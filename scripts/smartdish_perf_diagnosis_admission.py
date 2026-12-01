"""Read-only diagnostic output admission. Never applies a model patch."""
import json
from pathlib import Path
FIELDS={"status","first_fault","hypothesis","evidence","impact","verification","patch"}
def decode(raw):
    if len(raw)>60000:raise ValueError("DIAG_RESPONSE_SIZE")
    text=raw.decode("utf-8").strip()
    # Permit only a single JSON object, optionally fenced, no trailing text or schema echo.
    if text.startswith("```json\n") and text.endswith("\n```"):
        text=text[8:-4].strip()
    decoder=json.JSONDecoder()
    results=[]
    for i,ch in enumerate(text):
        if ch!="{":continue
        try:data,end=decoder.raw_decode(text[i:])
        except ValueError:continue
        if text[i+end:].strip():continue
        if type(data) is dict and set(data)==FIELDS and all(type(v) is str for v in data.values()):
            results.append(data)
    if len(results)!=1:raise ValueError("DIAG_RESPONSE_FORMAT")
    d=results[0]
    if d["status"]!="HOLD" or d["patch"].strip() or not all(d[k].strip() for k in FIELDS-{"patch"}):
        raise ValueError("DIAG_SCOPE")
    return d
if __name__=="__main__":
    import sys
    p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.write_text(json.dumps(decode(p.read_bytes()),ensure_ascii=False,indent=2)+"\n")
