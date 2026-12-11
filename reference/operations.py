# SPDX-License-Identifier: Apache-2.0
"""A transactional model for a sample quote, reservation, and nomination."""

from contextlib import contextmanager
from decimal import Decimal
from hmac import compare_digest
import json
import sqlite3

from .routing import digest, instant


class RoutingError(Exception):
    """A transition is refused with an explicit operational reason."""


class Operations:
    def __init__(self, path, stock):
        self.db = sqlite3.connect(path, isolation_level=None, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS stock
                (resource TEXT PRIMARY KEY, lots INTEGER NOT NULL CHECK(lots >= 0),
                 blocked INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS jobs
                (id TEXT PRIMARY KEY, version INTEGER, state TEXT, decision TEXT);
            CREATE TABLE IF NOT EXISTS holds
                (job TEXT PRIMARY KEY, resource TEXT, lots INTEGER, expires TEXT, state TEXT);
            CREATE TABLE IF NOT EXISTS events
                (job TEXT, seq INTEGER, body TEXT, hash TEXT, PRIMARY KEY(job, seq));
            CREATE TRIGGER IF NOT EXISTS events_no_update
                BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT, 'append only'); END;
            CREATE TRIGGER IF NOT EXISTS events_no_delete
                BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT, 'append only'); END;
        """)
        with self.write():
            self.db.executemany("INSERT OR IGNORE INTO stock(resource, lots) VALUES (?, ?)", stock.items())

    def close(self):
        self.db.close()

    @contextmanager
    def write(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def get(self, job):
        row = self.db.execute("SELECT * FROM jobs WHERE id=?", (job,)).fetchone()
        if row is None:
            raise RoutingError("unknown_request")
        return row["version"], row["state"], json.loads(row["decision"])

    def set_job(self, job, version, state, decision):
        self.db.execute(
            "INSERT INTO jobs VALUES (?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET "
            "version=excluded.version, state=excluded.state, decision=excluded.decision",
            (job, version, state, json.dumps(decision)),
        )

    def event(self, job, version, state, actor, now, **detail):
        last = self.db.execute("SELECT seq, hash FROM events WHERE job=? ORDER BY seq DESC LIMIT 1", (job,)).fetchone()
        sequence = last["seq"] + 1 if last else 1
        body = dict(job=job, sequence=sequence, version=version, state=state, actor=actor,
                    at=now, previous_hash=last["hash"] if last else None, **detail)
        self.db.execute("INSERT INTO events VALUES (?, ?, ?, ?)", (job, sequence, json.dumps(body), digest(body)))

    def history(self, job):
        return [dict(json.loads(row["body"]), sha256=row["hash"]) for row in
                self.db.execute("SELECT body, hash FROM events WHERE job=? ORDER BY seq", (job,))]

    def verify_history(self, job):
        previous = None
        for sequence, event in enumerate(self.history(job), 1):
            signature = event.pop("sha256")
            if event["previous_hash"] != previous or event["sequence"] != sequence or not compare_digest(signature, digest(event)):
                return False
            previous = signature
        return previous is not None

    def hold(self, job, decision, now, state):
        at, expires = instant(now), instant(decision["quote_expires_at"])
        if not at or not expires or at >= expires:
            raise RoutingError("quote_or_nomination_window_expired")
        route = decision["route"]
        resource = route["resource_id"]
        row = self.db.execute("SELECT lots, blocked FROM stock WHERE resource=?", (resource,)).fetchone()
        holds = self.db.execute("SELECT lots, state, expires FROM holds WHERE resource=? AND job<>?", (resource, job))
        used = sum(other["lots"] for other in holds if other["state"] != "offered" or instant(other["expires"]) > at)
        if row is None or row["blocked"] or row["lots"] - used < route["lots"]:
            return False
        self.db.execute(
            "INSERT INTO holds VALUES (?, ?, ?, ?, ?) ON CONFLICT(job) DO UPDATE SET "
            "resource=excluded.resource, lots=excluded.lots, expires=excluded.expires, state=excluded.state",
            (job, resource, route["lots"], decision["quote_expires_at"], state),
        )
        return True

    def quote(self, decision, now):
        job = decision["request_id"]
        if not job:
            raise RoutingError("attach an intake identifier before writing a job")
        with self.write():
            existing = self.db.execute("SELECT state, decision FROM jobs WHERE id=?", (job,)).fetchone()
            if existing:
                if json.loads(existing["decision"]) != decision:
                    raise RoutingError("existing_request_requires_explicit_transition")
                return existing["state"]
            return self.record_quote(job, 1, decision, now, "router", None)

    def review_quote(self, decision, version, now, actor, reason):
        if not actor or not reason:
            raise RoutingError("actor_and_reason_required")
        job = decision["request_id"]
        with self.write():
            current, state, _ = self.get(job)
            if current != version or state not in {"blocked", "conditional", "indicative", "blocked_capacity"}:
                raise RoutingError("quote_is_not_pending_review")
            return self.record_quote(job, version + 1, decision, now, actor, reason)

    def record_quote(self, job, version, decision, now, actor, reason):
        state = decision["state"]
        if state == "ready_to_hold":
            state = "offered" if self.hold(job, decision, now, "offered") else "blocked_capacity"
        self.set_job(job, version, state, decision)
        self.event(job, version, state, actor, now, decision=decision, reason=reason,
                   owner="operations" if state == "blocked_capacity" else decision["owner"],
                   next_action="obtain fresh capacity" if state == "blocked_capacity" else
                   "send the firm quote" if state == "offered" else decision["next_action"])
        return state

    def accept(self, job, version, now, customer):
        with self.write():
            current, state, decision = self.get(job)
            if state != "offered" or current != version or customer != decision["promise"]["customer"]:
                raise RoutingError("quote_version_or_customer_mismatch")
            if instant(now) is None or instant(now) >= instant(decision["quote_expires_at"]):
                raise RoutingError("quote_or_nomination_window_expired")
            self.db.execute("UPDATE holds SET state='accepted' WHERE job=?", (job,))
            self.set_job(job, version, "accepted", decision)
            self.event(job, version, "accepted", customer, now, next_action="operations sends the nomination")

    def nominate(self, job, version, now, actor, reference):
        if not actor or not reference:
            raise RoutingError("operator_and_nomination_reference_required")
        with self.write():
            current, state, decision = self.get(job)
            if current != version:
                raise RoutingError("stale_job_version")
            if state == "nominated":
                previous = self.history(job)[-1]
                if previous.get("nomination_reference") == reference:
                    return
                raise RoutingError("different_nomination_already_recorded")
            if state != "accepted":
                raise RoutingError("nomination_requires_accepted_state")
            if instant(now) is None or instant(now) >= instant(decision["route"]["cutoff_at"]):
                raise RoutingError("nomination_cutoff_expired")
            reservation = self.db.execute(
                "SELECT holds.state, stock.blocked FROM holds JOIN stock ON holds.resource=stock.resource WHERE holds.job=?",
                (job,),
            ).fetchone()
            if not reservation or reservation["state"] != "accepted" or reservation["blocked"]:
                raise RoutingError("nomination_requires_active_reservation")
            self.set_job(job, version, "nominated", decision)
            self.event(job, version, "nominated", actor, now, nomination_reference=reference,
                       next_action="await confirmed lift")

    def lift(self, job, version, now, actor, reference):
        if not actor or not reference:
            raise RoutingError("actor_and_lift_reference_required")
        with self.write():
            current, state, decision = self.get(job)
            if current != version or state != "nominated":
                raise RoutingError("lift_requires_current_nomination")
            self.db.execute("UPDATE holds SET state='consumed' WHERE job=?", (job,))
            self.set_job(job, version, "lifted", decision)
            self.event(job, version, "lifted", actor, now, lift_reference=reference,
                       contract_id=decision["route"]["contract_id"], lots=decision["route"]["lots"])

    def refuse_supply(self, job, version, now, actor, reason, failed_resource, closure_ref=None):
        if not actor or not reason:
            raise RoutingError("actor_and_reason_required")
        with self.write():
            current, state, decision = self.get(job)
            if version != current or state not in {"accepted", "nominated"}:
                raise RoutingError("there_is_no_current_accepted_job")
            if decision["route"]["resource_id"] != failed_resource:
                raise RoutingError("failed_resource_does_not_match_job")
            self.db.execute("UPDATE stock SET blocked=1 WHERE resource=?", (failed_resource,))
            self.db.execute("DELETE FROM holds WHERE job=?", (job,))
            self.set_job(job, version, "blocked_replan", decision)
            self.event(job, version, "blocked_replan", actor, now, reason=reason,
                       failed_resource=failed_resource, promise=decision["promise"],
                       previous_nomination_closed=state != "nominated" or bool(closure_ref),
                       closure_ref=closure_ref,
                       owner="operations", next_action="secure a replacement and check the existing promise")

    def close_previous_nomination(self, job, version, now, actor, closure_ref):
        if not actor or not closure_ref:
            raise RoutingError("actor_and_closure_reference_required")
        with self.write():
            current, state, _ = self.get(job)
            if current != version or state != "blocked_replan":
                raise RoutingError("job_is_not_blocked_for_replan")
            previous = self.history(job)[-1]
            self.event(job, version, state, actor, now, failed_resource=previous["failed_resource"],
                       previous_nomination_closed=True, closure_ref=closure_ref, owner="operations",
                       next_action="secure a replacement and check the existing promise")

    def replace(self, job, old_version, decision, now, actor, reason, approval=None):
        if not actor or not reason:
            raise RoutingError("actor_and_reason_required")
        with self.write():
            version, state, old = self.get(job)
            if old_version != version or state != "blocked_replan" or decision["request_id"] != job:
                raise RoutingError("job_is_not_blocked_for_replan")
            if decision["state"] != "ready_to_hold" or decision["snapshot_id"] == old["snapshot_id"]:
                raise RoutingError("replacement_requires_valid_result_from_fresh_snapshot")
            previous = self.history(job)[-1]
            if not previous["previous_nomination_closed"]:
                raise RoutingError("previous_nomination_still_open")
            failed_resource = previous["failed_resource"]
            if decision["route"]["resource_id"] == failed_resource:
                raise RoutingError("replacement_uses_failed_physical_capacity")
            before, after = old["promise"], decision["promise"]
            if before != after:
                approval = approval or {}
                price_changed = (Decimal(before["price"]) != Decimal(after["price"])
                                 or before["currency"] != after["currency"])
                if (approval.get("revised_promise") != after or not approval.get("customer_acceptance_ref")
                        or not approval.get("operations_lead") or (price_changed and not approval.get("pricing_lead"))):
                    raise RoutingError("revised_promise_requires_recorded_authority_and_customer_acceptance")
            if not self.hold(job, decision, now, "accepted"):
                raise RoutingError("replacement_capacity_unavailable")
            self.set_job(job, version + 1, "accepted", decision)
            self.event(job, version + 1, "accepted", actor, now, reason=reason, previous_promise=before,
                       new_promise=after, approval=approval, decision=decision,
                       next_action="operations sends the replacement nomination")
            return version + 1
