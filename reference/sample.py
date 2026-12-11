# SPDX-License-Identifier: Apache-2.0
"""Fictional example and openly simulated external responses."""

from copy import deepcopy
from decimal import Decimal
import json

from .operations import Operations
from .routing import evaluate, money

NOW = "2026-12-11T08:00:00+00:00"
ACCEPTED_AT = "2026-12-11T08:30:00+00:00"
EXPIRY = "2026-12-11T12:00:00+00:00"
LIFT_AT = "2026-12-14T09:00:00+00:00"
DELIVERY_AT = "2026-12-14T15:00:00+00:00"
DEADLINE = "2026-12-14T18:00:00+00:00"
CUTOFF = "2026-12-14T07:00:00+00:00"
STOCK = {"BATCH-A": 1, "BATCH-B": 1, "BATCH-C": 1, "BATCH-D": 1}

REQUEST = {
    "id": "REQ-ULSD-0001", "customer": "CUSTOMER-01", "product": "ULSD",
    "spec": "SAMPLE-ULSD-01", "origin": "GATE-R1", "destination": "TERM-N1",
    "service": "bulk-delivery", "commercial_rule": "AG-01", "ready_at": "2026-12-14T08:00:00+00:00",
    "deliver_by": DEADLINE, "litres": 20000, "lots": 1,
}
POLICY = {
    "version": "BE-ENERGY-1.0", "catalog_version": "EK-1.0", "currency": "CU",
    "litres_per_lot": 20000, "floor_per_lot": "1650.00", "markup": "0.12",
    "required_components": ["PROD", "LOG", "TERM"], "catalog": {"ALL": ["PROD", "LOG", "TERM"]},
    "weights": ["0.50", "0.20", "0.20", "0.10"], "tolerance": "0.03",
    "reconciliation_tolerance": "0.01",
    "customer_rules": {"AG-01": {"customer": "CUSTOMER-01", "allowed_modes": ["road", "barge"],
                                 "valid_until": "2027-01-01T00:00:00+00:00"}},
}


def _option(key, mode, reliability, charges, cutoff=CUTOFF, status="firm"):
    return {
        "id": key, "resource_id": f"BATCH-{key}", "agreement": f"SUP-{key}", "product": "ULSD",
        "spec": "SAMPLE-ULSD-01", "spec_status": status, "availability": status,
        "service": "bulk-delivery", "lift_at": LIFT_AT, "delivery_at": DELIVERY_AT,
        "cutoff_at": cutoff, "valid_until": EXPIRY, "screening": "clear", "available_lots": 1,
        "reliability": reliability,
        "legs": [{"from": "GATE-R1", "to": "TERM-N1", "party": f"SUPPLIER-{key}",
                  "mode": mode, "service": "bulk-delivery"}],
        "extra_costs": {"inventory": "0", "hedge": "0", "quality": "0", "known": True},
        "charges": [{"code": code, "amount": amount, "currency": "CU", "basis": "lot"}
                    for code, amount in charges],
    }


SNAPSHOT = {
    "id": "SUPPLY-0800", "fx_id": "FX-CU-0800", "valid_until": EXPIRY,
    "commitments": [{"id": "TOP-A", "committed": 40, "lifted": 36, "forecast": 3,
                     "penalty_per_lot": "400", "known": True}],
    "options": [
        dict(_option("A", "road", "0.92", [("PROD", "1400"), ("LOG", "110"), ("TERM", "50")]),
             contract_id="TOP-A"),
        _option("B", "road", "0.85", [("ALL", "1500")]),
        _option("C", "barge", "0.80", [("PROD", "1420"), ("LOG", "150"), ("TERM", "50")], status="provisional"),
        _option("D", "road", "0.88", [("ALL", "1480")], cutoff="2026-12-11T07:00:00+00:00"),
    ],
}


def simulated_customer_price(request, route, proposal, policy):
    # Fixed, separate fixture for the base contract and customer-facing prices.
    # No signal from a production ERP or CTRM is implied.
    amount_per_lot = {"A": "1680.00", "B": "1680.00", "C": "1814.40", "D": "1657.60"}
    return {"price": str(money(Decimal(amount_per_lot[route["id"]]) * route["lots"])),
            "reference": "SIMULATED-PRICE-ACK", "source": "simulation"}


def data():
    return deepcopy((REQUEST, SNAPSHOT, POLICY))


def main():
    request, snapshot, policy = data()
    model = Operations(":memory:", STOCK)
    decision = evaluate(request, snapshot, policy, NOW, simulated_customer_price)
    model.quote(decision, NOW)
    model.accept(request["id"], 1, ACCEPTED_AT, request["customer"])
    model.refuse_supply(request["id"], 1, "2026-12-11T08:40:00+00:00", "ops-demo",
                        "supplier A declined", "BATCH-A")
    snapshot["id"] = "SUPPLY-0845"
    snapshot["options"][0]["available_lots"] = 0
    replacement = evaluate(request, snapshot, policy, "2026-12-11T08:45:00+00:00", simulated_customer_price)
    version = model.replace(request["id"], 1, replacement, "2026-12-11T08:46:00+00:00",
                            "ops-demo", "supplier B confirmed distinct capacity")
    model.nominate(request["id"], version, "2026-12-11T08:47:00+00:00", "ops-demo", "NOM-B-DEMO")
    print(json.dumps({"evidence": "SAMPLE DATA", "events": model.history(request["id"])},
                     indent=2, ensure_ascii=False, sort_keys=True))
    model.close()


if __name__ == "__main__":
    main()
