"""Real Lean test for a returning ancestor obligation; scripted decisions, no API."""
from agent import Agent,BASE
w=Agent('∀ (a b c : ℝ), a ≤ b → b ≤ c → a ≤ c',BASE/'runs/cycle_guard_fixture',max_calls=10)
counts={}
def provider(p,w):
 n=p['current'];i=n['id'];counts[i]=counts.get(i,0)+1
 a={'action':'split','proof':None,'statement':None,'query':None,'reason':'목표 변환 후 동일 의무로 돌아가는지 검사한다.','criterion_id':'STRATEGY','expected_change':'순환을 차단하고 반사성으로 현재 목표를 닫는다.','evidence_source':'none','evidence_quote':''}
 if i=='Root':a['proof']='intro a b c h1 h2\napply le_trans h1'
 elif i=='N1':a['proof']='intro a b c h1 h2\napply le_trans h2'
 elif i=='N2':a['proof']='intro a b c h1 h2\napply le_of_eq'
 elif counts[i]==1:a['proof']='intro a b c h1 h2\napply le_antisymm'
 else:a.update(action='prove',proof='intro a b c h1 h2\nrfl')
 return a
r=w.run(provider);print(r['status']);assert r['status']=='verified'
assert any('순환 분해 중단' in h.get('text','') for n in r['nodes'].values() for h in n['history'])
