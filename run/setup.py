"""Fetch pinned sources without relying on another local lab."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name, source in json.loads((ROOT/'src/upstream.lock.json').read_text()).items():
    target=ROOT/'src/upstream'/name
    marker=target/'.lab-prepared'
    version=source['commit']
    if name=='wizard':
        version+=':'+hashlib.sha256((ROOT/'run/patch-wizard.py').read_bytes()).hexdigest()
    if marker.exists():
        if marker.read_text().strip()!=version:
            raise RuntimeError(f'{target}: source or patch changed; move this directory aside and rerun')
        continue
    if target.exists():
        raise RuntimeError(f'{target}: incomplete setup; move directory aside and rerun')
    subprocess.run(['git','-c','core.autocrlf=false','clone','--no-checkout',source['url'],str(target)],check=True)
    subprocess.run(['git','-c','core.autocrlf=false','-C',str(target),'checkout','--detach',source['commit']],check=True)
    if name=='wizard':
        subprocess.run([sys.executable,str(ROOT/'run/patch-wizard.py')],check=True)
    marker.write_text(version+'\n')
fixture=ROOT/'src/upstream/loire-fixture/src/vp-validation/service/fixtures/verifiable-presentation-validation-service/valid-verifiable-presentation-legal-person.json'
(ROOT/'src/upstream/participant-fixture.json').write_bytes(fixture.read_bytes())
subprocess.run([sys.executable,str(ROOT/'run/configure.py')],check=True)
