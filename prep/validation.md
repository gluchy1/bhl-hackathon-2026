# Validation Playbook

How we decide whether an idea or demo is worth building, and which of its numbers we may say out loud. This file owns the **procedure**. The candidate card lives in [ideas.md](ideas.md#falsification-standard-candidate-card-template), the claim tags in [ideas.md](ideas.md#claim-tagging), and the publishable numbers in [brief.md](brief.md#approved-claims).

## Pipeline

| Stage | Who | Output | Exit criterion |
|---|---|---|---|
| 0. Desk check | any teammate/agent | Card fields *User/Payer*, *Prior art*, jury fit ([event.md](event.md#judging)) with dated sources | A named payer and a concrete decision that changes; a one-line answer to "why not the existing tool/manual workflow" |
| 1. Pre-register | method author | Go/No-Go thresholds, including ≥1 safety gate, committed **before** any result | Thresholds in git history before the first backtest run |
| 2. Author backtest | method author | `mise run backtest` suite: baseline vs method, `n`, honest misses | Runs offline and deterministically in CI |
| 3. Blind red-team | different person **and** different model | New cases plus thresholds, committed before seeing the implementation; then results | The pre-registration commit is older than the results commit, and the method code is unchanged |
| 4. Verdict | team | Card updated with numbers and a verdict from the [rubric](#verdict-rubric) | The team, not an agent, signs off the verdict |
| 5. Promote | team | Row in [approved claims](brief.md#approved-claims) | Only numbers that passed stage 3, with their caveat |

## Rules

- **Separate the roles.** Whoever writes the method never writes the cases that judge it. A red-team reads only the input schema, the case format and the metric definitions until its cases are committed. In T3, run the red-team on a different provider or model than the author.
- **Pre-register, then never edit.** Thresholds and cases are frozen once committed. A case found invalid stays in place, marked invalid, and a corrected case is added next to it. If the method is tuned on a red-team set, that set becomes training data and a fresh blind set is needed.
- **Use an honest baseline.** It is the simplest thing a competent practitioner does today (first report wins, last write wins, linear burn, the manual workflow), with the same inputs as the method. A baseline built to lose invalidates the run.
- **Mix the cases.** Use ≥12 cases: ≥3 typical, ≥4 adversarial or edge cases aimed at the idea's *biggest risk*, and ≥2 where the baseline should be fine. Each case states its ground truth by construction, independently of the method, plus a one-line rationale.
- **Safety gate.** On the safety-critical metric (unsafe route, hospital runs dry, false "safe" answer, unpaid merchant), the method must be **no worse than the baseline**. Failing this caps the verdict at `go with changes`, whatever the other gains.
- **Report raw counts.** Every table shows `n` and raw counts (`3/11`), not only percentages, plus latency and bytes wherever the idea claims them. Honest misses name concrete case ids and the root cause.
- **Label synthetic data.** Synthetic cases are labelled synthetic in the table, the card and any pitch line. They never support a claim about real-world performance.

## Verdict rubric

- `go`: every pre-registered threshold passes on the blind red-team set, including the safety gate.
- `go with changes`: the headline claim holds, but a gate fails for a nameable, fixable reason. The fix and its re-test are listed in the card.
- `no-go`: the headline claim fails on the blind set, or the method loses to the baseline on the metric that motivates the idea.
- `hypothesis`: stage 3 has not run yet.

## Output contract for backtests

- Each suite prints a Markdown table (baseline rows and method rows with `n`), then an `Honest misses` list, then one pass/fail line per threshold.
- Author cases run under the default suite. Red-team cases live in `analyses/<slug>/redteam_cases.py` and run with `--suite redteam`.
- Pytests may check that a suite runs and that every threshold is evaluated. They must **not** assert that thresholds pass, because a failing idea is a valid result.

## Promotion checklist

Before a number goes into [pitch.md](../submission/pitch.md) or [submission.md](../submission/submission.md):

- [ ] It passed the blind red-team set (stage 3).
- [ ] The row in [approved claims](brief.md#approved-claims) has the command, commit SHA, `n`, the data type (synthetic/field) and the date.
- [ ] The card's honest misses are copied next to it, so Q&A answers are ready.
