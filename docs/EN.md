## Abstract

A request for 20,000 litres of ULSD may have several commercially attractive supply options. Dispatch first needs to know which options can deliver the agreed service at the specified terminal within the required window. Only those options are priced and ranked. For comparable options, customer value determines a tolerance band. Within that band, the router chooses the lowest all-in purchase cost plus attributable opportunity cost.

The result is a supply plan with a counterparty, quantity, physical path, lifting and delivery times, and a nomination deadline. A firm quote also requires a confirmed customer price and a physical reservation. If supply fails after acceptance, Operations takes ownership. A replacement may change the customer promise only with recorded approval and customer acceptance.

<div class="callout"><strong>Evidence.</strong> The values, counterparties, and time windows are fictional. The accompanying package tests behaviour with SAMPLE DATA and a simulated core-system response. There is no evidence from a connected ERP, CTRM, or terminal and no field measurement.</div>

<div class="cover-index">

| Section | Page |
|---|---:|
| Request and eligibility | 2 |
| Selecting a supply option | 3 |
| Customer price and quote release | 4 |
| Nomination and replacement supply | 5 |
| Ownership and audit record | 6 |
| Test cases and the pilot decision | 7 |
| System boundaries and sources | 8 |

</div>

<!-- page -->
## 1 · Request and eligibility

Intake assigns a unique request ID. Pricing checks whether the request contains enough information to decide. The supply book provides time-stamped candidates. Each candidate refers to a **physical resource**, such as a batch or reservable slot. Two supply offers can refer to the same resource.

| Request data | Check before selection |
|---|---|
| Request ID, customer, and current customer agreement | Verify identity and applicability. The agreement sets allowed modes, service, and any fixed price. |
| Product, required specification, quantity, and unit | Match specification, lot size, and evidenced quantity. |
| Origin, destination terminal, ready time, and delivery deadline | Validate the path and end-to-end window. Timestamps include a UTC offset. |
| Responsibility and service scope | Derive from the customer agreement before production use. The sample lane uses a predefined gate-to-terminal service. |

**Check order.** The record captures the first failed candidate check and its reason. Excluded candidates receive no customer score.

| Step | Hard rule |
|---|---|
| Request and data version | Mandatory fields, customer agreement, and a current snapshot must be present. |
| 1 · Product, path, service | Specification, continuous legs, destination, service, and allowed modes must match. |
| 2 · Supply terms and compliance | Supply agreement and offer must be valid. Missing or adverse screening excludes the option. In production, the system of record owns credit approval. |
| 3 · Quantity, deadline, and service window | Require a resource ID and enough capacity. Decide **before** the nomination deadline, which must precede or coincide with lifting. Lift and deliver within the customer window. |
| 4 · Cost basis | Charges must be complete, per lot, and in the same currency. The desk obtains missing costs. |

<div class="callout"><strong>Incomplete file.</strong> The Pricing Desk receives the missing terminal field. Once it obtains the value, it rechecks the request and saves a new version. Missing counterparty clearance excludes the candidate. If nothing remains, the Pricing Desk reviews the recorded exclusions.</div>

A provisional specification or availability can support only a conditional quote in the model. A specification mismatch excludes the option. Provisional and estimated candidates rank behind comparable firm options.

<!-- page -->
## 2 · Selecting a supply option

The router scores candidates within the best available quote class. Firm options take precedence. If none qualify, provisional options can support a conditional quote. If only estimates are available, the quote remains indicative. If an unapproved or missing cost rule can affect the choice, the Pricing Desk takes over.

1. Calculate customer value **S** from selling price, delivery reliability, specification status, and availability. The example weights are 0.50 / 0.20 / 0.20 / 0.10. The price score is the lowest selling price in the scored group divided by the candidate’s selling price.
2. Keep candidates with **S ≥ Smax − δ**. In the example δ is 0.03. Ties for the best customer option go to lower total cost, then to the option ID.
3. Minimise **A + m** within the band. A is all-in purchase cost. m covers volume commitments, inventory, hedge and quality costs to the extent they are outside A. Ties on total cost go to higher customer value, then to the option ID.

