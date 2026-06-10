# Orient Layer

A persistent runtime self-model layer for LLM agents.

Orient Layer is a small research prototype for making an agent's current
situation explicit, structured, and queryable outside the main context window.
It is a harness-level object that planners, routers, evaluators, and subagents
can read and update at every step.

## Why This Exists

Modern agent systems have planning loops, tool use, subagents, memory, and
evaluators, but the agent's current situational self-state is usually trapped in
prompt text, scratchpads, or logs. That makes it hard for other components to
ask simple questions like *what is done, what is blocked, what has been ruled
out, and how confident are we right now*.

Orient Layer separates that state into a small, schema-constrained runtime
object:

```json
{
  "task_type": "etl_debugging",
  "progress": { "done": [], "doing": [], "blocked": [] },
  "confidence": {
    "path": 0.72,
    "next_action": 0.81,
    "rationale": "The failed transform is localized; next step verifies schema mismatch."
  },
  "ruled_out": [],
  "open_questions": [],
  "strategy_hint": {
    "name": "localize_then_patch",
    "reason": "The error appears after extraction but before load.",
    "next_test": "Inspect transform input/output schema."
  },
  "last_observation_digest": "Transform failed because column customer_id is missing.",
  "updated_at_step": 4
}
```

## Quickstart

```bash
git clone https://github.com/<your-id>/orient.git
cd orient
python scripts/eval_orient_metrics.py examples/trajectory_sample.jsonl
```

This reads an example trajectory log and prints per-condition metrics:

```
condition,task_count,success_rate,avg_steps,ece,brier,repeated_error_rate
full_orient,1,1.0000,2.00,0.1400,0.0196,NA
```

No dependencies beyond the Python standard library (Python 3.8+).

## How It Works

1. The agent runs its normal loop (observe → act → result).
2. After each step, an **updater** is prompted with the last step and the
   previous OrientState, and returns a new OrientState as strict JSON
   (see [`prompts/orient_update_prompt.md`](prompts/orient_update_prompt.md)).
3. The new state is validated against
   [`schemas/orient_state_schema.json`](schemas/orient_state_schema.json).
4. Planner / router / evaluator / subagent read the OrientState instead of
   re-reading the full trajectory.

### State Fields

| Field | Purpose |
| --- | --- |
| `task_type` | Coarse task category for downstream routing. |
| `progress` | `done` / `doing` / `blocked` subgoals with evidence. |
| `confidence` | `path` and `next_action` probabilities + a short rationale. |
| `ruled_out` | Hypotheses/paths the trajectory shows should not be retried. |
| `open_questions` | Uncertainties that affect the next action. |
| `strategy_hint` | Current strategy name, reason, and next discriminating test. |
| `last_observation_digest` | Compact summary of the latest observation. |
| `updated_at_step` | Step index the state was last updated. |

## Positioning

Orient Layer is not a prompting method, memory system, workflow engine, or
dashboard. The claim is intentionally narrow:

| Work | Ontology | Reader | Lifetime |
| --- | --- | --- | --- |
| StateAct | Text inside the prompt trace | The same LLM | One inference trajectory |
| SAUP | Offline trajectory uncertainty score | Evaluator | After/during evaluation |
| LangGraph State | Generic runtime substrate | Graph nodes | Runtime/checkpointed |
| Orient Layer | Semantic runtime self-model | Planner/router/evaluator/subagent | Continuously maintained |

> StateAct externalizes environment state into the prompt trace. SAUP
> externalizes trajectory uncertainty into an evaluation score. Orient
> externalizes the agent's current situational self-model into the harness
> runtime.

## Evaluation

The metrics script reports, per condition: success rate, average steps,
calibration (ECE, Brier over `confidence.path` vs. final success), and
repeated-error rate (re-attempting an action that already failed the same way).

The intended evaluation compares three conditions on a debugging-style agent
loop — **No Orient**, **Progress-only**, and **Full Orient** — along success
rate, repeated-error rate, and calibration (ECE). Metric definitions live in
[`scripts/eval_orient_metrics.py`](scripts/eval_orient_metrics.py); run it on
your own trajectory logs to reproduce them.

## Repository Layout

- [`schemas/orient_state_schema.json`](schemas/orient_state_schema.json) — minimal OrientState schema.
- [`prompts/orient_update_prompt.md`](prompts/orient_update_prompt.md) — prompt for updating OrientState after each step.
- [`scripts/eval_orient_metrics.py`](scripts/eval_orient_metrics.py) — metrics for calibration and repeated-error analysis.
- [`examples/trajectory_sample.jsonl`](examples/trajectory_sample.jsonl) — example trajectory log format.

## References

- StateAct: https://arxiv.org/abs/2410.02810
- SAUP: https://arxiv.org/abs/2412.01033
- LLM-State: https://arxiv.org/abs/2311.17406
- AutoGuide: https://arxiv.org/abs/2403.08978
- LangGraph persistence: https://docs.langchain.com/oss/python/langgraph/persistence

## License

MIT — see [LICENSE](LICENSE).
