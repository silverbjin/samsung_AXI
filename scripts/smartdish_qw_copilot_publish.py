"""Inactive QW candidate admission and independent publication contract.
No CLI call, credential access, candidate execution, push or product approval.
"""
import ast
import json
import re
from smartdish_qw_copilot_scope import PATH,TEST,HEX,require,admit
from smartdish_qw_terminal import HASH,canonical,sha
from smartdish_ci_agent_patch import FIELDS,strict_profile_patch,MODES

MODE="qw_reviewer_schema"
CONTRACT_FIELDS={"contract_id","base_sha","first_fault","target_function",
                 "before","after","product_acceptance"}
FUNCTION="transfer_identity"
# These bindings are schema reads, not calls or mutable object access.
BINDINGS={"req","ack","nav","leg","receipt"}
KEYS={"destination_id","goal_uuid","request_id","operation","schema_version","profile",
      "stack_id","transfer_id","terminal_status","stop_verified","source_sha","run_id"}

def load_policy(raw):
    p=json.loads(raw)
    require(type(p) is dict and set(p)=={"schema","activation","approved_contracts"}
            and type(p["schema"]) is int and p["schema"]==1
            and p["activation"] is False and p["approved_contracts"]==[],"POLICY_NOT_INACTIVE")
    return p

def static_admission(policy):
    require(policy=={"schema":1,"activation":False,"approved_contracts":[]},"POLICY")
    return dict(status="HOLD_NO_APPROVED_REPAIR_CONTRACT",ai_calls=0,
                publication_authorized=False,product_acceptance=False)

def schema_read(expr):
    node=ast.parse(expr,mode="eval").body
    require(isinstance(node,ast.Subscript) and isinstance(node.value,ast.Name)
            and node.value.id in BINDINGS and isinstance(node.slice,ast.Constant)
            and type(node.slice.value) is str and node.slice.value in KEYS,"SCHEMA_READ")
    return node.value.id,node.slice.value

def validate_contract(contract,base_sha,first_fault):
    require(type(contract) is dict and set(contract)==CONTRACT_FIELDS,"CONTRACT_FIELDS")
    require(type(base_sha) is str and HEX.fullmatch(base_sha) and contract["base_sha"]==base_sha
            and contract["first_fault"]==first_fault and type(first_fault) is str and first_fault,
            "FAULT_BINDING")
    require(type(contract["contract_id"]) is str and re.fullmatch("[A-Za-z0-9_.:-]{1,128}",contract["contract_id"])
            and contract["target_function"]==FUNCTION and contract["product_acceptance"] is False,"CONTRACT_SCOPE")
    a=schema_read(contract["before"]);b=schema_read(contract["after"])
    require(a!=b and a[1]==b[1],"SCHEMA_CHANGE")
    return contract

def node_span(source,node):
    # AST offsets are UTF-8 byte offsets, not character offsets.
    rows=source.encode("utf-8").splitlines(keepends=True)
    return (sum(map(len,rows[:node.lineno-1]))+node.col_offset,
            sum(map(len,rows[:node.end_lineno-1]))+node.end_col_offset)

def candidate_semantics(base,candidate,contract,base_sha,first_fault):
    """Caller supplies an independently authorized exact fault contract.
    Candidate comments, imports, tests, conditions and every unrelated byte are immutable.
    A matching transformation is not semantic correctness or release authority.
    """
    validate_contract(contract,base_sha,first_fault)
    old=ast.parse(base);new=ast.parse(candidate)
    matches=[x for x in old.body if isinstance(x,ast.FunctionDef) and x.name==FUNCTION]
    require(len(matches)==1,"FUNCTION_IDENTITY")
    target=ast.parse(contract["before"],mode="eval").body
    found=[x for x in ast.walk(matches[0]) if isinstance(x,ast.Subscript)
           and ast.dump(x)==ast.dump(target)]
    require(len(found)==1,"REWRITE_NOT_UNIQUE")
    start,end=node_span(base,found[0]);raw=base.encode("utf-8")
    expected=(raw[:start]+contract["after"].encode("utf-8")+raw[end:]).decode("utf-8")
    require(candidate==expected,"UNAUTHORIZED_SOURCE_CHANGE")
    # A replacement may not turn an equality check into a tautology.
    for x in ast.walk(new):
        if isinstance(x,ast.Compare):
            parts=[x.left]+x.comparators
            require(all(ast.dump(a)!=ast.dump(b) for a,b in zip(parts,parts[1:])),"TAUTOLOGY")
    return dict(status="STATIC_CONTRACT_MATCH_ONLY",candidate_sha256=sha(candidate.encode()),
                base_sha=base_sha,contract_id=contract["contract_id"],publication_authorized=False,
                product_acceptance=False)

def strict_qw_patch(response):
    require(type(response) is dict and set(response)==FIELDS
            and all(type(v) is str for v in response.values()),"RESPONSE_SCHEMA")
    require(response["status"] in ("HOLD","PATCH") and all(response[k].strip() for k in FIELDS-{"status","patch"}),
            "RESPONSE_STATUS")
    patch=response["patch"]
    if response["status"]=="HOLD":
        require(not patch.strip(),"HOLD_WITH_PATCH");return "HOLD"
    require(0<len(patch.encode())<=30000 and patch.endswith("\n") and "\r" not in patch and "\0" not in patch,
            "PATCH_SIZE")
    # Reuse the existing strict pure-module unified diff header and hunk parser,
    # without changing the shared PERF modes permanently.
    require(MODE not in MODES,"MODE_COLLISION")
    MODES[MODE]={PATH}
    try: strict_profile_patch(patch,MODE)
    finally: del MODES[MODE]
    return "STATIC_DIFF_ONLY"

def publication_gate(scope,semantic,independent,remote,parent_head,current_head):
    """Pure gate for a future isolated writer; never executes or pushes candidate."""
    require(scope["status"]=="STATIC_SCOPE_ONLY" and scope["paths"]==[PATH]
            and scope["trusted_tests"]==[TEST] and scope["publication_authorized"] is False,"SCOPE")
    require(semantic["status"]=="STATIC_CONTRACT_MATCH_ONLY" and semantic["base_sha"]==scope["source_sha"]
            and semantic["publication_authorized"] is False,"SEMANTICS")
    require(type(parent_head) is str and HEX.fullmatch(parent_head) and parent_head==current_head==scope["source_sha"],
            "STALE_HEAD")
    require(independent["status"]=="INDEPENDENT_TESTS_PASS" and independent["source_sha"]==parent_head
            and independent["candidate_sha256"]==semantic["candidate_sha256"]
            and independent["tests"]==[TEST] and independent["product_acceptance"] is False
            and HASH.fullmatch(independent["artifact_sha256"]),"INDEPENDENT_EVIDENCE")
    require(remote["parent_sha"]==parent_head and remote["candidate_sha256"]==semantic["candidate_sha256"]
            and remote["files"]==[PATH] and HEX.fullmatch(remote["candidate_commit"])
            and re.fullmatch(r"ci/qw-copilot-[0-9]+-[0-9]+",remote["candidate_branch"])
            and remote["remote_verified"] is True,"REMOTE_CANDIDATE")
    # This module deliberately has no activation/publish capability.
    return dict(status="ISOLATED_CANDIDATE_CONTRACT_MATCH_ONLY",publication_authorized=False,
                candidate_commit=remote["candidate_commit"],product_acceptance=False)
