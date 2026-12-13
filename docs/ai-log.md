# AI log

This project was drafted with an AI assistant in this chat. The student should review every model and implementation decision before submission.

## Lab 1 — 2026-12-13

| | |
|---|---|
| **Tool** | OpenAI ChatGPT (Codex) |
| **What I asked** | Read the Lab 1 brief and complete the starter files for a system chosen from the instructor's list. |
| **What I accepted** | The equipment-loan topic, the student and lab-assistant roles, the request flow, and the availability and eligibility rules. I compared the diagram and specification with the Lab 1 checklist supplied in the assignment. |
| **What I rejected, and why** | I did not reuse the instructor's TopicBoard worked example because this project is about borrowing equipment. The student should confirm that the eligibility and notification rules match the course expectations before submitting. |

## Lab 2 — 2026-12-13

| | |
|---|---|
| **Tool** | OpenAI ChatGPT (Codex) |
| **What I asked** | Derive the class diagram and ERD from the Lab 1 equipment-loan requirements. |
| **What I accepted** | Student, LabAssistant, EquipmentCategory, EquipmentItem, and LoanRequest with associations derived from the use case and typed columns in the ERD. I checked each association against its sentence in the model mapping. |
| **What I rejected, and why** | I kept e-mail delivery out of the domain class diagram because it is an external service; the delivery queue is shown as a technical outbox table only. |

## Lab 3 — 2026-12-13

| | |
|---|---|
| **Tool** | OpenAI ChatGPT (Codex) |
| **What I asked** | Derive a sequence diagram and LoanRequest state machine from the request scenario and business rules. |
| **What I accepted** | The sequence messages for the seven UC1 steps, the guarded approval, and the state-event table. I checked that each listed API event has a defined outcome in every state. |
| **What I rejected, and why** | I did not add Overdue as a loan-request state; it can be derived from the requested-until date and does not change the request's return lifecycle in this project. |

## Lab 4 — 2026-12-13

| | |
|---|---|
| **Tool** | OpenAI ChatGPT (Codex) |
| **What I asked** | Adapt the C4 context and container model to the actors and participants from Labs 1–3, and write a technical decision record. |
| **What I accepted** | The Web App, API, Database, and University E-mail Service with labeled relationships; the API owns eligibility, availability, and state-transition rules. The C4 model rendered in Structurizr's playground. |
| **What I rejected, and why** | I rejected browser-only rules because stale data could allow conflicting approvals, and separate services because their deployment and coordination costs are not justified for this system. |

## Lab 5 — 2026-12-13

| | |
|---|---|
| **Tool** | OpenAI ChatGPT (Codex) |
| **What I asked** | Build the Request Equipment vertical slice, test its state machine, and compare the code with Labs 1–4. |
| **What I accepted** | The standard-library Python API, SQLite schema, guarded state transitions, notification outbox simulation, and tests for all 30 state-event pairs. The comparison found and repaired primary-key naming differences; an HTTP smoke check also exposed and fixed a conflict between the request handler's socket attribute and the database connection. |
| **What I rejected, and why** | I did not represent simulated outbox updates as real e-mail delivery and did not add browser authentication; those integrations need university service credentials and are outside this local lab slice. |
