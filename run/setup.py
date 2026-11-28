"""Fetch fixed official sources; apply the explicit lab Dispatcher adapter."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for name, commit in json.loads((ROOT / 'src/upstream.lock.json').read_text()).items():
    target = ROOT / 'src/upstream' / name
    marker = target / '.lab-prepared'
    if marker.exists():
        if marker.read_text().strip() != commit:
            raise RuntimeError(f'{name}: source pin changed; use a fresh clone')
        continue
    if target.exists():
        raise RuntimeError(f'{target}: incomplete setup; move this directory aside and rerun')
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['git', '-c', 'core.autocrlf=false', 'clone', '--no-checkout', f'https://gitlab.com/gaia-x/lab/gaia-x-danube-components/{name}.git', str(target)], check=True)
    subprocess.run(['git', '-c', 'core.autocrlf=false', '-C', str(target), 'checkout', '--detach', commit], check=True)
    if name == 'gx-compliance-dispatcher':
        subprocess.run(['git', '-C', str(target), 'apply', str(ROOT / 'src/patches/dispatcher-basic.patch')], check=True)
    marker.write_text(commit + '\n')
print('Official sources ready (fixed commits).')
