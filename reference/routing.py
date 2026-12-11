# SPDX-License-Identifier: Apache-2.0
"""Evaluate a request from a frozen supply snapshot. All fixtures are invented."""

from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import json


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def instant(value):
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed.utcoffset() is not None else None


def money(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def all_in(option, policy, lots):
    charges = option.get("charges") or []
    codes = [line["code"] for line in charges]
    components = [part for code in codes for part in policy["catalog"].get(code, [code])]
    if sorted(components) != sorted(policy["required_components"]):
        return None
    if any(line.get("basis") != "lot" or line.get("currency") != policy["currency"]
           for line in charges):
        return None
    return money(sum(money(line["amount"]) for line in charges) * lots)


def evaluate(request, snapshot, policy, now, customer_price=None):
    """Return a decision; 'ready_to_hold' still requires a live reservation."""
    now = instant(now)
    if now is None:
        raise ValueError("Decision time must contain a UTC offset")
    result = {
        "request_id": request.get("id"), "decided_at": now.isoformat(),
        "policy": policy["version"], "snapshot_id": snapshot["id"],
        "fx_snapshot_id": snapshot["fx_id"], "catalog_version": policy["catalog_version"],
        "rounding": "half-up per cost line, then per total",
        "input_sha256": digest({"request": request, "snapshot": snapshot, "policy": policy}),
        "options": [],
    }

    def stop(reason, owner, action):
        return dict(result, state="blocked", reason=reason, owner=owner, next_action=action)

    required = (
        "id", "customer", "product", "spec", "origin", "destination", "service",
        "commercial_rule", "ready_at", "deliver_by", "litres", "lots",
    )
    missing = [key for key in required if request.get(key) in (None, "")]
    if missing:
        return stop("missing_request_fields", "pricing_desk", {"obtain": missing})
    ready, deadline = instant(request["ready_at"]), instant(request["deliver_by"])
    lots = request["lots"]
    if (not ready or not deadline or ready > deadline or type(lots) is not int or lots < 1
            or type(request["litres"]) is not int
            or request["litres"] != lots * policy["litres_per_lot"]):
        return stop("invalid_window_or_quantity", "pricing_desk", "correct the request")
    if request["commercial_rule"] not in policy["customer_rules"]:
        return stop("unknown_customer_rule", "pricing_desk", "verify customer agreement")
    rule = policy["customer_rules"][request["commercial_rule"]]
    if rule["customer"] != request["customer"] or instant(rule["valid_until"]) <= now:
        return stop("customer_rule_not_applicable", "pricing_desk", "verify customer agreement")
    if not instant(snapshot.get("valid_until")) or instant(snapshot["valid_until"]) <= now:
        return stop("snapshot_expired", "procurement", "refresh the supply snapshot")

    candidates = []
    for option in snapshot["options"]:
        record = {"id": option["id"]}
        result["options"].append(record)
        lift, delivery, cutoff, expiry = (
            instant(option.get(key)) for key in ("lift_at", "delivery_at", "cutoff_at", "valid_until")
        )
        legs = option.get("legs") or []
        path_matches = (
            all(all(leg.get(key) for key in ("from", "to", "party", "mode", "service"))
                for leg in legs)
            and bool(legs) and legs[0]["from"] == request["origin"]
            and legs[-1]["to"] == request["destination"]
            and all(a["to"] == b["from"] for a, b in zip(legs, legs[1:]))
        )
        gates = (
            ("product_or_lane_mismatch", option.get("product") == request["product"] and path_matches),
            ("spec_or_service_mismatch", option.get("spec") == request["spec"]
             and option.get("spec_status") in {"firm", "provisional"}
             and option.get("service") == request["service"]),
            ("customer_rule_rejects_path", path_matches
             and all(leg["mode"] in rule["allowed_modes"] for leg in legs)),
            ("supplier_terms_invalid", bool(option.get("agreement")) and bool(expiry and expiry > now)),
            ("screening_not_clear", option.get("screening") == "clear"),
            ("capacity_insufficient", bool(option.get("resource_id"))
             and option.get("available_lots", 0) >= lots
             and option.get("availability") in {"firm", "provisional"}),
            ("cutoff_expired_or_missing", bool(cutoff and now < cutoff)),
            ("cannot_meet_requested_window", bool(lift and delivery and cutoff
             and cutoff <= lift and ready <= lift <= delivery <= deadline)),
        )
        failure = next((reason for reason, passed in gates if not passed), None)
        if failure:
            record.update(status="excluded", reason=failure)
            continue
        purchase = all_in(option, policy, lots)
        if purchase is None or purchase <= 0:
            record.update(status="excluded", reason="missing_or_invalid_cost_components")
            continue
        exposure = option["extra_costs"]
        if not exposure["known"] or any(not contract["known"] for contract in snapshot["commitments"]):
            record.update(status="manual", reason="opportunity_cost_rule_unknown")
            continue
        penalties = sum(
            Decimal(c["penalty_per_lot"]) * min(
                lots, max(0, c["committed"] - c["lifted"] - c["forecast"])
            )
            for c in snapshot["commitments"] if c["id"] != option.get("contract_id")
        )
        opportunity = money(penalties + sum(Decimal(exposure[key]) for key in ("inventory", "hedge", "quality")))
        floor = money(policy["floor_per_lot"]) * lots
        price = money(rule["fixed_price_per_lot"]) * lots if rule.get("fixed_price_per_lot") else max(
            floor, money(purchase * (1 + Decimal(policy["markup"])))
        )
        record.update(status="eligible", purchase=str(purchase), opportunity=str(opportunity),
                      total=str(purchase + opportunity), sell_before_match=str(price))
        candidates.append((option, record))

    if any(row["status"] == "manual" for row in result["options"]):
        return stop("unpriced_commitment_or_exposure", "pricing_desk", "obtain an approved cost rule")
    if not candidates:
        return stop("no_eligible_option", "pricing_desk", "review exclusion reasons and obtain fresh options")

    # Fixed terms are hard gates. Prefer choices that can actually support a firm
    # quote, then score within that group. If only provisional choices remain,
    # score them for a conditional or indicative quote.
    def readiness(option):
        return (0 if option.get("estimated") else
                2 if option["availability"] == option["spec_status"] == "firm" else 1)

    quote_group = max(readiness(option) for option, _ in candidates)
    scored = [(option, row) for option, row in candidates if readiness(option) == quote_group]
    cheapest = min(Decimal(row["sell_before_match"]) for _, row in scored)
    weights = [Decimal(weight) for weight in policy["weights"]]
    for option, row in scored:
        parts = (cheapest / Decimal(row["sell_before_match"]), Decimal(option["reliability"]),
                 Decimal("1") if option["spec_status"] == "firm" else Decimal("0.5"),
                 Decimal("1") if option["availability"] == "firm" else Decimal("0.5"))
        row["score_parts"] = [str(part) for part in parts]
        row["score"] = str(sum(weight * part for weight, part in zip(weights, parts)))

    best = min(scored, key=lambda item: (-Decimal(item[1]["score"]), Decimal(item[1]["total"]), item[0]["id"]))
    threshold = Decimal(best[1]["score"]) - Decimal(policy["tolerance"])
    band = [(option, row) for option, row in scored if Decimal(row["score"]) >= threshold]
    choice, row = min(band, key=lambda item: (Decimal(item[1]["total"]), -Decimal(item[1]["score"]), item[0]["id"]))
    offered = Decimal(row["sell_before_match"])
    best_price = Decimal(best[1]["sell_before_match"])
    if not rule.get("fixed_price_per_lot") and max(floor, Decimal(row["purchase"])) <= best_price < offered:
        offered = best_price
    route = {key: choice[key] for key in ("id", "agreement", "resource_id", "legs",
             "lift_at", "delivery_at", "cutoff_at", "valid_until")}
    route.update(lots=lots, litres=request["litres"], product=request["product"], spec=request["spec"],
                 service=request["service"], origin=request["origin"], destination=request["destination"],
                 contract_id=choice.get("contract_id"))
    valid_until = min(instant(route["cutoff_at"]), instant(route["valid_until"]),
                      instant(snapshot["valid_until"]), instant(rule["valid_until"]))
    result.update(route=route, best_customer_option=best[0]["id"], band=[item[0]["id"] for item in band],
                  disclose_alternative=best[0]["id"] if choice["id"] != best[0]["id"] and offered != best_price else None,
                  promise={"customer": request["customer"], "product": request["product"], "spec": request["spec"],
                           "litres": request["litres"], "destination": request["destination"],
                           "service": request["service"], "deliver_by": request["deliver_by"],
                           "price": str(offered), "currency": policy["currency"]},
                  quote_expires_at=valid_until.isoformat())
    # The kernel receives the proposed *customer* amount after price matching and
    # returns its independent result plus a reference to the pricing transaction.
    reply, core_price = None, None
    if customer_price and quote_group == 2:
        try:
            reply = customer_price(request, route, result["promise"], policy)
            if reply and reply.get("reference") and reply.get("price") is not None:
                amount = money(reply["price"])
                if amount.is_finite():
                    core_price = amount
        except (InvalidOperation, OSError, TypeError, ValueError):
            core_price = None
    delta = core_price - offered if core_price is not None else None
    result["reconciliation"] = {
        "router_customer_price": str(offered), "core_customer_price": str(core_price) if core_price is not None else None,
        "delta": str(delta) if delta is not None else None, "core_reference": reply.get("reference") if reply else None,
        "source": reply.get("source") if reply else None,
    }
    if offered < max(floor, Decimal(row["purchase"])):
        return stop("price_below_authority", "pricing_lead", "review price under delegated authority")
    if quote_group == 0:
        return dict(result, state="indicative", owner="pricing_desk", next_action="confirm estimated costs")
    if quote_group == 1:
        return dict(result, state="conditional", owner="operations", next_action="confirm specification and availability")
    if delta is None or abs(delta) > Decimal(policy["reconciliation_tolerance"]):
        return dict(result, state="indicative", owner="pricing_desk", next_action="resolve the customer price reconciliation")
    if core_price < max(floor, Decimal(row["purchase"])):
        return stop("price_below_authority", "pricing_lead", "review price under delegated authority")
    result["promise"]["price"] = str(core_price)
    if choice["id"] != best[0]["id"] and core_price > best_price:
        result["disclose_alternative"] = best[0]["id"]
    return dict(result, state="ready_to_hold", owner="operations", next_action="reserve physical capacity and record the quote")
