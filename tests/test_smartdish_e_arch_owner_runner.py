"""Actual local Git history and shell runtime checks; no Owner impersonation."""
import hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
from smartdish_e_arch_owner_manifest import TRACKED,COMMON_MODULES,common,verify,sha
RUN="20261201T000000Z-1"
def cmd(*args,cwd=None):
    return subprocess.check_output(args,cwd=cwd,text=True).strip()
def git(repo,*args):return cmd("git","-C",str(repo),*args)
def init(repo):
    repo.mkdir();git(repo,"init","-q");git(repo,"config","user.email","fixture@example.invalid");git(repo,"config","user.name","fixture")
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d))
def put(p,b):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
class T(unittest.TestCase):
 def test_actual_shallow_history_recovery_without_checkout(self):
    with tempfile.TemporaryDirectory() as t:
      p=Path(t);origin=p/"origin";init(origin)
      git(origin,"commit","--allow-empty","-qm","base");base=git(origin,"rev-parse","HEAD")
      for i in range(70):git(origin,"commit","--allow-empty","-qm",str(i))
      head=git(origin,"rev-parse","HEAD");work=p/"work"
      cmd("git","clone","-q","--depth","64",origin.as_uri(),str(work))
      self.assertEqual(git(work,"rev-parse","--is-shallow-repository"),"true")
      self.assertNotEqual(subprocess.run(["git","-C",str(work),"merge-base","--is-ancestor",base,head],capture_output=True).returncode,0)
      script=ROOT/"scripts/smartdish_e_owner_pin_history.sh"
      s=cmd("bash","-ec",'source "$1"; smartdish_owner_history "$2" "$3" "$4"',"_",str(script),str(work),head,base)
      self.assertIn("E_OWNER_L2_ANCESTRY_VERIFIED",s);self.assertEqual(git(work,"rev-parse","HEAD"),head)
      self.assertEqual(git(work,"rev-parse","--is-shallow-repository"),"false")
      self.assertEqual(git(work,"status","--porcelain"),"")
      # A wrong base must remain rejected even with complete history.
      r=subprocess.run(["bash","-ec",'source "$1"; smartdish_owner_history "$2" "$3" "$4"',"_",str(script),str(work),head,"a"*40],capture_output=True)
      self.assertNotEqual(r.returncode,0)
 def test_shell_domain_expression_actually_executes(self):
    text=(ROOT/"scripts/smartdish_e_product_owner_once.sh").read_text()
    line=next(x for x in text.splitlines() if x.startswith("export ROS_DOMAIN_ID="))
    out=cmd("bash","-ec",'RUN=fixture; '+line+'; printf "%s %s %s" "$ROS_DOMAIN_ID" "$ROS_AUTOMATIC_DISCOVERY_RANGE" "$GZ_PARTITION"')
    d,r,p=out.split();self.assertTrue(80<=int(d)<=179);self.assertEqual((r,p),("LOCALHOST","smartdish_a04_owner_fixture"))
    self.assertNotIn("--depth 64 origin",text)
 def test_manifest_positive_and_negative_fixture(self):
    with tempfile.TemporaryDirectory() as t:
      p=Path(t);repo=p/"repo";init(repo);root=p/"a04_live";root.mkdir()
      for k,v in TRACKED.items():put(repo/v,k.encode())
      records=[]
      for m in sorted(COMMON_MODULES):
        pkg,mod=m.split(".");path=repo/"src"/pkg/pkg/(mod+".py");put(path,m.encode())
        records.append(dict(package=pkg,module=mod,sha256=sha(path)))
      git(repo,"add",".");git(repo,"commit","-qm","fixture");pin=git(repo,"rev-parse","HEAD")
      for k,v in {"source_sha.txt":pin,"upstream_sha.txt":"45633014a14e8f438495b532a723e4ad45cbbd31","owner_robot_source.sdf":"robot","owner_nav2_source.yaml":"nav2","owner_packages.tsv":"pkg\t1\n"}.items():put(root/k,v.encode())
      save(root/"installed_origin.json",dict(source_sha=pin,records=records))
      h="a"*64;put(root/"ecm_binary.sha256",(h+"  /tmp/plugin\n").encode())
      clean=dict(clean=True,remaining=[]);save(root/"archive_cleanup.json",clean)
      save(root/"supervisor.json",dict(process_exit=0,reason=None,cleanup=clean))
      put(root/"runner_receipt.txt",f"source_sha={pin}\nrun_id={RUN}\nexit_code=0\nmode=--off-test\n".encode())
      e=dict(source_sha=pin,run_id=RUN,observer_plugin_sha256=h,launch_argv=["gui:=true"],map_sha256=h,localization_map_sha256=h)
      for arg,field in (("robot_sdf","robot_sha256"),("world_file","world_sha256"),("bridge_config","bridge_sha256"),("params_file","params_sha256")):
        path=root/"session/static"/arg;put(path,arg.encode());e[field]=sha(path);e["launch_argv"].append(arg+":=/actual/static/"+arg)
      save(root/"session/evidence.json",e)
      m=common(root,repo,pin,RUN,"off",h);save(root/"owner_common_input_manifest.json",m)
      self.assertEqual(verify(root,repo,pin,RUN,"off")["installed_common_modules"],m["installed_common_modules"])
      save(root/"installed_origin.json",dict(source_sha=pin,records=records[:-1]))
      with self.assertRaisesRegex(ValueError,"MODULE_SET"):verify(root,repo,pin,RUN,"off")
      save(root/"installed_origin.json",dict(source_sha=pin,records=records))
      put(root/"owner_packages.tsv",b"changed")
      with self.assertRaisesRegex(ValueError,"MANIFEST_DRIFT"):verify(root,repo,pin,RUN,"off")
      put(root/"owner_packages.tsv",b"pkg\t1\n");put(root/"session/static/robot_sdf",b"changed")
      with self.assertRaisesRegex(ValueError,"RESOLVED"):verify(root,repo,pin,RUN,"off")
if __name__=="__main__":unittest.main()
