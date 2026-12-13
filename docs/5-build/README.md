# Lab 5 — Build and check

## What was built

The `Request Equipment` use case runs from an HTTP request through the Python API to SQLite, with a simulated e-mail service for notifications.

| File | What it is | Model it follows |
|---|---|---|
| `src/app.py` | HTTP API, SQLite schema, loan-request rules, and loan state transitions | Labs 1–4: UC1, class diagram/ERD, state machine, and C4 containers |
| `tests/test_app.py` | Automated checks for request creation, constraints, transitions, and notification retry | Lab 3: TC1, TC2 and the state-event table |

## How to run it

Requires Python 3.10 or newer. No third-party packages are required.

```bash
python3 src/app.py
```

The server listens on `http://127.0.0.1:8000`. It creates `equipment-loans.sqlite3` in the current directory and seeds a demo student, lab assistant, category, and equipment item if the database is empty.

Browse equipment by category:

```bash
curl http://127.0.0.1:8000/equipment
```

Show an item's availability for a period:

```bash
curl 'http://127.0.0.1:8000/equipment/1/availability?from=2027-01-12&until=2027-01-14'
```

Create a request:

```bash
curl -i -X POST http://127.0.0.1:8000/requests \
  -H 'Content-Type: application/json' \
  -d '{"student_id":1,"item_id":1,"requested_from":"2027-01-12","requested_until":"2027-01-14","purpose":"Embedded systems lab"}'
```

The success response is `201 Created` with a request whose status is `Requested`. A conflicting or invalid request returns `409 Conflict` or `400 Bad Request` with a reason.

Run the automated checks:

```bash
python3 -m unittest discover -s tests -v
```

To simulate an unavailable e-mail service and exercise the retry path:

```bash
SIMULATE_EMAIL_FAILURE=1 python3 src/app.py
```

The request is still stored; its notification remains in the outbox as `Pending`.

After restarting without the failure flag, retry pending notifications:

```bash
curl -X POST http://127.0.0.1:8000/notifications/retry
```

## The state machine in the code

All loan status transitions are decided in `src/app.py` by `_next_status`. The API calls it through `transition_request`; approval guards are checked in the same transaction before the transition.

```python
def _next_status(current, event):
    target = TRANSITIONS.get((current, event))
    if target is None:
        if (current, event) in {("Approved", "approve"), ("Issued", "issue")}:
            return current
        raise LoanError("Event is not allowed in the current state", 409)
    return target
```

## Code against the models

| # | In the models | In the code | Verdict | Decision |
|---|---|---|---|---|
| 1 | UC1 stores a request as Requested after checks. | `create_request` validates the student, period, duplicate active request, and item before inserting a Requested row. | Convergence | Keep the API checks aligned with BR-1 and BR-2. |
| 2 | UC1 steps 1–2 show categorized equipment and availability for a period. | `GET /equipment` lists categorized items; `GET /equipment/{item_id}/availability` returns item details and availability. | Convergence | Keep availability read-only and recheck it at submission. |
| 3 | Student submits requests; LabAssistant maintains EquipmentItems; EquipmentCategory groups EquipmentItems. | `loan_requests.student_id` and `equipment_items.lab_assistant_id` / `category_id` store these associations. | Convergence | Keep each foreign key on the many side of its association. |
| 4 | LoanRequest follows Requested, Approved, Rejected, Issued, Returned, and Cancelled transitions. | `_next_status` is the only function that selects a target state; `transition_request` checks approval guards. | Convergence | Keep state changes behind the transition function. |
| 5 | Approval requires an eligible student and an available item. | The approval transaction rechecks eligibility and overlap with Approved or Issued requests. | Convergence | Recheck at approval because availability may change after submission. |
| 6 | The architecture includes a University E-mail Service. | The code simulates delivery and stores unsent e-mails in a SQLite outbox. | Divergence | Accept for this lab: no university e-mail credentials are available; the adapter makes success and retry behavior observable without sending real mail. |
| 7 | The models assume a signed-in student or assistant. | The local demo API uses seeded IDs and does not implement university authentication or role checks. | Absence | Accept for this lab: authentication is the UC1 precondition and is outside the single-use-case implementation scope. |

**What the comparison showed.** The data model, request checks, and lifecycle agree across the diagrams and implementation. Approval checks availability again, so a request that was valid when submitted cannot reserve an item that has since been approved for another student. E-mail delivery and university sign-in remain simulated or out of scope, as recorded above.
