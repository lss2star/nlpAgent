"""Deterministic fixtures for infrastructure, not autonomous model performance."""
from pathlib import Path
import json,copy
from workflow import Workflow,BASE,save
problem=json.loads((BASE/'problem.json').read_text());refs=json.loads((BASE/'private_reference/proofs.json').read_text())
root=BASE/'runs/offline_v2';root.mkdir(parents=True,exist_ok=True)

def ans(action='prove',proof=None,**kw):return {'action':action,'proof':proof,'reason':'현재 조건과 선행 결과를 사용한다.','rule_id':'ZERO_KERNEL_CHAIN','evidence_quote':'','expected_change':'현재 의무를 확인하고 다음 의무로 진행한다.','query':None,'obligation':None,**kw}
w=Workflow(problem,root/'reference_replay');r=w.run(lambda p,w:ans(proof=refs[p['node']['id']]),8)
assert r['status']=='verified',r
# Repeated proof and cyclic sub-obligation must be rejected, then recovery continues.
count={}
def adversarial(p,w):
 i=p['node']['id'];count[i]=count.get(i,0)+1
 if i=='L3' and count[i]==1:return ans(proof=next(x['initial_attempt'] for x in problem['nodes'] if x['id']==i))
 if i=='L3' and count[i]==2:return ans('add_obligation',obligation={'id':'Cycle','title':'순환 시도','statement':'False','deps':['L4']})
 return ans(proof=refs[i])
w=Workflow(problem,root/'repeat_and_cycle');r=w.run(adversarial,8);assert r['status']=='verified'
# A genuinely false auxiliary is refuted. Descendants remain blocked, not used as lemmas.
false_problem={'nodes':[{'id':'Bad','title':'영점 보존만으로 단사성','given':False,'deps':[],'statement':'∀ (T : ℝ →ₗ[ℝ] ℝ), T 0 = 0 → Function.Injective T'},{'id':'Downstream','given':False,'deps':['Bad'],'statement':'True'}],'target':'True','assembly':'trivial'}
body='intro h\nhave hi := h (0 : ℝ →ₗ[ℝ] ℝ) (by simp)\nhave bad : (0 : ℝ) = 1 := hi (by simp)\nnorm_num at bad'
w=Workflow(false_problem,root/'false_auxiliary');r=w.run(lambda p,w:ans('refute',body),3)
assert r['nodes']['Bad']['status']=='refuted';assert r['nodes']['Downstream']['status']=='blocked_by_dependencies';assert r['status']=='unresolved'
save(root/'RESULTS.json',{'reference_replay':'verified','repeat_and_cycle':'verified_after_host_rejections','false_auxiliary':'refuted_and_descendant_blocked','API_calls':0,'interpretation':'infrastructure fixtures; not LLM success rates'})
print('OFFLINE CHECKS COMPLETE')
