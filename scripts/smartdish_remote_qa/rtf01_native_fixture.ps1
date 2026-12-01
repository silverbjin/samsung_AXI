$ErrorActionPreference='Stop'
if ($env:COMPUTERNAME -ne 'DESKTOP-EDHHFAG') {throw 'WRONG_HOST'}
$py=@'
import pathlib,tempfile,hashlib,subprocess,sys,json,os,shutil
pin="96cb1b550cd217466b1fe780bdd30291eaceab06"
files={"scripts/smartdish_e_perf_probe.py":"d46a5a026ea38022ca7708f74aa63b2923fc4e21","scripts/smartdish_e_perf_probe_fixture.py":"7e93097abdbb360f52bce57e626d47c0abf45238","scripts/smartdish_e_arch_resource_probe.py":"a694b3a0720543bac77ca79134e8897ba3feb5fa","scripts/smartdish_e_rtf80_gate.py":"9cff005dd985bfb35697932b75204371c603d1e2"}
assert shutil.which('gz'), 'GZ_PATH'
import gz.transport13, gz.msgs10.world_stats_pb2
root=pathlib.Path('/home/jinho/SmartDish_Diagnostics')
with tempfile.TemporaryDirectory(prefix='rtf01-') as d:
 p=pathlib.Path(d)
 for name,h in files.items():
  out=p/pathlib.Path(name).name
  subprocess.run(['curl','-fsSL','--retry','2','--max-time','60','https://raw.githubusercontent.com/silverbjin/samsung_AXI/'+pin+'/'+name,'-o',str(out)],check=True)
  b=out.read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h,name
 out=root/('RTF01_NATIVE_FIXTURE_'+pin[:12]+'.json')
 assert not out.exists()
 subprocess.run([sys.executable,str(p/'smartdish_e_perf_probe_fixture.py'),'--source-sha',pin,'--out',str(out)],check=True,timeout=60)
 r=json.loads(out.read_text());rows=r['native_stats'];print('RTF01_FIXTURE_RESULT',json.dumps(dict(scope='NO_ROBOT_FIXTURE_NOT_PRODUCT',source=pin,rows=len(rows),status=r['status'],sim_delta_ns=rows[-1]['sim_ns']-rows[0]['sim_ns'],real_delta_ns=rows[-1]['real_ns']-rows[0]['real_ns'],steady_delta_ns=rows[-1]['steady_ns']-rows[0]['steady_ns'],max_gap_ns=max(b['steady_ns']-a['steady_ns'] for a,b in zip(rows,rows[1:])),contact=r['contacts'],receipt=r['probe_child_receipt'],sha256=hashlib.sha256(out.read_bytes()).hexdigest(),path=str(out))))

'@
$encoded=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($py.Replace("`r`n","`n")))
& "$env:SystemRoot\System32\wsl.exe" -d Ubuntu-24.04 --exec /bin/bash --noprofile --norc -c "source /opt/ros/jazzy/setup.bash && printf '%s' $encoded | /usr/bin/base64 -d | /usr/bin/python3 -"
exit $LASTEXITCODE
