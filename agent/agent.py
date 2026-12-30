"""Statement-only agent with actual Lean goal capture and dynamic auxiliary tasks."""
import argparse, getpass, hashlib, json, os, re, shutil, subprocess, time, urllib.request
from pathlib import Path
import lean_backend as backend
ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
MATHLIB = Path(os.environ.get('MATHLIB_DIR', str(BASE / 'vendor' / 'mathlib'))).resolve()

def sha(x):
    """소스·후보의 동일성 추적을 위한 SHA-256을 계산한다. 수학적 동치 판정이 아니다."""
    return hashlib.sha256(x.encode()).hexdigest()

def save(p, x):
    """읽을 수 있는 UTF-8 JSON으로 실행 자료를 보존한다."""
    p.write_text(json.dumps(x, ensure_ascii=False, indent=2))

def body(code):
    """증명 본문을 theorem의 by 블록에 맞춰 들여쓴다."""
    return ''.join(('  ' + x + '\n' for x in code.splitlines()))

def certified(text, name):
    """지정한 선언 이름의 공리 의존을 검사한다. 다른 선언의 성공이나 sorryAx를 인증으로 인정하지 않는다."""
    if "'" + name + "' does not depend on any axioms" in text:
        return True
    m = re.search("'" + re.escape(name) + "' depends on axioms: \\[([^]]*)\\]", text)
    return bool(m) and set((x.strip() for x in m[1].split(',') if x.strip())) <= {'propext', 'Classical.choice', 'Quot.sound'}

def validate(code):
    """모델 코드의 금지 구문과 호스트 전용 계측 전술을 거부한다. 수학적 정확성은 이후 Lean이 검사한다."""
    backend.validate_body(code)
    if re.search('\\b(export_workflow_goals|use_workflow_proof|compare_workflow_props)\\b', code):
        raise ValueError('host instrumentation cannot be used by model')
    return code.strip()
CRITERIA = [{'id': 'PREMISES', 'basis': '정리의 함의 전제를 실제 가정과 비교', 'check': '정리 타입 조회와 현재 목표에 적용한 실제 하위 목표로 전제 확인'}, {'id': 'LINEAR_KERNEL', 'basis': '선형성과 영핵 조건', 'check': '함수값 등식에서 차의 상을 0으로 만든 뒤 해당 사상의 영핵 조건을 적용'}, {'id': 'COMPOSITION', 'basis': '합성 함수에 적용되는 조건의 순서', 'check': 'S(Tv)=0에는 S의 영핵 조건을 먼저 적용하고 T의 조건을 이어 적용'}, {'id': 'BOUND_CHAIN', 'basis': '순서의 추이성', 'check': '현재 경계와 목표 사이의 연결 및 부호 조건 확인'}, {'id': 'CLOSE_TRIVIAL', 'basis': '반사성 및 가정 사용', 'check': '남은 목표가 등식·순서의 반사성 또는 현재 가정과 일치하면 추가 분해 대신 직접 증명'}, {'id': 'STRATEGY', 'basis': '보조 명제의 충분성과 진행 상태', 'check': '너무 강한 의무·같은 상태·반복된 오류를 점검하고 부모 목표의 다른 접근 선택'}]
SYSTEM = '당신은 Lean4.28/Mathlib 증명 에이전트다. 입력 명제와 실제 Lean 관찰을 받고, 필요한 lemma를 스스로 제안한다. 문제별 정답·보조 lemma 목록·잘못된 시작 코드는 제공되지 않는다. 별도 학습은 하지 않았다.\n응답 JSON 필드: action(prove/refute/split/add_lemma/search/inspect/stop), proof(본문 또는 null), statement(add_lemma일 때 닫힌 Lean Prop 또는 null), query(검색·조회 또는 null), reason(한국어), criterion_id(제공 기준ID), expected_change(한국어), evidence_source(lean/host/tool/none), evidence_quote(해당 실제 근거의 정확한 일부 또는 빈문자열).\nprove/refute는 현재 의무 또는 그 정확한 부정의 전체 증명 본문이다. split은 현재 목표에서 전술 prefix를 실행하고 남는 실제 목표를 호스트가 캡처해 별도 작업으로 해결하도록 한다. prefix에 sorry, admit, 구멍 우회를 넣지 말라. refine의 미해결 ?_는 하위 목표로 남기는 용도로 허용한다.\nadd_lemma는 현재 증명에 필요하다고 판단한 새로운 닫힌 보조 명제를 등록한다. 어떤 관계를 보완하고 부모에서 어떻게 사용할지 설명하라. 새 lemma의 불필요한 가정을 추가하지 말라. 완전히 같은 의무를 재등록하지 말라.\navailable_lemmas의 name은 실제 검증된 선언으로 사용 가능하다. 캡처된 의무의 statement는 정의 이름이며 closed_type과 actual_state가 그 내용이다. 증명시 intro는 모든 포착된 가정을 처리해야 한다.\nLean 오류, 호스트 거부, 검색 결과를 구분해 인용하라. 처음 상태 관찰은 실패한 증명이 아니다.\n원래 명제를 바꾸거나 import, 새공리, 메타실행, 주석, #명령을 쓰지 말라. proof는 바깥 by 없이 본문만 반환하라.\n보조 의무가 반증되면 부모로 돌아가 다른 lemma나 split 접근을 제안한다. 원래 목표가 거짓이라는 뜻은 아니다. 실제 오류에 따라 수정하고 같은 실패 반복 시 접근을 바꿔라. 자명한 목표나 현재 가정으로 끝나는 목표는 split을 반복하지 말고 prove로 닫아라. 중단 시 미해결 이유를 명시하라.\n'

