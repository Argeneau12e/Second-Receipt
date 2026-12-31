"""Second Receipt: offline judge entry point (Python 3.10+)."""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAB = ROOT / "veritas-judge-preview-v2"
WORLD_SHA = "80b67ed805dcbc866b9776ccf532de97a7782a45c91371f2c9664c25f414e602"
EPISODES_SHA = "33573361305d480f15187fca048176fd4b0fb6eb400689480c099cb3e6338e69"

def run_child(args, cwd, capture=False):
    allowed = ("PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "LANG", "LC_ALL")
    env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
               HOME=str(ROOT / ".isolated-home"), USERPROFILE=str(ROOT / ".isolated-home"))
    return subprocess.run([sys.executable, "-B", *args], cwd=cwd, env=env,
                          check=True, text=True, capture_output=capture)

def verify_world():
    if hashlib.sha256((LAB / "world.py").read_bytes()).hexdigest() != WORLD_SHA:
        raise ValueError("Frozen evaluator hash mismatch")

def strict_object(items):
    value = {}
    for key, item in items:
        if key in value:
            raise ValueError("Duplicate JSON key in fixture")
        value[key] = item
    return value

def read_spec(fixture, scenario):
    sys.path.insert(0, str(LAB))
    from preview import FIXTURES
    from world import _check_spec, canonical
    if fixture:
        with fixture.open("rb") as source:
            raw = source.read(65537)
        if len(raw) > 65536:
            raise ValueError("Fixture size exceeds 64 KiB")
        spec = json.loads(raw, object_pairs_hook=strict_object)
    else:
        spec = FIXTURES[scenario]
    if not isinstance(spec, dict):
        raise ValueError("Fixture must be a JSON object")
    # Python's JSON decoder accepts escaped lone surrogate code points, which
    # cannot be encoded in SQLite or in the observation protocol.
    try:
        json.dumps(spec, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ValueError("Fixture must contain finite, valid Unicode JSON") from exc
    spec, target = _check_spec(spec)
    # Explicit null fields distinguish unresolved/no-receipt from malformed fixture.
    if "target_return_id" not in spec["intake"]:
        raise ValueError("Fixture intake must provide target_return_id (ID or null)")
    if any("receipt_id" not in r for r in spec["returns"]):
        raise ValueError("Fixture return rows must provide receipt_id (ID or null)")
    # Validate public input before opening SQLite; frozen evaluator remains unchanged.
    max64 = 2**63 - 1
    existing = {r["receipt_id"] for r in spec["returns"] if r["receipt_id"] is not None}
    for r in spec["returns"]:
        writable = r["status"] == "uncredited" and r["return_id"] == target
        if r["amount_cents"] > max64 or r["revision"] > max64-(2 if writable else 0):
            raise ValueError("Fixture amount or revision exceeds safe SQLite signed64 range")
        if writable:
            key = hashlib.sha256(canonical([spec["scenario_id"],spec["order_id"],r["return_id"],
                                           r["revision"],r["amount_cents"],r["currency"]]).encode()).hexdigest()
            if "SR-" + key in existing:
                raise ValueError("Fixture preexisting receipt collides with generated target receipt")
    return spec

def compare(fixture, scenario, budget_aware=False):
    spec = read_spec(fixture, scenario)
    from world import run_episode
    from preview import POLICIES
    policies = dict(POLICIES)
    if budget_aware:
        from alk.budget_controls import good, cheat
        policies.update(good=good, cheat=cheat)
    result = {name: run_episode(spec, policy) for name, policy in policies.items()}
    print(json.dumps(result, indent=2, ensure_ascii=False))

def controller(fixture, scenario, policy_script):
    if os.name != "posix":
        raise ValueError("External policy runner supported on POSIX only")
    spec=read_spec(fixture, scenario)
    from policy_boundary import run
    script=policy_script.resolve(strict=True)
    result=run(spec,[sys.executable,"-B",str(script)])
    print(json.dumps(result,indent=2,ensure_ascii=False))


def alk():
    try:
        run = run_child([str(ROOT / "alk" / "runner.py")], ROOT, capture=True)
    except subprocess.CalledProcessError as exc:
        print("ALK callback failed. Use the pinned dependency setup in README.", file=sys.stderr)
        print(exc.stderr or "", file=sys.stderr)
        raise
    lines = run.stdout.strip().splitlines()
    if len(lines) != 2:
        raise ValueError("Unexpected ALK runner output")
    result = json.loads(lines[0])
    rows = result["cases"]
    expected = {s + "-" + p: p == "good" for s in ("easy", "medium", "hard")
                for p in ("good", "noop", "cheat")}
    if (len(rows) != 9 or {r["id"]: r["passed"] for r in rows} != expected
            or result["native_sdk"] != "0.3.9" or result["callback_count"] != 9
            or result["summary"]["passed_assertion_count"] != 24
            or result["summary"]["assertion_count"] != 36
            or result["episodes_sha256"] != EPISODES_SHA or result["blocked"]
            or result["suite_status"] != "failed" or result["exit_code"] != 1):
        raise ValueError("ALK evidence did not match the frozen development controls")
    print("Expected control outcomes verified. Strict suite failed intentionally: six negatives rejected.")
    print(json.dumps(result, indent=2))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("verify", help="Run the dependency-free regression tests")
    check.add_argument("--ipc", action="store_true", help="Also run optional POSIX process-boundary tests")
    check.add_argument("--alk", action="store_true", help="Also run live public ALK callback tests")
    demo = sub.add_parser("demo", help="Open the live local judge lab")
    demo.add_argument("--port", type=int, default=8765)
    case = sub.add_parser("compare", help="Run three controllers against a fresh synthetic fixture")
    case.add_argument("--scenario", choices=("easy", "medium", "hard"), default="medium")
    case.add_argument("--fixture", type=Path, help="Optional judge-authored synthetic JSON specification")
    controls = case.add_mutually_exclusive_group()
    controls.add_argument("--budget-aware-controls", action="store_true",
                          help="Use observation-only minimal-action controls (default with --fixture)")
    controls.add_argument("--legacy-controls", action="store_true",
                          help="Use original frozen controls for exact historical reproduction")
    custom=sub.add_parser("controller", help="Run a trusted POSIX Python policy over observation/action IPC")
    custom.add_argument("--fixture", type=Path)
    custom.add_argument("--scenario", choices=("easy", "medium", "hard"), default="medium")
    custom.add_argument("--policy", required=True, type=Path, help="Trusted Python policy script")
    sub.add_parser("evidence", help="Verify synthetic archived model evidence without inference")
    sub.add_parser("alk", help="Run live Future AGI ALK evaluation (pinned dependency required)")
    args = parser.parse_args()
    verify_world()
    if args.command == "demo":
        run_child(["preview.py", "--port", str(args.port)], LAB)
    elif args.command == "compare":
        budget_aware = args.budget_aware_controls or (args.fixture is not None and not args.legacy_controls)
        compare(args.fixture, args.scenario, budget_aware)
    elif args.command == "controller":
        controller(args.fixture,args.scenario,args.policy)
    elif args.command == "evidence":
        run_child([str(ROOT / "evidence" / "verify_recorded.py")],ROOT)
    elif args.command == "alk":
        alk()
    else:
        # Preserve process isolation: dev test module installs a no-network audit hook.
        for suite in ("test_dev.Check", "test_boundary_v2", "test_preview"):
            run_child(["-m", "unittest", "-v", suite], LAB)
        run_child(["-m", "unittest", "-v", "test_entrypoint"], ROOT)
        if args.ipc:
            if os.name != "posix":
                parser.error("Optional IPC verification is supported on POSIX only")
            run_child(["-m", "unittest", "-v", "test_policy_boundary"], LAB)
        if args.alk:
            alk()
        print("Requested verification phases complete.")

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.CalledProcessError) as exc:
        print(f"Verification error: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except KeyboardInterrupt:
        raise SystemExit(130)
