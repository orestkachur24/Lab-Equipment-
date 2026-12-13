# Lab 2 — Structure and data

## Class diagram (domain model)

```mermaid
classDiagram
    direction LR
    class Student {
        name
        email
        group
        eligible : Boolean
    }
    class LabAssistant {
        name
        email
    }
    class EquipmentCategory {
        name
    }
    class EquipmentItem {
        name
        description
    }
    class LoanRequest {
        submittedAt : DateTime
        requestedFrom : Date
        requestedUntil : Date
        purpose
        status : LoanRequestStatus
    }
    class LoanRequestStatus {
        <<enumeration>>
        Requested
        Approved
        Rejected
        Issued
        Returned
        Cancelled
    }
    Student "1" -- "0..*" LoanRequest : submits
    LoanRequest "0..*" -- "1" EquipmentItem : is for
    LabAssistant "1" -- "0..*" EquipmentItem : maintains
    EquipmentCategory "1" -- "0..*" EquipmentItem : groups
    LoanRequest ..> LoanRequestStatus : has state
```

How to read the associations, in both directions:

- A student submits zero or many loan requests; each loan request is submitted by exactly one student.
- An equipment item is in zero or many loan requests over time; each loan request is for exactly one item.
- A lab assistant maintains zero or many equipment items; each equipment item has exactly one responsible lab assistant.
- An equipment category groups zero or many equipment items; each equipment item belongs to exactly one category.
- Each loan request has one status from `LoanRequestStatus`.

The domain model has five domain classes and one enumeration. It contains no identifiers or foreign-key attributes; those appear only in the ERD.

A rule that the diagram cannot show: requestedUntil must be after requestedFrom. Periods include requestedFrom and exclude requestedUntil. Two Approved or Issued requests for the same item must not overlap. The API checks these rules when approving a request.

## ERD

```mermaid
erDiagram
    students ||--o{ loan_requests : submits
    equipment_items ||--o{ loan_requests : requested_in
    lab_assistants ||--o{ equipment_items : maintains
    equipment_categories ||--o{ equipment_items : groups
    students {
        integer id PK
        text name
        text email UK
        text group_name
        boolean eligible
    }
    lab_assistants {
        integer id PK
        text name
        text email UK
    }
    equipment_categories {
        integer id PK
        text name UK
    }
    equipment_items {
        integer id PK
        integer lab_assistant_id FK
        integer category_id FK
        text name
        text description
    }
    loan_requests {
        integer id PK
        integer student_id FK
        integer item_id FK
        text submitted_at
        text requested_from
        text requested_until
        text purpose
        text status
    }
    outbox {
        integer id PK
        text recipient
        text subject
        text created_at
        text sent_at
    }
```

`outbox` is a technical table for simulated e-mail delivery and retry. It has no domain class behind it and no relationship to another table; `sent_at` is empty while a notification is waiting to be sent.

SQLite stores the requested dates as ISO 8601 text, which sorts chronologically in this format; the application parses and validates them as dates.

## From the class diagram to the ERD

| In the class diagram | In the ERD | Rule used |
|---|---|---|
| class `Student` | table `students` | A persistent class becomes a plural, lower-case table. Its simple attributes become typed columns. |
| class `LabAssistant` | table `lab_assistants` | A persistent class becomes a table; compound names use snake_case. |
| class `EquipmentCategory` | table `equipment_categories` | A persistent class becomes a table. |
| class `EquipmentItem` | table `equipment_items` | A persistent class becomes a table. |
| class `LoanRequest` | table `loan_requests` | A persistent class becomes a table. |
| `Student "1" -- "0..*" LoanRequest` | `loan_requests.student_id` FK | For a one-to-many association, the FK goes on the many side. |
| `EquipmentItem "1" -- "0..*" LoanRequest` | `loan_requests.item_id` FK | For a one-to-many association, the FK goes on the many side. |
| `LabAssistant "1" -- "0..*" EquipmentItem` | `equipment_items.lab_assistant_id` FK | For a one-to-many association, the FK goes on the many side. |
| `EquipmentCategory "1" -- "0..*" EquipmentItem` | `equipment_items.category_id` FK | For a one-to-many association, the FK goes on the many side. |
| `LoanRequest.status : LoanRequestStatus` | `loan_requests.status` text | An enumeration becomes a text column whose allowed values are restricted by the database. |
| technical e-mail outbox | table `outbox` | The outbox supports an architecture decision; it is not a domain class and has no FK relationship. |

**A rule that the keys cannot enforce — and where it will be enforced:**

- Two approved or issued loans for one item must not overlap in time. SQLite keys cannot express this date-range exclusion rule, so the API checks it in a transaction when a lab assistant approves a request. The partial unique index separately enforces at most one active request for the same student and item.
