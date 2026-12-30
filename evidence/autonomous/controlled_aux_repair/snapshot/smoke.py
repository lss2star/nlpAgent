from agent import Agent,BASE
p='∀ (a b c : ℝ), a ≤ b → b ≤ c → a ≤ c'
w=Agent(p,BASE/'runs/smoke_split_v4',max_calls=8)
count={}
def answer(packet,w):
 i=packet['current']['id'];count[i]=count.get(i,0)+1
 a={'action':'prove','proof':None,'statement':None,'query':None,'reason':'실제 목표를 나누고 검증된 관계를 연결한다.','criterion_id':'BOUND_CHAIN','expected_change':'하위 목표를 해결하고 원래 증명을 완성한다.','evidence_source':'none','evidence_quote':''}
 if i=='Root':a.update(action='split',proof='intro a b c h1 h2\napply le_trans h1')
 else:a['proof']='intro a b c h1 h2\nexact h2'
 return a
r=w.run(answer);print(r['status']);assert r['status']=='verified',r
