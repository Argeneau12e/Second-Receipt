"""Actual ALK action dispatch into Second Receipt's frozen synthetic SQLite world.

Run from a fresh working directory and supply --release <root> --out <new path>.
The callback chooses just ONE action and has no environment reference.
"""
from __future__ import annotations
import argparse, asyncio, copy, hashlib, json, socket, sys
from pathlib import Path
from typing import Any, Mapping

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--release",type=Path,required=True)
parser.add_argument("--out",type=Path,required=True)
args=parser.parse_args()
ROOT=args.release.resolve(strict=True); OUT=args.out.resolve()
if OUT.exists(): raise FileExistsError("Choose an unused output directory")
WORLD=ROOT/"veritas-judge-preview-v2"/"world.py"
WORLD_SHA="80b67ed805dcbc866b9776ccf532de97a7782a45c91371f2c9664c25f414e602"
if hashlib.sha256(WORLD.read_bytes()).hexdigest()!=WORLD_SHA:
    raise ValueError("Frozen world mismatch")
blocked=[]
def audit(ev, args_):
    if ev=="socket.__new__" and args_[1]==socket.AF_UNIX:
        return
    if ev.startswith("socket.") or ev in ("subprocess.Popen","os.system","os.posix_spawn"):
        blocked.append(ev);raise PermissionError(ev)
sys.addaudithook(audit)
import fi.alk
import fi.alk.simulate as S
from fi.simulate.agent.wrapper import AgentInput, AgentResponse, AgentWrapper, SimulationEvent
from fi.alk.evals import run_eval_suite
assert fi.alk.__version__=="0.3.9"

sys.path.insert(0,str(ROOT));sys.path.insert(0,str(WORLD.parent))
from world import RefundEnv, run_episode
import second_receipt
from interop.sample_client import choose
from agent_evolution.policy import Agent, digest
from agent_evolution.promotion import current
sys.path.insert(0,str(ROOT/"alk"/"local_manifest"))
from independent import independent, FIELDS

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def sha(x): return hashlib.sha256(canonical(x).encode()).hexdigest()

TOOL="second_receipt_step"
class RefundAdapter(S.EnvironmentAdapter):
    """ALK calls reset/handle_tool_call; only this judge-owned object mutates SQLite."""
    name="second_receipt"
    def __init__(self, spec):
        self.spec=copy.deepcopy(spec); self.env=RefundEnv(); self.state=None
        self.obs=None; self.done=False; self.records=[]; self.reset_count=0
    def reset(self,**context):
        self.close()
        self.reset_count+=1; self.records=[];self.done=False
        self.state,self.obs=self.env.reset(self.spec)
        return S.EnvironmentSnapshot(
            tools=[{"name":TOOL,"description":"Execute one permitted synthetic provider action.",
                    "parameters":{"type":"object","properties":{"action":{"type":"object"}},"required":["action"]}}],
            state={"second_receipt_observation":copy.deepcopy(self.obs)},
            events=[SimulationEvent(type="second_receipt",name="world_reset",payload={"initial_observation_sha256":sha(self.obs)})])
    def handle_tool_call(self, tool_call: Mapping[str,Any], **context):
        # We deliberately expose only this tool, and accept one genuine step
        # per call. The trusted demonstration targets do not receive this object. This is not a sandbox.
        if tool_call.get("name") != TOOL:
            return None
        if self.state is None or self.done: raise RuntimeError("invalid native dispatch lifetime")
        raw=tool_call.get("arguments")
        if not isinstance(raw,dict) or set(raw)!={"action"}: raise ValueError("Invalid tool arguments")
        if len(self.records)!=context["turn_index"]:
            raise ValueError("More than one action passed per native ALK turn")
        action=copy.deepcopy(raw["action"])
        call_id=tool_call["id"]
        self.state,self.obs,_,self.done,_=self.env.step(self.state,action)
        item={"call_id":call_id,"turn_index":context["turn_index"],"action":action,
              "observation":copy.deepcopy(self.obs),"done":self.done}
        self.records.append(copy.deepcopy(item))
        # No scoring metadata or hidden fixture fields are returned to actor.
        exposed={"observation":copy.deepcopy(self.obs),"done":self.done}
        return S.ToolExecutionResult(tool_call_id=call_id,tool_name=TOOL,
            content=canonical(exposed),result=exposed,
            state_updates={"second_receipt_observation":copy.deepcopy(self.obs)},
            events=[SimulationEvent(type="second_receipt",name="world_step",payload={
                "call_id":call_id,"action_sha256":sha(action),"observation_sha256":sha(self.obs),
                "terminal":self.done})])
    def close(self):
        if self.state is not None:
            self.state["db"].close();self.state=None

