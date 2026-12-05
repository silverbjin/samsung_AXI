"""Bounded Copilot command contract; current MVP worker is deliberately inactive."""
import argparse,json,os,subprocess
from pathlib import Path
from smartdish_qw_copilot_scope import REPO,BRANCH,HEX,require
from smartdish_qw_copilot_publish import load_policy,static_admission

CLI_VERSION="1.0.117"
TIMEOUT_S=240
SOFT_CREDITS=30
MAX_CALLS_PER_EVENT=2

def command_contract(prompt):
    """Construct only; never invoke a model or inspect credentials."""
    require(type(prompt) is str and 0<len(prompt.encode("utf-8"))<=65536
            and "\0" not in prompt,"PROMPT_SIZE")
    return ["timeout",str(TIMEOUT_S),"copilot","-p",prompt,"-s",
            "--no-ask-user","--no-custom-instructions","--disable-builtin-mcps",
            "--available-tools=view,grep,glob","--allow-tool=read","--max-ai-credits="+str(SOFT_CREDITS)]

def admit_worker(plan,policy,expected,actual,repo,branch):
    require(repo==REPO and branch==BRANCH and type(expected) is str and HEX.fullmatch(expected)
            and actual==expected,"WORKER_IDENTITY")
    require(plan["repository"]==REPO and plan["branch"]==BRANCH and plan["activation"] is False,
            "INACTIVE_ONLY")
    r=static_admission(policy)
    return dict(r,source_sha=expected,cli_version=CLI_VERSION,timeout_s=TIMEOUT_S,
        soft_credits=SOFT_CREDITS,max_calls_per_event=MAX_CALLS_PER_EVENT,
        paid_fallback=False,actual_model_call=False,worker_activation=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--expected-pin",required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    plan=json.loads((root/"docs/plans/qw_copilot_continuation/PLAN_STATE.json").read_text())
    policy=load_policy((root/".github/smartdish/qw_copilot/repair_contracts.json").read_text())
    actual=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    r=admit_worker(plan,policy,a.expected_pin,actual,os.environ["GITHUB_REPOSITORY"],
                   os.environ["GITHUB_REF_NAME"])
    print(json.dumps(r,sort_keys=True))
    Path("worker-admission.json").write_text(json.dumps(r,sort_keys=True)+"\n")
if __name__=="__main__":main()
