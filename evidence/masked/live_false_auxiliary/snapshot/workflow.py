"""Dependency-managed closed Lean obligations. Fixed developer DAG, not automatic theorem decomposition."""
import json,re,hashlib,os,sys,getpass,argparse,time,urllib.request,urllib.error
from pathlib import Path
import lean_backend as lean
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
lean.MATHLIB=Path(os.environ.get('MATHLIB_DIR',str(BASE.parents[1]/'outputs/undergrad_meta_agent_v1/mathlib')))

def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2))
def block(name,statement,proof):return 'theorem '+name+' : '+statement+' := by\n'+''.join('  '+s+'\n' for s in proof.splitlines())+'\n'

class Graph:
 def __init__(self,nodes):
  self.nodes={n['id']:{**n,'status':'pending'} for n in nodes}
  if len(self.nodes)!=len(nodes):raise ValueError('duplicate node')
  self.validate()
 def validate(self):
  visiting=set();done=set()
  def visit(i):
   if i in visiting:raise ValueError('circular dependency')
   if i in done:return
   if i not in self.nodes:raise ValueError('unknown dependency')
   visiting.add(i)
   for d in self.nodes[i]['deps']:visit(d)
   visiting.remove(i);done.add(i)
  for i in self.nodes:visit(i)
 def ready(self):return [n for n in self.nodes.values() if n['status']=='pending' and all(self.nodes[d]['status']=='verified' for d in n['deps'])]
 def dependencies(self,i):
  result=[]
  def visit(j):
   for k in self.nodes[j]['deps']:
    visit(k)
    if k not in result:result.append(k)
  visit(i);return result
 def add(self,parent,child):
  if not re.fullmatch(r'[A-Z][A-Za-z0-9_]*',child['id']) or child['id'] in self.nodes:raise ValueError('invalid new obligation ID')
  if child['statement'].strip()==self.nodes[parent]['statement'].strip():raise ValueError('same obligation cannot discharge itself')
  if any(d not in self.nodes for d in child['deps']):raise ValueError('unknown dependency')
  old=list(self.nodes[parent]['deps']);self.nodes[child['id']]={**child,'status':'pending','given':False}
  self.nodes[parent]['deps'].append(child['id'])
  try:self.validate()
  except Exception:
   del self.nodes[child['id']];self.nodes[parent]['deps']=old;raise

def verdict(v):
 d=v['text'];m=re.search(r"'current_goal' depends on axioms: \[([^]]*)\]",d)
 if v['exit_code'] is None:return 'unverified'
 if v['exit_code']!=0:return 'candidate_failed'
 if 'sorryAx' in d:return 'incomplete'
 if "'current_goal' does not depend on any axioms" in d or m and set(x.strip() for x in m[1].split(','))<={'propext','Quot.sound','Classical.choice'}:return 'verified'
 return 'unverified'

