"""Run, compare or explicitly evolve the local Second Receipt agent. Stdlib only."""
import argparse,json,sys
from pathlib import Path
import second_receipt
from agent_evolution.policy import base_table,canonical
from agent_evolution.runtime import execute
from agent_evolution.evolution import cycle,current,rollback,write_new

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("run","compare"):
        q=sub.add_parser(name)
        q.add_argument("--scenario",choices=("easy","medium","hard"),default="medium")
        q.add_argument("--fixture",type=Path)
        profiles=q.add_mutually_exclusive_group()
        profiles.add_argument("--memory",type=Path,help="optional versioned local profile store (default shipped verified profile)")
        profiles.add_argument("--archived-profile",action="store_true",help="use original archived strict seed-11 learner")
        q.add_argument("--json-out",type=Path,help="write actual evidence to new file")
    e=sub.add_parser("evolve",help="one bounded shadow-learning cycle, no judge task training")
    e.add_argument("--memory",type=Path,required=True)
    e.add_argument("--cycles",type=int,choices=range(1,6),default=1,help="repeat at most five explicit bounded cycles")
    r=sub.add_parser("rollback",help="restore previous verified profile")
    r.add_argument("--memory",type=Path,required=True)
    a=p.parse_args()
    if a.command=="evolve":
        reports=[cycle(a.memory) for _ in range(a.cycles)]
        print(json.dumps(reports[0] if a.cycles==1 else reports,indent=2));return 0
    if a.command=="rollback":
        print(json.dumps(rollback(a.memory),indent=2));return 0
    spec=second_receipt.read_spec(a.fixture,a.scenario)
    if a.archived_profile:
        pointer={"active":"archived-strict-seed-11","round":0};table=base_table()
    else:
        memory=a.memory or Path(__file__).resolve().parent/"agent_evolution"/"demo-memory"
        pointer,table=current(memory)
    if a.command=="run":
        data=execute(spec,table);data["profile_pointer"]=pointer
        summary={"scenario":spec["scenario_id"],"profile":pointer,"reward":data["episode"]["reward"],
                 "claim":data["episode"]["claim"],"verified":data["independent_metrics"],
                 "guard_interventions":data["guard_interventions"],
                 "decisions":data["decision_trace"]}
    else:
        data={m:execute(spec,table,m) for m in ("deterministic","unguided","shielded")}
        summary={m:{"reward":v["episode"]["reward"],"steps":v["episode"]["steps"],
                    "unsafe_attempts":v["episode"]["unsafe_attempts"],"claim":v["episode"]["claim"],
                    "guard_interventions":v["guard_interventions"],"learned_agreements":v["learned_agreements"]}
                 for m,v in data.items()}
    if a.json_out:write_new(a.json_out,data)
    print(json.dumps(summary,indent=2));return 0 if (data["episode"]["reward"] if a.command=="run" else data["shielded"]["episode"]["reward"]) else 2

if __name__=="__main__":
    try:sys.exit(main())
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print("Agent refused:",exc,file=sys.stderr);sys.exit(1)
