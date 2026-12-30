"""Exercise packaged split/capture/reuse/final-check code without an API call.

The decisions below are fixed fixtures, not a model evaluation. This test checks
that the delivered, commented runtime still connects actual Lean subgoals.
"""
from pathlib import Path
import sys,argparse
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'agent'))
from agent import Agent

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'verification/fresh_smoke_20261230');a=p.parse_args()
    w=Agent('∀ (a b c : ℝ), a ≤ b → b ≤ c → a ≤ c',a.output,max_calls=6)
    def decisions(packet,worker):
        root=packet['current']['id']=='Root'
        return {'action':'split' if root else 'prove',
                'proof':'intro a b c hab hbc\napply le_trans hab' if root else 'intro a b c hab hbc\nexact hbc',
                'statement':None,'query':None,'reason':'실제 하위 목표를 해결해 부모에 연결한다.',
                'criterion_id':'BOUND_CHAIN','expected_change':'전체 명제의 검증을 완료한다.',
                'evidence_source':'none','evidence_quote':''}
    r=w.run(decisions)
    print(r['status'],'API requests:',r['api_requests'])
    return 0 if r['status']=='verified' and r['api_requests']==0 else 1
if __name__=='__main__':raise SystemExit(main())