class Agent:

    def __init__(self, statement, folder, condition='free', max_calls=16, seconds=900):
        """원래 명제와 Root 하나로 시작한다. 실행 폴더 재사용을 거부하고 코드 스냅샷을 보존한다."""
        validate(statement)
        self.folder = Path(folder).resolve()
        self.folder.mkdir(parents=True, exist_ok=True)
        if (self.folder / 'trace.jsonl').exists():
            raise FileExistsError('새 출력 폴더 필요')
        self.original = statement
        self.condition = condition
        self.max_calls = max_calls
        self.deadline = time.monotonic() + seconds
        self.nodes = {'Root': {'id': 'Root', 'statement': 'InputTarget', 'closed_type': statement, 'status': 'pending', 'parent': None, 'children': [], 'history': [], 'seen': [], 'plan': None}}
        self.modules = []
        self.calls = 0
        self.requests = 0
        self.tokens = 0
        self.cost = 0.0
        self.cost_missing = 0
        self.lean_calls = 0
        self.serial = 0
        self.counter = 0
        self.lookups = set()
        snap = self.folder / 'snapshot'
        snap.mkdir(exist_ok=True)
        for f in ROOT.iterdir():
            if f.is_file() and f.suffix in {'.py', '.json', '.lean'}:
                shutil.copy2(f, snap / f.name)
        save(self.folder / 'input.json', {'statement': statement, 'condition': condition, 'initial_auxiliaries': [], 'max_calls': max_calls, 'wall_limit_seconds': seconds})

    def event(self, kind, data):
        """요청·판단·실행·상태 전환을 순서 있는 JSONL에 남긴다. API 인증 헤더는 전달하지 않는다."""
        with (self.folder / 'trace.jsonl').open('a') as f:
            f.write(json.dumps({'index': sum((1 for _ in (self.folder / 'trace.jsonl').open())) + 1 if (self.folder / 'trace.jsonl').exists() else 1, 'kind': kind, 'data': data}, ensure_ascii=False) + '\n')
        save(self.folder / 'state.json', {'nodes': self.nodes, 'verified': [i for i, n in self.nodes.items() if n['status'] == 'verified']})

    def runlean(self, src, label, compile=True):
        """고정 Mathlib 환경에서 소스 파일을 검사·컴파일한다. 전체 예산과 한 프로세스 시간 제한을 적용한다."""
        if time.monotonic() > self.deadline:
            raise TimeoutError('operational wall limit, not impossibility')
        path = self.folder / (label + '.lean')
        path.write_text(src)
        self.lean_calls += 1
        cmd = [str(backend.BIN / 'lake'), 'env', 'lean']
        if compile:
            cmd += ['-R', str(self.folder), '-o', str(path.with_suffix('.olean'))]
        cmd += [str(path)]
        env = {**os.environ, 'PATH': str(backend.BIN) + os.pathsep + os.environ.get('PATH', ''), 'LEAN_PATH': str(self.folder) + os.pathsep + os.environ.get('LEAN_PATH', '')}
        start = time.monotonic()
        try:
            p = subprocess.run(cmd, cwd=MATHLIB, env=env, capture_output=True, text=True, timeout=min(45, max(1, self.deadline - start)))
            v = {'exit_code': p.returncode, 'text': p.stdout + p.stderr, 'seconds': time.monotonic() - start}
        except (OSError, subprocess.TimeoutExpired) as e:
            v = {'exit_code': None, 'text': type(e).__name__, 'seconds': time.monotonic() - start}
        v.update(file=str(path), source_sha256=sha(src))
        self.event('lean_result', {'label': label, **v})
        return v

    def prelude(self):
        """고정 라이브러리와 이 실행에서 확인한 모듈을 불러온다. 미검증 증명 본문을 공리로 추가하지 않는다."""
        return ''.join(('import ' + x + '\n' for x in backend.CONFIG['imports'] + ['WorkflowSupport'] + self.modules)) + 'open scoped Topology\n'

    def initialize(self):
        """계측 모듈과 입력 Prop을 컴파일한다. 이 단계는 명제의 참거짓 판정이 아니다."""
        v = self.runlean((ROOT / 'WorkflowSupport.lean').read_text(), 'WorkflowSupport')
        if v['exit_code'] != 0:
            raise ValueError('support compilation failed: ' + v['text'])
        v = self.runlean(self.prelude() + 'def InputTarget : Prop := ' + self.original + '\n#print axioms InputTarget\n', 'InputModule')
        if v['exit_code'] != 0 or not certified(v['text'], 'InputTarget'):
            raise ValueError('statement/environment not verified')
        self.modules.append('InputModule')
        self.event('input_ready', {'truth_status': 'unknown', 'statement': self.original})

    def observe(self, n):
        """현재 목표를 열린 채 관찰한다. 의도된 열린 목표를 실패한 증명 시도로 계산하지 않는다."""
        label = 'Observe_' + n['id'] + '_' + str(self.serial)
        self.serial += 1
        v = self.runlean(self.prelude() + 'theorem Observation : ' + n['statement'] + ' := by\n  trace_state\n', label, False)
        n['history'].append({'source': 'lean', 'kind': 'initial_observation', 'result': v, 'solution_attempt': False})
        return v

    def packet(self, n):
        """현재 의무·실제 결과·검증된 lemma·분야별 기준을 모델에 제공한다. managed는 관찰 조건이다."""
        p = {'original_statement': self.original, 'current': {k: v for k, v in n.items() if k not in {'history', 'seen', 'plan'}}, 'history': n['history'][-12:], 'available_lemmas': [{'id': i, 'name': 'Solved_' + i, 'statement': x['statement'], 'closed_type': x['closed_type']} for i, x in self.nodes.items() if x['status'] == 'verified'], 'criteria': CRITERIA, 'condition': self.condition}
        if self.condition == 'managed':
            p['experiment_instruction'] = '이번 조건은 단계별 의무 관리 관찰이다. 수학적 중간 관계를 최소 하나 add_lemma 또는 의미 있는 split으로 등록한 뒤 해결하라. 의무 목록이나 정답은 주어지지 않는다. 이는 직접 증명을 자유롭게 허용하는 free 조건과 구분한다.'
        return p

    def check_citation(self, a, n):
        """인용문이 표시한 출처에 실제 존재하는지 확인한다. 규칙 적용의 의미적 충분성은 보증하지 않는다."""
        source = a.get('evidence_source')
        q = a.get('evidence_quote')
        if source == 'none' and q == '':
            return
        texts = [str(x.get('result', {}).get('text', x.get('text', ''))) for x in n['history'] if x.get('source') == source]
        if source == 'host':
            texts.append(json.dumps({'available_lemmas': [{'id': i, 'name': 'Solved_' + i, 'statement': x['statement'], 'closed_type': x['closed_type']} for i, x in self.nodes.items() if x['status'] == 'verified']}, ensure_ascii=False))
        if source == 'lean':
            texts.extend((str(n.get(k, '')) for k in ['actual_state', 'closed_type']))
        if source not in {'lean', 'host', 'tool'} or not isinstance(q, str) or (not q) or (not any((q in t for t in texts))):
            raise ValueError('근거 출처 또는 정확한 인용 불일치')

    def attempt(self, n, code, negative=False, host=False):
        """현재 명제 또는 정확한 부정을 검사한다. 지정 선언의 인증이 통과할 때만 결과를 저장한다."""
        if not host:
            validate(code)
        self.serial += 1
        label = 'Proof_' + n['id'] + '_' + str(self.serial)
        name = ('Refuted_' if negative else 'Solved_') + n['id']
        target = '¬ (' + n['statement'] + ')' if negative else n['statement']
        v = self.runlean(self.prelude() + 'theorem ' + name + ' : ' + target + ' := by\n' + body(code) + '#print axioms ' + name + '\n#print ' + name + '\n', label)
        ok = v['exit_code'] == 0 and certified(v['text'], name)
        v['status'] = 'verified' if ok else 'candidate_failed' if v['exit_code'] is not None else 'unverified'
        v['negative'] = negative
        v['node'] = n['id']
        v['proof'] = code
        self.event('candidate_result', v)
        n['history'].append({'source': 'lean', 'kind': 'candidate', 'proof': code, 'result': v})
        if ok:
            self.modules.append(label)
            n['proof'] = code
            n['status'] = 'refuted' if negative else 'verified'
            n['certificate'] = {'module': label, 'name': name, 'source_sha256': v['source_sha256'], 'target': target}
            self.event('node_' + n['status'], {'node': n['id'], 'name': name, 'parent': n['parent']})
        else:
            norm = re.sub('[^\\s]*\\.lean:\\d+:\\d+:', 'FILE:', v['text'])
            signature = sha(norm)
            n.setdefault('diagnostics', []).append(signature)
            if n['diagnostics'].count(signature) >= 2:
                self.feedback(n, '같은 실제 진단 반복: 필요한 전제·중간 관계·접근을 변경해야 함', 'stagnation')
        return ok

    def feedback(self, n, text, kind='rejection'):
        """거부·무진전·재계획 이유를 다음 모델 입력에 넣고 실행 기록에 보존한다."""
        n['history'].append({'source': 'host', 'kind': kind, 'text': text})
        self.event(kind, {'node': n['id'], 'text': text})

    def ancestor_types(self, n):
        """현재 의무에서 원래 목표까지의 상위 명제 타입을 수집한다."""
        out = []
        current = n
        while current is not None:
            out.append(current['statement'])
            current = self.nodes.get(current['parent']) if current['parent'] else None
        return out

    def cycle_audit_source(self, n, names):
        """Lean의 정의적 동치 비교 코드를 만든다. 모든 논리적 동치를 결정하는 알고리즘은 아니다."""
        return ''.join(('example : True := by\n  compare_workflow_props ' + name + ' against ' + ancestor + '\n  trivial\n' for name in names for ancestor in self.ancestor_types(n)))

    def reject_ancestor_cycle(self, v):
        """상위 의무와 정의적으로 같은 새 의무를 거부한다. 거부는 증명 불가능 판정이 아니다."""
        comparisons = [json.loads(x) for x in re.findall('WORKFLOW_EQ_JSON: (\\{.*\\})', v['text'])]
        if any((x['equal'] for x in comparisons)):
            raise ValueError('새 의무가 상위 의무와 정의적으로 같음: 순환 분해 중단, 반사성·기존 가정 또는 다른 접근을 사용하라')

    def add(self, n, statement, reason):
        """모델이 제안한 닫힌 보조 Prop을 타입 검사한 뒤 child로 등록한다. 참인지는 아직 미정이다."""
        validate(statement)
        if statement.strip() in {n['statement'], n['closed_type'].strip(), self.original.strip()}:
            raise ValueError('동일한 목표를 보조 의무로 다시 등록할 수 없음')
        if len(self.nodes) >= 14:
            raise ValueError('작업 수 운영 상한; 불가능성 아님')
        self.counter += 1
        i = 'N' + str(self.counter)
        label = 'LemmaType_' + i
        typename = 'AuxType_' + i
        v = self.runlean(self.prelude() + 'def ' + typename + ' : Prop := ' + statement + '\n#print axioms ' + typename + '\n' + self.cycle_audit_source(n, [typename]), label)
        if v['exit_code'] != 0 or not certified(v['text'], typename):
            n['history'].append({'source': 'lean', 'kind': 'proposed_type', 'result': v})
            return
        self.reject_ancestor_cycle(v)
        self.modules.append(label)
        child = {'id': i, 'statement': typename, 'closed_type': statement, 'status': 'pending', 'parent': n['id'], 'children': [], 'history': [], 'seen': [], 'plan': None, 'origin': 'model_proposed'}
        self.nodes[i] = child
        n['children'].append(i)
        n['plan'] = {'kind': 'lemma', 'children': [i]}
        n['history'].append({'source': 'host', 'kind': 'lemma_registered', 'text': json.dumps({'child': i, 'statement': statement, 'reason': reason}, ensure_ascii=False)})
        self.event('lemma_added', {'parent': n['id'], 'child': i, 'statement': statement, 'reason': reason})

    def split(self, n, code, reason):
        """모델 prefix를 실행해 실제 Lean 목표를 캡처한다. scaffold 자체를 증명으로 사용하지 않는다."""
        validate(code)
        self.serial += 1
        label = 'Capture_' + n['id'] + '_' + str(self.serial)
        parenttype = 'ParentType_' + label
        base = 'CaptureScaffold' + label + '.Goal'
        src = self.prelude() + 'def ' + parenttype + ' : Prop := ' + n['statement'] + '\ntheorem CaptureScaffold' + label + ' : ' + n['statement'] + ' := by\n' + body(code) + '  export_workflow_goals ' + base + ' against ' + parenttype + '\n'
        v = self.runlean(src, label)
        m = re.search('WORKFLOW_GOALS_JSON: (\\[.*\\])', v['text'])
        if v['exit_code'] != 0 or not m:
            n['history'].append({'source': 'lean', 'kind': 'split_failed', 'proof': code, 'result': v})
            self.event('split_failed', {'node': n['id'], 'result': v})
            return
        goals = json.loads(m[1])
        if len(goals) == 1 and goals[0]['same_as_parent']:
            raise ValueError('단순 도입만으로 원래 의무와 같은 목표를 재등록함; 실질적 분해 필요')
        if len(self.nodes) + len(goals) > 14:
            raise ValueError('작업 수 운영 상한; 불가능성 아님')
        audit = self.runlean('import ' + label + '\n' + ''.join(('#print axioms ' + g['name'] + '\n' for g in goals)) + self.cycle_audit_source(n, [g['name'] for g in goals]), label + '_audit', False)
        if audit['exit_code'] != 0 or not all((certified(audit['text'], g['name']) for g in goals)):
            raise ValueError('보조 타입에 미검증 scaffold 의존이 있음')
        self.reject_ancestor_cycle(audit)
        self.modules.append(label)
        children = []
        for g in goals:
            self.counter += 1
            i = 'N' + str(self.counter)
            self.nodes[i] = {'id': i, 'statement': g['name'], 'closed_type': g['closed_type'], 'actual_state': g['actual_state'], 'status': 'pending', 'parent': n['id'], 'children': [], 'history': [], 'seen': [], 'plan': None, 'origin': 'actual_lean_goal'}
            children.append(i)
        n['children'] += children
        n['plan'] = {'kind': 'split', 'prefix': code, 'children': children}
        n['history'].append({'source': 'lean', 'kind': 'captured_goals', 'result': {'text': json.dumps(goals, ensure_ascii=False)}, 'prefix': code})
        self.event('actual_goals_registered', {'parent': n['id'], 'children': children, 'goals': goals, 'reason': reason, 'scaffold_is_not_a_proof': True})

    def invalidate(self, n, bad):
        """실패·반증된 child를 포함한 계획을 해제하고 부모에게 대상과 결과를 전달한다."""
        self.event('replan_required', {'parent': n['id'], 'blocked_child': bad['id'], 'child_status': bad['status'], 'original_target_refuted': False})
        for i in n['children']:
            x = self.nodes[i]
            if x['status'] == 'pending':
                x['status'] = 'retired'
        n['children'] = []
        n['plan'] = None
        detail = {'child': bad['id'], 'statement': bad['closed_type'], 'status': bad['status'], 'certificate': bad.get('certificate'), 'last_result': bad.get('history', [])[-1:]}
        self.feedback(n, '보조 의무 검사 결과: ' + json.dumps(detail, ensure_ascii=False) + ' 원래 가정을 유지하고 다른 lemma, split, 또는 직접 증명으로 접근을 바꿔라.', 'replan_feedback')

    def pick(self):
        """부모보다 미해결 child를 우선 선택한다. 검증된 child는 재사용하고 split 부모는 조립한다."""

        def visit(n):
            if n['status'] != 'pending':
                return None
            if n['plan']:
                children = [self.nodes[i] for i in n['plan']['children']]
                bad = next((x for x in children if x['status'] in {'refuted', 'needs_investigation', 'unverified'}), None)
                if bad:
                    self.invalidate(n, bad)
                    return n
                pending = next((x for x in children if x['status'] == 'pending'), None)
                if pending:
                    return visit(pending)
                if all((x['status'] == 'verified' for x in children)):
                    if n['plan']['kind'] == 'split':
                        code = n['plan']['prefix'] + '\n' + '\n'.join(('use_workflow_proof Solved_' + x['id'] for x in children))
                        self.event('parent_assembly_requested', {'parent': n['id'], 'children': [x['id'] for x in children]})
                        ok = self.attempt(n, code, host=True)
                        n['plan'] = None
                        if ok:
                            return None
                        self.feedback(n, '하위 의무는 검증되었으나 부모 재조립이 실패했다. 실제 결과를 보고 수정하라.')
                        return n
                    n['plan'] = None
                    return n
            return n
        return visit(self.nodes['Root'])

    def run(self, provider):
        """입력 확인부터 모델 행동·의무 생성·복구·전체 재검증까지 수행한다. 전체 모델 순서는 호스트가 관리한다."""
        self.initialize()
        self.observe(self.nodes['Root'])
        while self.calls < self.max_calls and time.monotonic() < self.deadline:
            n = self.pick()
            if self.nodes['Root']['status'] != 'pending':
                break
            if n is None:
                continue
            if not n['history']:
                self.observe(n)
            packet = self.packet(n)
            self.event('decision_request', packet)
            self.calls += 1
            a = provider(packet, self)
            self.event('decision', {'node': n['id'], 'answer': a})
            try:
                if a.get('criterion_id') not in {x['id'] for x in CRITERIA}:
                    raise ValueError('등록되지 않은 판단 기준')
                if not all((isinstance(a.get(k), str) and re.search('[가-힣]', a[k]) for k in ['reason', 'expected_change'])):
                    raise ValueError('한국어 판단 이유와 기대 변화 필요')
                self.check_citation(a, n)
                action = a['action']
                if action == 'stop':
                    n['status'] = 'needs_investigation'
                    self.event('stop', {'node': n['id'], 'reason': a['reason']})
                    continue
                signature = sha(action + '\n' + str(a.get('proof')) + '\n' + str(a.get('statement')) + '\n' + str(a.get('query')))
                if signature in n['seen']:
                    raise ValueError('동일 후보/계획 재실행 차단; 다른 접근 필요')
                n['seen'].append(signature)
                if action in {'prove', 'refute'}:
                    if self.condition == 'managed' and n['id'] == 'Root' and (len(self.nodes) == 1) and (action == 'prove'):
                        raise ValueError('의무 관리 관찰 조건: 의미 있는 split 또는 보조 lemma를 먼저 등록하라')
                    self.attempt(n, a['proof'], action == 'refute')
                elif action == 'split':
                    self.split(n, a['proof'], a['reason'])
                elif action == 'add_lemma':
                    self.add(n, a['statement'], a['reason'])
                elif action in {'search', 'inspect'}:
                    q = a['query']
                    sig = action + str(q)
                    if sig in self.lookups:
                        raise ValueError('동일 조회 반복 차단')
                    self.lookups.add(sig)
                    backend.MATHLIB = MATHLIB
                    v = backend.search(q) if action == 'search' else backend.inspect_declaration(q, self.folder, 'Lookup_' + str(self.calls))
                    n['history'].append({'source': 'tool', 'action': action, 'result': v})
                    self.event('tool_result', {'node': n['id'], 'action': action, 'query': q, 'result': v})
                else:
                    raise ValueError('지원하지 않는 행동')
            except (KeyError, TypeError, ValueError) as e:
                self.feedback(n, str(e))
        self.pick()
        status = self.nodes['Root']['status']
        final = None
        if status in {'verified', 'refuted'}:
            target = self.original if status == 'verified' else '¬ (' + self.original + ')'
            name = 'Solved_Root' if status == 'verified' else 'Refuted_Root'
            final = self.runlean(self.prelude() + 'theorem final_target : ' + target + ' := ' + name + '\n#print axioms final_target\n', 'Final')
            if final['exit_code'] != 0 or not certified(final['text'], 'final_target'):
                status = 'assembly_unverified'
        elif status == 'pending':
            status = 'unresolved_budget_or_time'
        return self.finish(status, final)

    def finish(self, status, final=None):
        """최종 상태·호출량·의무·인증서를 기록한다. 예산 중단을 거짓으로 보고하지 않는다."""
        row = {'status': status, 'original_statement': self.original, 'condition': self.condition, 'nodes': self.nodes, 'decision_calls': self.calls, 'api_requests': self.requests, 'tokens': self.tokens, 'reported_cost': self.cost, 'missing_costs': self.cost_missing, 'lean_executions': self.lean_calls, 'final': final, 'initial_obligations_supplied': False, 'persistent_lean_session': False}
        save(self.folder / 'summary.json', row)
        self.event('finish', {'status': status})
        return row

