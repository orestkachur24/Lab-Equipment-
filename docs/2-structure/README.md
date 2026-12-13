# Lab 2 — Structure and data

## Class diagram (domain model)

```mermaid
classDiagram
    direction LR
    class Student {
        studentId
        name
        eligible : Boolean
    }
    class EquipmentItem {
        itemId
        name
        description
    }
    class LoanRequest {
        requestId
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
    EquipmentItem "1" -- "0..*" LoanRequest : is requested in
    LoanRequest ..> LoanRequestStatus
```

How to read it:

- A student may submit zero or many loan requests; every loan request belongs to exactly one student.
- An equipment item may appear in zero or many loan requests over time; every loan request is for exactly one item.
- Each loan request has one status from the enumeration.

A rule that the diagram cannot show: requestedUntil must be after requestedFrom. Periods include requestedFrom and exclude requestedUntil. An item may not have overlapping Approved or Issued requests. The API checks both rules when a request is approved.

## ERD

```mermaid
erDiagram
    students ||--o{ loan_requests : submits
    equipment_items ||--o{ loan_requests : requested_in
    students {
        integer student_id PK
        text name
        boolean eligible
    }
    equipment_items {
        integer item_id PK
        text name
        text description
    }
    loan_requests {
        integer request_id PK
        integer student_id FK
        integer item_id FK
        date requested_from
        date requested_until
        text purpose
        text status
    }
```

## From the class diagram to the ERD

| In the class diagram | In the ERD | Rule used |
|---|---|---|
| class `Student` | table `students` | A persistent class becomes a table; its name is plural and lower-case. |
| class `EquipmentItem` | table `equipment_items` | A persistent class becomes a table; compound names use snake_case. |
| class `LoanRequest` | table `loan_requests` | A persistent class becomes a table. |
| `Student "1" -- "0..*" LoanRequest` | `loan_requests.student_id` FK | In a one-to-many association, the foreign key is on the many side. |
| `EquipmentItem "1" -- "0..*" LoanRequest` | `loan_requests.item_id` FK | In a one-to-many association, the foreign key is on the many side. |
| `LoanRequest.status : LoanRequestStatus` | `loan_requests.status` text | An enum is stored as a column value; the allowed values are enforced by the application. |

**A rule the ERD cannot express — and where it will be enforced:**

- Two Approved or Issued requests for the same item must not overlap in time. The API enforces this in a database transaction when approving a request; the database also prevents duplicate active requests by the same student for the same item.
