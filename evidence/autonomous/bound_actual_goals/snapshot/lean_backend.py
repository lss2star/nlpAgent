"""선형대수/기초해석학 공통 에이전트. 기본 실행은 정답 없이 시작하며, 통제 실험의 초기 시도는 별도 표시한다."""
from progress_guard import LookupGuard
import argparse
from datetime import datetime, timezone
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import time
import urllib.request

ROOT=Path(__file__).resolve().parent
MATHLIB=Path(os.environ.get('MATHLIB_DIR',str(ROOT/'mathlib'))).resolve()
BIN=Path(os.environ.get('LEAN_BIN_DIR',str(Path.home()/'.elan/toolchains/leanprover--lean4---v4.28.0/bin')))
CONFIG=json.loads((ROOT/'config.json').read_text())
SYSTEM='''Lean 4.28/Mathlib에서 주어진 고정 명제를 증명하는 에이전트다. 한국어로 설명하라.
문제별 정답은 제공되지 않는다. 기존 정리를 직접 적용하는 유효한 짧은 증명도 허용한다.
원래 명제/가정을 변경하거나 sorry, admit, 새 공리, 메타 실행으로 우회하지 말라.
출력은 다음 필드만 갖는 JSON 객체:
action: prove/refute/probe/probe_refute/search/inspect/stop
proof: prove/refute/probe/probe_refute이면 by 다음 본문, 아니면 null
query: search이면 하나의 정확한 부분 문자열, inspect이면 정리의 정확한 이름, 그 외 null
reason: 선택 이유와 진단(한국어)
scheme_ids: 활용한 등록 규칙 ID 배열
citations: [{evidence_id: 관찰 ID, quote: 해당 근거의 정확한 부분 문자열}]
obligations: [{id: 의무 식별자, statement: 필요한 사실, depends_on: 의존 의무 ID 배열}]
expected_progress: 다음 행동으로 기대하는 변화(한국어)
의무는 제안일 뿐이다. 검증됐다고 스스로 선언하지 말라.
현재 가정에서 사실이 안 보인다는 이유로 도출 불가능/거짓이라 단정하지 말라.
실패한 후보와 다른 전략을 검토하라. stop은 현재 탐색으로 미해결이다.
입력 명제의 참/거짓은 알려주지 않는다. prove는 원래 명제 P, refute는 정확한 부정 ¬P의 증명을 제출한다.
refute에서 그럴듯한 반례 설명만으로 완료하지 말고 Lean으로 ¬P를 증명해야 한다.
probe는 P에 대한 부분 증명 전체 prefix를 실행하여 남은 목표와 가정을 얻는다.
probe_refute는 ¬P의 부분 증명 prefix를 실행한다. 다음 probe에도 전체 prefix를 다시 제출한다.
부분 증명에서는 sorry를 쓰지 말고 마지막 미해결 목표를 열린 채 두어라. 호스트가 trace_state를 붙인다.
probe 사용은 선택 사항이다. 단번에 증명할 수 있으면 바로 제출하고 불필요한 단계를 만들지 않는다.
초기에는 조건을 분석하여 증명/반증/부분 관찰/검색 중 하나를 선택한다.
search는 자연어/다중 키워드 검색이 아니라 하나의 문자열 그대로 찾는 로컬 검색이다.
이름을 찾으면 inspect로 Lean #check 결과(전체 타입과 가정)를 확인할 수 있다.
proof에는 바깥쪽 by를 넣지 말라. intro, exact 등 전술로 시작하는 본문만 반환하라.
모든 판단은 실제 진단으로 보완하고, 검색 결과가 없다는 사실을 정리 부재로 해석하지 말라.
'''

def ssl_context():
    cert=Path('/etc/ssl/cert.pem')
    return ssl.create_default_context(cafile=str(cert) if cert.is_file() else None)

def read(path): return json.loads(path.read_text(encoding='utf-8'))
def save(path,obj): path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(text): return hashlib.sha256(text.encode()).hexdigest()

def validate_body(body):
    if not isinstance(body,str) or not body.strip() or len(body)>20000:
        raise ValueError('빈 증명 또는 길이 초과')
    forbidden=r'[#"\x00]|--|/\*|\*/|\b(sorry|admit|import|axiom|unsafe|initialize|run_tac|run_elab|elab|macro|syntax|set_option|theorem|def|opaque|namespace|section|end|attribute|open|include|omit)\b'
    match=re.search(forbidden,body)
    if match:raise ValueError('지원하지 않는 명령 또는 증명 우회: '+repr(match.group(0)))
    if re.match(r'^\s*by\b',body):raise ValueError('바깥쪽 by를 제외한 증명 본문만 필요')
    return body.strip('\n')

