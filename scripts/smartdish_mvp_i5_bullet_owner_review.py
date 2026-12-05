"""Independent Bullet vs retained ODE reference; no promotion or gate waiver."""
import csv,json,math,pathlib,statistics,sys,tempfile,xml.etree.ElementTree as E
from smartdish_mvp_i5_full_owner_review import verify_archive,sha,need
from smartdish_qw_to_return_p3_gate import route_geometry,geometry_match
REF_SHA="35bd7cf06171bdd1dd2067e95ec2a0543c4c3b753fa118866240e0522ee521b5"
REF_SOURCE="6fe90fd17a1fb3fa4293bfeefcc0d3294554cae3"
REF_RUN="20261205T080848Z-306028"
NAMES={f"smartdish_product_dish_{i:02}" for i in range(3)}
def support(row):
    graph={};total=0
    def node(x):
        if x=="waffle_pi/smartdish_product_tray":return "TRAY"
        n=x.split("/")[0];return n if n in NAMES else None
    for item in row["pairs"].split(";"):
        if not item:continue
        k,n=item.rsplit("=",1);a,b=k.split("|",1);total+=int(n);a,b=node(a),node(b)
        if a and b:graph.setdefault(a,set()).add(b);graph.setdefault(b,set()).add(a)
    need(total==int(row["contacts"]),"contact count")
    seen={"TRAY"};todo=["TRAY"]
    while todo:
        for x in graph.get(todo.pop(),set())-seen:seen.add(x);todo.append(x)
    return NAMES<=seen
def routes(path,phases):
    pts={k:[] for k in phases};last={}
    with path.open() as f:
        for x in csv.DictReader(f,delimiter="\t"):
            if None in x or any(v is None for v in x.values()):continue
            t=int(x["sim_ns"])
            for k,p in phases.items():
                if p["lo"]<=t<=p["hi"]:
                    need(t==p["lo"] if k not in last else t-last[k]==1000000,"route continuity")
                    last[k]=t;pts[k].append((float(x["waffle_pi_x"]),float(x["waffle_pi_y"])))
    need(all(last.get(k)==v["hi"] for k,v in phases.items()),"route end coverage")
    return {k:route_geometry(x) for k,x in pts.items()}
def contact_review(p,phases):
    c=p/"trace.contacts.tsv";ph=next(p.glob("trace.physics.*.tsv"));out={}
    with c.open() as f:rows=list(csv.DictReader(f,delimiter="\t"))
    need(rows and all(None not in r and all(v is not None for v in r.values()) for r in rows),"contact trace row")
    need(all(r["detector"]=="bullet" and int(r["max_contacts"])==10000 and int(r["seq"])==100*i for i,r in enumerate(rows,1)),"effective detector / sample sequence")
    lookup={int(r["seq"]):r for r in rows}
    samples={k:[] for k in phases}
    with ph.open() as f:
        for x in csv.DictReader(f,delimiter="\t"):
            if None in x or any(v is None for v in x.values()):continue
            t=int(x["sim_ns"]);seq=int(x["world_seq"])
            if seq%100:continue
            for k,q in phases.items():
                if q["lo"]<=t<=q["hi"]:
                    need(seq in lookup,"contact sample missing")
                    samples[k].append(lookup[seq])
    for k,rr in samples.items():
        need(len(rr)>=10,"contact samples")
        out[k]=dict(samples=len(rr),contact_count_mean=statistics.mean(int(x["contacts"]) for x in rr),support_connected_samples=sum(support(x) for x in rr),max_penetration_m=max(float(x["max_penetration_m"]) for x in rr),scope="SAMPLED_DART_CONTACT_RESULT_NOT_EVERY_STEP_PROOF")
    return out
def strict_physics(root,e,work):
    # Use exact existing physical gate on a derivative that removes only a
    # malformed final post-route row; original raw artifact never changed.
    from smartdish_a04_ecm import verify_ticks
    sys.path.insert(0,str(work/"src/smartdish_robot"))
    from smartdish_a04_motion import contact_category
    s=root/"session";legs=e["moving"]["legs"]
    with tempfile.TemporaryDirectory(prefix="i5-bullet-ecm-") as d:
        copy=pathlib.Path(d)/"ticks.tsv"
        with (s/"ecm_ticks.tsv").open() as f:lines=f.readlines()
        need(len(lines)>2,"ECM lines");tail=0
        bad=[i for i,x in enumerate(lines) if len(x.rstrip("\n").split("\t"))!=38]
        if bad:
            need(bad==[len(lines)-1],"interior malformed ECM")
            need(int(lines[-2].split("\t")[0])>max(x["end_sim_ns"] for x in legs),"tail intersects route")
            lines=lines[:-1];tail=1
        copy.write_text("".join(lines))
        result=verify_ticks(copy,s/"ecm_pairs.tsv",legs,json.loads((s/"static/geometry.json").read_text()),contact_category,"product")
        return dict(original_tail_hold=bool(tail),derivative_removed_rows=tail,derivative_sha256=sha(copy),strict_result=result,scope="EXISTING_PRODUCT_EVERY_STEP_GATE_ON_DERIVATIVE_ONLY_NO_ACCEPTANCE")
