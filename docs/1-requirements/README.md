# Lab 1 — Requirements

## Use case diagram

![Use case diagram](use-case-diagram.svg)

Source: [use-case-diagram.puml](use-case-diagram.puml)

| Actor | Kind | What they want from the system |
|---|---|---|
| **Student** | primary, a person | Find equipment and request to borrow it for a study-related period. |
| **Lab Assistant** | primary, a person | Review requests and record when equipment is issued or returned. |
| **University E-mail Service** | supporting, an external system | Deliver request and decision notifications to students and lab assistants. |

## Use case specification: UC1 Request Equipment

| Field | Content |
|---|---|
| **Primary actor** | Student |
| **Level** | user goal |
| **Precondition** | The student is signed in with a university account. |
| **Success guarantee** | A loan request with status Requested is stored for the student, the equipment item, and the requested period. |

**Main success scenario**

1. Student browses equipment by category, selects an item, and specifies the period and study purpose.
2. System shows the item's description and availability for that period.
3. Student submits the loan request.
4. System checks that the student is eligible, has no active request for the same item, and that the item is available for the requested period.
5. System stores the request with status Requested.
6. System sends a notification to the lab assistant through the University E-mail Service.
7. System shows the student the request and its status.

**Extensions**

- **4a.** The student is not eligible to borrow equipment or already has an active request for this item: System refuses the request and explains the reason. The use case ends.
- **4b.** The item is no longer available for the requested period: System explains that the period is unavailable. The use case continues at step 1.
- **6a.** The University E-mail Service is unavailable: System keeps the request and queues the notification for retry. The use case continues at step 7.

**Words used above.** An **active request** has status Requested, Approved, or Issued. A **requested period** starts on requestedFrom and ends before requestedUntil; requestedUntil is the first date the item can be borrowed again. An **equipment category** groups similar items, and each item has one responsible lab assistant. **Eligible** means the student has an active university account and no borrowing restriction.
