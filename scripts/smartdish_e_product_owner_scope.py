"""Explicit WSL2 Owner-only scope; never emulate CI or authorize general product model."""
import os,re,subprocess,sys
from pathlib import Path
CI_L2_PIN="28dd5150b96ae842bebab1cd2ee1a3ce78cc4a33"
MODEL_SHA="6afdcfe526e6dfd7e19e934e9af405d13d2fc4f4f940291ec0ff97cfadd6ab7c"
MODEL_VERSION="resnet18-"+MODEL_SHA[:12]
OWNER_VERDICT="E_OWNER_WSL2_PRODUCT_L3_CANDIDATE"
OWNER_SCOPE="ACTUAL_E_SINGLE_WORLD_OWNER_PRIVATE_MODEL"
MODEL_SCOPE="OWNER_ACTUAL_PRIVATE_MODEL"

def off_mode():
    return os.environ.get("SMARTDISH_E_MODEL_MODE")=="off"

def check_identity(env,kernel,tty,pin,run_id):
    if (env.get("CI","").lower()=="true" or env.get("GITHUB_ACTIONS") or
        not env.get("WSL_DISTRO_NAME") or "microsoft" not in kernel.lower() or not tty or not env.get("DISPLAY")):
        raise RuntimeError("E_OWNER_WSL2_TTY_GUI_REQUIRED")
    if (not re.fullmatch("[0-9a-f]{40}",pin) or not re.fullmatch("[0-9]{8}T[0-9]{6}Z-[0-9]+",run_id) or
        env.get("SMARTDISH_E_OWNER_PRODUCT_RUN")!=run_id or env.get("SMARTDISH_E_SOURCE_SHA")!=pin or
        env.get("GZ_PARTITION")!="smartdish_a04_owner_"+run_id or env.get("SMARTDISH_E_OWNER_CONSENT")!={"private":"YES-E-PRODUCT-GO","fixture":"YES-E-INTEGRATION-TEST-GO","off":"YES-E-OFF-TEST-GO"}.get(env.get("SMARTDISH_E_MODEL_MODE","private"))):
        raise RuntimeError("E_OWNER_SESSION_IDENTITY")
    if env.get("SMARTDISH_E_MODEL_MODE","private") not in ("private","fixture","off"):raise RuntimeError("E_OWNER_BAD_MODEL_MODE")
    if env.get("SMARTDISH_E_MODEL_MODE")=="off" and (env.get("SMARTDISH_E_OWNER_RELEASE_SHA")!=pin or any(env.get(k) for k in ("SMARTDISH_E_CI_PRODUCT_OFF","SMARTDISH_E_CI_SYNTHETIC_L2","SMARTDISH_E_FIXTURE_SHA","SMARTDISH_E_C_SITE_PACKAGES","SMARTDISH_C_V1_CHECKPOINT","SMARTDISH_E_ARCH_NEGATIVE_L2","SMARTDISH_E_ARCH_PHYSICAL_NEGATIVE","SMARTDISH_E_ARCH_PREACCEPT_L2","SMARTDISH_E_ARCH_PRESEND_CM_NEGATIVE"))):
        raise RuntimeError("E_OWNER_OFF_SCOPE_CONFLICT")
    if not re.fullmatch("[0-9]+",env.get("ROS_DOMAIN_ID","")):
        raise RuntimeError("E_OWNER_DOMAIN_REQUIRED")

def require_owner(pin,run_id):
    check_identity(os.environ,Path("/proc/sys/kernel/osrelease").read_text(),os.isatty(0),pin,run_id)
    if Path(sys.executable).resolve()!=Path("/usr/bin/python3").resolve():
        raise RuntimeError("E_OWNER_ROS_PYTHON_REQUIRED")
    actual=subprocess.check_output(["git","rev-parse","HEAD"],text=True,timeout=10).strip()
    if actual!=pin or subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True,timeout=10).strip():
        raise RuntimeError("E_OWNER_SOURCE_PIN_DRIFT")
    if subprocess.run(["git","merge-base","--is-ancestor",CI_L2_PIN,pin],timeout=10).returncode:
        raise RuntimeError("E_OWNER_L2_ANCESTRY_REQUIRED")
    return True

def model_receipt(d):
    return (d.get("scope")==MODEL_SCOPE and d.get("private_model_loaded") is True and
            d.get("checkpoint_sha256")==MODEL_SHA and d.get("model_version")==MODEL_VERSION and
            d.get("test4_opened") is False and d.get("general_product_approved") is False)