### Worked model · 20,000 litres of ULSD

One lot from GATE-R1 to TERM-N1, ready on 14 December at 08:00 UTC for delivery by 18:00 UTC. The decision time is 11 December at 08:00 UTC. CU are fictional currency units.

| Option | Purchase A | Sell before match | S | m | Result |
|---|---:|---:|---:|---:|---|
| A · Contract, road | 1,560 | 1,747.20 | 0.965 | 0 | Selected |
| B · Spot, road | 1,500 | 1,680.00 | 0.970 | 400 | Best customer option |
| C · Barge | 1,620 | — | — | — | Provisional, separate quote class |
| D · Futures + truck | 1,480 | — | — | — | 07:00 UTC deadline already passed |

Contract A has 40 committed lots, 36 confirmed lifts, and three further lots in the forecast. The charge for one missing lot is 400 CU. In the model A costs 1,560 CU and B costs 1,900 CU in total. B wins if there is no expected shortfall. For A, the customer receives B’s price of **1,680 CU** because it covers the 1,650 CU price floor and purchase cost. At the same selling price, the model gives 120 CU for A and −220 CU for B after opportunity cost.

<div class="fine">Source · Accompanying package, <code>reference/sample.py</code> and <code>examples/sample_trace.json</code>. Customer scores are rounded for display. Band membership uses the unrounded values. All values are SAMPLE DATA.</div>

<!-- page -->
## 3 · Customer price and quote release

The commercial system of record returns the final customer amount. The router passes the supply and pricing components with the agreement, version, currency, and rounding identifiers. The confirmed price must cover the same request, service, and quantity.

A valid customer agreement takes precedence. Without a fixed price, apply markup to all-in cost and enforce the price floor. Match the best customer option only if its lower price covers both the floor and the purchase cost of the selected option. If matching is unavailable, disclose the better alternative. A price below delegated authority goes to the Pricing Lead.

<div class="flow">
<div><strong>01 · Calculate</strong><span>Compute the price after customer terms and matching.</span></div>
<div><strong>02 · Reconcile</strong><span>Check the core-system customer amount and reference.</span></div>
<div><strong>03 · Reserve</strong><span>Reserve the quantity against the physical resource.</span></div>
<div><strong>04 · Send</strong><span>Record the quote version, expiry, and customer promise.</span></div>
</div>

| Quote status | Trigger | Action |
|---|---|---|
| Blocked | Required input, eligible option, pricing approval, or available capacity missing | Hold automatic sending. Assign and resolve the recorded cause. |
| Indicative | Estimated costs, no price response, or absolute difference > 0.01 CU | The Pricing Desk resolves the price basis or interface. Booking stays blocked. |
| Conditional | Specification or availability is provisional | Operations obtains the missing confirmation before rechecking. |
| Firm | Firm service, reconciliation within tolerance, active reservation, and approvals | Send a versioned quote at the system-of-record amount with an expiry time. |

**Control case.** A’s expected customer amount is 1,680 CU. If the core system returns 1,680 CU, the difference is 0.00 CU. If it returns the purchase cost of 1,560 CU, the difference is −120 CU. Only the first clears the pricing check. Log both amounts, the signed difference, and the pricing reference.

<div class="callout"><strong>Reservation and lifting are distinct events.</strong> A reservation holds physical quantity until the quote expires. Timely acceptance keeps it assigned to the order. Only a confirmed lift counts towards contractual fulfilment.</div>

<!-- page -->
## 4 · Nomination and replacement supply

Operations receives a plan tied to the accepted quote version. It contains the supply agreement and counterparty, resource ID, product and specification, quantity and unit, legs with origin, destination, party, mode, and service, plus lifting time, delivery time, and nomination deadline. The record shows the promised latest delivery, customer price, and subsequent changes.

