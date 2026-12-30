"""Recheck the saved non-syntax lemma failure and its model-generated correction."""
from pathlib import Path
import subprocess,os,json,argparse
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--mathlib',type=Path,required=True);a=p.parse_args()
bin=Path(os.environ.get('LEAN_BIN_DIR',str(Path.home()/'.elan/toolchains/leanprover--lean4---v4.28.0/bin')))
source=ROOT/'evidence/masked/live_hidden_reuse';dest=ROOT/'verification/compiled/masked';dest.mkdir(parents=True,exist_ok=True);rows=[]
for name,expected in [('L4_attempt_4.lean','candidate_failed'),('L4_attempt_5.lean','verified')]:
    f=dest/name;f.write_bytes((source/name).read_bytes())
    r=subprocess.run([str(bin/'lake'),'env','lean',str(f)],cwd=a.mathlib,capture_output=True,text=True,timeout=60,env={**os.environ,'PATH':str(bin)+':'+os.environ.get('PATH','')})
    text=r.stdout+r.stderr;status='verified' if r.returncode==0 and 'sorryAx' not in text else 'candidate_failed'
    rows.append({'file':name,'expected':expected,'status':status,'passed':status==expected,'exit_code':r.returncode,'text':text})
print([(x['file'],x['passed'])for x in rows])
(ROOT/'verification/masked_failure_replay_20261230.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
assert all(x['passed']for x in rows)