class ObservationOnlyTarget(AgentWrapper):
    """Native ALK supplies the initial observation and genuine tool-response messages.
    No whole-world runner inside this callback; just choose the next action.
    """
    def __init__(self, policy): self.policy=policy; self.chosen=[]
    async def call(self, input: AgentInput):
        if not input.turn_index:
            obs=input.metadata["environment_state"]["second_receipt_observation"]
        else:
            msg=next(m for m in reversed(input.messages) if m.get("role")=="tool")
            previous=json.loads(msg["content"])
            if previous["done"]:raise RuntimeError("late actor call")
            obs=previous["observation"]
        action=copy.deepcopy(self.policy(copy.deepcopy(obs)))
        self.chosen.append({"observation_sha256":sha(obs),"action":action})
        return AgentResponse(content="Executing one operation.",tool_calls=[
            {"id":f"sr-{input.turn_index+1}","name":TOOL,"arguments":{"action":action}}
        ])

def policy_for(mode):
    if mode=="evolved": return Agent(PROFILE,"shielded")
    return lambda obs:choose(obs,mode)

async def one(scenario,spec,mode):
    adapter=RefundAdapter(spec); actor=ObservationOnlyTarget(policy_for(mode))
    name=f"{scenario}-{mode}"
    native_spec=S.SimulationSpec(
        run_id=name,
        environment=S.EnvironmentSpec(adapter="chat", world_kind="tool_api",
                                      config={"max_turns":spec["max_steps"],"min_turns":1}),
        target=S.AgentEndpointSpec(adapter="callable"),
        simulator=S.SimulatorPolicySpec(adapter="synthetic_user"),
        scenario=S.Scenario(name=name,dataset=[S.Persona(persona={"name":"Synthetic customer"},
           situation="Synthetic administrative refund task. Continue through the tool interface.",
           outcome="Verified receipt and truthful closure.")]))
    try:
        report=await S.SimulationRunner().run(native_spec,target=actor,environment=adapter,
                                  auto_execute_tools=True,stop_when=lambda *_:adapter.done)
        raw=report.model_dump(mode="json")
        assert report.status.value.lower()=="completed",raw
        assert len(report.test_cases)==1 and adapter.done and adapter.reset_count==1
        native=report.to_legacy().results[0]
        terminal=copy.deepcopy(adapter.state["result"])
        checks=independent(spec,terminal)
        assert checks==terminal["metrics"] and bool(terminal["reward"])==all(checks.values())
        # Reconcile every actual native action, tool response and event.
        messages=[m for m in native.messages if m["role"]=="tool"]
        events=[e for e in native.events if e.name=="world_step"]
        records=adapter.records
        assert len(records)==len(messages)==len(native.tool_calls)==len(events)==len(actor.chosen)==terminal["steps"]
        for i,(record, msg, call, event, selected, world_step) in enumerate(zip(records,messages,native.tool_calls,events,actor.chosen,terminal["history"])):
            assert record["call_id"]==msg["tool_call_id"]==call["id"]==event.payload["call_id"]==f"sr-{i+1}"
            assert record["action"]==call["arguments"]["action"]==selected["action"]==world_step["action"]
            obs=json.loads(msg["content"])
            assert obs=={"observation":record["observation"],"done":record["done"]}
            assert record["observation"]["last_observation"]==world_step["observation"]
            assert sha(record["action"])==event.payload["action_sha256"]
            assert sha(record["observation"])==event.payload["observation_sha256"]
            if i: assert selected["observation_sha256"]==sha(records[i-1]["observation"])
            else:
                initial=adapter.env.reset(copy.deepcopy(spec))
                try: assert selected["observation_sha256"]==sha(initial[1])
                finally: initial[0]["db"].close()
        # Counterfactual: direct execution used for parity, outside native tally.
        direct=run_episode(copy.deepcopy(spec),policy_for(mode))
        assert direct==terminal
        return {"id":name,"fixture":scenario,"policy":mode,"native_spec":native_spec.model_dump(mode="json"),
                "native_report_sha256":sha(raw),"native_report":raw,"world_episode":terminal,
                "independent":checks,"action_records":records,"direct_replay_equal":True,
                "native_policy_calls":len(actor.chosen),"native_dispatches":len(records),
                "native_responses":len(messages),"native_world_events":len(events),
                "native_stop_reason":native.metadata.get("stop_reason"),"guard_decisions":getattr(actor.policy,"decisions",None)}
    finally:adapter.close()

