# SPDX-License-Identifier: Apache-2.0
import sqlite3
from tempfile import TemporaryDirectory
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import unittest

from reference.operations import Operations, RoutingError
from reference.routing import evaluate
from reference.sample import ACCEPTED_AT, CUTOFF, NOW, STOCK, data, simulated_customer_price

REPLAN = "2026-12-11T08:45:00+00:00"


class RoutingTest(unittest.TestCase):
    def setUp(self):
        self.request, self.supply, self.policy = data()
        self.job = self.request["id"]
        self.ops = Operations(":memory:", STOCK)
        self.addCleanup(self.ops.close)

    def decision(self, core=simulated_customer_price, now=NOW):
        return evaluate(self.request, self.supply, self.policy, now, core)

    def refusal(self):
        self.assertEqual(self.ops.quote(self.decision(), NOW), "offered")
        self.ops.accept(self.job, 1, ACCEPTED_AT, self.request["customer"])
        self.ops.refuse_supply(self.job, 1, REPLAN, "op-1", "supplier declined", "BATCH-A")
        self.supply["id"] = "FRESH-SUPPLY"
        self.supply["options"][0]["available_lots"] = 0

    def test_base_case(self):
        result = self.decision()
        self.assertEqual((result["route"]["id"], result["promise"]["price"]), ("A", "1680.00"))
        self.assertEqual(result["best_customer_option"], "B")
        self.assertEqual(result["reconciliation"]["delta"], "0.00")
        self.assertEqual(result["state"], "ready_to_hold")
        self.assertEqual(result["route"]["legs"][0]["to"], self.request["destination"])

    def test_no_take_or_pay_shortfall(self):
        self.supply["commitments"][0]["forecast"] = 4
        self.assertEqual(self.decision()["route"]["id"], "B")

    def test_missing_request_fields(self):
        del self.request["ready_at"], self.request["destination"]
        result = self.decision()
        self.assertEqual(result["state"], "blocked")
        self.assertEqual(result["owner"], "pricing_desk")
        self.assertEqual(result["next_action"]["obtain"], ["destination", "ready_at"])

    def test_wrong_terminal_blocks(self):
        self.request["destination"] = "WRONG"
        self.assertEqual(self.decision()["reason"], "no_eligible_option")

    def test_corrected_request_writes_new_quote_version(self):
        correct_destination = self.request.pop("destination")
        self.assertEqual(self.ops.quote(self.decision(), NOW), "blocked")
        self.request["destination"] = correct_destination
        self.assertEqual(self.ops.review_quote(self.decision(), 1, NOW, "desk", "terminal confirmed"), "offered")
        events = self.ops.history(self.job)
        self.assertEqual([(e["version"], e["state"]) for e in events], [(1, "blocked"), (2, "offered")])
        self.assertEqual(events[1]["reason"], "terminal confirmed")

    def test_nonmatching_customer_rule_blocks(self):
        self.request["customer"] = "WRONG"
        self.assertEqual(self.decision()["reason"], "customer_rule_not_applicable")

    def test_customer_mode_rule_precedes_ranking(self):
        self.policy["customer_rules"]["AG-01"]["allowed_modes"] = ["barge"]
        result = self.decision()
        self.assertEqual(result["route"]["id"], "C")
        self.assertEqual(result["state"], "conditional")

    def test_fixed_customer_price(self):
        self.policy["customer_rules"]["AG-01"]["fixed_price_per_lot"] = "1700.00"
        result = self.decision(core=lambda *_: {"price": "1700.00", "reference": "TEST"})
        self.assertEqual(result["state"], "ready_to_hold")
        self.assertEqual(result["promise"]["price"], "1700.00")

    def test_cutoff_vs_current_time_and_supply_validity(self):
        self.assertEqual(self.decision()["options"][3]["reason"], "cutoff_expired_or_missing")
        self.assertEqual(self.decision(now=CUTOFF)["reason"], "snapshot_expired")
        self.supply["valid_until"] = "2026-12-15T00:00:00+00:00"
        for candidate in self.supply["options"]:
            candidate["valid_until"] = self.supply["valid_until"]
        self.assertEqual(self.decision(now=CUTOFF)["reason"], "no_eligible_option")

    def test_delivery_window_is_a_hard_gate(self):
        self.request["deliver_by"] = "2026-12-14T14:00:00+00:00"
        self.assertEqual(self.decision()["options"][0]["reason"], "cannot_meet_requested_window")

    def test_missing_screening_excludes_candidate(self):
        del self.supply["options"][0]["screening"]
        result = self.decision()
        self.assertEqual(result["options"][0]["reason"], "screening_not_clear")
        self.assertEqual(result["route"]["id"], "B")

    def test_missing_cost_and_unreadable_contract(self):
        self.supply["options"][0]["charges"].pop()
        result = self.decision()
        self.assertEqual(result["options"][0]["reason"], "missing_or_invalid_cost_components")
        self.supply["commitments"][0]["known"] = False
        self.assertEqual(self.decision()["reason"], "unpriced_commitment_or_exposure")

    def test_price_reconciliation_uses_customer_total(self):
        for price, state, difference in (("1560.00", "indicative", "-120.00"),
                                          ("1680.01", "ready_to_hold", "0.01"),
                                          ("1680.02", "indicative", "0.02")):
            with self.subTest(price=price):
                result = self.decision(core=lambda *_: {"price": price, "reference": "TEST"})
                self.assertEqual(result["reconciliation"]["delta"], difference)
                self.assertEqual(result["state"], state)
                if state == "ready_to_hold":
                    self.assertEqual(result["promise"]["price"], price)
        self.assertEqual(self.decision(core=None)["state"], "indicative")
        self.assertEqual(self.decision(core=lambda *_: {"price": "NaN", "reference": "TEST"})["state"], "indicative")

    def test_capacity_contention_and_idempotent_quote(self):
        result = self.decision()
        self.assertEqual(self.ops.quote(result, NOW), "offered")
        self.assertEqual(self.ops.quote(result, NOW), "offered")
        self.assertEqual(len(self.ops.history(self.job)), 1)
        self.request["id"] = "ANOTHER"
        self.assertEqual(self.ops.quote(self.decision(), NOW), "blocked_capacity")

    def test_two_writers_cannot_reserve_one_lot(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.sqlite3"
            Operations(path, STOCK).close()
            first = self.decision()
            self.request["id"] = "OTHER"
            second = self.decision()

            def offer(decision):
                ops = Operations(path, STOCK)
                try:
                    return ops.quote(decision, NOW)
                finally:
                    ops.close()

            with ThreadPoolExecutor(max_workers=2) as pool:
                self.assertCountEqual(pool.map(offer, [first, second]), ["blocked_capacity", "offered"])

    def test_expired_quote_cannot_be_accepted(self):
        self.ops.quote(self.decision(), NOW)
        with self.assertRaisesRegex(RoutingError, "expired"):
            self.ops.accept(self.job, 1, "2026-12-11T12:00:00+00:00", self.request["customer"])

    def test_shared_failed_batch_cannot_be_reused(self):
        self.refusal()
        self.supply["options"][1]["resource_id"] = "BATCH-A"
        with self.assertRaisesRegex(RoutingError, "failed_physical_capacity"):
            self.ops.replace(self.job, 1, self.decision(now=REPLAN), REPLAN, "op-1", "alternate rate")
        self.assertEqual(self.ops.get(self.job)[1], "blocked_replan")

    def test_failed_batch_cannot_be_reserved_from_stale_view(self):
        stale_request = dict(self.request, id="SECOND")
        stale_decision = evaluate(stale_request, self.supply, self.policy, NOW, simulated_customer_price)
        self.refusal()
        self.assertEqual(self.ops.quote(stale_decision, REPLAN), "blocked_capacity")

    def test_open_prior_nomination_blocks_replacement(self):
        self.ops.quote(self.decision(), NOW)
        self.ops.accept(self.job, 1, ACCEPTED_AT, self.request["customer"])
        self.ops.nominate(self.job, 1, ACCEPTED_AT, "op-1", "NOM-A")
        self.ops.refuse_supply(self.job, 1, REPLAN, "op-1", "capacity lost", "BATCH-A")
        self.supply["id"] = "FRESH-SUPPLY"
        self.supply["options"][0]["available_lots"] = 0
        with self.assertRaisesRegex(RoutingError, "previous_nomination_still_open"):
            self.ops.replace(self.job, 1, self.decision(now=REPLAN), REPLAN, "op-1", "distinct capacity")
        self.ops.close_previous_nomination(self.job, 1, REPLAN, "op-1", "CANCEL-A")
        self.assertEqual(self.ops.replace(self.job, 1, self.decision(now=REPLAN), REPLAN,
                                          "op-1", "distinct capacity"), 2)

    def test_replacement_preserves_promise_and_records_nomination_once(self):
        self.refusal()
        self.assertEqual(self.ops.replace(self.job, 1, self.decision(now=REPLAN), REPLAN, "op-1",
                                          "distinct capacity"), 2)
        with self.assertRaisesRegex(RoutingError, "stale_job_version"):
            self.ops.nominate(self.job, 1, REPLAN, "op-1", "NOM-B")
        self.ops.nominate(self.job, 2, REPLAN, "op-1", "NOM-B")
        self.ops.nominate(self.job, 2, REPLAN, "op-1", "NOM-B")
        self.assertEqual([e["state"] for e in self.ops.history(self.job)],
                         ["offered", "accepted", "blocked_replan", "accepted", "nominated"])
        self.ops.lift(self.job, 2, "2026-12-14T09:00:00+00:00", "op-1", "LIFT-B")
        self.assertEqual(self.ops.history(self.job)[-1]["lift_reference"], "LIFT-B")
        self.assertTrue(self.ops.verify_history(self.job))

    def test_changed_customer_promise_requires_approval(self):
        self.refusal()
        self.request["deliver_by"] = "2026-12-15T18:00:00+00:00"
        self.policy["customer_rules"]["AG-01"]["fixed_price_per_lot"] = "1700.00"
        result = self.decision(now=REPLAN, core=lambda *_: {"price": "1700.00", "reference": "TEST"})
        with self.assertRaisesRegex(RoutingError, "requires_recorded_authority"):
            self.ops.replace(self.job, 1, result, REPLAN, "ops", "later delivery")
        approval = {"revised_promise": result["promise"], "customer_acceptance_ref": "CUSTOMER-ACK",
                    "operations_lead": "ops-lead"}
        with self.assertRaisesRegex(RoutingError, "requires_recorded_authority"):
            self.ops.replace(self.job, 1, result, REPLAN, "ops", "later delivery", approval)
        approval["pricing_lead"] = "price-lead"
        self.ops.replace(self.job, 1, result, REPLAN, "ops", "later delivery", approval)
        event = self.ops.history(self.job)[-1]
        self.assertNotEqual(event["previous_promise"], event["new_promise"])
        self.assertEqual(event["approval"]["customer_acceptance_ref"], "CUSTOMER-ACK")

    def test_audit_history_is_append_only(self):
        self.ops.quote(self.decision(), NOW)
        self.assertTrue(self.ops.verify_history(self.job))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "append only"):
            self.ops.db.execute("UPDATE events SET body='{}'")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "append only"):
            self.ops.db.execute("DELETE FROM events")


if __name__ == "__main__":
    unittest.main()
