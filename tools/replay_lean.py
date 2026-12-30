"""Recompile saved local modules in dependency order; never call an LLM.

Stored API outcomes and fresh replay outcomes remain separate. A successfully
replayed final theorem is evidence about that source and environment, not a
newly discovered proof or an independent benchmark trial.
"""
from pathlib import Path
import argparse,os,re,subprocess,json,sys,time
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mathlib',type=Path,required=True);parser.add_argument('--runs',nargs='*');args=parser.parse_args()
    binary=Path(os.environ.get('LEAN_BIN_DIR',str(Path.home()/'.elan/toolchains/leanprover--lean4---v4.28.0/bin')))
    selected=args.runs or ['composition_free','composition_managed','model_added_lemma','controlled_aux_repair','bound_revised']
    summaries=[]
    for name in selected:
        source=ROOT/'evidence/autonomous'/name;dest=ROOT/'verification/compiled'/name;dest.mkdir(parents=True,exist_ok=True)
        env={**os.environ,'PATH':str(binary)+os.pathsep+os.environ.get('PATH',''),'LEAN_PATH':str(dest)}
        visited=set();order=[]
        def dependencies(module):
            if module in visited:return
            visited.add(module);file=source/(module+'.lean')
            for dep in re.findall(r'^import ([\w.]+)$',file.read_text(),re.M):
                if (source/(dep+'.lean')).exists():dependencies(dep)
            order.append(module)
        dependencies('Final');results=[]
        for module in order:
            code=(source/(module+'.lean')).read_text();path=dest/(module+'.lean');path.write_text(code)
            cmd=[str(binary/'lake'),'env','lean','-R',str(dest),'-o',str(path.with_suffix('.olean')),str(path)]
            t=time.monotonic();p=subprocess.run(cmd,cwd=args.mathlib,env=env,capture_output=True,text=True,timeout=60)
            results.append({'module':module,'exit_code':p.returncode,'text':p.stdout+p.stderr,'seconds':round(time.monotonic()-t,3)})
            if p.returncode:break
        passed=len(results)==len(order) and all(x['exit_code']==0 for x in results) and 'sorryAx' not in results[-1]['text'] and 'final_target' in results[-1]['text']
        row={'run':name,'passed':passed,'module_count':len(order),'results':results,'API_calls':0};summaries.append(row);print(name,passed,len(results),'/',len(order),flush=True)
    (ROOT/'verification/lean_replay_20261230.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2))
    return 0 if all(x['passed'] for x in summaries) else 1
if __name__=='__main__':raise SystemExit(main())
