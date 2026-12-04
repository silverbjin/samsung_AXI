"""QW02-R camera SDF candidate, source overlay only; never modify installed models."""
import copy
from xml.etree import ElementTree as ET
FRONT="camera"
TRAY="smartdish_tray_rgb"
TRIGGER="/smartdish/tray/trigger"
PRODUCT_WIDTH,PRODUCT_HEIGHT=320,280
MODES=("BASELINE","FRONT_OFF","TRAY_OFF","TRAY_2HZ","TRAY_TRIGGERED","PRODUCT_CANDIDATE","TRAY_320_RETAIN_SENSORS","MVP_LIGHT_640")
def need(ok,code):
    if not ok:raise ValueError(code)
def sensors(root):
    return [(link,s) for link in root.iter("link") for s in link.findall("sensor")]
def one(root,name):
    pairs=[(l,s) for l,s in sensors(root) if s.get("name")==name]
    need(len(pairs)==1,"QW02_CAMERA_IDENTITY_"+name)
    return pairs[0]
def prepare(root,mode):
    need(mode in MODES,"QW02_CAMERA_MODE")
    root=copy.deepcopy(root)
    front_link,front=one(root,FRONT);tray_link,tray=one(root,TRAY)
    for s,hz,topic in ((front,"30","camera/image_raw"),(tray,"5","/smartdish/tray/image_raw")):
        need(s.get("type")=="camera" and s.findtext("update_rate")==hz and s.findtext("topic")==topic and s.findtext("camera/image/width")=="640" and s.findtext("camera/image/height")=="480","QW02_CAMERA_BASELINE")
    lidar=one(root,"hls_lfcd_lds")[1]
    need(lidar.get("type")=="gpu_lidar" and lidar.findtext("update_rate")=="10","QW02_LIDAR_BASELINE")
    if mode in ("FRONT_OFF","PRODUCT_CANDIDATE","MVP_LIGHT_640"):front_link.remove(front)
    if mode=="TRAY_OFF":tray_link.remove(tray)
    if mode=="TRAY_2HZ":tray.find("update_rate").text="2"
    if mode in ("TRAY_TRIGGERED","PRODUCT_CANDIDATE","MVP_LIGHT_640"):
        cam=tray.find("camera")
        need(cam.find("triggered") is None and cam.find("trigger_topic") is None,"QW02_TRIGGER_ALREADY_PRESENT")
        ET.SubElement(cam,"triggered").text="true"
        ET.SubElement(cam,"trigger_topic").text=TRIGGER
        if mode=="PRODUCT_CANDIDATE":
            cam.find("image/width").text=str(PRODUCT_WIDTH)
            cam.find("image/height").text=str(PRODUCT_HEIGHT)
    if mode=="TRAY_320_RETAIN_SENSORS":
        tray.find("camera/image/width").text=str(PRODUCT_WIDTH)
        tray.find("camera/image/height").text=str(PRODUCT_HEIGHT)
    return root
def write(source,dest,mode):
    need(not dest.exists(),"QW02_OUTPUT_EXISTS")
    tree=prepare(ET.parse(source).getroot(),mode)
    with dest.open("xb") as f:ET.ElementTree(tree).write(f,encoding="utf-8",xml_declaration=True)
# The product controller must check actual stopped-at-table + verified LOAD state.
# This pure admission is not a camera transport publisher.
def permit_trigger(phase,at_table,stop_verified,nav_active):
    return phase in ("LOADING","CAPTURING") and at_table is True and stop_verified is True and nav_active is False


def verify_product_sensor_baseline(source):
    """Read-only current Owner product baseline; never rewrite installed/generated SDF."""
    import hashlib
    raw=source.read_bytes()
    root=ET.fromstring(raw)
    validated=prepare(root,"BASELINE")
    need(ET.tostring(validated)==ET.tostring(root),"QW02_BASELINE_TREE_DRIFT")
    for name in (FRONT,TRAY):
        camera=one(root,name)[1].find("camera")
        need(camera.find("triggered") is None and camera.find("trigger_topic") is None,
             "QW02_BASELINE_ALREADY_TRIGGERED")
    digest=hashlib.sha256(raw).hexdigest()
    need(source.read_bytes()==raw,"QW02_BASELINE_SOURCE_DRIFT")
    return dict(policy="FRONT_RGB_30HZ_RETAINED_V2",original_sha256=digest,
                candidate_sha256=digest,scope="E_PRODUCT_GENERATED_SDF_ONLY",
                tray_mode="BASELINE_640",width=640,height=480,
                sensor_names=[s.get("name") for _,s in sensors(root)])
