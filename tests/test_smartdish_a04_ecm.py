import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_a04_ecm import verify_ticks,NAMES
from smartdish_a04_motion import contact_category
def fixture(tmp_path,mission_mode="both"):
    pair=tmp_path/"pairs.tsv";pair.write_text("id1\tid2\tname1\tname2\n7\t127\tfloor::body::floor_collision\twaffle_pi::wheel_left_link::wheel_left_collision\n200\t201\twaffle_pi::smartdish_product_tray::platform_collision\tsmartdish_product_dish_00::body::envelope\n")
    header=['sim_ns','iteration','dt_ns','contact_components','pair_count','pairs']+[n+'_'+k for n in NAMES for k in ('id','x','y','z','qx','qy','qz','qw')]
    rows=[];legs=[]
    for i in (range(3,6) if mission_mode=="product" else range(6)):
        start=(i*4+1)*1000000;end=start+2000000;ids=[301,302,303] if i==4 else []
        legs.append(dict(mission='e-product' if mission_mode=="product" else 'a04-empty' if i<3 else 'a04-loaded',leg=('TO_TABLE','TO_RETURN','TO_HOME')[i%3],status='SUCCEEDED',start_sim_ns=start,end_sim_ns=end,loaded_entity_ids=ids))
        for n in range(3):
            stamp=start+n*1000000;robot=[89,-2.6,-2.2,.01,0,0,0,1];ds=[]
            for j in range(3):ds+=([ids[j],-2.6,-2.2,.01+.445+.037*(j+.5),0,0,0,1] if ids else [0,0,0,0,0,0,0,1])
            rows.append([stamp,stamp//1000000,1000000,28,2 if ids else 1,'7:127;200:201' if ids else '7:127',*robot,*ds])
    g={"floor":{"lo":[-5,-4.5,-.2],"hi":[5,4.5,0]},"obstacles":[],"robot_collisions":[{"link":"smartdish_product_tray","collision":"platform_collision","lo":[-.27,-.27,.415],"hi":[.27,.27,.445]},{"link":"smartdish_product_tray","collision":"mast_collision","lo":[-.2675,-.0125,.43],"hi":[-.2525,.0125,1.13]}]}
    tick=tmp_path/"ticks.tsv"
    def run():
        tick.write_text("\t".join(header)+"\n"+"\n".join("\t".join(map(str,row)) for row in rows)+"\n")
        return verify_ticks(tick,pair,legs,g,contact_category,mission_mode)
    return rows,run
def test_complete_fixture(tmp_path):
    rows,run=fixture(tmp_path);r=run()
    assert r['pass'] and not r['negative_contact_inferred_from_silence']
def test_gap_rejected(tmp_path):
    rows,run=fixture(tmp_path);rows.pop(1);assert not run()['pass']
def test_missing_positive_contact_not_zero(tmp_path):
    rows,run=fixture(tmp_path)
    for row in rows:row[4]=0;row[5]='-'
    assert not run()['pass']
def test_dish_displacement_rejected(tmp_path):
    rows,run=fixture(tmp_path);rows[12][15]+=.02
    assert not run()['pass']

def test_product_every_step_support_positive(tmp_path):
    rows,run=fixture(tmp_path,"product")
    r=run()
    assert r["pass"] and all(p["support_evidence"]["ground"]["missing_steps"]==0 for p in r["phases"])
    assert r["phases"][1]["support_evidence"]["tray"]["missing_steps"]==0

def test_product_single_tray_pair_absence_fails_without_claiming_physical_loss(tmp_path):
    rows,run=fixture(tmp_path,"product")
    rows[4][4]=1;rows[4][5]="7:127"
    r=run();p=r["phases"][1];s=p["support_evidence"]["tray"]
    assert not r["pass"] and not r["negative_contact_inferred_from_silence"]
    assert p["positive_tray_steps"]==2 and p["errors"]==["TRAY_SUPPORT_STEP_UNPROVEN"]
    assert s["missing_steps"]==s["max_consecutive_missing_steps"]==1
    assert s["first_missing_sim_ns"]==s["last_missing_sim_ns"]==rows[4][0]
    assert s["missing_sample_sim_ns"]==[rows[4][0]]

def test_product_ground_pair_absence_fails(tmp_path):
    rows,run=fixture(tmp_path,"product")
    rows[4][4]=1;rows[4][5]="200:201"
    r=run();assert not r["pass"]
    assert r["phases"][1]["errors"]==["GROUND_SUPPORT_STEP_UNPROVEN"]

def test_legacy_a_research_scope_remains_unchanged(tmp_path):
    rows,run=fixture(tmp_path)
    rows[13][4]=1;rows[13][5]="7:127"
    r=run()
    assert r["pass"] and r["phases"][4]["positive_tray_steps"]==2
    assert "support_evidence" not in r["phases"][4]