class Workflow:
 def __init__(self,problem,folder):
  self.problem=problem;self.graph=Graph(problem['nodes']);self.folder=Path(folder);self.folder.mkdir(parents=True,exist_ok=True)
  self.proofs={};self.attempts={};self.model_calls=0;self.tokens=0;self.cost=0.;self.cost_missing=0;self.tools=0
 def log(self,kind,data):
  with (self.folder/'trace.jsonl').open('a') as f:f.write(json.dumps({'kind':kind,'data':data},ensure_ascii=False)+'\n')
  save(self.folder/'state.json',{'nodes':self.graph.nodes,'verified_ids':list(self.proofs)})
 def source(self,i,proof,refute=False):
  src=lean.header()
  for d in self.graph.dependencies(i):
   if d not in self.proofs:raise ValueError('unverified dependency')
   n=self.graph.nodes[d];src+=block(d,n['statement'],self.proofs[d])
  statement=self.graph.nodes[i]['statement'];statement='¬ ('+statement+')' if refute else statement
  return src+block('current_goal',statement,proof)+'#print axioms current_goal\n'
 def check(self,i,proof,label,refute=False):
  proof=lean.validate_body(proof);src=self.source(i,proof,refute)
  self.log('lean_request',{'node':i,'proof':proof,'dependencies':self.graph.dependencies(i),'refute':refute})
  v=lean.lean(src,self.folder/(label+'.lean'));v.update(status=verdict(v),source_sha256=sha(src),checked_statement=self.graph.nodes[i]['statement'],refute=refute)
  self.log('lean_result',{'node':i,**v});return v
 def accept(self,i,proof,v):
  if v['status']!='verified' or v.get('refute'):raise ValueError('only verified positive obligation can become dependency')
  self.graph.nodes[i]['status']='verified';self.proofs[i]=proof
  self.log('obligation_completed',{'node':i,'source_sha256':v['source_sha256'],'available_to_dependents':True})
 def run(self,provider,max_calls=12):
  # Given results are rechecked; they are never injected as axioms.
  for n in list(self.graph.nodes.values()):
   if n.get('given'):
    v=self.check(n['id'],n['proof'],n['id']+'_given')
    if v['status']!='verified':return self.finish('setup_unverified')
    self.accept(n['id'],n['proof'],v)
  while self.graph.ready():
   n=self.graph.ready()[0];i=n['id'];history=[];seen=set();state_counts={};stop=False
   if n.get('initial_attempt'):
    body=n['initial_attempt'];v=self.check(i,body,i+'_seed');history.append({'proof':body,'result':v,'origin':'developer_supplied_wrong_attempt'})
    seen.add(sha(body));self.log('seed_failure',{'node':i,'status':v['status']})
    if v['status']=='verified':self.accept(i,body,v);continue
   while self.model_calls<max_calls:
    packet={'node':{k:v for k,v in n.items() if k not in {'proof','initial_attempt'}},'verified_dependencies':[{'id':d,'statement':self.graph.nodes[d]['statement'],'proof':self.proofs[d]} for d in self.graph.dependencies(i)],'history':history,'criteria':CRITERIA,'graph':[{k:v for k,v in x.items() if k not in {'proof','initial_attempt'}} for x in self.graph.nodes.values()]}
    answer=provider(packet,self);self.model_calls+=1;self.log('decision',{'node':i,'answer':answer})
    try:
     action=answer['action'];reason=answer['reason']
     if answer.get('rule_id') not in {c['id'] for c in CRITERIA}:raise ValueError('unregistered criterion')
     quote=answer.get('evidence_quote','')
     diagnostic='\n'.join(str(x.get('result',{}).get('text','')) for x in history)
     if not isinstance(quote,str) or quote and quote not in diagnostic:raise ValueError('invented diagnostic citation')
     if not isinstance(answer.get('expected_change'),str) or not re.search('[가-힣]',answer['expected_change']):raise ValueError('expected change required in Korean')
     if not isinstance(reason,str) or not re.search('[가-힣]',reason):raise ValueError('Korean reason required')
     if action=='stop':n['status']='needs_investigation';self.log('stop',{'node':i,'reason':reason});stop=True;break
     if action=='add_obligation':
      child=answer['obligation'];lean.validate_body(child['statement']);self.graph.add(i,child);self.log('decomposition',{'parent':i,'child':child,'reason':reason});break
     if action in {'search','inspect'}:
      query=answer['query'];signature=sha(action+query)
      if signature in seen:raise ValueError('identical lookup blocked; use existing result or change strategy')
      seen.add(signature);self.tools+=1
      if self.tools>12:raise ValueError('tool resource limit; not impossibility')
      v=lean.search(query) if action=='search' else lean.inspect_declaration(query,self.folder,'inspect_'+str(self.model_calls))
      self.log('tool_result',{'node':i,'action':action,'query':query,'result':v});history.append({'action':action,'query':query,'result':v});continue
     if action not in {'prove','refute'}:raise ValueError('unsupported action')
     body=answer['proof'];digest=sha(action+'\n'+body)
     # Seed hashes use both forms so an identical supplied failure is blocked as well.
     if digest in seen or sha(body) in seen:raise ValueError('identical candidate blocked; explain changed mathematical approach')
     seen.add(digest);v=self.check(i,body,i+'_attempt_'+str(self.model_calls),refute=action=='refute')
     history.append({'answer':answer,'result':v})
     if v['status']=='verified':
      if action=='prove':self.accept(i,body,v)
      else:n['status']='refuted';self.log('obligation_refuted',{'node':i,'original_target_refuted':False})
      break
     # Keep exact diagnostic equality only; this is not semantic goal equivalence.
     normalized=re.sub(r'[^\s]*\.lean:\d+:\d+:','FILE:',v['text']);sig=sha(normalized)
     state_counts[sig]=state_counts.get(sig,0)+1
     if state_counts[sig]>=2:
      history.append({'criterion':'same_diagnostic_repeated','required_change':'다른 전술 이름만 시도하지 말고 전제·분해·중간 관계를 재검토','impossibility':False});self.log('stagnation',history[-1])
     if v['status'] in {'unverified','incomplete'}:n['status']='unverified';break
    except (KeyError,TypeError,ValueError) as exc:
     history.append({'host_rejection':str(exc)});self.log('rejected',{'node':i,'reason':str(exc)})
   if self.model_calls>=max_calls and n['status']=='pending':n['status']='budget_exhausted';self.log('budget_stop',{'node':i,'impossibility':False})
   self.attempts[i]=history
   if stop:continue
  if all(n['status']=='verified' for n in self.graph.nodes.values()):
   source=lean.header()+''.join(block(i,self.graph.nodes[i]['statement'],self.proofs[i]) for i in self.proofs)+block('current_goal',self.problem['target'],self.problem['assembly'])+'#print axioms current_goal\n'
   v=lean.lean(source,self.folder/'assembled.lean');v['status']=verdict(v);self.log('assembly_result',v);return self.finish(v['status'])
  for n in self.graph.nodes.values():
   if n['status']=='pending':n['status']='blocked_by_dependencies'
  return self.finish('unresolved')
 def finish(self,status):
  row={'status':status,'nodes':self.graph.nodes,'model_calls':self.model_calls,'tokens':self.tokens,'reported_cost':self.cost,'missing_costs':self.cost_missing,'final_goal_requires_assembly':True,'automatic_initial_decomposition':False,'mathlib':str(lean.MATHLIB),'lean_version':lean.CONFIG['lean_version']}
  save(self.folder/'summary.json',row);self.log('finish',{'status':status});return row

