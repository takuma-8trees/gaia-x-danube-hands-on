"""Extend the Loire hands-on with Dispatcher and its supported Wizard."""
import json
import os
import runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'.runtime'
R.mkdir(exist_ok=True)
if (R/'compose.json').exists():
    previous=json.loads((R/'compose.json').read_text())
    os.environ.setdefault('COMPOSE_PROJECT_NAME',previous['name'])
    ports=previous['services']['gateway']['ports']
    os.environ.setdefault('GAIA_HTTPS_PORT',ports[0].split(':')[-2])
    os.environ.setdefault('GAIA_HTTP_PORT',ports[1].split(':')[-2])
    for network, variable in [('default','LAB_SUBNET'),('lei-fixture','LAB_MOCK_SUBNET')]:
        ipam=previous.get('networks',{}).get(network,{}).get('ipam',{}).get('config',[])
        if ipam: os.environ.setdefault(variable,ipam[0]['subnet'])
runpy.run_path(str(ROOT/'src/loire/init.py'))
path=R/'compose.json'
config=json.loads(path.read_text())
config['name']=os.environ.get('COMPOSE_PROJECT_NAME','gaiax-danube-loire')
s=config['services']
s['wizard']['volumes'][0]='../src/upstream/wizard:/app'
s['wizard']['environment'].update({
    'USE_LOCAL_GAIAX_SERVICES':'true',
    'LOCAL_DISPATCHER_URL':'http://dispatcher:3000',
    'LOCAL_NOTARY_URL':'http://notary:3000',
    'LAB_COMPLIANCE_URL':'https://gx.localhost/compliance',
    'GAIAX_REGISTRY_URL':'http://registry:3000',
})
s['wizard']['environment'].pop('NEXT_PUBLIC_COMPLIANCE_URL',None)
s['wizard']['command']=['sh','-c','npm ci --no-audit --no-fund > /tmp/npm-install.log 2>&1 && npm run dev -- --hostname 0.0.0.0']
s['lei-mock']['volumes']=['../src/lei-mock/server.cjs:/app/server.cjs:ro']
s['dispatcher']={
    'build':{'context':'../src/upstream/dispatcher','dockerfile':'../../Dockerfile.node'},
    'environment':{'BASE_URL':'https://gx.localhost/dispatcher','APP_PATH':'',
        'TRUST_SCOPES':'["GX_LOIRE_COMPLIANCE"]',
        'GX_LOIRE_COMPLIANCE_URL':'http://compliance:3000/api/credential-offers',
        'OID_FEATURE':'false','TEST_ENDPOINTS':'false','REDIS_HOST':'redis'},
    'depends_on':['redis','compliance']}
s['redis']={'image':'redis@sha256:7f7d30b7fdd09467bac58198a1f166dd69789d348d4fe859cccb20e0cf287fbe',
    'command':['redis-server','--save','','--appendonly','no']}
# Optional CIDRs, persisted in generated configuration for subsequent commands.
for network, variable in [('default','LAB_SUBNET'),('lei-fixture','LAB_MOCK_SUBNET')]:
    if os.environ.get(variable):
        config['networks'][network]['ipam']={'config':[{'subnet':os.environ[variable]}]}
path.write_text(json.dumps(config,indent=2))
path.chmod(0o600)
caddy=(R/'Caddyfile').read_text()
caddy=caddy.replace(' handle_path /compliance/* {',' handle_path /dispatcher/* {\n  reverse_proxy dispatcher:3000\n }\n handle_path /compliance/* {')
(R/'Caddyfile').write_text(caddy)
print('Configured Wizard → Dispatcher → Loire; Meta-Registry is not deployed.')
