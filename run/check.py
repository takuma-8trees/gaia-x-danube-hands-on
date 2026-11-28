"""Readiness and real Wizard/Dispatcher discovery checks."""
import json
import sys
import time
import urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
config=json.loads((ROOT/'.runtime/compose.json').read_text())
port=config['services']['wizard']['environment']['BASE_URL']
def get(path,timeout=10):
    with urllib.request.urlopen(port+path,timeout=timeout) as response:
        return response.read().decode()
for attempt in range(180):
    try:
        extensions=json.loads(get('/dispatcher/api/ecosystem-compliance/extensions',2))
        assert [e['trustScope'] for e in extensions]==['GX_LOIRE_COMPLIANCE']
        assert 'standard-compliance' in extensions[0]['complianceLevels']
        houses=json.loads(get('/api/clearing-houses',5))
        assert '/dispatcher' in json.dumps(houses)
        assert 'GX_LOIRE_COMPLIANCE' in json.dumps(houses)
        print('Ready: '+port+'; Wizard discovers Loire through Dispatcher.')
        break
    except (OSError,ValueError,AssertionError):
        time.sleep(2)
else:
    raise RuntimeError('Services not ready. Inspect compose logs and Wizard /tmp/npm-install.log')
