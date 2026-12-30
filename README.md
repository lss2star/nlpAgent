# Lean 메타비평 에이전트

입력한 Lean 명제에 대해 보조 lemma를 제안하거나 실제 하위 목표를 등록하고, 검증된 결과를 재사용해 전체 증명에 연결하는 수업 프로젝트입니다. 별도 모델 학습·파인튜닝은 하지 않았습니다.

## 무엇이 작동하나요?

1. 명제의 타입과 환경을 확인합니다. 처음부터 참·거짓을 판정하지 않습니다.
2. 모델이 `prove`, `refute`, `add_lemma`, `split`, `search`, `inspect`, `stop`을 제안합니다.
3. Python이 도구를 실행하고 Lean이 실제 목표와 증명을 검사합니다.
4. 검증된 child만 부모에 재사용합니다. 반증된 child는 부모의 다른 접근을 요청합니다.
5. 원래 명제 또는 정확한 부정의 `final_target`을 별도로 검사합니다.

초기 의무 목록 없이 Root 하나로 시작합니다. 모든 명제의 성공이나 수학 전반의 일반화를 보장하지 않습니다. 모델의 이유 설명도 형식 검증된 증명과 구분합니다.

## 빠른 시작

Python 3.10+, Git, elan/Lean 4.28.0과 `agent/config.json`의 고정 Mathlib이 필요합니다. Python 추가 패키지는 없습니다. 검색에는 ripgrep이 필요합니다.

```bash
python3 -m unittest discover -s agent -p 'test_*.py' -v
python3 tools/audit_records.py
python3 tools/setup_mathlib.py --existing /absolute/path/to/pinned/mathlib
export MATHLIB_DIR="/absolute/path/to/pinned/mathlib"
python3 tools/smoke_no_api.py
python3 run_agent.py --statement-file examples/composition.lean \
  --output runs/my_run --condition managed --max-calls 16
```

기존 Mathlib이 없으면 `python3 tools/setup_mathlib.py --install`로 고정 리비전과 캐시를 준비할 수 있습니다. 큰 다운로드가 발생합니다. 제출 준비에서는 기존 설치를 검증했으며 새 컴퓨터 설치 전체는 시험하지 않았습니다.

실제 모델 실행은 OpenRouter 키를 숨김 입력으로 받습니다. `OPENROUTER_API_KEY` 환경 변수도 사용할 수 있습니다. 키를 저장소·코드·로그에 쓰지 마세요. 기본 모델 ID는 실험 기록의 `openai/gpt-6.1-sol`이며 API에서 해당 모델에 접근할 수 있어야 합니다. 현재 모델 제공 여부를 이 저장소가 보장하지는 않습니다.

`--condition free`는 직접 증명을 허용합니다. `managed`는 의무 관리 경로를 관찰하도록 중간 관계를 요청하는 조건입니다. 정답이나 구체적인 의무 목록을 제공하지는 않지만 자유 실행의 자발적 분해 빈도 평가와 구분해야 합니다. 입력 파일은 `theorem` 이름과 `:= by`를 제외한 Lean 명제만 담습니다. 출력 폴더는 새 이름이어야 합니다.

## 실험과 근거

- `evidence/masked_results.json`: 본문을 가린 3개 개발 실행, API 응답 9개.
- `evidence/autonomous_results.json`: 명제 입력 6개 개발 실행, API 요청 34개.
- 합계 43개 응답, 75,116토큰, 기록된 비용 $0.273338. 독립 명제 9개의 성공률을 뜻하지 않습니다.
- `evidence/*/*/trace.jsonl`: 실제 요청·모델 출력·도구 결과·수정·최종 판정.
- `evidence/*/*/snapshot/`: 실행 당시 코드. 현재 주석판과 분리합니다.
- `evidence/MANIFEST.json`: 변경하지 않은 원 기록의 해시.
- `verification/`: 제출 준비에서 수행한 자동 검사·Lean 재컴파일·패키지 smoke 결과.
- `paper/`: 한국어 프리프린트 PDF와 LaTeX 본문·상세 부록.

대표 실행은 `model_added_lemma`, `composition_managed`, `controlled_aux_repair`입니다. `controlled_aux_repair`의 거짓 의무는 실험자가 주입했습니다. 모델의 자발적인 오류로 해석하지 않습니다. `bound_actual_goals`는 불필요한 반복 분해로 중단했고, `bound_revised`는 지시와 제어기를 바꾼 동일 입력의 재실행입니다. 실패를 숨기거나 독립 성공으로 합산하지 않았습니다.

## API 없이 원 기록 재확인

```bash
python3 tools/replay_lean.py --mathlib "$MATHLIB_DIR"
python3 tools/replay_masked_failure.py --mathlib "$MATHLIB_DIR"
```

첫 명령은 저장된 최종 모듈들을 의존 순서대로 재컴파일합니다. 두 번째는 실제 rewrite 실패와 수정된 코드를 다시 검사합니다. 이것은 새로운 모델 증명 발견 실험이 아닙니다.

## 코드와 신뢰 경계

- `agent/agent.py`: 함수별 주석을 붙인 입력·의무 관리·재계획·최종 검사.
- `agent/WorkflowSupport.lean`: 실제 목표를 닫힌 Prop으로 캡처하고 검증된 증명을 원래 문맥에 적용.
- `agent/lean_backend.py`: 고정 환경과 검색·선언 조회 및 금지 구문 검사.
- `run_agent.py`: 한 명령 실행 진입점.

목표 캡처용 scaffold는 미완성 계측 코드입니다. 그 자체를 증명으로 인정하지 않으며 export된 타입과 최종 선언의 공리 의존을 각각 확인합니다. `sorryAx`는 승인하지 않습니다. 동일 후보와 상위 목표로 돌아오는 정의적 동치를 차단하지만, 모든 논리 동치나 불가능성을 결정하지 않습니다. 운영 상한은 증명 불가능 판정이 아닙니다.

지원은 Prop, 고정 imports, 해결된 메타변수와 지원되는 지역 문맥으로 제한됩니다. local let과 일반적인 의존 witness 처리, 동적 import, 지속 Lean 세션, 수학 전반의 일반화는 없습니다. 이 코드는 임의의 악성 Lean 코드를 안전하게 실행하는 보안 격리 환경이 아닙니다.

## 논문 형식과 출처

`paper/`는 수업 제출용 arXiv 스타일 프리프린트입니다. 실제 arXiv 등록이나 학회 게재를 뜻하지 않습니다. 스타일은 kourgeorge/arxiv-style에서 가져왔고 라이선스·출처를 함께 포함했습니다. 기반 개념은 Mathematics in Lean의 선형사상·핵과 단사성 설명을 참고합니다. 과제 본문에서는 구현과 확인 범위, 상세 부록에서는 실제 코드·로그 위치·재현 명령을 제시합니다.
