# University Equipment Loan System

The University Equipment Loan System helps students borrow equipment for coursework and lab projects. Students browse equipment by category and submit loan requests, while lab assistants review requests and manage the items assigned to them. Today, requests are handled through messages and informal lists, so two students can request the same item and requesters may not know whether or when they can collect it. The system records each request and its status, checks availability before approval, and notifies the responsible lab assistant by university e-mail.

| | |
|---|---|
| **Author** | Orest Kachur, ІПЗ-32 |
| **Roles** | Student; Lab Assistant |
| **Main use case** | Request Equipment |
| **Entity with a life cycle** | Loan Request: Requested → Approved → Issued → Returned; Requested → Rejected or Cancelled; Approved → Cancelled |
| **External system** | University E-mail Service |

## Labs

| Lab | What is in it | Page |
|---|---|---|
| 1 — Requirements | use case diagram; the specification of one use case | [docs/1-requirements](docs/1-requirements/README.md) |
| 2 — Structure and data | class diagram; ERD; how one maps to the other | [docs/2-structure](docs/2-structure/README.md) |
| 3 — Behavior | one sequence diagram; one state machine with its state-event table | [docs/3-behavior](docs/3-behavior/README.md) |
| 4 — Architecture | C4 model: system context and container views; one decision record | [docs/4-architecture](docs/4-architecture/README.md) |
| 5 — Build and check | the code of the main use case, and the code compared with the models | [docs/5-build](docs/5-build/README.md) |

How AI was used: [docs/ai-log.md](docs/ai-log.md).

## Business rules

| # | Rule |
|---|---|
| BR-1 | A student may have at most one active loan request for the same equipment item. Active means Requested, Approved, or Issued. |
| BR-2 | A loan request may be approved only when the item is available for the requested period and the student is eligible to borrow it. |
