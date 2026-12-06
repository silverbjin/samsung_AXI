"""Independent candidate test adapter. No AI call, push, or product authority.
The caller must independently authorize the exact fault contract and scope.
"""
import io,os,re,subprocess,sys,tarfile,tempfile
from pathlib import Path,PurePosixPath
from smartdish_qw_copilot_scope import PATH,TEST,HEX,require
from smartdish_qw_copilot_publish import strict_qw_patch,candidate_semantics
from smartdish_qw_terminal import sha

def env(home):
    # Do not inherit GH_TOKEN, provider tokens, Python startup or Git config.
    return dict(PATH=os.defpath,HOME=str(home),LANG="C.UTF-8",LC_ALL="C.UTF-8",
                PYTHONNOUSERSITE="1",PYTHONDONTWRITEBYTECODE="1",
                GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,
                GIT_TERMINAL_PROMPT="0")

def git(root,home,*args,input=None):
    return subprocess.check_output(["git","-C",str(root),*args],input=input,
        env=env(home),stderr=subprocess.PIPE,timeout=25)

def extract(raw,target):
    require(len(raw)<=32_000_000,"ARCHIVE_LIMIT")
    seen=set();total=0
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as z:
        for m in z:
            p=PurePosixPath(m.name)
            require(not p.is_absolute() and all(k not in ("",".","..") for k in m.name.split("/"))
                    and chr(92) not in m.name and ":" not in m.name
                    and (p.parts[0]=="scripts" or m.name in ("tests",TEST))
                    and (m.isfile() or m.isdir()) and not m.issparse()
                    and m.name not in seen,"ARCHIVE_MEMBER")
            seen.add(m.name);total+=m.size
            require(len(seen)<=3000 and total<=32_000_000 and 0<=m.size<=8_000_000,"ARCHIVE_LIMIT")
            dest=target/m.name
            if m.isdir():dest.mkdir(parents=True,exist_ok=True)
            else:
                dest.parent.mkdir(parents=True,exist_ok=True)
                b=z.extractfile(m).read()
                require(len(b)==m.size,"ARCHIVE_SIZE")
                with dest.open("xb") as f:f.write(b)

def run_candidate(root,source,response,contract,scope):
    require(type(source) is str and HEX.fullmatch(source),"SOURCE")
    require(type(scope) is dict and scope.get("status")=="STATIC_SCOPE_ONLY"
            and scope.get("source_sha")==source and scope.get("paths")==[PATH]
            and scope.get("trusted_tests")==[TEST] and scope.get("publication_authorized") is False
            and scope.get("product_acceptance") is False,"SCOPE")
    kind=strict_qw_patch(response)
    if kind=="HOLD":
        return dict(status="HOLD_MODEL_RESPONSE",publication_authorized=False,product_acceptance=False)
    require(response["first_fault"]==contract["first_fault"],"RESPONSE_FAULT")
    root=Path(root).resolve()
    with tempfile.TemporaryDirectory(prefix="qw-candidate-") as d:
        work=Path(d);home=work/"home";home.mkdir();candidate=work/"candidate";candidate.mkdir()
        require(git(root,home,"rev-parse","HEAD").decode().strip()==source,"SOURCE_HEAD")
        require(not git(root,home,"status","--porcelain","--untracked-files=no").strip(),"SOURCE_DIRTY")
        base=git(root,home,"show",source+":"+PATH)
        trusted_test=git(root,home,"show",source+":"+TEST)
        extract(git(root,home,"archive","--format=tar",source,"scripts",TEST),candidate)
        require((candidate/PATH).read_bytes()==base and (candidate/TEST).read_bytes()==trusted_test,
                "ARCHIVE_PIN")
        # Static diff first, then exact allowed transformation BEFORE importing candidate.
        patch=response["patch"].encode()
        git(candidate,home,"apply","--check","-",input=patch)
        git(candidate,home,"apply","-",input=patch)
        changed=(candidate/PATH).read_bytes()
        semantic=candidate_semantics(base.decode(),changed.decode(),contract,source,response["first_fault"])
        require((candidate/TEST).read_bytes()==trusted_test,"TEST_MUTATED")
        e=env(home);e["PYTHONPATH"]=str(candidate/"scripts")
        cmd=[sys.executable,"-m","unittest","discover","-s","tests","-p",Path(TEST).name,"-v"]
        try:
            r=subprocess.run(cmd,cwd=candidate,env=e,stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,timeout=60)
        except subprocess.TimeoutExpired:
            return dict(status="HOLD_TEST_TIMEOUT",publication_authorized=False,product_acceptance=False)
        log=r.stdout
        require(len(log)<=1_000_000,"TEST_LOG_LIMIT")
        matches=re.findall(rb"Ran ([1-9][0-9]*) tests? in ",log)
        good=r.returncode==0 and len(matches)==1 and re.search(rb"^OK$",log,re.M) is not None
        require((candidate/PATH).read_bytes()==changed and (candidate/TEST).read_bytes()==trusted_test,
                "CANDIDATE_OR_TEST_MUTATED")
        require(git(root,home,"rev-parse","HEAD").decode().strip()==source and
                not git(root,home,"status","--porcelain","--untracked-files=no").strip(),"SOURCE_DRIFT")
        return dict(status="CANDIDATE_TRUSTED_TESTS_PASS" if good else "HOLD_CANDIDATE_TEST_RED",
            source_sha=source,candidate_sha256=semantic["candidate_sha256"],
            patch_sha256=sha(patch),trusted_test_sha256=sha(trusted_test),test_log_sha256=sha(log),
            test_count=int(matches[0]) if len(matches)==1 else None,tests=[TEST],exit_code=r.returncode,
            publication_authorized=False,product_acceptance=False)
