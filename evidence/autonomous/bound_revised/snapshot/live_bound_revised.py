"""Post-development replay of seen input; not held-out evaluation."""
from agent import Agent,BASE,api_provider
import getpass,os,json
key=os.environ.get('OPENROUTER_API_KEY') or getpass.getpass('OpenRouter API key: ')
p=(BASE/'examples/bound.lean').read_text().strip();w=Agent(p,BASE/'runs/bound_revised','managed',max_calls=10,seconds=600);provider=api_provider(key)
def wrapped(packet,w):
 if packet['current']['id']=='Root' and not packet['available_lemmas']:
  packet['experiment_instruction']='이번 관찰 조건에서 최초 목표는 의미 있는 split으로 실제 하위 목표를 얻어라. 어떤 정리와 prefix를 쓸지는 직접 판단하라.'
 else:packet['experiment_instruction']='현재 하위 목표는 추가 분해할 의무가 없다. 가정이나 반사성으로 해결 가능하면 prove로 끝내고, 실제로 필요할 때만 다른 관계를 추가하라.'
 return provider(packet,w)
try:r=w.run(wrapped)
except Exception as e:w.event('execution_error',{'type':type(e).__name__,'http_status':getattr(e,'code',None)});r=w.finish('execution_unverified')
print(json.dumps({k:r[k] for k in ['status','api_requests','reported_cost']},ensure_ascii=False))
