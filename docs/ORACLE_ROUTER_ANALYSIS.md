# Oracle routing analysis — 2026-12-17

## Method

An oracle uses the saved correctness judgments to select an observed answer
for each of the same 200 questions. It first selects the workflows whose
answers meet every requirement. Among those workflows it selects the lowest
recorded API cost, breaking ties by elapsed time and then workflow name.
If all three answers fail, it selects the least expensive attempt and scores
the question zero. All 200 questions therefore contribute to cost and latency.

The main comparison uses Simple and Agentic from the December 13 recovered
run and Enhanced 0.6B from December 16. A second diagnostic uses the original
Enhanced 4B attempts. All input questions, split labels, document dataset hashes,
and saved API rates match. The script replays the original judgments and token
usage. It also reports a hypothetical total with the exact routing request cost
and decision duration recorded for each question in the completed v6/4B run.
The oracle itself makes no routing or generation requests.

## Results across 200 questions

| Policy | Fully correct | Abstention F1 | API requests | Estimated API cost | Median latency | p95 latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Always Simple | 122/200 (61.0%) | 0.619 | 200 | $0.058506 | 0.81 s | 1.43 s |
| Always Enhanced 4B | 168/200 (84.0%) | 0.875 | 391 | $0.151127 | 54.87 s | 70.36 s |
| Always Enhanced 0.6B | 165/200 (82.5%) | 0.897 | 397 | $0.165585 | 19.74 s | 30.74 s |
| Always Agentic | 176/200 (88.0%) | 0.932 | 508 | $0.122475 | 37.18 s | 80.81 s |
| Router v5, 4B, direct fallback | 169/200 (84.5%) | 0.933 | 720 | $0.144031 | 6.24 s | 150.75 s |
| Router v6, 4B, direct fallback | 166/200 (83.0%) | 0.959 | 664 | $0.123069 | 3.98 s | 135.58 s |
| Oracle, Enhanced 4B, recorded routing overhead | 184/200 (92.0%) | 0.959 | 489 | $0.076518 | 2.14 s | 52.60 s |
| Oracle, Enhanced 0.6B, recorded routing overhead | 186/200 (93.0%) | 0.972 | 499 | $0.080464 | 2.11 s | 45.00 s |

Without the recorded routing overhead, the 4B and 0.6B oracle API estimates
are $0.068513 and $0.072459, with 289 and 299 requests. Adding the 200
recorded v6 decisions adds $0.0080055 and 194.86 seconds in total, preserving
the oracle's choices and correctness. Relative to Always Agentic, the 0.6B
oracle with overhead costs 34.3% less, has 94.3% lower median latency,
and yields ten additional fully correct answers in these saved attempts.

### Which workflows contribute?

| Selection (200 questions) | Oracle 4B | Oracle 0.6B |
| --- | ---: | ---: |
| Simple | 126 (63.0%) | 129 (64.5%) |
| Enhanced | 17 (8.5%) | 8 (4.0%) |
| Agentic | 57 (28.5%) | 63 (31.5%) |
| No correct saved answer | 16 | 14 |

The final row is a subset of the selections above. The 14 unsolved questions
in the 0.6B oracle all select Simple because it is cheapest on those cases.
Among the 186 solvable questions, Simple is selected 115 times, Enhanced eight
times, and Agentic 63 times. Enhanced 0.6B is the only correct standalone
workflow on P62, N071 and N076. Agentic is the only correct workflow on 14
questions and Simple on three. Using all three workflows therefore covers
three additional questions beyond the saved Simple and Agentic answers.

### Quality across question groups

| Group | Questions | Always Agentic | Router v6 (4B) | Oracle 4B | Oracle 0.6B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single document | 87 | 76 | 71 | 80 | 81 |
| Multiple documents | 33 | 26 | 21 | 28 | 28 |
| Direct tool | 15 | 15 | 15 | 15 | 15 |
| Document plus tool | 15 | 14 | 11 | 15 | 15 |
| Dependent tools | 15 | 11 | 14 | 11 | 12 |
| Insufficient evidence | 35 | 34 | 34 | 35 | 35 |
| Development | 120 | 102 | 95 | 108 | 109 |
| Previously reserved | 80 | 74 | 71 | 76 | 77 |

The 0.6B oracle has a successful standalone answer for 22 questions that
Router v6/4B answered incorrectly. Router v6 answered two questions (N034 and
N054) correctly for which all three standalone attempts failed. The net
difference is 20 answers. Initial v6 choices match the cheapest correct
standalone workflow on 130 of the 186 oracle-solvable questions. A further
32 initial choices have a correct saved attempt but are more expensive.
The remaining 24 initial choices have no correct standalone attempt for the
chosen workflow, even though a different workflow has one. These are observed
opportunities for routing improvement, with downstream generation variation.

### Failure localization before the next Router experiment

Of the 22 incorrect v6/4B answers with a correct saved standalone alternative
under the 0.6B profile, 10 finished in a workflow that had no correct saved
standalone answer. Twelve finished in a workflow that had answered correctly
in its standalone run. The latter group includes two initial misroutes that
fell back to the correct workflow but still produced an incorrect answer.
This split is descriptive because the runs used different prompts and model
execution samples. It explains why changing the Router selection alone may
leave answer-quality failures.

For example, P67 chose Simple in both runs. The routed answer omitted required
maintenance approval details that the saved standalone answer included. N004
ended with an incomplete structured Enhanced answer at the configured
1000-output-token limit, while standalone Simple answered correctly. N071
selected Enhanced and fell back to Agentic, but the 0.6B standalone Enhanced
attempt was the only correct recorded standalone answer.

**Next development step:** The evidence-aware v7 candidate is
[implemented](STATUS.md#evidence-aware-router-v7--2026-12-17). Compare it with
question-only v6 routing, including the extra retrieval and preview-token
overhead. Investigate incomplete answers and incorrect fallbacks separately
after grading the current v6/0.6B run. Reserve fresh questions for the eventual
evaluation of the selected policy.

## Interpretation and limits

The oracle is an offline, hindsight diagnostic of observed responses. It uses
the answer labels and knows realized API costs in advance. A live router
has neither of these inputs. The diagnostic does not predict attainable
accuracy, price, or latency on unseen questions. The standalone runs were made
at different times, with different code snapshots, and include recovered
Agentic records. The smaller-model run also overlapped another benchmark.
The observed v6 direct-fallback policy sometimes recovered answers that the
standalone attempts missed, so its accuracy can exceed this oracle on some
questions. Adding the same recorded routing requests is an illustrative
overhead estimate. No new Router v6/0.6B result was used while that run is active.

## Reproduction

```sh
PYTHONPATH=src:. .venv/bin/python scripts/analyze_oracle_router.py \
  outputs/evaluation/evaluation-20261213T204224941202Z-agentic-recovered \
  outputs/evaluation/evaluation-20261216T181139551714Z \
  outputs/evaluation/evaluation-20261216T181219530830Z \
  outputs/evaluation/oracle-router-20261217/oracle.json
```

The JSON includes per-question workflow choices, all three candidate grades,
costs, trace IDs, split and group summaries, and source file hashes. The script
reads local files only. No hosted model or database call is required.
