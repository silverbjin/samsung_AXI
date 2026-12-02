"""Lossless UI evidence journal. Single-owner; canonical snapshot at teardown."""
import json,time
from pathlib import Path
class UiJournal:
    def __init__(self,root,clock=time.monotonic):
        self.root=Path(root);self.clock=clock;self.events=[]
        self.stream=(self.root/"ui_events.jsonl").open("x",encoding="utf-8")
    def record(self,event,body):
        row=dict(event=event,steady_s=self.clock(),body=body)
        line=json.dumps(row,allow_nan=False,separators=(",",":"))
        self.stream.write(line+"\n");self.stream.flush()
        self.events.append(json.loads(line))
    def close(self):
        self.stream.close()
        # Atomic final compatibility artifact; incomplete runs retain JSONL.
        tmp=self.root/"ui_events.json.tmp"
        with tmp.open("x",encoding="utf-8") as f:json.dump(self.events,f,indent=2,allow_nan=False);f.write("\n")
        tmp.replace(self.root/"ui_events.json")
