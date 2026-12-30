"""Additional small development trials. No reference proof is loaded."""
import getpass,json,copy,os
from pathlib import Path
from workflow import Workflow,BASE,model_provider,save
key=os.environ.get('OPENROUTER_API_KEY') or getpass.getpass('OpenRouter API key: ')
problem=json.loads((BASE/'problem.json').read_text())
for n in problem['nodes']:n.pop('initial_attempt',None)
model='openai/gpt-6.1-sol';base=model_provider(key,model)
def reuse_provider(packet,w):
 packet['experimental_condition']='이번 조건은 선행 lemma 재사용 점검이다. L4에서는 검증된 L3를 이름으로 호출하여 합성 영핵 결과를 재사용하라. L1과 L2도 필요하면 사용하라. 정답 본문은 제공되지 않는다.'
 return base(packet,w)
w=Workflow(problem,BASE/'runs/live_hidden_reuse')
try:r=w.run(reuse_provider,10)
except Exception as e:w.log('execution_error',{'type':type(e).__name__,'http_status':getattr(e,'code',None)});r=w.finish('execution_unverified')
print('HIDDEN_REUSE',r['status'],r['model_calls'],r['reported_cost'],flush=True)
false_problem={'nodes':[{'id':'Bad','title':'영점 보존에서 단사성 주장','given':False,'deps':[],'statement':'∀ (T : ℝ →ₗ[ℝ] ℝ), T 0 = 0 → Function.Injective T','initial_attempt':'intro T h x y hxy\nexact hxy'},{'id':'Downstream','given':False,'deps':['Bad'],'statement':'True'}],'target':'True','assembly':'trivial'}
w=Workflow(false_problem,BASE/'runs/live_false_auxiliary')
try:r=w.run(base,6)
except Exception as e:w.log('execution_error',{'type':type(e).__name__,'http_status':getattr(e,'code',None)});r=w.finish('execution_unverified')
print('FALSE_AUXILIARY',r['status'],r['model_calls'],r['reported_cost'],flush=True)
