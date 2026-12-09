# BookFlow | Product definition

## Vision and goals

Help small service businesses turn a free slot into a reliable confirmed visit. Let customers make routine changes independently, while owners retain control of schedules and customer data. This is the managed product inside ProductOps AI.

**GOAL-01** targets reliable self-service. Pilot gates include no duplicate bookings in a concurrency test, preservation of the original reservation after a failed move and a clear cancellation boundary.

**GOAL-02** targets less manual coordination. Owners need accurate appointment status and a weekly export. Pilot discovery should measure owner interventions per 100 bookings. A baseline has not been collected.

## Personas

- **Ana, customer.** Books on her phone, needs a clear deadline, and wants a failed reschedule to preserve her original booking.
- **Jonas, studio owner.** Publishes durations and hours, reconciles daily changes, and needs access limited to his own business.
- **Maya, front-desk coordinator.** Handles exceptions, checks notification failures and needs an auditable policy for staff overrides.

## Sprint and release narrative

| Iteration | Goal and exit evidence |
|---|---|
| Sprint 1 · November | Establish identity, tenant boundaries and the service catalog. Four items marked Done. |
| Sprint 2 · November | Confirm a free slot only once and send confirmation. Four items marked Done. |
| Sprint 3 · 1–14 December | Allow cancellation and safe moves. Resolve the stale lock before relying on atomic changes. |
| Pilot · 16 December | Require passing booking, isolation and cancellation boundary checks. Review open PRs before accepting Done scope. |
| Insights · 18 January | Validate service exports and history, and decide scope for unlinked retention and waitlist requests. |

## Change requests

**CR-01** sets a 24-hour cancellation boundary. Clarify the exact cutoff, staff overrides and whether rescheduling follows the same rule. Treat the original rule in REQ-006 as authoritative until approval.

**CR-02** adds a waitlist for a full day. Confirm invitation order, expiry and consent. Select REQ-013 from the uncovered requirements to generate a candidate.

**CR-03** removes personal data from exported reports after 30 days. Review obligations for downloaded reports and backups. REQ-014 has no work item at baseline.

## Baseline requirements

REQ-011 through REQ-012 address access control and latency. REQ-014 covers data retention. Other rows describe functional behavior. A traceability gap is deliberate.

| ID | Requirement | Backlog links |
|---|---|---|
| REQ-001 | Register by email, verify ownership, sign in and recover access. | BOOK-81 |
| REQ-002 | Customers manage only their own profiles. Owners administer their business. | BOOK-82 |
| REQ-003 | Owners publish services with duration, price and working hours. | BOOK-83 |
| REQ-004 | Return only free slots in the business time zone and hold a slot atomically. | BOOK-91, BOOK-111 |
| REQ-005 | Confirm one booking per free slot and reject simultaneous duplicates. | BOOK-92, BOOK-94 |
| REQ-006 | Allow customers to cancel any time before the appointment starts. Release the slot. | BOOK-101, BOOK-102 |
| REQ-007 | Move an appointment to a free slot without losing the original on failure. | BOOK-103, BOOK-104, BOOK-109 |
| REQ-008 | Send one confirmation, cancellation or reschedule email per event. | BOOK-93, BOOK-105, BOOK-107, BOOK-113, BOOK-115 |
| REQ-009 | Show daily appointments and booking status in an owner dashboard. | BOOK-106, BOOK-114 |
| REQ-010 | Export weekly counts by service as CSV for the signed-in business. | BOOK-112 |
| REQ-011 | Enforce tenant isolation and expire idle sessions after 30 minutes. | BOOK-84, BOOK-110 |
| REQ-012 | Return availability in under 400 ms at p95 with 50 simultaneous clients. | BOOK-108 |
| REQ-013 | Offer a waitlist when all slots for a selected date are full. | Gap |
| REQ-014 | Purge personal data from exported reports after 30 days. | Gap |

## Epics and work items

### EPIC-001 · Identity & access

**BOOK-81 · Verify new accounts**  
Story · Sprint 1 · Done · Medium · 5 pts · REQ-001 · Pilot  
As a customer, I want to verify new accounts so that I can manage appointments independently.  
Acceptance — Unverified accounts cannot open the booking form.  
Dependencies — None recorded

**BOOK-82 · Create business and customer profiles**  
Story · Sprint 1 · Done · Medium · 3 pts · REQ-002 · Pilot  
As a customer, I want to create business and customer profiles so that I can manage appointments independently.  
Acceptance — An owner can create a business with a unique slug.  
Dependencies — None recorded

**BOOK-84 · Enforce tenant boundaries**  
Task · Sprint 1 · Done · Medium · 5 pts · REQ-011 · Pilot  
Enforce tenant isolation and expire idle sessions after 30 minutes.  
Acceptance — Cross-tenant profile requests return 403.  
Dependencies — None recorded

**BOOK-110 · Expire idle sessions**  
Task · Sprint 3 · Done · Medium · 2 pts · REQ-011 · Pilot  
Enforce tenant isolation and expire idle sessions after 30 minutes.  
Acceptance — A session is invalid after 30 idle minutes.  
Dependencies — None recorded

### EPIC-002 · Service catalog

**BOOK-83 · Publish a service**  
Story · Sprint 1 · Done · Medium · 5 pts · REQ-003 · Pilot  
As a business owner, I want to publish a service so that I can manage appointments independently.  
Acceptance — A service without a positive duration is rejected.  
Dependencies — None recorded

### EPIC-003 · Booking engine

