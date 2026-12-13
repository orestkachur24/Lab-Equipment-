# Lab 4 — Architecture

The model is one text file: [workspace.dsl](workspace.dsl) (Structurizr DSL). Both pictures below are views of that one model.

## System context view

![System context view](context.svg)

## Container view

![Container view](containers.svg)

| Container | Technology | What it is responsible for |
|---|---|---|
| **Web App** | HTML, JavaScript; browser | Lets students browse equipment and submit requests; lets lab assistants review requests and record returns. |
| **API** | Python, HTTP/JSON | Applies eligibility, duplicate-request, availability, and state-transition rules. |
| **Database** | SQLite | Stores students, equipment, loan requests, and queued notifications. |

## ADR-001 — The API owns loan decisions

**Status:** accepted

**Context.** UC1 checks student eligibility and equipment availability before creating a request. Availability can change while a lab assistant reviews a request, so the approval check and state change must use one authoritative set of rules.

**Decision.** The API checks eligibility, active-request limits, and overlapping approved loans in a database transaction. The Web App presents results but does not make these decisions.

**Consequences.**

- ✓ Students and lab assistants receive the same decision for the same data, and simultaneous approvals cannot silently reserve the same item twice.
- ✗ The API must handle transaction conflicts and return clear errors to the Web App.

**Alternatives that were rejected.** Enforcing availability only in the Web App would let different clients apply different rules and would allow stale availability data to pass.
