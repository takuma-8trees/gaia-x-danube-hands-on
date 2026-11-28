"""Local Issuer/Holder test driver. Never represents a real legal entity."""
import base64
import copy
import datetime as dt
import json
import os
import time
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.x509.oid import NameOID

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / '.lab'
PRIVATE = LAB / 'private'

def b64(value):
    return base64.urlsafe_b64encode(value).decode().rstrip('=')

def key(name):
    path = PRIVATE / f'{name}.key'
    if path.exists():
        return serialization.load_pem_private_key(path.read_bytes(), None)
    result = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    path.write_bytes(result.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    path.chmod(0o600)
    return result

def certificate(name, subject_key, issuer=None, issuer_key=None, ca=False, dns=None):
    path = PRIVATE / f'{name}.crt'
    if path.exists():
        result = x509.load_pem_x509_certificate(path.read_bytes())
        expires = result.not_valid_after_utc if hasattr(result, 'not_valid_after_utc') else result.not_valid_after.replace(tzinfo=dt.timezone.utc)
        if expires < dt.datetime.now(dt.timezone.utc):
            raise RuntimeError('Lab certificate expired; stop the stack, move .lab aside and run setup again')
        path.chmod(0o644)
        if not dns or set(dns).issubset(result.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)):
            return result
    now = dt.datetime.now(dt.timezone.utc)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Danube lab ' + name)])
    builder = x509.CertificateBuilder().subject_name(subject).issuer_name(issuer.subject if issuer else subject).public_key(subject_key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-dt.timedelta(minutes=5)).not_valid_after(now+dt.timedelta(days=30)).add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
    if dns:
        builder = builder.add_extension(x509.SubjectAlternativeName([x509.DNSName(n) for n in dns]), critical=False)
    result = builder.sign(issuer_key or subject_key, hashes.SHA256())
    path.write_bytes(result.public_bytes(serialization.Encoding.PEM))
    path.chmod(0o644)
    return result

def sign(payload, actor, typ):
    did = f'did:web:{actor}.did.local'
    header = {'alg':'RS256', 'typ':typ+'+jwt', 'cty':typ, 'iss':did, 'kid':did+'#key-1'}
    data = (b64(json.dumps(header).encode())+'.'+b64(json.dumps(payload).encode())).encode()
    return data.decode()+'.'+b64(key(actor).sign(data, padding.PKCS1v15(), hashes.SHA256()))

def presentation(vcs):
    now = int(time.time())
    payload = {'@context':['https://www.w3.org/ns/credentials/v2'], 'type':['VerifiablePresentation'],
        'holder':'did:web:holder.did.local', 'iss':'did:web:holder.did.local', 'iat':now, 'nbf':now, 'exp':now+3600,
        'verifiableCredential':[{'@context':'https://www.w3.org/ns/credentials/v2', 'type':'EnvelopedVerifiableCredential', 'id':'data:application/vc+jwt,'+sign(v,'issuer','vc')} for v in vcs]}
    return sign(payload, 'holder', 'vp')

def main():
    os.umask(0o077)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    (LAB / 'evidence').mkdir(exist_ok=True)
    root_key = key('root')
    root = certificate('root', root_key, ca=True)
    certificate('tls', key('tls'), root, root_key, dns=['issuer.did.local','holder.did.local','compliance.did.local'])
    certificate('compliance', key('compliance'), root, root_key)
    for actor in ['issuer','holder']:
        k = key(actor)
        cert = certificate(actor,k,root,root_key)
        numbers = k.public_key().public_numbers()
        did = f'did:web:{actor}.did.local'
        jwk = {'kty':'RSA','alg':'RS256','use':'sig','n':b64(numbers.n.to_bytes((numbers.n.bit_length()+7)//8,'big')),'e':b64(numbers.e.to_bytes((numbers.e.bit_length()+7)//8,'big')),'x5c':[base64.b64encode(cert.public_bytes(serialization.Encoding.DER)).decode()]}
        document = {'@context':['https://www.w3.org/ns/did/v1'],'id':did,'verificationMethod':[{'id':did+'#key-1','type':'JsonWebKey2020','controller':did,'publicKeyJwk':jwk}],'assertionMethod':[did+'#key-1']}
        target = LAB / 'public' / f'{actor}.did.local' / '.well-known'
        target.mkdir(parents=True,exist_ok=True)
        (target / 'did.json').write_text(json.dumps(document,indent=2))
    source = ROOT / 'src/upstream/gx-basic-functions/src/shacl/examples/vp-legalPerson.json'
    text = source.read_text().replace('https://gaia-x.eu/.well-known/','https://example.invalid/lab/')
    vcs = json.loads(text)['verifiableCredential']
    now = dt.datetime.now(dt.timezone.utc)
    for vc in vcs:
        vc['issuer'] = 'did:web:issuer.did.local'
        vc['validFrom'] = (now-dt.timedelta(minutes=1)).isoformat()
        vc['validUntil'] = (now+dt.timedelta(hours=1)).isoformat()
        vc.pop('evidence', None)
    subject = vcs[0]['credentialSubject']
    subject['schema:name'] = 'Example Danube Lab (fictional)'
    for field in ['gx:headquartersAddress','gx:legalAddress']:
        subject[field] = {'@type':'gx:Address','gx:countryCode':'BE'}
    vcs[1]['credentialSubject']['gx:vatID'] = 'BE0000000000'
    vcs[1]['description'] = 'Synthetic lab fixture; no registry lookup or Notary issuance'
    (LAB / 'credentials.json').write_text(json.dumps(vcs,indent=2))
    (LAB / 'presentation.vp.jwt').write_text(presentation(vcs))
    bad = copy.deepcopy(vcs)
    del bad[0]['credentialSubject']['gx:legalAddress']
    (LAB / 'missing-address.vp.jwt').write_text(presentation(bad))
    print('Generated local DID documents and fresh signed test VP (expires in one hour).')

if __name__ == '__main__':
    main()
