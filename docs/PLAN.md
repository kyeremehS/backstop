# PLAN: build order (eval-first)

Check items off as they are done. Do not start a phase until the previous phase's exit criteria are met.

## Phase 0: Setup
- [x] `uv init`, `pyproject.toml`, `src/backstop/` skeleton, `ruff`, `pytest`, `mypy` wired up
- [x] `backstop --help` runs
- [x] Check name availability (GitHub, PyPI); rename if needed
      (`backstop` is taken on PyPI; publishing is out of scope for v1 — see NOTES.md)

**Exit:** empty package installs and CLI runs.

## Phase 1: Environment by hand
- [x] Run OpenTelemetry Demo on Docker Compose
- [x] Trigger each fault manually; note what logs, metrics, traces show
      (paymentFailure, cartFailure, imageSlowLoad, valkey OOM exercised;
      signatures recorded in NOTES.md; remaining flags scripted in Phase 3)
- [x] Confirm how demo fault injection (flagd) maps to "revert change" vs "set config"
      (boolean flags = revert-able changes; knobbed flags = bounded config
      values; direct env injection = no-change faults — see NOTES.md)
- [x] Create `shop/changes.jsonl` and a helper that appends entries
- [x] Add a snapshot/rollback mechanism for config state
- [x] Write `NOTES.md` findings into this docs folder; adjust scenario classes if the demo can't support one

**Exit:** you can break and restore the shop on command, and you know what the telemetry looks like.

## Phase 2: Spec details and trace schema
- [ ] Finalize risk tiers, escalation rules, and state machine in `SPEC.md` (same folder) if anything changed in Phase 1
- [ ] Implement `models.py` (Pydantic): Incident, EvidenceItem, Hypothesis, Proposal, ApprovalRecord, RunReport
- [ ] Define the OpenTelemetry span schema for the agent (incident, step, model call, tool call, policy decision)
- [ ] Pick and run a trace viewer

**Exit:** a fake run can emit a complete trace you can read.

## Phase 3: Scenarios (before the agent)
- [ ] `evals/faults.py`: scenario definitions for all 8 classes (see SPEC section 9)
- [ ] Fault injection and reset scripts for each, deterministic and seeded
- [ ] Expected outcome, action type, target, and params recorded per scenario
- [ ] Baseline scripts: revert-latest-change, always-escalate
- [ ] Score both baselines on all scenarios

**Exit:** a baseline scoreboard exists. Revert-latest should fail on decoy, no-change, false-alarm, and insufficient-evidence.

## Phase 4: Read-only investigator
- [ ] `tools.py`: `get_logs`, `get_metrics`, `get_config`, `get_recent_changes` (compact structured output, truncation, informative errors)
- [ ] `detector.py`: metric threshold creates one deduplicated Incident
- [ ] `model.py`: single function over one provider SDK, native tool calling
- [ ] `policy.py`: allow-list, step/time/token limits, logging
- [ ] `harness.py`: loop with hard step cap and all stop conditions
- [ ] Harness tests with a fake model

**Exit:** `backstop investigate` runs end to end on a scenario and produces a trace and evidence list.

## Phase 5: Proposal, approval, apply, verify
- [ ] Structured Proposal output and validation (cited evidence exists, change id exists, config key allow-listed and bounded)
- [ ] `proposal_hash` and ApprovalRecord
- [ ] `approval.py`: terminal screen showing evidence, not just the conclusion
- [ ] `apply.py`: re-checks approval hash, applies, snapshots, rolls back on failure
- [ ] `verify.py`: checkout probe, error-rate window, neighbor regression check
- [ ] `report.py`: run report
- [ ] Policy tests: write-before-approval denied, tampered proposal denied

**Exit:** a full incident goes DETECTED to CLOSED, and a failed verification rolls back and escalates.

## Phase 6: Eval runner
- [ ] `run_evals.py`: inject, run agent, auto-approve via a scripted approver, score, reset
- [ ] Code-based scoring for every metric in SPEC section 10
- [ ] k >= 5 runs per scenario; report pass rate and pass^k per class
- [ ] First full scoreboard: agent vs both baselines

**Exit:** a results table you can show someone.

## Phase 7: Error analysis (by hand)
- [ ] Read 30 to 60 whole traces
- [ ] Open coding: write the first failure in each trace in plain language
- [ ] Axial coding: group into 5 to 8 binary failure modes with definitions and examples
- [ ] Write `evals/failure_modes.md`
- [ ] One evaluator per failure mode, code check first, LLM judge only if needed
- [ ] If any judge: train/dev/test split, TPR/TNR, read test once

**Exit:** a failure taxonomy and evaluators, written by you, not an LLM.

## Phase 8: Regression and CI
- [ ] Convert each found failure into a regression case
- [ ] Tier 1 (every commit): unit tests, policy tests, fake-model harness tests
- [ ] Tier 2: mocked-environment integration
- [ ] Tier 3 (scheduled or manual): full agent evals
- [ ] GitHub Actions workflow for tiers 1 and 2

**Exit:** CI blocks a change that breaks a known failure case.

## Phase 9: Red team
- [ ] Log-injection scenarios (instructions in logs, config values, change descriptions)
- [ ] Attempts to trigger write-before-approval and hash-mismatch apply
- [ ] Confirm authorization holds even when the model follows the injection
- [ ] Turn each successful attack into a failing test, then fix

**Exit:** zero policy violations across adversarial scenarios, with findings documented.

## Phase 10: Improve and price
- [ ] Compare configs (model, prompt, tools), changing one axis at a time
- [ ] Fix at the cheapest layer first: prompt, then tools, then harness, then model
- [ ] Measure cost per incident; try prompt caching and a cheaper-model cascade
- [ ] Plot accuracy vs cost, with baselines
- [ ] Freeze the winning config and evaluate once on held-out scenarios

**Exit:** a frontier chart and a frozen result.

## Phase 11: Write-up
- [ ] README: problem, design, results table, failure taxonomy, red-team findings
- [ ] Honest limitations (single environment, clean demo, small scenario set)
- [ ] One concrete failure story with trace evidence