def header():
    return ''.join('import '+i+'\n' for i in CONFIG['imports'])+'open scoped Topology\n'

def lean(source,path):
    path.write_text(source,encoding='utf-8')
    start=time.monotonic()
    try:
        p=subprocess.run([str(BIN/'lake'),'env','lean',str(path.resolve())],cwd=MATHLIB,
            capture_output=True,text=True,timeout=45,env={**os.environ,'PATH':str(BIN)+os.pathsep+os.environ.get('PATH','')})
        return {'exit_code':p.returncode,'text':p.stdout+p.stderr,'seconds':time.monotonic()-start,'file':str(path)}
    except (OSError,subprocess.TimeoutExpired) as exc:
        return {'exit_code':None,'text':type(exc).__name__,'seconds':time.monotonic()-start,'file':str(path)}

def observe(task,directory):
    # An intentionally open goal is an observation, not an attempted solution.
    result=lean(header()+'theorem target : '+task['statement']+' := by\n  trace_state\n',directory/'initial_state.lean')
    errors=[s for s in result['text'].splitlines() if 'error:' in s]
    ok=result['exit_code']==1 and bool(errors) and all('unsolved goals' in s for s in errors) and '⊢' in result['text']
    return {**result,'status':'ready_open_goal' if ok else 'unverified','solution_attempt':False}

def diagnostic_category(text):
    if 'unexpected token' in text:return 'syntax'
    if any(x in text.lower() for x in ['type mismatch','synthesize implicit argument','failed to infer','application type mismatch']):return 'type'
    if 'Unknown identifier' in text or 'unknown identifier' in text:return 'lookup'
    if 'unsolved goals' in text:return 'open_goal'
    return 'other'


def check(task,body,directory,label,refute=False,probe=False):
    body=validate_body(body)
    statement='¬ ('+task['statement']+')' if refute else task['statement']
    source=header()+'theorem target : '+statement+' := by\n'+''.join('  '+s+'\n' for s in body.splitlines())+('  try trace_state\n' if probe else '')+'\n#print axioms target\n'
    result=lean(source,directory/(label+'.lean'))
    d=result['text']; m=re.search(r"'target' depends on axioms: \[([^]]*)\]",d)
    if result['exit_code'] is None or 'unknown module prefix' in d or 'object file' in d and 'does not exist' in d:status='unverified'
    elif result['exit_code']!=0:status='candidate_failed'
    elif 'sorryAx' in d:status='incomplete'
    elif "'target' does not depend on any axioms" in d:status='verified'
    elif m and {x.strip() for x in m[1].split(',') if x.strip()} <= {'propext','Quot.sound','Classical.choice'}:status='verified'
    else:status='unverified'
    errors=[line for line in d.splitlines() if 'error:' in line]
    if probe and status=='candidate_failed' and errors and all('unsolved goals' in line for line in errors) and '⊢' in d:status='partial_open'
    return {**result,'status':status,'polarity':'negation' if refute else 'original','probe':probe,'checked_statement':statement,'source_sha256':sha(source),'diagnostic_category': diagnostic_category(d)}

