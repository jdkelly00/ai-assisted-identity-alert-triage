# Sample evaluation

The baseline and included ChatGPT drafts achieved **6/6 correct dispositions** and **6/6 exact evidence-ID matches**. The automated checks cover those two measures. A manual review checked the summary, open questions, and next steps against the source records. The baseline and AI draft both identified the key limitations in these cases. The AI draft was easier to scan in the example below. This sample measures one run on six fictional cases, with no independent scoring or time measurement.

| Case | Scenario | Expected decision | Baseline | AI draft |
| --- | --- | --- | --- | --- |
| E-S01 | Successful post-cutoff sign-in with earlier assigned access | Escalate | Match | Match |
| E-S02 | Failed post-cutoff sign-in | Review | Match | Match |
| E-S03 | Successful sign-in before cutoff | Close | Match | Match |
| E-S04 | Offboarding cutoff missing | Review | Match | Match |
| E-S05 | Successful sign-in at the cutoff with a later access snapshot | Escalate | Match | Match |
| E-S06 | Successful post-cutoff sign-in after an older disabled snapshot | Escalate | Match | Match |

A match means both the disposition and the evidence-ID set match the answer key.

## Case E-S06

| UTC time | Record | Observation |
| --- | --- | --- |
| Dec 11, 22:00 | E-O06 | Scheduled access cutoff |
| Dec 12, 12:00 | E-A06 | Snapshot shows the account disabled |
| Dec 14, 16:30 | E-S06 | Sign-in succeeds |

**Rules baseline** records the three timestamps, recommends escalation, and asks for application activity logs and any account status change between the snapshot and sign-in.

**AI draft**

> LAB-06 successfully signed in after the cutoff (E-S06, E-O06). Snapshot E-A06 showed the account disabled on December 12, before the December 14 sign-in.

The draft also asks about account status changes and requests application activity logs. It cites the same three records. Both tickets support an escalation because the sign-in was successful and after the cutoff. Account history would help explain how the account state changed. Application logs would help establish whether someone used an application.

**Interview walkthrough**

> I used Python to correlate a synthetic sign-in with a scheduled offboarding cutoff and an access snapshot. A successful sign-in happened after an earlier disabled snapshot. I escalated the case and asked for account change history because the snapshot only establishes the earlier state. The baseline and AI draft cited the same records. The draft made the timeline easier to read, and I reviewed it for unsupported conclusions before using it as a handoff.
