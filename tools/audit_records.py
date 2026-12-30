"""Check immutable input, event ordering, declarations and final scope in saved records."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
count=0
for folder in sorted((root/'evidence/autonomous').iterdir()):
    events=[json.loads(s) for s in (folder/'trace.jsonl').read_text().splitlines()]
    assert [e['index'] for e in events]==list(range(1,len(events)+1))
    summary=json.loads((folder/'summary.json').read_text())
    inp=json.loads((folder/'input.json').read_text())
    assert inp['statement']==summary['original_statement']
    assert inp['initial_auxiliaries']==[]
    if summary['status']=='verified':
        assert summary['final']['exit_code']==0
        assert 'sorryAx' not in summary['final']['text']
        assert 'final_target' in summary['final']['text']
    count+=1
print(f'{count} saved runs passed record consistency checks; this is not new proof discovery.')