def search(query):
    if not isinstance(query,str) or not query.strip() or len(query)>120:raise ValueError('검색어 형식 오류')
    # Literal search of local source, bounded output. Not a semantic search engine.
    p=subprocess.Popen(['rg','-n','-F','--',query,str(MATHLIB/'Mathlib')],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    rows=[]
    try:
        for line in p.stdout:
            rows.append(line.rstrip())
            if len(rows)>=12:break
    finally:
        p.terminate();p.communicate(timeout=5)
    return {'query':query,'text':'\n'.join(rows) if rows else '검색 결과 없음','commit':CONFIG['mathlib_commit']}

def valid_declaration_name(name):
    # Restricted plain Lean identifiers; Unicode letters/digits (including subscripts)
    # are allowed, but whitespace, quotes-as-commands and command punctuation are not.
    if not isinstance(name,str) or not name or len(name)>120:return False
    parts=name.split('.')
    return all(part and (part[0].isalpha() or part[0]=='_') and
               all(c.isalnum() or c in "_'" for c in part) for part in parts)


def inspect_declaration(name,directory,label):
    if not valid_declaration_name(name):
        raise ValueError('inspect에는 정확한 선언 이름 하나만 필요')
    result=lean(header()+'#check '+name+'\n',directory/(label+'.lean'))
    return {**result,'name':name,'kind':'lean_declaration',
            'status':'declaration_checked' if result['exit_code']==0 else 'lookup_failed',
            'commit':CONFIG['mathlib_commit']}


def validate_response(answer,rules,evidence,require_citation):
    required={'action','proof','query','reason','scheme_ids','citations','obligations','expected_progress'}
    if not isinstance(answer,dict) or set(answer)!=required:raise ValueError('응답 스키마 불일치')
    if answer['action'] not in {'prove','refute','probe','probe_refute','search','inspect','stop'}:raise ValueError('알 수 없는 행동')
    for field in ('reason','expected_progress'):
        s=answer[field]
        if not isinstance(s,str) or not re.search('[가-힣]',s) or re.search('[\u3040-\u30ff\u4e00-\u9fff]',s):raise ValueError('한국어 설명 필요: '+field)
    if not isinstance(answer['scheme_ids'],list) or any(not isinstance(x,str) or x not in {r['id'] for r in rules} for x in answer['scheme_ids']):raise ValueError('등록되지 않은 전략')
    citations=answer['citations']
    if not isinstance(citations,list) or require_citation and not citations:raise ValueError('관찰 근거 인용 필요')
    for c in citations:
        if not isinstance(c,dict) or set(c)!={'evidence_id','quote'}:raise ValueError('인용 형식 오류')
        if not isinstance(c['evidence_id'],str) or c['evidence_id'] not in evidence:raise ValueError('존재하지 않는 근거')
        if not isinstance(c['quote'],str) or not c['quote'].strip() or c['quote'] not in evidence[c['evidence_id']]['text']:raise ValueError('원문에 없는 인용')
    obligations=answer['obligations']
    if not isinstance(obligations,list):raise ValueError('의무 목록 필요')
    ids=[]
    for o in obligations:
        if not isinstance(o,dict) or set(o)!={'id','statement','depends_on'}:raise ValueError('의무 형식 오류')
        if not isinstance(o['id'],str) or not o['id'] or not isinstance(o['statement'],str) or not o['statement'].strip():raise ValueError('빈 의무')
        if not isinstance(o['depends_on'],list) or not all(isinstance(x,str) for x in o['depends_on']):raise ValueError('의무 의존성 형식 오류')
        ids.append(o['id'])
    if len(ids)!=len(set(ids)):raise ValueError('중복 의무 ID')
    graph={o['id']:o['depends_on'] for o in obligations}
    def visit(i,path):
        if i not in graph:raise ValueError('없는 의무를 참조')
        if i in path:raise ValueError('의무 순환 의존')
        for dep in graph[i]:visit(dep,path|{i})
    for i in graph:visit(i,set())
    if answer['action'] in {'prove','refute','probe','probe_refute'}:
        validate_body(answer['proof'])
        if answer['query'] is not None:raise ValueError('증명/관찰 행동에는 query=null')
    elif answer['action'] in {'search','inspect'}:
        if answer['proof'] is not None or not isinstance(answer['query'],str) or not answer['query'].strip() or len(answer['query'])>120:raise ValueError('검색 필드 오류')
        if answer['action']=='inspect' and not valid_declaration_name(answer['query']):raise ValueError('inspect는 정확한 선언 이름 하나만 허용')
    elif answer['proof'] is not None or answer['query'] is not None:raise ValueError('stop 필드 오류')
    return answer

def validate_feedback(answer, evidence, latest_id):
    """Require an exact quote from the most recent observation, not an old goal.
    This checks provenance/recency only, never the semantics of the critique.
    """
    if latest_id and not any(c['evidence_id']==latest_id for c in answer['citations']):
        raise ValueError('직전 실행 근거 '+latest_id+'를 인용하고 다음 행동의 이유를 설명해야 함')


def validate_seed(task, seed):
    """A controlled starting attempt must be bound to the unchanged problem."""
    if seed.get('task_id') != task['id'] or seed.get('statement_sha256') != sha(task['statement']):
        raise ValueError('초기 시도와 문제 선언이 일치하지 않음')
    validate_body(seed.get('proof'))
    if seed.get('proof_sha256') != sha(seed['proof']):
        raise ValueError('초기 시도 해시 불일치')
    if seed.get('polarity') not in {'original','negation'}:
        raise ValueError('초기 시도의 증명 방향 오류')
    return seed


def call_model(key,model,context):
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(context,ensure_ascii=False)}]
    payload={'model':model,'messages':messages,'max_tokens':3000,'response_format':{'type':'json_object'},'provider':{'allow_fallbacks':False}}
    request=urllib.request.Request('https://openrouter.ai/api/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    ctx=ssl_context() if Path('/etc/ssl/cert.pem').exists() else ssl.create_default_context()
    with urllib.request.urlopen(request,timeout=90,context=ctx) as response:raw=json.load(response)
    choice=raw['choices'][0]
    try:answer=json.loads(choice['message']['content']) if choice.get('finish_reason')=='stop' else None
    except (ValueError,TypeError):answer=None
    return answer,{'messages':messages,'response':raw}

def run(task,args,key,folder):
    folder.mkdir()
    def log(action,data):
        with (folder/'trace.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'action':action,'data':data},ensure_ascii=False)+'\n')
    state=observe(task,folder);log('observe',state)
    evidence={'state_0':{'text':state['text'],'kind':'lean_state'},'problem':{'text':task['statement'],'kind':'fixed_statement'}}
    rules=[r for r in read(ROOT/'schemes.json') if r['domain'] in {'common',task['domain']}] if args.policy in {'schemes','grounded'} else []
    seen=set();lookup_guard=LookupGuard();history=[];last=None;calls=0;attempts=0;probes=0;status='unverified';reason='environment_or_statement_check'
    if state['status']=='ready_open_goal':status='ready';reason='preflight_only'
    if args.preflight or status!='ready':
        summary={'task':task['id'],'status':status,'reason':reason,'llm_calls':0,'proof_attempts':0,'probes':0};save(folder/'summary.json',summary);return summary
    latest_id=None; checkpoint_seen=False
    seed=getattr(args,'seed_data',None)
    if seed is not None:
        validate_seed(task,seed)
        last=seed['proof']
        result=check(task,last,folder,'seed_probe',refute=seed['polarity']=='negation',probe=True)
        if result['status'] not in {'partial_open','candidate_failed'}:
            raise ValueError('통제 실험 초기 상태는 열린 목표 또는 실제 후보 오류여야 함')
        latest_id='seed_verification';evidence[latest_id]=result
        log('seed',{'source':seed['source'],'proof':last,'proof_sha256':seed['proof_sha256'],
                    'statement_sha256':seed['statement_sha256'],'experimenter_supplied':seed['source'] != 'model generated initial proof'})
        log('seed_verify',{'id':latest_id,**result})
        history.append({'action':'supplied_initial_attempt','result':result['status'],'evidence_id':latest_id})
        checkpoint_seen=True
    deadline=time.monotonic()+args.max_seconds
    while calls<args.max_calls and time.monotonic()<deadline:
        context={'policy':args.policy,'task':task,'evidence':evidence,'schemes':rules,'previous_proof':last,'history':history,
          'instruction': '증명 후보와 실제 오류를 이용해 다음 행동을 선택하라.' if args.policy=='baseline' else '이전 시도의 타당성과 다음 전략을 비평하라. 근거와 의무를 구분하라.',
          'citation_required':args.policy=='grounded','library_commit':CONFIG['mathlib_commit'],
          'latest_feedback_id':latest_id,
          'execution_mode':getattr(args,'mode','direct'),
          'initial_attempt_supplied':seed is not None,
          'checkpoint_instruction':('이번 조건은 단계별 관찰 실험이다. 첫 완성 증명 전에 핵심 중간 사실을 하나 이상 증명하는 의미 있는 probe/probe_refute를 제출하라. 단순 intro만으로 관찰을 채우지 말라. 열린 목표를 실제로 확인한 후 다음 행동을 선택하라. 이는 자율 선택 실험과 별도 조건이다.' if getattr(args,'mode','direct')=='checkpoint' and not checkpoint_seen else '필요한 도구를 선택하라.'),
          'feedback_instruction':'직전 실행 근거 ID가 있다면 그 원문을 인용하고 남은 조건 또는 실패 원인이 다음 선택에 어떻게 연결되는지 설명하라.'}
        calls+=1
        try:answer,raw=call_model(key,args.model,context);log('model_response',raw)
        except Exception as exc:
            log('api_error',{'type':type(exc).__name__,'http_status':getattr(exc,'code',None)});status='unverified';reason='api_error';break
        try:
            answer=validate_response(answer,rules,evidence,args.policy=='grounded')
            if args.policy=='grounded':validate_feedback(answer,evidence,latest_id)
            if getattr(args,'mode','direct')=='checkpoint' and not checkpoint_seen and answer['action'] in {'prove','refute'}:
                raise ValueError('단계별 관찰 조건: 완성 증명 전에 probe 또는 probe_refute 필요')
        except ValueError as exc:
            history.append({'rejected':str(exc)});log('response_rejected',history[-1]);continue
        log('decision',answer)
        if not lookup_guard.reserve(answer['action'],answer['query']):
            history.append({'rejected':'동일 조회를 이미 실행함. 기존 결과를 사용하거나 다른 전략을 선택해야 함','action':answer['action'],'query':answer['query']});log('no_progress_lookup',history[-1]);continue
        # An obligation graph is proposed, not formally proven by its presence.
        save(folder/'latest_obligations.json',{'status':'proposed_unverified','items':answer['obligations']})
        if answer['action']=='stop':status='unresolved';reason='model_stopped_search';break
        if answer['action']=='inspect':
            result=inspect_declaration(answer['query'],folder,f'declaration_{calls}');eid=f'declaration_{calls}';evidence[eid]=result;log('inspect',{'id':eid,**result});history.append({'action':'inspect','evidence_id':eid});continue
        if answer['action']=='search':
            result=search(answer['query']);eid=f'library_{calls}';evidence[eid]=result;log('search',{'id':eid,**result});history.append({'action':'search','evidence_id':eid});continue
        proof=answer['proof'];action=answer['action'];digest=sha(action+'\n'+proof)
        if digest in seen:
            history.append({'rejected':'동일 후보 반복: 다른 전략 또는 검색 필요'});log('repeat',history[-1]);continue
        seen.add(digest)
        is_probe=action in {'probe','probe_refute'};is_refute=action in {'refute','probe_refute'}
        if is_probe:probes+=1
        else:attempts+=1
        log('candidate',{'before':last,'after':proof,'statement_sha256':sha(task['statement']),'action':action})
        last=proof;result=check(task,proof,folder,f'call_{calls}_{action}',refute=is_refute,probe=is_probe)
        eid=f'verification_{calls}';latest_id=eid;evidence[eid]=result;
        if is_probe:checkpoint_seen=True
        log('verify',{'id':eid,**result})
        history.append({'action':action,'result':result['status'],'reason':answer['reason'],'evidence_id':eid})
        if result['status']=='verified':
            status='refuted' if is_refute else 'verified';reason='lean_checked_negation' if is_refute else 'lean_checked';break
        if result['status'] in {'unverified','incomplete'}:status='unverified';reason=result['status'];break
    else:status='unresolved';reason='resource_limit_not_impossibility'
    summary={'task':task['id'],'policy':args.policy,'mode':getattr(args,'mode','direct'),'status':status,'reason':reason,'llm_calls':calls,'proof_attempts':attempts,'probes':probes,'seed_supplied':seed is not None,'final_proof':last,'critique_semantics':'not_automatically_verified'}
    save(folder/'summary.json',summary);log('finish',summary);return summary

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--preflight',action='store_true',help='문제 선언과 Lean 상태만 확인; API 호출 없음')
    p.add_argument('--ids',nargs='+')
    p.add_argument('--policy',choices=['baseline','free','schemes','grounded'],default='grounded')
    p.add_argument('--model')
    p.add_argument('--mode',choices=['direct','checkpoint'],default='direct',help='checkpoint는 중간 관찰을 요구하는 별도 실험 조건')
    p.add_argument('--ask-key',action='store_true')
    p.add_argument('--max-calls',type=int,default=6)
    p.add_argument('--max-seconds',type=int,default=600)
    args=p.parse_args()
    if args.max_calls<1 or args.max_seconds<1:p.error('운영 한도는 양수여야 함')
    tasks=read(ROOT/'tasks.json')
    if args.ids:
        unknown=set(args.ids)-{t['id'] for t in tasks}
        if unknown:p.error('알 수 없는 문제 ID: '+str(unknown))
        tasks=[t for t in tasks if t['id'] in args.ids]
    key=None
    if not args.preflight:
        if not args.model:p.error('실제 실행에는 --model 필요. 환경 점검은 --preflight')
        key=getpass.getpass('OpenRouter API key: ') if args.ask_key else os.environ.get('OPENROUTER_API_KEY')
        if not key:p.error('--ask-key 또는 OPENROUTER_API_KEY 필요')
    actual=subprocess.run(['git','rev-parse','HEAD'],cwd=MATHLIB,capture_output=True,text=True).stdout.strip()
    if actual!=CONFIG['mathlib_commit']:p.error('Mathlib commit 불일치')
    folder=ROOT/'runs'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');folder.mkdir(parents=True)
    files=['agent.py','tasks.json','schemes.json','config.json']
    snapshot=folder/'snapshot';snapshot.mkdir()
    for name in files:(snapshot/name).write_bytes((ROOT/name).read_bytes())
    save(folder/'manifest.json',{'arguments':vars(args),'mathlib_commit':actual,'files':{n:sha((ROOT/n).read_text()) for n in files}})
    results=[run(t,args,key,folder/t['id']) for t in tasks]
    save(folder/'summary.json',results)
    print(json.dumps({'run':str(folder),'results':results},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
