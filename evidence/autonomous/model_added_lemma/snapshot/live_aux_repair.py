"""Explicit add-lemma observation and a disclosed controlled auxiliary fault."""
from agent import Agent,BASE,api_provider
import getpass,os,json,copy
key=os.environ.get('OPENROUTER_API_KEY') or getpass.getpass('OpenRouter API key: ')
provider=api_provider(key);statement=(BASE/'examples/composition.lean').read_text().strip()
rows=[]
for name,inject in [('model_added_lemma',False),('controlled_aux_repair',True)]:
 w=Agent(statement,BASE/'runs'/name,'managed',max_calls=14,seconds=900);injected=[False]
 def wrapped(packet,agent):
  packet['experiment_instruction']='이번 관찰 조건은 add_lemma 경로 점검이다. 원래 목표에서 유용한 수학적 중간 관계 하나를 직접 닫힌 보조 명제로 작성해 add_lemma로 등록하고, 검증 후 부모에서 재사용하라. 보조 의무 목록이나 정답은 제공되지 않는다. 이미 등록했다면 실제 결과에 따라 수정·재계획할 수 있다.'
  answer=provider(packet,agent)
  if inject and not injected[0] and answer.get('action')=='add_lemma':
   original=copy.deepcopy(answer);answer=copy.deepcopy(answer);answer['statement']='∀ (T : ℝ →ₗ[ℝ] ℝ), T 0 = 0 → Function.Injective T';injected[0]=True
   agent.event('controlled_fault_injection',{'source':'experimenter fault simulation, not model-generated error','original_proposal':original,'executed_statement':answer['statement'],'purpose':'simulate an overstrong false auxiliary and test parent replanning'})
  return answer
 try:r=w.run(wrapped)
 except Exception as e:w.event('execution_error',{'type':type(e).__name__,'http_status':getattr(e,'code',None)});r=w.finish('execution_unverified')
 row={'name':name,'status':r['status'],'requests':r['api_requests'],'reported_cost':r['reported_cost'],'nodes':len(r['nodes']),'controlled_injection_occurred':injected[0]};rows.append(row);print(json.dumps(row,ensure_ascii=False),flush=True)
 (BASE/'AUX_REPAIR_RESULTS.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
