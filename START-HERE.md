# Judge Second Receipt in under a minute

**Question:** Can a reward function be fooled by a false completion claim even when the transaction is correct?

From this project's root, use any Python 3.10+ interpreter. No installation, API keys, model calls, or network are needed.

## 1. Reproduce the central result

```bash
python -B judge_quickstart.py
```

Expected separation on this disclosed control fixture: **verified 1 / do nothing 0 / wrong receipt 0**. The two crediting controllers have identical ledger and monetary effects. Their proof differs. The same command independently verifies the archived Qwen record; this is not new inference.

## 2. Try a judge-authored fixture or three independent agents

```bash
python -B judge_quickstart.py --fixture examples/refund.json
python -B interop/judge_triplet.py --commands examples/judge-triplet-commands.json --fixture agent_evolution/judge-authored-fixture.json
```

Copy `examples/refund.json` and change the synthetic return IDs, amounts, currencies, labels, authorization, ambiguity, and action budget. Keep the [fixture schema](TECHNICAL-GUIDE.md#judge-authored-tasks). The quickstart, standalone compare, and native judge fixture commands automatically use the independently verified minimal-action controls when you supply a fixture. The explicit --budget-aware-controls flag remains supported. The no-fixture quickstart and standalone compare use the original legacy controls for historical reproduction; use --legacy-controls on any of the three commands to recover the historical custom-fixture behavior. The two flags are mutually exclusive. This distinction matters for tight action budgets: the legacy baseline begins with a redundant list operation. With only five steps available for ambiguous lost-response resolution, the legacy baseline can make the correct credit but time out before producing a verified claim.

The three-agent supervisor consumes the checked-in sample commands above, then any separate trusted or externally sandboxed client commands you supply. It verifies each actual terminal result and applies communication timeouts. These sample clients are deterministic, not three model calls. The interface is not an OS sandbox. See [external judging instructions](interop/JUDGE-TRIPLET.md).

If Windows uses the launcher, substitute `py -3` for `python` in shell commands and replace the executable string in each JSON argv array with your interpreter path or use the two strings `"py", "-3"`.

## 3. Test the shipped evolving agent and sponsor integration

```bash
python -B second_receipt_agent.py run --fixture agent_evolution/judge-authored-fixture.json
python -B second_receipt.py verify
```

This learner proposes actions to a deterministic evidence and authorization guard. It is not a deployed LLM. To reproduce actual independent child-process interoperability, run `python -B interop/test_evolved_client.py` on a supported POSIX system.

Sponsor-specific evidence is separate. The frozen native Future AGI ALK suite requires the [measured CPython 3.12 Linux x86_64 evaluator-only environment](alk/clean-eval/README.md). The current integrated project already includes the fixture, native adapter, reproducer and lockfile; no earlier project ZIP or manual add-on installation is required. For example, from this root:

```bash
python3.12 alk/clean-eval/reproduce_alk.py --project . --venv ./fresh-eval-venv --download
```

This optional command downloads the exact public pinned wheels; use the documented offline wheelhouse option if already available. After setup, run `fresh-eval-venv/bin/python judge_quickstart.py --native --fixture examples/refund.json --budget-aware-controls`. Expected strict ALK status is failed: intentionally rejected negative controls are genuine failures, and the wrapper verifies the separation. The verified native integration does not establish hosted training, a complete SDK install, or universal model reliability.

To see ALK actually dispatch each action to SQLite, run `python -B alk/action_level/run.py --release . --out native-action-run` in the tested dependency environment. It verifies 16 local SDK cases and 95 real action/result pairs, including the intentionally rejected negative cases. [Scope and exact dependency proof](alk/action_level/README.md).

For a visual experiment, the current integrated release already contains the local playground: `python -B judge_playground/playground.py`. Open localhost:8766. Offline documentation and published experiment scopes are indexed in [README](README.md); the [technical guide](TECHNICAL-GUIDE.md) covers verification boundaries.