def compare(root,review,claim,ode_receipt):
    need(claim["probe_scope"]["ode_full_owner_review_sha256"]==REF_SHA and ode_receipt["review_sha256"]==REF_SHA,"ODE ref")
    ode=ode_receipt["review"];need(ode["source_sha"]==REF_SOURCE and ode["run_id"]==REF_RUN and ode["review"]=="PASS_DIAGNOSTIC_PHASE_JOIN","ODE identity")
    root=pathlib.Path(root);s=root/"session";p=s/"i5_server_probe";e=json.loads((s/"evidence.json").read_text())
    c=e["i5_collision_candidate"];world=s/"static/world.sdf";need(c["detector"]=="bullet" and c["step_ns"]==1000000 and c["after_sha256"]==sha(world)==e["world_sha256"],"candidate world")
    x=E.parse(world).getroot();w=x.find("world");q=w.find("physics");need(q.findtext("dart/collision_detector")=="bullet" and q.findtext("max_step_size")=="0.001","world config")
    w.remove(q)
    import hashlib
    need(hashlib.sha256(E.tostring(x)).hexdigest()==c["normalized_xml_sha256"],"world normalized")
    old=pathlib.Path.home()/".local/state/smartdish-e-product"/REF_SOURCE/"runs"/REF_RUN
    oldroot=old/"a04_live";olds=oldroot/"session"
    h,oldhash=verify_archive(oldroot,old/"a04-live.tar.gz",old/"a04-live.tar.gz.sha256",[olds/"ecm_ticks.tsv",olds/"evidence.json",olds/"static/world.sdf",olds/"static/geometry.json"])
    need(h==ode["archive_sha256"],"ODE archive")
    newh,newhash=verify_archive(root,root.parent/"a04-live.tar.gz",root.parent/"a04-live.tar.gz.sha256",[world,s/"static/geometry.json",p/"trace.contacts.tsv",s/"ecm_ticks.tsv",s/"ecm_pairs.tsv",s/"evidence.json"])
    need(newh==review["archive_sha256"],"candidate archive")
    a=routes(olds/"ecm_ticks.tsv",ode["phases"]);b=routes(s/"ecm_ticks.tsv",review["phases"])
    out={};match=True
    for k,x in review["phases"].items():
        y=ode["phases"][k];g=geometry_match(a[k],b[k]);match=match and g["matched"]
        out[k]=dict(route_match=g,ode_native_rtf=y["native_rtf"],bullet_native_rtf=x["native_rtf"],delta_native_pp=100*(x["native_rtf"]-y["native_rtf"]),ode_raw_rtf=y["raw_rtf"],bullet_raw_rtf=x["raw_rtf"],solver_reduction_pct=100*(1-x["solver_cpu_us"]/y["solver_cpu_us"]),physics_reduction_pct=100*(1-x["physics_cpu_us"]/y["physics_cpu_us"]),ode_main_cpu_us=y["main_cpu_us"],bullet_main_cpu_us=x["main_cpu_us"],native_samples=x["native_samples"])
    def aggregate(r):return sum(x["hi"]-x["lo"] for x in r["phases"].values())/sum(x["native_real_ns"] for x in r["phases"].values())
    ag0,ag1=aggregate(ode),aggregate(review)
    support_result=contact_review(p,review["phases"])
    work=pathlib.Path.home()/"samsung_AXI_e_product_recovery"/review["source_sha"]
    import subprocess
    need(subprocess.check_output(["git","-C",str(work),"rev-parse","HEAD"],text=True).strip()==review["source_sha"],"physics reviewer pin")
    physical=strict_physics(root,e,work)
    ok=physical["strict_result"]["pass"] and support_result["TO_RETURN"]["support_connected_samples"]==support_result["TO_RETURN"]["samples"]
    # Diagnostic selection only, never acceptance even if every candidate screen passes.
    decision="HOLD_ROUTE_MISMATCH" if not match else "HOLD_PHYSICAL" if not ok else "BULLET_ROUTE_DIAGNOSTIC_EFFECT_OBSERVED" if out["TO_RETURN"]["delta_native_pp"]>3 else "SUBTHRESHOLD"
    return dict(scope="ONE_ACTUAL_ODE_BULLET_ROUTE_COMPARISON_NOT_FORMAL_BAAB",decision=decision,all_routes_matched=match,phases=out,ode_all_active_native_rtf=ag0,bullet_all_active_native_rtf=ag1,delta_all_active_pp=100*(ag1-ag0),contact=support_result,strict_physics=physical,world_candidate=c,reference_hashes=oldhash,candidate_hashes=newhash,physical="HOLD",product_acceptance=False,owner_acceptance="HOLD")
