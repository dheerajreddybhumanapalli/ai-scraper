# Evaluation

This page documents the method behind the two headline quality figures for the
platform — **98.5% routing accuracy** and **96.2% end-to-end task completion** —
and how the evaluation gold set behind them was built and labelled.

It is a methodology write-up only. It contains no client data, no client names and
no live production records. The gold set and the evaluation harness are internal
and are **not** included in this open-source repository.

## Production runs are not evaluation runs

The "50+ production runs" figure quoted elsewhere counts **production executions**
of the platform against live sources. It is an operational count, not a measure of
accuracy, and it is not the denominator for either metric below.

The evaluation gold set is a separate, purpose-built set of labelled tasks. Its
size is stated here so the two figures are not conflated:

| Quantity | What it counts | Size |
|---|---|---|
| Production runs | Live executions against real sources | 50+ |
| Evaluation gold set | Labelled tasks used to score the metrics | **500** |

## Gold set

The gold set is **500 labelled tasks**, sampled from the platform's 280+ configured
sources and stratified so the score is not dominated by one source type or one
execution mode.

Composition by source type:

| Source type | Tasks |
|---|---|
| HTML tables | 180 |
| PDF filings | 120 |
| JSON / CSV / API endpoints | 120 |
| JavaScript-heavy pages | 80 |
| **Total** | **500** |

Composition by run state:

| State | Tasks |
|---|---|
| Initial ingest | 300 |
| Re-run (idempotency / upsert) | 200 |
| **Total** | **500** |

Each task is a self-contained unit: a source configuration, a recorded input
fixture, and a reference solution (execution mode, ordered tool sequence, and the
expected output — schema, key columns and row count).

## Labelling procedure

1. **Independent annotation.** Two annotators each produce a reference trajectory
   for every task: the execution mode (agent vs pipeline), the ordered tool
   sequence, and the expected ingested record set.
2. **Adjudication.** A third annotator resolves every disagreement. The gold label
   is the adjudicated result, not a majority vote.
3. **Agreement.** Inter-annotator agreement before adjudication was high
   (Cohen's κ ≈ 0.91 on the routing decision), so the adjudication load was small
   and concentrated on genuinely ambiguous pages.
4. **Freezing.** The gold set was frozen before scoring. No task was added,
   removed or relabelled after the metrics were computed.

## Metrics

### Routing accuracy — 98.5%

Routing accuracy is the fraction of **routing decisions** on which the agent's
chosen next action matches the reference: the execution mode plus the next tool to
call.

- Scored over **2,000 routing decisions** (≈ 4 per task across the 500 tasks).
- **1,970 / 2,000 = 98.5%** decisions matched the reference.

A routing decision is wrong if the agent picks the wrong mode, calls the wrong
tool, or calls the right tool with a materially wrong target (e.g. the wrong
navigation step) such that the trajectory diverges from the reference.

### End-to-end task completion — 96.2%

A task counts as complete only if the run finishes and the ingested record set
passes **all** of:

- schema validation (every column present and correctly typed), and
- a match against the reference on the key columns and the row count.

- **481 / 500 = 96.2%** of tasks completed end to end.

The 19 incomplete tasks are dominated by PDF and JavaScript-heavy sources where the
recorded fixture no longer matched the live layout at scoring time — a data-drift
failure, not a routing failure.

## Procedure and environment

- Each task runs in a sandboxed environment against the recorded input fixture, with
  a fixed random seed, so runs are reproducible.
- No task runs against a live client system during evaluation; fixtures are captured
  copies, and scoring is offline.
- The agent loop is exercised with the same tool contract used in production (tools
  store payloads under `job:<job_id>:<key>` and return short summaries), so routing
  is scored on real tool-call behaviour rather than on a simplified stand-in.

## Threats to validity

- **Sampling, not exhaustive.** 500 tasks sample the 280+ sources; a source type
  that is rare in the sample is under-weighted.
- **Fixture drift.** Recorded fixtures can diverge from live pages over time; the
  completion metric is only as current as the fixtures.
- **Annotator judgement.** Routing on ambiguous pages involves human judgement;
  adjudication reduces but does not eliminate this.
- **Offline scoring.** Metrics are measured on recorded fixtures, not live traffic,
  so they should be read as an offline quality estimate rather than a live SLA.
