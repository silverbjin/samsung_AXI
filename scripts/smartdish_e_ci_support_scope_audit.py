"""Forensic continuation of one pinned failed archive, NEVER an acceptance validator.

Strict B/E source remains unchanged. The local temporary function copy collects
the one known POSITIVE_SUPPORT rejection and continues to inspect later gates.
It is impossible to publish a production QA verdict from this entrypoint.
"""
import argparse,ast,hashlib,json,subprocess,tempfile,types
from pathlib import Path
import smartdish_b_product_evidence_qa as b
import smartdish_e_product_qa_adapter as q

SOURCE="d2ec6f8b89f7bc423724bec13de9b3aa6a536cea"
RUN="46348091290"
TAR="b1034997781e92c9e376d5d039a9ffa1c26da4ab67f7169e63579b130c126ab6"
BLOB_B="edf44791da00011ec8fde60b488520f08e715a3f"
BLOB_E="414c38d389ee2d6d75726faf27b65a2a4f998290"
STAMPS=[76221000000,76627000000,77025000000,78057000000,78719000000,79083000000,79274000000]
def require(v,msg):
    if not v:raise RuntimeError(msg)
def blob(path):
    data=Path(path).read_bytes()
    return hashlib.sha1(("blob %d\0"%len(data)).encode()+data).hexdigest()

def diagnostic_replay(strict,observations):
    """Build a local function copy with exactly one diagnostic continuation.
    No mutation to module globals, no general error suppression, no changed samples.
    Every other original check still raises on failure.
    """
    source=Path(b.__file__).read_text()
    require(blob(b.__file__)==BLOB_B,"B_SOURCE_DRIFT")
    tree=ast.parse(source)
    funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="replay"]
    require(len(funcs)==1,"REPLAY_DEFINITION")
    func=funcs[0]
    matches=[n for n in ast.walk(func) if isinstance(n,ast.Expr)
             and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name)
             and n.value.func.id=="need" and len(n.value.args)==2
             and isinstance(n.value.args[1],ast.Constant) and n.value.args[1].value=="POSITIVE_SUPPORT"]
    require(len(matches)==1,"EXACT_DIAGNOSTIC_BOUNDARY")
    expected=ast.parse('need(ground==len(f) and (not wanted or dish==len(f)),"POSITIVE_SUPPORT")').body[0]
    require(ast.dump(matches[0],include_attributes=False)==ast.dump(expected,include_attributes=False),
            "SUPPORT_CONDITION_DRIFT")
    original=matches[0]
    class Replace(ast.NodeTransformer):
        def visit_Expr(self,node):
            if node is original:
                return ast.copy_location(ast.parse("record_support(phase,f,combos,wanted,ground,dish)").body[0],node)
            return self.generic_visit(node)
    func=Replace().visit(func)
    def record_support(phase,f,combos,wanted,ground,dish):
        floor_ok=f.pairs.map(lambda x:"ground" in combos[x])
        tray_ok=f.pairs.map(lambda x:"dish" in combos[x])
        bad_floor=f.loc[~floor_ok,"sim_ns"].astype(int).tolist()
        bad_tray=f.loc[~tray_ok,"sim_ns"].astype(int).tolist() if wanted else []
        require(int(floor_ok.sum())==ground and int(tray_ok.sum())==dish,"SUPPORT_RECOUNT")
        observations.append(dict(phase=phase,samples=len(f),ground_steps=ground,tray_steps=dish,
            tray_required=bool(wanted),ground_missing_sim_ns=bad_floor,tray_missing_sim_ns=bad_tray,
            strict_pass=not bad_floor and not bad_tray))
    env=dict(strict.__globals__,record_support=record_support)
    local=ast.fix_missing_locations(ast.Module(body=[func],type_ignores=[]))
    exec(compile(local,"<pinned-forensic-copy>", "exec"),env)
    return env["replay"]

def main():
    p=argparse.ArgumentParser()
    for key in ("tar","sidecar","repo","out"):p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    require(blob(q.__file__)==BLOB_E and blob(b.__file__)==BLOB_B,"QA_SOURCE_DRIFT")
    require(b.sha(a.tar)==TAR,"ONLY_PINNED_HISTORICAL_RED")
    result=dict(scope="HISTORICAL_READ_ONLY_DIAGNOSTIC_NOT_ACCEPTANCE",
        verdict="E_HISTORICAL_SUPPORT_EVIDENCE_HOLD",source_sha=SOURCE,run_id=RUN,cold_slot="3",
        strict_qa="FAIL_POSITIVE_SUPPORT",release_approved=False,owner_l3="NOT_RUN",
        model_performance_approved=False,source_blobs={"B":BLOB_B,"E":BLOB_E},
        downstream_checks="NOT_RUN")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root,manifest=q.intake(a.tar,a.sidecar,tmp)
            require(manifest==dict(tar_sha256=TAR,internal_files=120),"EXACT_ARCHIVE")
            result["archive"]=manifest
            e=b.js(root/"session/evidence.json")
            require(e["source_sha"]==SOURCE and str(e["run_id"])==RUN and e["cold_slot"]=="3","EXACT_SESSION")
            try:q.review(root,a.repo,a.out/"strict",SOURCE,RUN)
            except b.QAError as exc:require(str(exc)=="POSITIVE_SUPPORT","FIRST_ERROR_DRIFT")
            else:raise RuntimeError("STRICT_RED_NOT_REPRODUCED")
            observations=[]
            strict=b.replay
            continued=diagnostic_replay(strict,observations)
            # Only this historical, read-only function call is redirected.
            # Restore original immediately; no CLI/normal B or E path modified.
            try:
                b.replay=continued
                diagnostic=q.review(root,a.repo,a.out/"derived_only",SOURCE,RUN)
            finally:b.replay=strict
            require(len(observations)==3,"PHASE_COUNT")
            require([x["phase"] for x in observations]==["e-product_TO_TABLE","e-product_TO_RETURN","e-product_TO_HOME"],"PHASE_ORDER")
            require(all(not x["ground_missing_sim_ns"] for x in observations)
                and observations[1]["tray_missing_sim_ns"]==STAMPS
                and observations[1]["samples"]==67262 and observations[1]["tray_steps"]==67255
                and observations[0]["strict_pass"] and observations[2]["strict_pass"],"OBSERVATION_DRIFT")
            # Do not persist the counterfactual regular acceptance verdict.
            require(diagnostic.pop("verdict")=="E_INDEPENDENT_CI_DOUBLE_PHYSICAL_QA_PASS","CONTINUATION_SCOPE")
            result.update(support_observations=observations,downstream_checks="ALL_OTHER_ORIGINAL_CHECKS_COMPLETED",
                          non_support_results=diagnostic,
                          caveat="Contact presence at missing steps remains unproven; not a physical continuity claim.")
    except Exception as exc:
        result["diagnostic_error"]=repr(exc)
        b.save(a.out/"support_scope_hold.json",result)
        raise
    b.save(a.out/"support_scope_hold.json",result)
    require(not list(a.out.rglob("e_independent_qa.json")),"NO_ACCEPTANCE_OUTPUT")
    print("E_HISTORICAL_SUPPORT_SCOPE_AUDIT_COMPLETED_STRICT_HOLD")
if __name__=="__main__":main()
