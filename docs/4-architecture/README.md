# Lab 4 — Architecture

The model is one text file: [workspace.dsl](workspace.dsl) (Structurizr DSL). Both pictures below show its context and container views.

## System context view

![System context view](context.svg)

## Container view

![Container view](containers.svg)

| Container | Technology | What it is responsible for |
|---|---|---|
| **Web App** | HTML, JavaScript; browser | Lets students browse equipment and submit requests; lets lab assistants review requests and record returns. |
| **API** | Python | Applies eligibility, duplicate-request, availability, and state-transition rules; exposes the HTTP/JSON API. |
| **Database** | SQLite | Stores students, equipment, loan requests, and queued notifications. |

## ADR-001 — Keep loan rules in the API

**Status:** accepted

**Context.** UC1 checks student eligibility and equipment availability before creating a request. Lab assistants also approve requests and record issue and return events. Availability can change while a request is being reviewed, and the API is the shared entry point for these state changes.

**Decision.** The API owns eligibility, active-request limits, period availability, and loan-request state transitions. It checks and changes the relevant records in a database transaction. The Web App presents results but does not decide whether an operation is allowed.

**Consequences.**

- ✓ Students and lab assistants receive the same decision for the same data, and simultaneous approvals cannot silently reserve the same item twice.
- ✓ A future mobile app or assistant tool can use the same rules through the API.
- ✗ Every new use case must be implemented in the API, which makes it the central service the team must maintain.
- ✗ The API must handle transaction conflicts and return clear errors to the Web App.

**Alternatives that were rejected.** Enforcing the rules only in the Web App would let stale browser data or a future second client bypass them. Splitting the rules among separate services would add deployments and cross-service coordination for this small system.
