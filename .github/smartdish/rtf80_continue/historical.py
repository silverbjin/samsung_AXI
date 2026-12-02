import hashlib,io,json,os,tarfile,tempfile,zipfile
from pathlib import Path
from gate import artifact,need
from offline_tf import reconstruct
def main():
    b,a=artifact(46430062898,"e-arch-g03-off-46430062898",300_000_000)
    need(a["id"]==15385685346 and a["digest"]=="sha256:603eeb4e088dffa3cb4ef4d2ec9edfc2a4d1b2414722afb632c661fe35ff5d5b","HISTORICAL_ID")
    with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(io.BytesIO(b)) as z:
        root=Path(tmp);s=root/"safety";t=root/"tf";s.mkdir();t.mkdir()
        names=[i for i in z.infolist() if i.filename.endswith("a04-live.tar.gz")]
        need(len(names)==1 and names[0].file_size<=300_000_000,"HISTORICAL_ZIP")
        with z.open(names[0]) as raw,tarfile.open(fileobj=raw,mode="r|gz") as tar:
            wanted={"safety/history.jsonl.gz":s/"history.jsonl.gz","safety/writer_receipt.json":s/"writer_receipt.json"}
            for m in tar:
                prefix="a04_live/session/architecture_shadow/"
                if m.name.startswith(prefix) and m.name[len(prefix):] in wanted:
                    need(m.isfile() and m.size<=100_000_000,"HISTORICAL_MEMBER")
                    with wanted[m.name[len(prefix):]].open("xb") as f:f.write(tar.extractfile(m).read())
        r=reconstruct(s,t,source="447e5995046f7d9c8de25cee938aadd58861f7aa",run="46430062898")
        need(r["safety_rows"]==8489 and r["tf_rows"]==4245 and r["history_sha256"]=="59c76824900c62bf3f9168c3ce4658ad97d5d826e984e06dd35025194e1c39b6" and r["snapshot_sha256"]=="267e218ea11d60731635ad713d276d4670901029f00d337cfaea980d17fd2f30","HISTORICAL_PARITY")
        r["original_artifact"]=a;Path("historical_result.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r))
if __name__=="__main__":main()