def owner_request(d,*,ai_enabled=True):
    return (d.get("schema_version")==2 and d.get("profile")=="OWNER_PRODUCT_RECOVERY" and
            d.get("table_id")=="T03" and type(ai_enabled) is bool and d.get("ai_enabled") is ai_enabled and
            type(d.get("table_wait_s")) is int and d["table_wait_s"]==10 and
            type(d.get("dropoff_wait_s")) is int and d["dropoff_wait_s"]==5)

C_VERSIONS={"torch":"2.5.1+cpu","torchvision":"0.20.1+cpu","numpy":"1.26.4","PIL":"10.2.0"}
def loaded_receipt(d):
    return (model_receipt(d) and d.get("versions")==C_VERSIONS and d.get("bytes")==44786668 and
            isinstance(d.get("installed_module_hashes"),dict) and
            set(d["installed_module_hashes"])=={"model_runtime","product_stability_inference_node","product_inference"} and
            all(isinstance(x,str) and re.fullmatch("[0-9a-f]{64}",x) for x in d["installed_module_hashes"].values()))

FIXTURE_VERSION="resnet18-local-fixture-v1"
FIXTURE_SCOPE="WSL2_LOCAL_SYNTHETIC_MODEL_TEST_ONLY"
FIXTURE_SESSION="ACTUAL_E_SINGLE_WORLD_WSL2_SYNTHETIC_MODEL"
FIXTURE_VERDICT="E_WSL2_SYNTHETIC_INTEGRATION_CANDIDATE"
def fixture_mode():
    return os.environ.get("SMARTDISH_E_MODEL_MODE")=="fixture"
def fixture_receipt(d,sha=None,loaded=False):
    digest=d.get("checkpoint_sha256")
    return (d.get("scope")==FIXTURE_SCOPE and d.get("model_version")==FIXTURE_VERSION and
            d.get("private_model_loaded") is False and d.get("synthetic_model_loaded") is True and
            d.get("model_performance_pass") is False and d.get("general_product_approved") is False and
            d.get("test4_opened") is False and isinstance(digest,str) and re.fullmatch("[0-9a-f]{64}",digest) is not None and
            digest!=MODEL_SHA and (sha is None or digest==sha) and
            (not loaded or (d.get("versions")==C_VERSIONS and isinstance(d.get("bytes"),int) and d["bytes"]>0 and
                set(d.get("installed_module_hashes",{}))=={"model_runtime","product_stability_inference_node","product_inference"})))


# Explicit CI synthetic scope; no Owner impersonation.
CI_FIXTURE_SCOPE="CI_ACTUAL_SYNTHETIC_MODEL_L2_ONLY"
CI_FIXTURE_SESSION="ACTUAL_E_SINGLE_WORLD_CI_SYNTHETIC_MODEL"
CI_FIXTURE_VERDICT="E_SINGLE_WORLD_CI_SYNTHETIC_L2_PASS"
def check_ci_fixture_identity(env,kernel,container,pin,run_id):
    if (env.get("CI")!="true" or env.get("GITHUB_ACTIONS")!="true" or
        env.get("SMARTDISH_E_CI_SYNTHETIC_L2")!="1" or not container or
        env.get("WSL_DISTRO_NAME") or "microsoft" in kernel.lower() or
        env.get("SMARTDISH_E_OWNER_CONSENT") or env.get("SMARTDISH_E_MODEL_MODE") or
        not env.get("GZ_PARTITION","").startswith("smartdish_a04_e_") or
        not re.fullmatch("[0-9a-f]{40}",pin) or env.get("GITHUB_SHA")!=pin or
        not re.fullmatch("[0-9]+",str(run_id)) or env.get("GITHUB_RUN_ID")!=str(run_id) or
        not re.fullmatch("[0-9]+",env.get("ROS_DOMAIN_ID",""))):
        raise RuntimeError("E_CI_SYNTHETIC_L2_SCOPE")
def require_ci_fixture(pin,run_id):
    check_ci_fixture_identity(os.environ,Path("/proc/sys/kernel/osrelease").read_text(),
                              Path("/.dockerenv").is_file(),pin,run_id)
    if Path(sys.executable).resolve()!=Path("/usr/bin/python3").resolve():
        raise RuntimeError("E_CI_SYNTHETIC_ROS_PYTHON")
    if (subprocess.check_output(["git","rev-parse","HEAD"],text=True,timeout=10).strip()!=pin or
        subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True,timeout=10).strip()):
        raise RuntimeError("E_CI_SYNTHETIC_SOURCE_DRIFT")
def ci_fixture_receipt(d,sha=None,loaded=False):
    return d.get("scope")==CI_FIXTURE_SCOPE and fixture_receipt(d|{"scope":FIXTURE_SCOPE},sha,loaded)
