# Lab 5 — Build and check

## What was built

The `Request Equipment` use case runs from an HTTP request through the Python API to SQLite, with a simulated e-mail service for notifications.

| File | What it is | Model it follows |
|---|---|---|
| `src/app.py` | HTTP API, SQLite schema, loan-request rules, and loan state transitions | Labs 1–4: UC1, class diagram/ERD, state machine, and C4 containers |
| `tests/test_app.py` | Twelve automated checks for request creation, constraints, transitions, and notification retry | Labs 1 and 3: use-case extensions, main path, findings, and every state-event pair |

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

Run the same create request a second time for student 1 and item 1 to exercise extension 4a. It returns `409 Conflict` with `Student already has an active request for this item`. Retrieve a created request with `curl http://127.0.0.1:8000/requests/1`; it remains in SQLite after the server restarts.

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
| 1 | Lab 1 UC1 steps 1–5: browse equipment, check period availability, validate eligibility and active requests, then store a `Requested` loan. | `GET /equipment`, `GET /equipment/{id}/availability`, and `POST /requests` perform these actions; `create_request` stores the status in SQLite. | Convergence | Keep the API checks aligned with the use case and recheck availability inside the write transaction. |
| 2 | UC1 extension 4a refuses an ineligible student or duplicate active request; extension 4b refuses an unavailable period. | `create_request` returns an error for each condition; the HTTP API answers `409 Conflict`. | Convergence | Keep each expected refusal as a readable error response rather than a server failure. |
| 3 | Lab 2 ERD names each entity primary key `id`; its foreign keys are `student_id`, `item_id`, `lab_assistant_id`, and `category_id`. | The first schema used entity-specific primary-key names. It now uses `id` and explicit joins to those keys, matching the ERD. | Divergence, repaired | Fixed the code to follow the ERD; request and item responses now expose `id`. |
| 4 | The original Lab 2 ERD used `date` for requested period columns; the domain attributes represent dates. | SQLite stores ISO dates as text; `_parse_period` parses and validates them with Python's date type. | Divergence, repaired | Changed the ERD column types to `text` and documented the SQLite representation; keep date semantics and validation in the domain/API. |
| 5 | Lab 3 state machine and state-event table define six allowed transitions, two ignored repeats, and reject every other state-event pair. | `TRANSITIONS` and `_next_status` implement those outcomes. A test enumerates all 30 pairs; separate tests cover the approval guard and lifecycle. | Convergence | Keep the transition map as the single state decision point and run the full pair test. |
| 6 | Lab 3 sequence shows `GET /equipment`, availability lookup, and `POST /requests` passing through Web App, API, and Database. | The API exposes these routes and performs the corresponding reads, checks, and request inserts in SQLite. | Convergence | Keep the route and query names connected to the sequence messages. |
| 7 | Lab 4 C4 includes a Web App container used by students and lab assistants. | No browser interface is built; the user sends HTTP requests directly to the API with `curl`. | Absence | Accept for this vertical slice. The Web App remains future work, as required by the C4 model. |
| 8 | The University E-mail Service is an external system in Labs 1, 3, and 4. | The API does not make an HTTPS request to that service; it writes an outbox record and the retry endpoint simulates delivery. | Divergence | Accept for this lab; a real adapter requires university service credentials and configuration. |
| 9 | UC1's precondition says the student is signed in; the actors also include the Lab Assistant. | There is no sign-in, identity verification, or role authorization; demo IDs are accepted in requests. | Absence | Accept only for the local lab demonstration. Authentication and authorization are required before real use. |
| 10 | The Lab 3 sequence focuses on the main `Request Equipment` use case. | The API also exposes `GET /requests/{id}`, state routes (`approve`, `reject`, `cancel`, `issue`, `return`), and `POST /notifications/retry`. | Divergence | Accept as support operations for checking stored requests, exercising the Lab 3 state machine, and Lab 1 extension 6a; they do not represent a built UI or complete workflows. |

**What the comparison showed.** The use-case checks, ERD relationships, and LoanRequest lifecycle agree with the implementation. The comparison repaired two mismatches: primary-key names in the code and the SQLite date representation in the ERD. The C4 Web App, real authentication, and real e-mail integration remain unbuilt and are explicit limits of this local vertical slice; the extra state and retry routes support the state machine and notification extension but do not make the system production-ready.
