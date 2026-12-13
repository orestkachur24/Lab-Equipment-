# Lab 3 — Behavior

## Sequence diagram: UC1 Request Equipment

```mermaid
sequenceDiagram
    actor Student
    participant Web as Web App
    participant API
    participant DB as Database
    participant Email as University E-mail Service

    Student->>Web: browse equipment by category
    Web->>API: GET /equipment
    API->>DB: read categories and equipment items
    DB-->>API: categorized equipment list
    API-->>Web: equipment list
    Web-->>Student: show equipment by category
    Student->>Web: choose item, period, and purpose
    Web->>API: GET /equipment/{item_id}/availability?from=...&until=...
    API->>DB: read item, category, responsible assistant, and overlapping loans
    DB-->>API: item details and approved or issued loans
    API-->>Web: item description and period availability
    Web-->>Student: show item details and availability
    Student->>Web: submit loan request
    Web->>API: POST /requests
    API->>DB: check eligibility and active request for this student and item
    DB-->>API: student eligibility and matching active requests
    API->>DB: recheck item availability for the requested period
    DB-->>API: current availability
    alt student is restricted or already has an active request (4a)
        API-->>Web: 409 Conflict with reason
        Web-->>Student: show reason
    else item became unavailable (4b)
        API-->>Web: 409 Conflict with availability reason
        Web-->>Student: ask student to choose another item or period
    else request is valid
        API->>DB: insert LoanRequest with status Requested
        DB-->>API: request saved
        API->>DB: insert e-mail into outbox for the item's lab assistant
        DB-->>API: pending outbox entry saved
        API->>Email: send request notification
        alt e-mail service is unavailable (6a)
            Email-->>API: delivery unavailable
            API->>DB: leave sent_at empty for retry
            DB-->>API: notification remains pending
        else e-mail is accepted
            Email-->>API: accepted
            API->>DB: set outbox.sent_at
            DB-->>API: notification marked sent
        end
        API-->>Web: 201 Created with request and status
        Web-->>Student: show request status
    end
```

Every synchronous request has a reply: each Web App/API and API/Database request receives a reply, and the e-mail request receives either `accepted` or `delivery unavailable`.

How it follows the use case:

| Use case | In the diagram |
|---|---|
| Step 1 | `GET /equipment` returns the categorized list; student chooses an item, period, and purpose. |
| Step 2 | `GET /equipment/{item_id}/availability` reads item details and overlapping approved or issued loans; the Web App shows the result. |
| Step 3 | Student submits the request; the Web App calls `POST /requests`. |
| Step 4 | API checks eligibility, active requests, and current period availability. |
| Step 5 | API stores a LoanRequest in Requested state and creates an outbox entry. |
| Step 6 | API sends the notification; it marks the outbox entry sent or leaves it pending for retry. |
| Step 7 | API returns the request and status; the Web App shows them to the student. |
| Extension 4a | The first conflict branch refuses a restricted student's request or a duplicate active request. |
| Extension 4b | The second conflict branch reports that the period became unavailable after the student viewed it. |
| Extension 6a | The e-mail failure branch keeps the outbox entry pending and still returns the stored request. |

## State machine: LoanRequest

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Requested : submit
    Requested --> Approved : approve [student eligible and item available]
    Requested --> Rejected : reject
    Requested --> Cancelled : cancel
    Approved --> Issued : issue [assistant hands item to student]
    Approved --> Cancelled : cancel
    Issued --> Returned : return [assistant receives item]
    Rejected --> [*]
    Cancelled --> [*]
    Returned --> [*]
```

The states are exactly the values of `LoanRequestStatus` in the [class diagram](../2-structure/README.md). Approval is guarded by student eligibility and item availability. A request may be cancelled before the item is handed over; after issue, the assistant records its return.

## State-event table

In this table, **reject (409)** means the event is refused and the state does not change. The `reject` event column is the lab assistant's decision to reject a Requested loan.

| State \ Event | approve | reject | cancel | issue | return |
|---|---|---|---|---|---|
| **Requested** | → Approved, if student eligible and item available; else reject (409) | → Rejected | → Cancelled | reject (409) | reject (409) |
| **Approved** | ignore | reject (409) | → Cancelled | → Issued, when assistant hands item to student | reject (409) |
| **Rejected** | reject (409) | reject (409) | reject (409) | reject (409) | reject (409) |
| **Issued** | reject (409) | reject (409) | reject (409) | ignore | → Returned, when assistant receives item |
| **Returned** | reject (409) | reject (409) | reject (409) | reject (409) | reject (409) |
| **Cancelled** | reject (409) | reject (409) | reject (409) | reject (409) | reject (409) |

Every event can reach the API, including from a stale screen, so invalid attempts receive 409 rather than being treated as impossible. Repeated `approve` while Approved and repeated `issue` while Issued are idempotent and leave the current state unchanged.

## Findings

| # | Cell | What the table showed | Decision |
|---|---|---|---|
| **F1** | Issued × cancel | Cancelling after handover would leave the physical item unaccounted for. | Reject cancellation after issue; require the lab assistant to record the return. |
| **F2** | Approved × approve | A stale or repeated approval can arrive after another assistant already approved the request. | Ignore the duplicate approval and return the current state; the API checks the current state in the transaction. |

## Tests that follow from the model

| Test | Events | Expected | Covers |
|---|---|---|---|
| TC1 | submit, approve, issue, return | Requested → Approved → Issued → Returned | the main path |
| TC2 | submit, cancel, approve | Requested → Cancelled; approve returns 409 and state remains Cancelled | a terminal-state rule |
| TC3 | submit, approve, approve | Requested → Approved; repeated approve leaves Approved unchanged | finding F2 |
