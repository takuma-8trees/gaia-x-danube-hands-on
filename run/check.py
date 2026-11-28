"""Exercise real endpoints and independently verify returned signatures."""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from fixtures import LAB

BASE = 'http://127.0.0.1:' + os.environ.get('LAB_PORT','18888')

def request(path, body=None, timeout=90):
    req = urllib.request.Request(BASE+path, data=body.encode() if body is not None else None,
        headers={'Content-Type':'application/vp+jwt','Accept':'application/vc+jwt' if body is not None else 'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=timeout) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()

def decode(part):
    return base64.urlsafe_b64decode(part+'===')

def main():
    for attempt in range(90):
        try:
            status, body = request('/dispatcher/api/ecosystem-compliance/', timeout=2)
            if status == 200 and 'GX_BASIC_COMPLIANCE' in body:
                break
        except (OSError, TimeoutError):
            pass
        time.sleep(2)
    else:
        raise RuntimeError('Stack not ready; inspect sh run/compose.sh logs --tail 80')
    if '--wait-only' in sys.argv:
        print('Ready at '+BASE)
        return
    results = []
    def record(name, status, expected):
        results.append({'test':name,'http':status,'expected':expected})
        assert status == expected, f'{name}: HTTP {status}, expected {expected}'
        print(f'PASS {name}: HTTP {status}')
    record('meta-registry',request('/meta-registry/README.md')[0],200)
    status,body=request('/basic-functions/api/did/did%3Aweb%3Aissuer.did.local/verification')
    record('issuer-did',status,200)
    assert json.loads(body)['valid'] is True
    vp = (LAB/'presentation.vp.jwt').read_text()
    cert = x509.load_pem_x509_certificate((LAB/'private/compliance.crt').read_bytes())
    for name,path in [('direct','/basic-compliance/validateAndSignVcFromVp'),('dispatcher','/dispatcher/api/ecosystem-compliance/GX_BASIC_COMPLIANCE')]:
        vcid='urn:uuid:danube-lab-'+name
        status, body = request(path+'?vcid='+vcid,vp)
        (LAB/'evidence'/f'{name}.response').write_text(body)
        record(name,status,201)
        token=json.loads(body)['signedComplianceCredentialJwt'] if name=='direct' else body.strip()
        a,b,c=token.split('.')
        assert json.loads(decode(a))['alg']=='PS256'
        cert.public_key().verify(decode(c),(a+'.'+b).encode(),padding.PSS(mgf=padding.MGF1(hashes.SHA256()),salt_length=32),hashes.SHA256())
        payload=json.loads(decode(b))
        assert payload['id']==vcid
        assert payload['issuer']=='did:web:compliance.did.local'
        assert 'gx:LabelCredential' in payload['type']
        assert len(payload['credentialSubject']['gx:compliantCredentials'])==3
        (LAB/'evidence'/f'{name}.decoded.json').write_text(json.dumps(payload,indent=2))
        print('PASS '+name+': PS256, issuer, id, type and evidence count')
    a,b,c=vp.split('.')
    data=json.loads(decode(b))
    data['labTampered']=True
    tampered=a+'.'+base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip('=')+'.'+c
    path='/dispatcher/api/ecosystem-compliance/GX_BASIC_COMPLIANCE?vcid=urn:uuid:negative'
    for name,body in [('tampered',tampered),('missing-address',(LAB/'missing-address.vp.jwt').read_text())]:
        status,response=request(path,body)
        (LAB/'evidence'/f'{name}.response').write_text(response)
        record(name,status,400)
    (LAB/'evidence/results.json').write_text(json.dumps(results,indent=2))
    print('All checks passed; results in .lab/evidence/.')

if __name__=='__main__':
    main()