| Transition | Condition for the next action |
|---|---|
| Offered → accepted | Correct customer and current version within the validity window. The reservation stays with the order. |
| Accepted → nominated | Operations checks version, deadline, and reservation. In production the adapter sends with a stable key and reconciles retries with the counterparty. |
| Nominated → lifted | Capture confirmation with reference, timestamp, agreement, and quantity. The system of record then advances contractual fulfilment. |
| Accepted or nominated → blocked | Refusal or loss of capacity. Operations stops execution, records cause and resource, and resolves any nomination already sent. |
| Blocked → replacement version | Check a fresh snapshot, exclude the failed resource, and reserve replacement capacity. Check the customer promise again. |

### The 06:10 case

The customer accepted A at 1,680 CU. Supplier A declines. The refreshed snapshot shows B as a second rate on **the same batch**. The order remains blocked and B cannot be nominated. The supply line changed. The failed physical resource is the same. The block also applies to new requests using older snapshots.

If B has confirmed, separate capacity and preserves destination, quantity, specification, service, delivery deadline, and price, Operations reserves the lot and releases a replacement version for nomination. If B can deliver only after the promised deadline, the order remains blocked. The Operations Lead approves the changed service. The Pricing Lead also signs if the price changes. The revised version can be nominated after documented customer acceptance.

<div class="callout"><strong>Testable result.</strong> The reference model rejects a replacement on the failed batch. With distinct capacity and the same promise it records version 2. It rejects a nomination against version 1.</div>

<div class="fine">If a nomination was already sent, Operations needs a refusal or cancellation reference before releasing a replacement.</div>

<!-- page -->
## 5 · Ownership and audit record

Executive management approves the policy and its limits. An individual approval records the case, authorised person, reason, and effect. A commercial override cannot clear hard product, compliance, or capacity gates.

| Trigger | Owner | Next action |
|---|---|---|
| Missing field, missing price response, or price mismatch | Pricing Desk | Obtain the input or clarify the price response, then rerun the checks. |
| Unclear terms, cost basis, or volume rule | Procurement | Evidence the applicable source or rule. The Pricing Desk retains the case. |
| Screening incomplete | Compliance | Check the actual parties and movement. The candidate stays blocked. |
| Capacity unavailable, supplier declines, or deadline has passed | Operations | Stop nomination and verify current, separate replacement capacity. |
| Customer promise needs to change | Operations Lead and, for a price change, Pricing Lead | Approve the change, evidence customer acceptance, and release a new version. |
| Price below delegated floor | Pricing Lead | Review the specific case. Keep it blocked pending recorded approval. |

### What the journal must show

- **Before selection.** Request ID and input state, decision time, policy version, provenance and snapshots, currency, and rounding. Rates need both commercial validity and the time at which the system knew them.
- **At selection.** Candidates with exclusions or score components, total costs, band, selected option, quote class, both customer amounts with difference and price reference.
- **During execution.** Quote and job versions, resource ID, acceptance, nomination, lift, and where applicable the block reason, actor, old and new promises, approval, and customer reference.

Each action appends to the journal. The reference model blocks event updates and deletes with SQLite triggers and links events with hashes. Production acceptance must cover authorised write paths, retention, and external backups. The protected record holds purchase prices and confidential terms. The customer view shows the terms of the offer.

<div class="fine">The reference checks and logs approval fields. Production systems must verify identities, permissions, and external acceptance references.</div>

<!-- page -->
## 6 · Test cases and the pilot decision

The Python and SQLite reference checks rules and transitions with fictional data and core-system responses.

