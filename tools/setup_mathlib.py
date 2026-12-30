"""Validate an existing pinned Mathlib checkout, or install it on explicit request.

This helper never overwrites an existing destination. Installation may download
substantial Lean/Mathlib cache data and requires network access. The submission
checks reused an existing checkout; a clean-machine installation was not tested.
"""
from pathlib import Path
import argparse,json,os,shutil,subprocess
ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'agent/config.json').read_text())

def run(args,cwd=None,env=None):
    return subprocess.run(args,cwd=cwd,env=env,check=True,text=True,capture_output=True).stdout.strip()

def main():
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--existing',type=Path);g.add_argument('--install',action='store_true');a=p.parse_args()
    if not shutil.which('git'):raise SystemExit('Git is required.')
    path=a.existing.resolve() if a.existing else ROOT/'vendor/mathlib'
    if a.install:
        if path.exists():raise SystemExit('Destination exists; use --existing instead.')
        path.mkdir(parents=True)
        run(['git','init'],path)
        run(['git','remote','add','origin','https://github.com/leanprover-community/mathlib4.git'],path)
        run(['git','fetch','--depth','1','origin',CONFIG['mathlib_commit']],path)
        run(['git','checkout','--detach','FETCH_HEAD'],path)
        if not shutil.which('elan'):raise SystemExit('Install elan, then repeat environment preparation.')
        run(['elan','toolchain','install','leanprover/lean4:v'+CONFIG['lean_version']])
        bin=Path.home()/('.elan/toolchains/leanprover--lean4---v'+CONFIG['lean_version']+'/bin')
        env={**os.environ,'PATH':str(bin)+':'+os.environ.get('PATH','')}
        run([str(bin/'lake'),'exe','cache','get'],path,env)
    head=run(['git','rev-parse','HEAD'],path)
    if head!=CONFIG['mathlib_commit']:raise SystemExit('Mathlib revision mismatch: '+head)
    print('Pinned Mathlib verified:',path)
    print('Set MATHLIB_DIR to this path before running the agent.')
if __name__=='__main__':main()
