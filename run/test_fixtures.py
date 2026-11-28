"""Offline tests for the lab driver; does not replace API integration checks."""
import base64
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
import fixtures

def decode(value):
    return base64.urlsafe_b64decode(value+'===')

class FixtureTests(unittest.TestCase):
    def test_generated_identities_signatures_and_synthetic_input(self):
        original = fixtures.ROOT, fixtures.LAB, fixtures.PRIVATE
        try:
            with tempfile.TemporaryDirectory() as temporary:
                fixtures.ROOT = Path(temporary)
                fixtures.LAB = fixtures.ROOT/'.lab'
                fixtures.PRIVATE = fixtures.LAB/'private'
                relative = 'src/upstream/gx-basic-functions/src/shacl/examples/vp-legalPerson.json'
                target = fixtures.ROOT/relative
                target.parent.mkdir(parents=True)
                shutil.copyfile(original[0]/relative, target)
                fixtures.main()
                first_key = (fixtures.PRIVATE/'issuer.key').read_bytes()
                fixtures.main()
                self.assertEqual(first_key,(fixtures.PRIVATE/'issuer.key').read_bytes())
                def verify(token, actor):
                    a,b,c=token.split('.')
                    cert=x509.load_pem_x509_certificate((fixtures.PRIVATE/f'{actor}.crt').read_bytes())
                    cert.public_key().verify(decode(c),(a+'.'+b).encode(),padding.PKCS1v15(),hashes.SHA256())
                    with self.assertRaises(InvalidSignature):
                        cert.public_key().verify(decode(c),(a+'.'+b+'A').encode(),padding.PKCS1v15(),hashes.SHA256())
                    return json.loads(decode(b))
                vp=verify((fixtures.LAB/'presentation.vp.jwt').read_text(),'holder')
                self.assertEqual(len(vp['verifiableCredential']),3)
                vcs=[verify(e['id'].split(',',1)[1],'issuer') for e in vp['verifiableCredential']]
                self.assertEqual(vcs[0]['credentialSubject']['schema:name'],'Example Danube Lab (fictional)')
                self.assertEqual(vcs[1]['credentialSubject']['gx:vatID'],'BE0000000000')
                self.assertTrue(all(v['issuer']=='did:web:issuer.did.local' for v in vcs))
                self.assertTrue(all('evidence' not in v for v in vcs))
                for actor in ['issuer','holder']:
                    did=json.loads((fixtures.LAB/f'public/{actor}.did.local/.well-known/did.json').read_text())
                    jwk=did['verificationMethod'][0]['publicKeyJwk']
                    cert=x509.load_der_x509_certificate(base64.b64decode(jwk['x5c'][0]))
                    self.assertEqual(cert.public_key().public_numbers().n,int.from_bytes(decode(jwk['n']),'big'))
                tls=x509.load_pem_x509_certificate((fixtures.PRIVATE/'tls.crt').read_bytes())
                self.assertIn('compliance.did.local',tls.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName))
        finally:
            fixtures.ROOT, fixtures.LAB, fixtures.PRIVATE = original

if __name__=='__main__':
    unittest.main()