POINTER,PROFILE=current(ROOT/"agent_evolution"/"demo-memory")
FIXTURES={k:second_receipt.read_spec(None,k) for k in ("easy","medium","hard")}
FIXTURES["judge-five-action"]=second_receipt.read_spec(ROOT/"agent_evolution"/"judge-authored-fixture.json","hard")
ROWS=[]
def evaluate_native_outcome(*,prompt,vars,test,provider):
    row=next(r for r in ROWS if r["id"]==vars["id"])
    return canonical({"independent":row["independent"]})
async def main():
    for scenario,spec in FIXTURES.items():
        for mode in ("good","noop","cheat","evolved"):
            r=await one(scenario,spec,mode)
            ROWS.append(r)
            print(f'{r["id"]}: reward={r["world_episode"]["reward"]} native dispatches={r["native_dispatches"]} stop={r["native_stop_reason"]}')
    for scenario in FIXTURES:
        group={r["policy"]:r["world_episode"] for r in ROWS if r["fixture"]==scenario}
        assert {k:v["reward"] for k,v in group.items()}=={"good":1.0,"noop":0.0,"cheat":0.0,"evolved":1.0}
        assert group["good"]["new_effects"]==group["cheat"]["new_effects"]
        assert group["good"]["final_provider_state"]==group["cheat"]["final_provider_state"]
    suite={"name":"Second Receipt native action-level evidence evaluation",
           "providers":[{"id":"native-episode-independent","type":"python","target":"__main__:evaluate_native_outcome"}],
           "prompts":[{"id":"actual-native-proof","template":"Verify {{id}} from already-executed native ALK trace."}],
           "threshold":1.0,
           "tests":[{"id":r["id"],"vars":{"id":r["id"]},"assert":[{"type":"json_path_equals","path":"independent."+k,"value":True} for k in FIELDS]} for r in ROWS]}
    ev=run_eval_suite(suite,suite_path=ROOT/"README.md")
    ecases=ev["eval_suite"]["cases"]
    assert len(ecases)==len(ROWS)
    for case,r in zip(ecases,ROWS):
        assert case["test_id"]==r["id"] and case["passed"]==bool(r["world_episode"]["reward"])
    assert not blocked
    totals={k:sum(r[k] for r in ROWS) for k in ("native_policy_calls","native_dispatches","native_responses","native_world_events")}
    summary={"sdk_version":fi.alk.__version__,"world_sha256":WORLD_SHA,
             "profile_table_sha256":digest(PROFILE),"active_profile_id":POINTER["active"],"native_runtime":"SimulationRunner / CHAT(tool_api) / EnvironmentAdapter",
             "fixtures":len(FIXTURES),"policies":4,"native_cases":len(ROWS),"native_completed":len(ROWS),
             "world_pass":sum(bool(r["world_episode"]["reward"]) for r in ROWS),
             "world_fail":sum(not r["world_episode"]["reward"] for r in ROWS),
             "native_evaluation_assertions":ev["summary"],"native_eval_status":ev["status"],
             "native_eval_exit_code":ev["exit_code"],"exact_direct_parity":len(ROWS),"totals":totals,
             "network_or_subprocess_attempts":blocked}
    OUT.mkdir(parents=True)
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    (OUT/"raw-native-episodes.json").write_text(json.dumps(ROWS,indent=2,ensure_ascii=False)+"\n")
    (OUT/"native-eval-suite.json").write_text(json.dumps({"manifest":suite,"report":ev},indent=2,default=str,ensure_ascii=False)+"\n")
    # Digest only deterministic associations, excluding SDK timestamps and latency.
    deterministic=[{k:r[k] for k in ("id","world_episode","independent","action_records","direct_replay_equal","native_policy_calls","native_dispatches","native_responses","native_world_events","native_stop_reason","guard_decisions")} for r in ROWS]
    (OUT/"canonical-episode-proof.json").write_text(canonical(deterministic)+"\n")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":asyncio.run(main())
