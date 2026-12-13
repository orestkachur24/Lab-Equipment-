# Lab 3 — Behavior

## Sequence diagram: UC1 Request Equipment

```mermaid
sequenceDiagram
    actor Student
    participant Web as Web App
    participant API
    participant DB as Database
    participant Email as University E-mail Service

    Student->>Web: select item, period, and purpose
    Web->>API: POST /requests
    API->>DB: check eligibility, duplicate active request, and availability
    DB-->>API: eligibility and matching requests
    alt student is restricted or has an active request for this item
        API-->>Web: 409 Conflict with reason
        Web-->>Student: show reason
    else item is unavailable for the period
        API-->>Web: 409 Conflict with availability reason
        Web-->>Student: ask student to choose another period or item
    else request is valid
        API->>DB: insert request with status Requested
        DB-->>API: saved request
        API->>Email: notify lab assistant
        alt e-mail service is unavailable
            API->>DB: queue notification for retry
            DB-->>API: notification queued
        else e-mail accepted
            Email-->>API: accepted
        end
        API-->>Web: 201 Created with request and status
        Web-->>Student: show request status
    end
```

How it follows the use case:

| Use case | In the diagram |
|---|---|
| Steps 1–4 | Student submits item, period, and purpose; API checks eligibility, active requests, and availability. |
| Steps 5–7 | API stores a Requested loan, sends or queues the notification, and returns the request status. |
| Extension 4a | The first conflict branch refuses a restricted student's request or a duplicate active request. |
| Extension 4b | The second conflict branch reports that the requested period is no longer available. |
| Extension 6a | The notification branch queues e-mail for retry and continues to the success response. |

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

The states are the values of `LoanRequestStatus` in the [class diagram](../2-structure/README.md). Requested and Approved requests can be cancelled; after issue, the item must be recorded as returned.

## State-event table

| State \ Event | approve | reject | cancel | issue | return |
|---|---|---|---|---|---|
| **Requested** | → Approved, if student eligible and item available; else reject | → Rejected | → Cancelled | n/a | n/a |
| **Approved** | ignore | reject | → Cancelled | → Issued, when assistant hands item to student | n/a |
| **Rejected** | n/a | n/a | n/a | n/a | n/a |
| **Issued** | n/a | n/a | reject | ignore | → Returned, when assistant receives item |
| **Returned** | n/a | n/a | n/a | n/a | n/a |
| **Cancelled** | n/a | n/a | n/a | n/a | n/a |

## Findings

| # | Cell | What the table showed | Decision |
|---|---|---|---|
| **F1** | Issued × cancel | Cancelling after handover would leave the physical item unaccounted for. | Disallow cancellation after issue; require the lab assistant to record the return. |
| **F2** | Approved × approve | A repeated approval must not create a second reservation or send duplicate state changes. | Ignore a repeated approval event; the code will return the current state. |

## Tests that follow from the model

| Test | Events | Expected | Covers |
|---|---|---|---|
| TC1 | submit, approve, issue, return | Requested → Approved → Issued → Returned | the main path |
| TC2 | submit, cancel | Requested → Cancelled; a later approve is rejected | a terminal-state rule |
