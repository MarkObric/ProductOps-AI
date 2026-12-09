# Five minutes with ProductOps AI

Use the demo workspace with Replay selected. Reset first if you have already changed BookFlow. Keep the browser near 100% zoom. State that the data is synthetic, the graph and metrics run locally, and authored examples simulate model advice. No paid service is needed.

## 0:00–1:00 | Frame the decision

Open **Overview**. “Our goal is self-service cancellation and rescheduling. We have completed 13 of 34 points, or 38% after rounding. Four of eleven items are Done. Two are blocked. I want to know what prevents the remaining work from moving.”

Hover over 7 December on the burndown. Scope grew by two points after BOOK-111 entered the sprint. The line uses dated events. It does not predict a finish date.

![Overview](overview.png)

## 1:00–2:00 | Inspect changes

Open **Daily Briefing**, leave the older snapshot on the left and click **Refresh briefing**. Point out BOOK-104 becoming blocked, BOOK-111 returning to In progress and BOOK-106 moving to Done while PR-34 is still open. PR-35 has no issue link. Expand one High finding and read the action. “I would confirm whether PR-34 is required for the release and get an unblock condition for BOOK-103.”

![Briefing](briefing.png)

## 2:00–3:00 | Refine work

Open **Backlog**. Show the four lanes, then select **Story review**. BOOK-107 is selected. Its reminder request lacks criteria and resembles BOOK-113. Click **Generate improvement**. Compare the original with the proposed send time, cancellation exception and retry behavior. The timing is a proposed assumption. Leave this draft unsubmitted.

![Board](board.png)

![Review](review.png)

## 3:00–4:00 | Trace a policy change

Open **Change Impact**. Keep the prefilled request and REQ-006. Click **Analyze impact**. “We currently allow cancellation right up to the start. I would confirm whether the exact 24-hour boundary is inclusive.” The draft assumes it is. Click BOOK-106 in the graph and expand relationship evidence. The five exposed issues are BOOK-101, BOOK-102, BOOK-105, BOOK-106 and BOOK-112. REQ-007 is a possible policy interaction with rescheduling. It is outside the confirmed path.

![Exposure](impact.png)

## 4:00–5:00 | Make and audit the decision

Scroll to the diff and select **Send to approvals**. Review the proposed criteria. Optionally edit the title. Enter “Pilot owner confirmed an inclusive cutoff. Retest the boundary.” Click **Approve locally**. Expand the history entry to compare the original, submitted and accepted values. Open **Requirements** and show the retest flag for REQ-006. The prior issue and merge history remain intact.

![Decision](decision.png)

**Reset for the next interview** in Integrations and Settings. Select the clear-demo checkbox, then Reset demo. If an older proposal became stale, reject it and run the analysis on the current snapshot.
