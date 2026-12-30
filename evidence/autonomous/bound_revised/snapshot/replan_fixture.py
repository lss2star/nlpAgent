"""Deterministic actual-Lean fixture for false-auxiliary replacement, not an LLM score."""
from agent import Agent,BASE
p='∀ (a b c : ℝ), a ≤ b → b ≤ c → a ≤ c'
w=Agent(p,BASE/'runs/replan_fixture',max_calls=10);count={}
def provider(packet,w):
 n=packet['current'];i=n['id'];count[i]=count.get(i,0)+1
 a={'action':'prove','proof':None,'statement':None,'query':None,'reason':'보조 의무의 검사 결과에 따라 접근을 수정한다.','criterion_id':'STRATEGY','expected_change':'검증된 중간 관계로 부모 목표를 완성한다.','evidence_source':'none','evidence_quote':''}
 if i=='Root' and count[i]==1:a.update(action='split',proof='intro a b c h1 h2')
 elif i=='Root' and count[i]==2:a.update(action='add_lemma',statement='∀ x : ℝ, |x| = x')
 elif i=='Root':a.update(action='split',proof='intro a b c h1 h2\napply le_trans h1')
 elif n['origin']=='model_proposed':a.update(action='refute',proof='intro h\nhave hx := h (-1)\nnorm_num at hx')
 else:a['proof']='intro a b c h1 h2\nexact h2'
 return a
r=w.run(provider);print(r['status']);assert r['status']=='verified';assert r['nodes']['N1']['status']=='refuted';assert r['nodes']['Root']['status']=='verified'
