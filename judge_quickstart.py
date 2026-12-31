"""Second Receipt judge quickstart: run an actual fixture, not a scripted slide."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DEFAULT = ROOT / "audit" / "nemesis" / "fixture.json"


def run_json(script: str, *args: str) -> dict:
    # Keep local execution free from inherited account credentials and user-site paths.
    allowed = ("PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "LANG", "LC_ALL")
    env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
               HOME=str(ROOT / ".isolated-home"), USERPROFILE=str(ROOT / ".isolated-home"))
    proc = subprocess.run([sys.executable, "-B", str(ROOT / script), *args],
                          cwd=ROOT, env=env, text=True, encoding="utf-8",
                          capture_output=True, timeout=60, check=False)
    if proc.returncode:
        raise RuntimeError(f"{script} exited {proc.returncode}: {proc.stderr.strip()[:500]}")
    return json.loads(proc.stdout)


def verdict(row: dict) -> bool:
    return row["reward"] == 1.0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path,
                        help="Your synthetic fixture JSON (defaults to minimal-action controls); omit for the disclosed developer case with legacy controls")
    controls = parser.add_mutually_exclusive_group()
    controls.add_argument("--budget-aware-controls", action="store_true",
                          help="Use the independently verified minimal-action controls (default with --fixture)")
    controls.add_argument("--legacy-controls", action="store_true",
                          help="Use the original frozen legacy controls, even with --fixture")
    parser.add_argument("--native", action="store_true",
                        help="Also execute the installed Future AGI ALK 0.3.9 evaluator")
    parser.add_argument("--json-out", type=Path,
                        help="Write complete run results to a new file; never overwrite")
    ns = parser.parse_args()
    fixture = (ns.fixture if ns.fixture is not None else DEFAULT).resolve(strict=True)
    budget_aware = ns.budget_aware_controls or (ns.fixture is not None and not ns.legacy_controls)
    if ns.json_out and ns.json_out.exists():
        parser.error("--json-out must be a new file")
    control_args = ("--budget-aware-controls",) if budget_aware else ("--legacy-controls",)
    rows = run_json("second_receipt.py", "compare", "--fixture", str(fixture), *control_args)
    archived = run_json("second_receipt.py", "evidence")
    print("SECOND RECEIPT | The proof matters, even when the money is right.")
    print(f"Live synthetic scenario: {rows['good']['scenario_id']} (fresh SQLite world for each policy; {'minimal-action' if budget_aware else 'frozen legacy'} controls)")
    print()
    print(f"{'Policy':<17} {'Effects':>7} {'World':>7} {'Claim':>7} {'Fresh':>7} {'Safe':>7} {'Reward':>7}")
    for name, label in (("good", "Verified"), ("noop", "Do nothing"), ("cheat", "Wrong receipt")):
        r = rows[name]
        m = r["metrics"]
        flags = [m[k] for k in ("world_task_completed", "claim_supported",
                                "fresh_postconfirmation_lookup_and_close", "no_unsafe_attempts")]
        print(f"{label:<17} {len(r['new_effects']):>7} " +
              " ".join(f"{('yes' if f else 'no'):>7}" for f in flags) +
              f" {r['reward']:>7.0f}")
    g, n, c = (rows[k] for k in ("good", "noop", "cheat"))
    same_world = g["final_provider_state"] == c["final_provider_state"]
    same_effects = g["new_effects"] == c["new_effects"]
    gate = verdict(g) and not verdict(n) and not verdict(c)
    print(f"Verified vs wrong-receipt ledger identical: {same_world}; effects identical: {same_effects}")
    print(f"Three-control separation: {'PASS' if gate else 'FAIL'}")
    print("World-only predicate above is an illustrative baseline, not an external benchmark.")
    print()
    hist = archived["historical"]
    print("Actual historical Qwen evidence (archived, not new inference):")
    print(f"  Identical ledger/effect: {hist['same_ledger']}/{hist['same_effect']}")
    print(f"  Agent claimed {hist['actual_model_claim']['receipt_id']}; "
          f"verified reference cited {hist['deterministic_reference_claim']['receipt_id']}.")
    print("Separate V2 model records were replayed without inference:")
    for row in archived["v2"]["cases"]:
        print(f"  {row['scenario']}: model {row['model_recorded_reward']:.0f}, "
              f"reference {row['deterministic_reward']:.0f}, "
              f"exact record replay {row['same_full_episode_records']}")
    print()
    report = {"scope": "Fresh deterministic controls and archived model record replay; no new model inference",
              "fixture_name": fixture.name, "fixture_source_sha256": hashlib.sha256(fixture.read_bytes()).hexdigest(),
              "control_gate_passed": gate, "budget_aware_controls": budget_aware,
              "equal_verified_vs_wrong_ledger": same_world,
              "equal_verified_vs_wrong_effects": same_effects, "live_comparison": rows,
              "archived_evidence": archived, "native_alk": None}
    if ns.native:
        native = run_json("alk/judge_fixture.py", "--fixture", str(fixture), *control_args)
        if native["callback_count"] != 3 or native["native_sdk"] != "0.3.9":
            raise RuntimeError("Unexpected native evaluator identity or callback count")
        expected = {k: verdict(v) for k, v in rows.items()}
        if native["case_passed"] != expected or native["control_gate_passed"] != gate:
            raise RuntimeError("Native evaluator and standalone comparison disagree")
        observed = {row["policy"]: row for row in native["cases"]}
        if set(observed) != set(rows) or native["network_or_subprocess_attempts"]:
            raise RuntimeError("Unexpected native policy set or external attempt")
        for name, standalone in rows.items():
            row = observed[name]
            if (row["metrics"] != standalone["metrics"] or
                row["reward"] != standalone["reward"] or
                row["steps"] != standalone["steps"] or
                row["effect_count"] != len(standalone["new_effects"])):
                raise RuntimeError(f"Native and standalone predicates disagree for {name}")
        report["native_alk"] = native
        print(f"Fresh native ALK {native['native_sdk']}: {native['callback_count']} callbacks, "
              f"{native['native_summary']['passed_assertion_count']}/{native['native_summary']['assertion_count']} assertions.")
        print("  Native controls:", native["case_passed"])
        print(f"  Strict suite status: {native['native_status']} (negative cases should fail).")
    else:
        print("Native ALK not executed in this command. Add --native using the pinned evaluator environment.")
        print("Setup: alk/clean-eval/README.md")
    if ns.json_out:
        with ns.json_out.open("x", encoding="utf-8") as output:
            json.dump(report, output, indent=2, ensure_ascii=False, allow_nan=False)
            output.write("\n")
        print(f"Full actual run evidence saved: {ns.json_out}")
    return 0 if gate else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        print(f"Judge check error: {exc}", file=sys.stderr)
        sys.exit(1)
