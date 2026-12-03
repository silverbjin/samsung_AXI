"""WSL2 actual private-model product candidate using the shared accepted E runner."""
import argparse,functools,os
from pathlib import Path
from smartdish_e_product_owner_scope import require_owner,fixture_mode,off_mode
def main():
    p=argparse.ArgumentParser()
    for k in ("out","robot-source","bridge-source","world-source","map","poses","params","observer-plugin"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--checkpoint",type=Path);p.add_argument("--ai-off",action="store_true")
    p.add_argument("--pin",required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    require_owner(a.pin,a.run_id)
    from smartdish_e_arch_owner_observation import require_observation
    require_observation(a.pin,a.run_id)
    if off_mode() is not a.ai_off or (a.checkpoint is None) is not a.ai_off:raise RuntimeError("E_OWNER_MODEL_ARG_SCOPE")
    from smartdish_a04_no_goal import run
    from smartdish_e_product_session import session
    owner=dict(pin=a.pin,run_id=a.run_id,checkpoint=str(a.checkpoint) if a.checkpoint is not None else None,fixture=fixture_mode(),off=a.ai_off)
    a.mode="candidate";a.motion=True;a.mission="product"
    from smartdish_qw_to_return_p3_runtime import requested,session as p3_session,validate_scope,ROUTE
    if requested(os.environ) is not None:
        validate_scope(os.environ,owner,a.ai_off)
        route=requested(os.environ)==ROUTE
        run(a,product_session=functools.partial(p3_session,owner=owner),owner=owner,ai_off=True,p3_no_goal=not route,p3_route=route)
    else:
        run(a,product_session=functools.partial(session,owner=owner,ai_off=a.ai_off),owner=owner,ai_off=a.ai_off)
if __name__=="__main__":main()
