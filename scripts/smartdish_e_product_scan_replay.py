#!/usr/bin/env python3
"""Offline sparse-scan comparative diagnostic, NOT AMCL runtime or admission proof.
Run on previously verified CI mission ZIPs; no ROS, no writes to navigation.
Each phase initializes from recorded map pose, never from world truth.
World truth is used only to score the estimate. Fixed-size particles, systematic
resampling, approximate grid lookup; not a recreation of AMCL's KLD filter.
"""
import zipfile,tarfile,io,json,math,numpy as np,yaml,sys
from scipy.ndimage import distance_transform_edt
from PIL import Image

def yaw(q):return math.atan2(2*(q[3]*q[2]+q[0]*q[1]),1-2*(q[1]**2+q[2]**2))
def angle(a):return (a+np.pi)%(2*np.pi)-np.pi

def load(path):
    with zipfile.ZipFile(path) as z, tarfile.open(fileobj=io.BytesIO(z.read("a04-live.tar.gz"))) as a:
        p="a04_live/session/";rs=[json.loads(l) for l in a.extractfile(p+"motion_pose.jsonl")];by={r["robot_world"]["sim_ns"]:r for r in rs}
        m=np.array(Image.open(a.extractfile(p+"static/localization.pgm")))[::-1]
        dist=np.minimum(distance_transform_edt(m!=0)*.02,2.);ox,oy=yaml.safe_load(a.extractfile(p+"static/localization.yaml"))["origin"][:2]
        obs=[];seen=set()
        for r in rs:
            if "scan" not in r:continue
            s=r["scan"];t=s["stamp_ns"];rr=by.get(t)
            if rr is None or t in seen or rr["phase"]!=r["phase"]:continue
            seen.add(t);o=rr["odom_to_base"];g=rr["robot_world"];mp=rr["map_to_base"]
            obs.append((rr["phase"],t,np.array([*o["xyz"][:2],yaw(o["q"])]),
                        np.array([g["xyz"][0]+2.6,g["xyz"][1]+2.2,yaw(g["q"])]),
                        np.array([*mp["xyz"][:2],yaw(mp["q"])]),s))
        return obs,dist,ox,oy

def run(obs,dist,ox,oy,mode,sigma,seed,N=768):
    rng=np.random.default_rng(seed);errors=[];phase=None
    for ph,t,odom,gt,am,s in obs:
        if phase!=ph:
            particles=am+rng.normal(0,[.03,.03,.025],(N,3));prev=odom;phase=ph
        else:
            dx,dy,dh=odom-prev;dh=angle(dh);d=math.hypot(dx,dy)
            r1=0 if d<.01 else angle(math.atan2(dy,dx)-prev[2]);r2=angle(dh-r1)
            n1=min(abs(angle(r1)),abs(angle(r1-np.pi)));n2=min(abs(angle(r2)),abs(angle(r2-np.pi)));a=.015
            rr1=r1-rng.normal(0,np.sqrt(a*(n1*n1+d*d)),N);dd=d-rng.normal(0,np.sqrt(a*(d*d+n1*n1+n2*n2)),N)
            rr2=r2-rng.normal(0,np.sqrt(a*(n2*n2+d*d)),N)
            particles[:,0]+=dd*np.cos(particles[:,2]+rr1);particles[:,1]+=dd*np.sin(particles[:,2]+rr1)
            particles[:,2]=angle(particles[:,2]+rr1+rr2);prev=odom
        v=np.array([x if x is not None else np.nan for x in s["ranges"]])
        step=max(1,math.ceil(len(v)/120) if mode=="prob" else (len(v)-1)//119)
        ix=np.arange(0,len(v),step);ix=ix[np.isfinite(v[ix])&(v[ix]>=s["range_min"])&(v[ix]<s["range_max"])]
        ang=s["angle_min"]+ix*s["angle_increment"];v=v[ix];h=particles[:,2,None]
        xx=particles[:,0,None]-.064*np.cos(h)+v*np.cos(ang+h)
        yy=particles[:,1,None]-.064*np.sin(h)+v*np.sin(ang+h)
        i=np.floor((xx-ox)/.02).astype(int);j=np.floor((yy-oy)/.02).astype(int)
        valid=(i>=0)&(i<dist.shape[1])&(j>=0)&(j<dist.shape[0]);d=np.full(i.shape,2.)
        d[valid]=dist[j[valid],i[valid]];pz=.9*np.exp(-d*d/(2*sigma*sigma))+.1/3.5
        if mode=="prob":
            log=np.log(pz).sum(axis=1);w=np.exp(log-log.max())
        else:w=1+(pz**3).sum(axis=1)
        w/=w.sum();est=np.sum(particles[:,:2]*w[:,None],axis=0)
        errors.append((ph,t,float(np.linalg.norm(est-gt[:2])),float(np.linalg.norm(am[:2]-gt[:2])),float(1/np.sum(w*w))))
        c=np.cumsum(w);c[-1]=1.;particles=particles[np.searchsorted(c,(rng.random()+np.arange(N))/N)].copy()
    return errors

if __name__=="__main__":
    for f in sys.argv[1:]:
        o,d,x,y=load(f)
        for mode,sigma in (("sum",.045),("prob",.045),("prob",.08)):
            for seed in (17,29):
                r=run(o,d,x,y,mode,sigma,seed)
                print(json.dumps(dict(artifact=f,scans=len(o),mode=mode,sigma=sigma,seed=seed,
                    phases={p:dict(count=len(v),max_mm=round(max(v)*1000,1),p95_mm=round(float(np.percentile(v,95))*1000,1))
                            for p in dict.fromkeys(t[0] for t in r) if (v:=[t[2] for t in r if t[0]==p])},
                    min_ess=round(min(t[4] for t in r),1))),flush=True)
