"""현재 에이전트가 사용하는 고정 환경·검사·검색·선언 조회 어댑터. 과거 실험용 CLI는 snapshot에 보존한다."""
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import time
ROOT = Path(__file__).resolve().parent
MATHLIB = Path(os.environ.get('MATHLIB_DIR', str(ROOT / 'mathlib'))).resolve()
BIN = Path(os.environ.get('LEAN_BIN_DIR', str(Path.home() / '.elan/toolchains/leanprover--lean4---v4.28.0/bin')))
CONFIG = json.loads((ROOT / 'config.json').read_text())

def ssl_context():
    """OS 인증서 저장소로 HTTPS 문맥을 만든다. 키나 인증 헤더는 기록하지 않는다."""
    cert = Path('/etc/ssl/cert.pem')
    return ssl.create_default_context(cafile=str(cert) if cert.is_file() else None)

def validate_body(body):
    """허용하지 않는 명령과 증명 우회 구문을 거부한다. 완전한 악성 코드 격리 장치는 아니다."""
    if not isinstance(body, str) or not body.strip() or len(body) > 20000:
        raise ValueError('빈 증명 또는 길이 초과')
    forbidden = '[#"\\x00]|--|/\\*|\\*/|\\b(sorry|admit|import|axiom|unsafe|initialize|run_tac|run_elab|elab|macro|syntax|set_option|theorem|def|opaque|namespace|section|end|attribute|open|include|omit)\\b'
    match = re.search(forbidden, body)
    if match:
        raise ValueError('지원하지 않는 명령 또는 증명 우회: ' + repr(match.group(0)))
    if re.match('^\\s*by\\b', body):
        raise ValueError('바깥쪽 by를 제외한 증명 본문만 필요')
    return body.strip('\n')

def header():
    """현재 환경에서 고정한 Mathlib import 목록을 구성한다. 전체 라이브러리의 동적 import는 하지 않는다."""
    return ''.join(('import ' + i + '\n' for i in CONFIG['imports'])) + 'open scoped Topology\n'

def lean(source, path):
    """검색한 선언의 타입 조회에 사용할 Lean 프로세스를 실행한다. 결과 문자열과 종료 상태를 반환한다."""
    path.write_text(source, encoding='utf-8')
    start = time.monotonic()
    try:
        p = subprocess.run([str(BIN / 'lake'), 'env', 'lean', str(path.resolve())], cwd=MATHLIB, capture_output=True, text=True, timeout=45, env={**os.environ, 'PATH': str(BIN) + os.pathsep + os.environ.get('PATH', '')})
        return {'exit_code': p.returncode, 'text': p.stdout + p.stderr, 'seconds': time.monotonic() - start, 'file': str(path)}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {'exit_code': None, 'text': type(exc).__name__, 'seconds': time.monotonic() - start, 'file': str(path)}

def search(query):
    """Mathlib 소스를 정확한 부분 문자열로 검색한다. 검색 결과가 없다는 사실은 정리가 없다는 증거가 아니다."""
    if not isinstance(query, str) or not query.strip() or len(query) > 120:
        raise ValueError('검색어 형식 오류')
    p = subprocess.Popen(['rg', '-n', '-F', '--', query, str(MATHLIB / 'Mathlib')], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    rows = []
    try:
        for line in p.stdout:
            rows.append(line.rstrip())
            if len(rows) >= 12:
                break
    finally:
        p.terminate()
        p.communicate(timeout=5)
    return {'query': query, 'text': '\n'.join(rows) if rows else '검색 결과 없음', 'commit': CONFIG['mathlib_commit']}

def valid_declaration_name(name):
    """선언 이름의 형식을 제한하여 inspect 인자에 Lean 명령을 주입하지 못하게 한다."""
    if not isinstance(name, str) or not name or len(name) > 120:
        return False
    parts = name.split('.')
    return all((part and (part[0].isalpha() or part[0] == '_') and all((c.isalnum() or c in "_'" for c in part)) for part in parts))

def inspect_declaration(name, directory, label):
    """정확한 선언 이름에 #check를 실행한다. 타입 조회 성공을 전체 증명 성공과 구분한다."""
    if not valid_declaration_name(name):
        raise ValueError('inspect에는 정확한 선언 이름 하나만 필요')
    result = lean(header() + '#check ' + name + '\n', directory / (label + '.lean'))
    return {**result, 'name': name, 'kind': 'lean_declaration', 'status': 'declaration_checked' if result['exit_code'] == 0 else 'lookup_failed', 'commit': CONFIG['mathlib_commit']}