CRITERIA=[
 {'id':'LINEAR_DIFFERENCE','basis':'선형성','check':'함수값 등식에서 차의 상이 0임을 보이려면 차 보존을 확인','action':'현재 타입에 맞는 선형사상의 차 보존을 조회·적용'},
 {'id':'ZERO_KERNEL_CHAIN','basis':'합성의 영핵 조건','check':'S(Tv)=0에서 먼저 S의 영핵 조건으로 Tv=0, 다음 T의 영핵 조건으로 v=0','forbidden':'S(Tv)=0을 T v=0 전제에 바로 넣지 않음'},
 {'id':'INJECTIVITY_BRIDGE','basis':'자명한 영핵과 단사성','check':'x-y의 상이 0임을 보인 후 영핵 조건과 차가 0인 등식으로 연결'},
 {'id':'NO_PROGRESS','basis':'탐색 상태와 의존관계','check':'동일 후보·조회 반복을 거부하고 동일 진단 재발 시 접근 변경을 요구; 순환 의무 추가 거부','limits':'완전한 의미 동치·불가능성 판정이 아님'}]
SYSTEM='''당신은 Lean lemma 작업을 수행하는 에이전트다. 현재 명제와 실제 오류, 검증된 선행 lemma, 분야별 점검 기준을 받는다.
원래 명제나 가정을 바꾸거나 sorry/admit/공리/메타 실행을 사용하지 말라. 기존 library 정리 사용은 허용되지만 숨긴 참고 정답은 제공되지 않는다.
각 응답은 JSON: action(prove/refute/search/inspect/add_obligation/stop), reason(한국어), rule_id(기준ID), evidence_quote(직전 실제 오류의 정확한 일부 또는 빈문자열), expected_change(한국어), proof(증명 본문 또는 null), query(문자열 또는 null), obligation(null 또는 {id,title,statement:닫힌 Lean Prop,deps:기존 의무 ID 배열}).
prove/refute는 현재 명제 또는 정확한 부정의 전체 본문이다. 모든 의무는 닫힌 명제이며 local 가정을 임의로 추가하면 안 된다.
검증된 선행 lemma는 이름으로 재사용할 수 있다. 후속 의무나 미검증 의무를 사용하면 안 된다. 막힌 경우 더 작은 닫힌 보조 의무를 제안할 수 있다.
Lean 실패만으로 거짓을 선언하지 말라. 같은 실패를 반복할 때 필요한 관계·전제를 점검하고 접근을 바꾸라. 성공을 강제하지 말고 남은 장애를 설명해 stop할 수 있다.'''

def model_provider(key,model):
 def call(packet,w):
  messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(packet,ensure_ascii=False)}];w.log('model_request',{'model':model,'messages':messages})
  payload={'model':model,'messages':messages,'max_tokens':2200,'response_format':{'type':'json_object'},'provider':{'allow_fallbacks':False}}
  req=urllib.request.Request('https://openrouter.ai/api/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=75,context=lean.ssl_context()) as r:raw=json.load(r)
  w.log('model_response',raw);u=raw.get('usage',{});w.tokens+=u.get('total_tokens',0)
  if u.get('cost') is None:w.cost_missing+=1
  else:w.cost+=u['cost']
  if raw['choices'][0].get('finish_reason')!='stop':raise ValueError('model output incomplete')
  return json.loads(raw['choices'][0]['message']['content'])
 return call

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--max-calls',type=int,default=12);p.add_argument('--model',default='openai/gpt-6.1-sol');a=p.parse_args()
 problem=json.loads((BASE/'problem.json').read_text());w=Workflow(problem,a.output)
 key=os.environ.get('OPENROUTER_API_KEY') or getpass.getpass('OpenRouter API key: ')
 try:r=w.run(model_provider(key,a.model),a.max_calls)
 except Exception as exc:w.log('execution_error',{'type':type(exc).__name__,'http_status':getattr(exc,'code',None)});r=w.finish('execution_unverified')
 print(json.dumps({k:r[k] for k in ['status','model_calls','tokens','reported_cost']},ensure_ascii=False))
