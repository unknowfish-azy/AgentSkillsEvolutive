"""Tests orchestration only; does not train a model or claim accuracy."""
import json,os,time
from pathlib import Path
out=Path(os.environ['NBA_OUTPUT_DIR']);out.mkdir(parents=True,exist_ok=True)
for step in range(3):
    print(json.dumps({'step':step,'status':'smoke_test'}),flush=True);time.sleep(.1)
(out/'metrics.json').write_text(json.dumps({'smoke_test':True,'steps':3}),encoding='utf8')
(out/'test-artifact.txt').write_text('Test artifact. Not trained model weights.',encoding='utf8')