**BOOK-91 · Calculate free slots**  
Story · Sprint 2 · Done · Medium · 8 pts · REQ-004 · Pilot  
As a customer, I want to calculate free slots so that I can manage appointments independently.  
Acceptance — Reserved slots are excluded from availability.  
Dependencies — BOOK-83

**BOOK-92 · Confirm an appointment**  
Story · Sprint 2 · Done · Medium · 5 pts · REQ-005 · Pilot  
As a customer, I want to confirm an appointment so that I can manage appointments independently.  
Acceptance — A successful request returns a unique booking ID.  
Dependencies — BOOK-91

**BOOK-94 · Prevent duplicate reservations**  
Bug · Sprint 2 · Done · Medium · 5 pts · REQ-005 · Pilot  
Confirm one booking per free slot and reject simultaneous duplicates.  
Acceptance — Two simultaneous writes yield one booking.  
Dependencies — None recorded

**BOOK-108 · Measure availability latency**  
Task · Sprint 3 · In progress · Medium · 2 pts · REQ-012 · Pilot  
Return availability in under 400 ms at p95 with 50 simultaneous clients.  
Acceptance — Record p95 under 50 concurrent clients.  
Dependencies — None recorded

**BOOK-111 · Correct daylight saving offsets**  
Bug · Sprint 3 · In progress · High · 2 pts · REQ-004 · Pilot  
Return only free slots in the business time zone and hold a slot atomically.  
Acceptance — Repeated clock times display their UTC offsets.  
Dependencies — None recorded

### EPIC-004 · Appointment changes

**BOOK-101 · Cancel an appointment**  
Story · Sprint 3 · Done · High · 5 pts · REQ-006 · Pilot  
As a customer, I want to cancel an appointment so that I can manage appointments independently.  
Acceptance — Customers may cancel any time before the start.  
Dependencies — BOOK-92

**BOOK-102 · Return cancelled slots to availability**  
Story · Sprint 3 · Done · High · 3 pts · REQ-006 · Pilot  
As a customer, I want to return cancelled slots to availability so that I can manage appointments independently.  
Acceptance — A cancelled slot appears in the next availability response.  
Dependencies — BOOK-101

**BOOK-103 · Fix stale reservation locks**  
Bug · Sprint 3 · Blocked · Critical · 3 pts · REQ-007 · Pilot  
Move an appointment to a free slot without losing the original on failure.  
Acceptance — Expired holds are released before another move.  
Dependencies — BOOK-91

**BOOK-104 · Reschedule without losing the original slot**  
Story · Sprint 3 · Blocked · High · 5 pts · REQ-007 · Pilot  
As a customer, I want to reschedule without losing the original slot so that I can manage appointments independently.  
Acceptance — Failed moves preserve the old reservation.  
Dependencies — BOOK-103

**BOOK-109 · Confirm rescheduled appointments**  
Story · Sprint 3 · To do · High · 3 pts · REQ-007 · Pilot  
As a customer, I want to confirm rescheduled appointments so that I can manage appointments independently.  
Acceptance — Successful moves show the new time and date.  
Dependencies — BOOK-104

### EPIC-005 · Customer messaging

**BOOK-93 · Send confirmation emails**  
Story · Sprint 2 · Done · Medium · 3 pts · REQ-008 · Pilot  
As a customer, I want to send confirmation emails so that I can manage appointments independently.  
Acceptance — Retrying a confirmation sends only one email.  
Dependencies — BOOK-92

**BOOK-105 · Notify customers after cancellation**  
Story · Sprint 3 · In progress · High · 3 pts · REQ-008 · Pilot  
As a customer, I want to notify customers after cancellation so that I can manage appointments independently.  
Acceptance — A single cancellation email follows a successful change.  
Dependencies — BOOK-101

**BOOK-107 · Improve appointment reminders**  
Story · Sprint 3 · To do · Medium · 3 pts · REQ-008 · Pilot  
Make reminders better and faster.  
Acceptance — Missing intentionally for the refinement exercise.  
Dependencies — BOOK-93

**BOOK-113 · Improve appointment reminders for customers**  
Story · Backlog · To do · Low · 0 pts · REQ-008 · Insights  
As a customer, I want to improve appointment reminders for customers so that I can manage appointments independently.  
Acceptance — Missing intentionally for the refinement exercise.  
Dependencies — None recorded

**BOOK-115 · Email a receipt after a move**  
Story · Backlog · To do · Medium · 3 pts · REQ-008 · Insights  
As a customer, I want to email a receipt after a move so that I can manage appointments independently.  
Acceptance — One receipt references the new slot.  
Dependencies — BOOK-104

### EPIC-006 · Business insights

**BOOK-106 · Show booking status on the dashboard**  
Story · Sprint 3 · Done · Medium · 3 pts · REQ-009 · Pilot  
As a business owner, I want to show booking status on the dashboard so that I can manage appointments independently.  
Acceptance — A cancelled booking shows a Cancelled label.  
Dependencies — BOOK-101

**BOOK-112 · Export weekly service counts**  
Story · Backlog · To do · Medium · 5 pts · REQ-010 · Insights  
As a business owner, I want to export weekly service counts so that I can manage appointments independently.  
Acceptance — The CSV contains one row per service.  
Dependencies — BOOK-106

**BOOK-114 · Show cancellation and reschedule history**  
Story · Backlog · To do · Low · 13 pts · REQ-009 · Insights  
As a business owner, I want to show cancellation and reschedule history so that I can manage appointments independently. Requires BOOK-104.  
Acceptance — Owners can browse past changes.  
Dependencies — None recorded