| Input or event | Expected result |
|---|---|
| Destination terminal or ready time missing | Blocked. Pricing Desk receives the field names. |
| Wrong terminal, expired deadline, or no screening response | Exclude the affected candidate. |
| Core system returns 1,680 instead of 1,560 CU | 1,680 CU reconciles. 1,560 CU yields −120 CU and an indicative quote. |
| Concurrent requests for the same last lot | One reservation wins. The other request is blocked and assigned to Operations. |
| Supplier declines after acceptance and B uses the same batch | Job stays blocked. Only distinct, confirmed capacity permits a replacement. |
| Replacement changes price or service promise | Blocked pending required approvals and evidence of customer acceptance. |
| Nomination against old version or repeat transmission | Reject the old version. Record a repeated nomination once. |

### Approval for a pilot

Start with one product family and lane. Procurement and data owners sign off on which sources, rates, capacity IDs, and usage rights are complete and current. Architecture proves the interfaces for customer pricing, reservations, and nominations. Operations tests the fallback to manual dispatch.

In shadow operation, the desk and the model process the same eligible requests with sending disabled. Controlling compares decision time, escalations, promise fulfilment, quote-to-invoice variance, and contribution margin. Include cases without a quote. Set the sample, comparator, and thresholds before starting.

| Decision point | Owner and timing |
|---|---|
| Authorise shadow operation | Executive management after signed data inventory and interface proof. The Product Owner records the calendar date before work starts. |
| Start, revise, or stop the pilot | Executive management with Operations and Controlling after the shadow report. Use full costs for data, integration, operations, desk effort, and controls alongside measured results. |

<div class="fine">No operating data, budget approval, or scheduled pilot decisions are available. The pilot question is whether released quotes can safely become executable nominations.</div>

<!-- page -->
## 7 · System boundaries and sources

| System of record | Contribution to the decision |
|---|---|
| Refinery and blend planning | Supplies feasible output, product limits, and specifications. |
| Inventory routing | Supplies feasible physical movements and capacity across sites and periods. |
| CTRM or ERP | Owns agreement, credit, customer price, nomination, and the confirmation of a lift. |
| Router and dispatch | Decide and record the case against these objects. Operations owns the physical exception. |

The Smart Order Routing comparison holds for selection under a published or internally approved rule and for reconstructing the decision. Downstream supply offers are private, may draw on the same physical stock, and depend on quality and nomination windows. Quoting, customer acceptance, and lifting are distinct events. Legal effect and liability require review for the intended operating scope.

The model covers one standard lane, discrete lots, and one currency. Uncertain forecasts, tiered take-or-pay provisions, competing multi-site plans across lanes, inventory segregation, and production integrations remain future work. The numbers establish no operating savings or service improvement.

### Sources and reproducibility

- Gandolfi, P. (2026). *Smart Order Routing for Downstream Energy*. Gandolfi Insight, Earlier circulation drafts, German lead and English companion. Release 1.0 revises the procedure, checks, and layout.
- Gandolfi, P. (2026). *Smart order routing for forwarders*. Gandolfi Insight Working Paper 2026/23, version 1.0. [Zenodo](https://doi.org/10.5281/zenodo.25084283) · [Freight quote kit, commit 01a6c74](https://github.com/philipp-gandolfi/smart-order-routing-kit/tree/01a6c74a96ae864c1a6c05e6aba144286660261f).
- Ende, B., Gomber, P., & Lutat, M. (2009). *Smart order routing technology in the new European equity trading landscape*. [DOI](https://doi.org/10.1007/978-3-642-04280-5_17).
- Coelho, L. C., Cordeau, J.-F., & Laporte, G. (2014). *Thirty years of inventory routing*. [DOI](https://doi.org/10.1287/trsc.2013.0472).

<div class="callout"><strong>Accompanying package.</strong> The release includes sources for both editions, the shared layout, tests, and a reproducible execution record. The German edition is authoritative.</div>

<div class="fine">Philipp Gandolfi · Gandolfi Insight, Basel · ORCID 0009-0001-6326-384X. Independent working paper without peer review. AI-assisted tools were used in the editorial and technical revision. Text and figures CC BY 4.0, code Apache-2.0.</div>
