#!/usr/bin/env python3
"""I5 group preparation/solve/finalization direct boundary timing, diagnostic only."""
import csv,statistics
import smartdish_mvp_i5_dart_lcp as lcp
from smartdish_mvp_i5_dart_archive_geometry import require
FIELDS=("pre_cpu_ns","pre_raw_ns","lcp_raw_ns","post_cpu_ns","post_raw_ns","group_raw_ns","phase_group_calls","multi_lcp_group")
original_source=lcp.source
original_check=lcp.check
def source():
    src=original_source()
    src=src.replace("U extra[18]{};","U extra[26]{},group_cpu_start=0,group_raw_start=0,lcp_cpu_end=0,lcp_raw_end=0,group_lcp_count=0;")
    src=src.replace("i<18;++i)s.extra[i]=0","i<26;++i)s.extra[i]=0")
    src=src.replace(r"pgs_wall_ns\n",r"pgs_wall_ns,"+",".join(FIELDS)+r"\n")
    src=src.replace("%ld,"+",".join(["%llu"]*35)+r"\n","%ld,"+",".join(["%llu"]*43)+r"\n")
    src=src.replace("(unsigned long long)s.extra[17])<0","(unsigned long long)s.extra[17],"+",".join(f"(unsigned long long)s.extra[{i}]" for i in range(18,26))+")<0")
    before="U w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);\n f(self,g);s.extra[4]+=now(CLOCK_THREAD_CPUTIME_ID)-c;s.extra[5]+=now(CLOCK_MONOTONIC)-w;"
    after="""s.group_lcp_count=0; U raw=now(CLOCK_MONOTONIC_RAW),w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);
 s.group_cpu_start=c;s.group_raw_start=raw;
 f(self,g);U endc=now(CLOCK_THREAD_CPUTIME_ID),endraw=now(CLOCK_MONOTONIC_RAW);
 s.extra[4]+=endc-c;s.extra[5]+=now(CLOCK_MONOTONIC)-w;s.extra[23]+=endraw-raw;
 if(s.group_lcp_count==1){s.extra[21]+=endc-s.lcp_cpu_end;s.extra[22]+=endraw-s.lcp_raw_end;++s.extra[24];}
 else ++s.extra[25];"""
    require(src.count(before)==1,"group insertion");src=src.replace(before,after)
    before="U w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);\n bool ok=f(self,n,A,x,b,nub,lo,hi,fi,early);"
    after="""U raw=now(CLOCK_MONOTONIC_RAW),w=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID);
 if(++s.group_lcp_count==1){s.extra[18]+=c-s.group_cpu_start;s.extra[19]+=raw-s.group_raw_start;}
 bool ok=f(self,n,A,x,b,nub,lo,hi,fi,early);
 U endc=now(CLOCK_THREAD_CPUTIME_ID),endraw=now(CLOCK_MONOTONIC_RAW);
 s.lcp_cpu_end=endc;s.lcp_raw_end=endraw;s.extra[20]+=endraw-raw;"""
    require(src.count(before)==2,"LCP insertion");src=src.replace(before,after)
    for i in (10,16):
        before=f"s.extra[{i}]+=now(CLOCK_THREAD_CPUTIME_ID)-c;"
        require(src.count(before)==1,"LCP end insertion")
        src=src.replace(before,f"s.extra[{i}]+=endc-c;")
    return src
def check(arm,steps,loaded):
    r=original_check(arm,steps,loaded)
    with next(arm.glob("trace.*.csv")).open() as f:rows=[{k:int(v) for k,v in x.items()} for x in csv.DictReader(f)]
    for x in rows:
        require(x["phase_group_calls"]==x["groups"] and x["multi_lcp_group"]==0,"single LCP per group required")
        require(x["pre_cpu_ns"]+x["dantzig_cpu_ns"]+x["pgs_cpu_ns"]+x["post_cpu_ns"]==x["group_cpu_ns"],"exact CPU partition")
        require(x["pre_raw_ns"]+x["lcp_raw_ns"]+x["post_raw_ns"]==x["group_raw_ns"],"exact RAW partition")
    ss=rows[steps//2:]
    r["phase_means_us"]={k:statistics.mean(x[k] for x in ss)/1000 for k in FIELDS if k.endswith("_ns")}
    r["phase_means_us"]["lcp_cpu_ns"]=statistics.mean(x["dantzig_cpu_ns"]+x["pgs_cpu_ns"] for x in ss)/1000
    r["group_cpu_gt_raw_rows"]=sum(x["group_cpu_ns"]>x["group_raw_ns"] for x in ss)
    r["phase_partition"]="EXACT_NONOVERLAPPING_BOUNDARIES"
    return r
if __name__=="__main__":
    lcp.source=source;lcp.check=check;lcp.main()
