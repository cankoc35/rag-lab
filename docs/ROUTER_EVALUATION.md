# Router v5 selection and error analysis

Evaluated on 2026-12-14 using the scored
`outputs/evaluation/evaluation-20261213T204224941202Z-agentic-recovered/`
working comparison. The four policies share the same 200 question IDs and
reference requirements. The direct Agentic comparison includes nine recovered
attempts. Each workflow produced one saved answer per question, and a single
editorial review scored it. The manifest provides evidence groups. Per-question
routing targets for the full set are still open.

## Route distribution and net benefit

| Question set | Simple | Enhanced | Agentic |
| --- | ---: | ---: | ---: |
| All 200 | 117 (58.5%) | 57 (28.5%) | 26 (13.0%) |
| Development 120 | 96 (80.0%) | 18 (15.0%) | 6 (5.0%) |
| Held-out 80 | 21 (26.25%) | 39 (48.75%) | 20 (25.0%) |
| Balanced diagnostic 30 | 15 (50.0%) | 5 (16.7%) | 10 (33.3%) |

| Evidence group | Questions | Sent to Simple | Sent to Enhanced | Sent to Agentic |
| --- | ---: | ---: | ---: | ---: |
| Single document | 87 | 83 | 3 | 1 |
| Multiple documents | 33 | 16 | 13 | 4 |
| Direct sandbox tool | 15 | 5 | 10 | 0 |
| Document and sandbox tool | 15 | 1 | 11 | 3 |
| Dependent steps | 15 | 0 | 1 | 14 |
| Insufficient evidence | 35 | 12 | 19 | 4 |

Measure success against a fixed-workflow baseline using answer quality,
end-to-end latency, and estimated API cost including the routing decision.
Route share shows how often the Router delegates to simpler workflows.
For example, routing 90 of 100 questions to Agentic leaves only ten chances
to save execution cost relative to always running Agentic. The savings on
those ten must cover all 100 routing decisions for the policy to reduce API
cost, and the resulting quality must meet the study's accepted margin.

| Question set | Routed workflow execution | Router decisions | Routed total | Always Agentic | Net savings with Router |
| --- | ---: | ---: | ---: | ---: | ---: |
| All 200 | $0.091541695 | $0.010926000 | $0.102467695 | $0.122475090 | $0.020007395 |
| Held-out 80 | $0.044154095 | $0.004432500 | $0.048586595 | $0.044608085 | −$0.003978510 |

On the complete set, Router v5 saved 16.3% in estimated API cost and returned
166 fully correct answers compared with 176 for Agentic. On the held-out set,
the chosen workflows saved $0.000453990 in execution. Router overhead raised
the total cost to 8.9% above Agentic. Full correctness was 63/80 for the
Router and 74/80 for Agentic. Their p95 latencies were 40.90 s and 59.38 s.

## Where routed answers lost points

Compare the Router's answer with the standalone attempt for its chosen
workflow, then check the other two standalone attempts. A successful
alternative identifies an observed opportunity, subject to variation between
model calls and the recorded recovery attempts.

| Chosen workflow | Incorrect | Standalone chosen workflow incorrect, alternative correct | Standalone chosen workflow correct | All standalone attempts incorrect |
| --- | ---: | ---: | ---: | ---: |
| Simple | 19/117 | 12 | 1 | 6 |
| Enhanced | 9/57 | 4 | 3 | 2 |
| Agentic | 6/26 | 0 | 1 | 5 |
| All | 34/200 | 16 | 5 | 13 |

Agentic alone succeeded among the three standalone attempts on five routed
failures. The Router chose Simple for `P74` and `N047`, and Enhanced for
`N049`, `N068`, and `N070`. This identifies observed answer failures.
Expected routes should also account for which evidence and tool calls the
question requires.

- **Frozen records sent to Simple.** In `N009`, `N028`, and `N047`, Simple
  withheld the requested sandbox facts. Enhanced answered the first two.
  Agentic answered all three. Across the 10 direct sandbox cases in the
  balanced diagnostic, the Router chose Simple for five.
- **Repeated tool needed after selecting Enhanced.** In `N068`, the caller
  needed statistics for two different tables. Enhanced executed the first
  statistics call and rejected the second call to the same tool. Agentic
  executed both calls and gave both rows and storage figures.
- **Evidence obtained, final answer wrong.** In `N049`, both routed and
  standalone Enhanced obtained the backup record. Both answered yes despite
  computing a three-minute miss. In `N070`, they used the snapshot reference
  time instead of the required completion time.
- **Dependent steps missed within Agentic.** The Router sent 14 of the 15
  dependent cases to Agentic. Five of those answers were incomplete. For
  `N034`, Agentic found the scanned table and its foreign key. Argument
  checks rejected the downstream statistics lookup. Direct Agentic also
  missed the page count.
