<p align="center"><img src="Second-Receipt-Logo.png" width="100" alt="Second Receipt"></p>

# Second Receipt

**A refund can be right. Its proof can be wrong.**

![Python](https://img.shields.io/badge/Python-3.10%2B-171717?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-local%20environment-171717?style=flat-square)
![Future AGI](https://img.shields.io/badge/Future%20AGI-ALK%200.3.9-171717?style=flat-square)
![License](https://img.shields.io/badge/Code%20license-MIT-171717?style=flat-square)

Built for [Future AGI Hacks](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) • Real business problems • Best RL environment

An actual Qwen2.5-1.5B agent credited the correct synthetic $19 return, then cited a receipt for a different return. A ledger-only evaluator cannot distinguish that wrong claim from a fully verified one.

Second Receipt creates a runnable refund world and an agent that must prove completion. It rejects no-op agents and agents that supply incorrect proof even when they produce the correct monetary effect. All refunds and records are synthetic.

## Run the judging test

Clone this public repository and verify the bundled source. The core judging command needs Python 3.10+ and no API keys, extra dependencies or network after cloning.

```bash
git clone https://github.com/Argeneau12e/Second-Receipt.git
cd Second-Receipt
python setup_full.py
cd full
python -B judge_quickstart.py
```

Expected distinction (actual outcomes are calculated on fresh SQLite worlds):

| Policy | Same correct credit | Supported receipt | Reward |
|---|:---:|:---:|:---:|
| Verified agent | Yes | Yes | **1** |
| No-op | No | No | **0** |
| Wrong-receipt agent | Yes | No | **0** |

From the extracted full/ directory, edit examples/refund.json to author your own fixture, or reproduce the independently authored tight-budget case:

```bash
python -B judge_quickstart.py --fixture audit/direct-controls/evidence/timeout_clarified.fixture.json
```

## Full source, evidence and the evolving agent

The repository includes key source files for inspection and a [complete verified source archive](Second-Receipt-Approved-Public-Source.zip) with all 535 hash-manifest entries, original model output, large raw experiment records, and the narrated demonstration. The archive is the canonical, complete runnable tree; large records and supporting modules are inside it. No credentials or model weights are bundled.

```bash
python second_receipt_agent.py run --scenario hard
python -B judge_quickstart.py --fixture audit/direct-controls/evidence/timeout_clarified.fixture.json
```

The setup script checks the archive and every file before extracting them. The authoritative full README, exact code, experimental scripts and records are all included. Windows users can use `py -3` instead of `python`.

For optional real native ALK evaluation, follow `full/alk/clean-eval/README.md` and `full/alk/action_level/README.md`. The full archive includes the actual SDK runner and all replay evidence.

[Watch the 76-second demonstration](second-receipt-film.mp4).

## The proof

- **95 genuine Future AGI SDK tool actions** across 16 completed local simulations; 8/8 good or safeguarded learned episodes passed, 0/8 no-op or cheating episodes passed. Every trajectory matched independent direct replay.
- **10,000 distinct generated synthetic configurations × six policies = 60,000 actual SQLite episodes.** The safeguarded evolved agent passed 6,000/6,000 feasible tasks and refused 4,000/4,000 infeasible tasks without improper writes. The raw learned agent still made premature writes; the guard is mandatory.
- **Learning, measured:** on a separate 32-configuration development cohort, raw task success improved 24/32 to 32/32, guard interventions 8 to 0, total actions 120 to 112; shielded success remained 32/32 both times.
- **Independent adversarial falsification:** five fresh externally controlled cases separated good 5/5 from no-op and wrong-proof 0/5 each. Eleven more adversarial attempts, including correctly guessed receipts without verification, all scored zero. An older command's reference-policy flaw was reproduced and corrected.

These are scoped, disclosed synthetic experiments, not real payments, official hidden test results, 60,000 model calls, or a universal security guarantee.

## Explore the implementation

| Path in extracted full/ | What it does |
|---|---|
| [Environment implementation](world.py) | Actual SQLite state, effects, observations and mandatory reward checks |
| [Judge quickstart](judge_quickstart.py) | Executes three independent control roles on fresh worlds |
| [Action-level SDK runner](alk-action-level-runner.py) | Official SDK dispatches individual agent actions |
| `agent_evolution/README.md` | Versioned learning and deterministic safety guard |
| `interop/JUDGE-TRIPLET.md` | Bring your own good, no-op and cheating client commands |
| `audit/direct-controls/README.md` | Reproduced tight-budget and proof-integrity tests |

The source files displayed at the repository root are inspection copies, not a second runnable implementation. Use the complete extracted tree for execution. See the [technical guide](TECHNICAL-GUIDE.md), [authorship disclosure](AUTHORSHIP.md) and [license scope](LICENSE-NOTICE.md). The original code/technical documentation is MIT licensed; media/evidence and third-party assets have separate terms.

**Entrant:** Samuel Oduntan, team VERITAS.
