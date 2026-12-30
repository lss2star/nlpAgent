"""Statement-only small development trials; no reference proof or initial lemma list."""
from agent import Agent,BASE,api_provider
import getpass,os,json
key=os.environ.get('OPENROUTER_API_KEY') or getpass.getpass('OpenRouter API key: ')
provider=api_provider(key)
cases=[('composition_free','composition.lean','free',None),('composition_managed','composition.lean','managed',None),('bound_actual_goals','bound.lean','managed','이번 관찰 조건에서는 split을 사용해 정리를 적용한 뒤 Lean이 남긴 실제 목표를 별도 의무로 해결하라. prefix와 정리 선택은 직접 판단하라. 이는 split 경로 점검 조건이다.')]
results=[]
for name,file,condition,instruction in cases:
 statement=(BASE/'examples'/file).read_text().strip();w=Agent(statement,BASE/'runs'/name,condition,max_calls=14,seconds=900)
 def wrapped(packet,agent):
  if instruction:packet['experiment_instruction']=instruction
  return provider(packet,agent)
 try:r=w.run(wrapped)
 except Exception as e:
  w.event('execution_error',{'type':type(e).__name__,'http_status':getattr(e,'code',None),'message':str(e)[:500] if not getattr(e,'code',None) else 'HTTP failure'});r=w.finish('execution_unverified')
 results.append({'name':name,'status':r['status'],'requests':r['api_requests'],'reported_cost':r['reported_cost'],'nodes':len(r['nodes'])});print(json.dumps(results[-1],ensure_ascii=False),flush=True)
 (BASE/'LIVE_RESULTS.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