def api_provider(key, model='openai/gpt-6.1-sol'):
    """기존 API 모델을 호출하는 공급자를 만든다. 추가 학습을 하지 않으며 키는 헤더에서만 사용한다."""

    def call(packet, w):
        messages = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': json.dumps(packet, ensure_ascii=False)}]
        payload = {'model': model, 'messages': messages, 'max_tokens': 2600, 'response_format': {'type': 'json_object'}, 'provider': {'allow_fallbacks': False}}
        w.requests += 1
        w.event('api_request', {'model': model, 'messages': messages})
        req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', data=json.dumps(payload).encode(), headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=min(75, max(1, w.deadline - time.monotonic())), context=backend.ssl_context()) as r:
            raw = json.load(r)
        w.event('api_response', raw)
        u = raw.get('usage', {})
        w.tokens += u.get('total_tokens', 0)
        if u.get('cost') is None:
            w.cost_missing += 1
        else:
            w.cost += u['cost']
        if raw['choices'][0].get('finish_reason') != 'stop':
            raise ValueError('incomplete API response')
        return json.loads(raw['choices'][0]['message']['content'])
    return call
if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--statement-file', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--condition', choices=['free', 'managed'], default='free')
    p.add_argument('--max-calls', type=int, default=16)
    a = p.parse_args()
    w = Agent(a.statement_file.read_text().strip(), a.output, a.condition, a.max_calls)
    key = os.environ.get('OPENROUTER_API_KEY') or getpass.getpass('OpenRouter API key: ')
    try:
        r = w.run(api_provider(key))
    except Exception as e:
        w.event('execution_error', {'type': type(e).__name__, 'http_status': getattr(e, 'code', None), 'message': str(e)[:700] if not isinstance(e, urllib.error.HTTPError) else 'API HTTP error'})
        r = w.finish('execution_unverified')
    print(json.dumps({k: r[k] for k in ['status', 'decision_calls', 'api_requests', 'reported_cost']}, ensure_ascii=False))
