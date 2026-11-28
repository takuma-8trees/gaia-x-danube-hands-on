"""Local wiring over the official Dispatcher-capable Wizard; signing is unchanged."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
W=ROOT/'src/upstream/wizard'
def replace(file, old, new):
    p=W/file
    text=p.read_text()
    if new in text: return
    if old not in text: raise RuntimeError('Patch context missing: '+file)
    p.write_text(text.replace(old,new))

replace('pages/api/service/clearing-houses.service.ts',
    '      dispatcherUrl,\n      extensions: await dispatcherExtensions(fetchLocalJson, dispatcherUrl)',
    "      dispatcherUrl: process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? '/dispatcher' : dispatcherUrl,\n      extensions: await dispatcherExtensions(fetchLocalJson, dispatcherUrl)")
replace('pages/api/service/clearing-houses.service.ts',
    "const fetchTrustedIssuers = (now = Date.now()): Promise<TrustedIssuers> =>\n  cachedFor",
    "const fetchTrustedIssuers = (now = Date.now()): Promise<TrustedIssuers> =>\n  process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? Promise.resolve({}) : cachedFor")
replace('pages/api/legalRegistrationNumber.ts',
    "import { notaryService } from '@/pages/api/service/providers.service'",
    "import { NotaryService } from '@/pages/api/service/notary.service'\nconst notaryService = new NotaryService()")
replace('pages/api/legalRegistrationNumber.ts',
    "getString(req.query[ISSUER_PARAM]) === 'managed' ? wizardKeyNotary : await notaryFor(clearingHouse || undefined)",
    "process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? await notaryFor() : getString(req.query[ISSUER_PARAM]) === 'managed' ? wizardKeyNotary : await notaryFor(clearingHouse || undefined)")
replace('hooks/useCompliance.ts',
    "  const { data } = await axios.get<{ url: string }>(environment(globalThis.location.href).requestComplianceServiceEndpoint(customIssuer, preferred))",
    "  if (process.env.NEXT_PUBLIC_LAB_MODE === 'true') return dispatcherSubmission({ dispatcherUrl: '/dispatcher', trustScope: DEFAULT_TRUST_SCOPE, complianceLevel: DEFAULT_COMPLIANCE_LEVEL }, vcId)\n  const { data } = await axios.get<{ url: string }>(environment(globalThis.location.href).requestComplianceServiceEndpoint(customIssuer, preferred))")
replace('pages/api/did-verification.ts', '    const basicFunctionsUrl =',
    "    if (process.env.NEXT_PUBLIC_LAB_MODE === 'true') {\n      if (did !== 'did:web:gx.localhost:participant') return res.status(400).json({ message: 'Only the lab participant is supported' })\n      const { data } = await axios.get('https://gx.localhost/participant/did.json')\n      return res.json({result: data}) // resolution only; Loire performs trust validation\n    }\n    const basicFunctionsUrl =")
replace('hooks/useIssuer.ts', "const [issuer, setIssuer] = useState('')", "const [issuer, setIssuer] = useState(process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? 'did:web:gx.localhost:participant' : '')")
replace('hooks/useIssuer.ts', "const [verificationMethod, setVerificationMethod] = useState('')", "const [verificationMethod, setVerificationMethod] = useState(process.env.NEXT_PUBLIC_LAB_MODE === 'true' ? 'did:web:gx.localhost:participant#key-1' : '')")
replace('components/Stepper/SigningStep/SigningStep.tsx',
    "        {method === 'privateKey' && <PrivateKey",
    "        {process.env.NEXT_PUBLIC_LAB_MODE === 'true' && method === 'privateKey' && <button type=\"button\" className=\"p-3 bg-blue-600 text-white rounded\" onClick={async () => { const data = await fetch('/api/lab-key').then(r => r.json()); privateKeyUse.setPrivateKey(data.privateKey); setPrivateKeyChanged(true) }}>Load generated LAB key (test only)</button>}\n        {method === 'privateKey' && <PrivateKey")
replace('components/Stepper/OnboardingStepperContainer.tsx',
    '<div className="flex flex-col h-[calc(100vh-5rem)] overflow-hidden">',
    '<div className="flex flex-col h-[calc(100vh-5rem)] overflow-hidden">\n      {process.env.NEXT_PUBLIC_LAB_MODE === \'true\' && <div className="text-center bg-amber-100 p-2 text-sm">LOCAL LAB: Wizard → Dispatcher → Loire. Synthetic identity; no official certification.</div>}')
(W/'pages/api/lab-key.ts').write_text('''import type { NextApiRequest, NextApiResponse } from 'next'
import fs from 'fs'
export default function handler(req: NextApiRequest, res: NextApiResponse) {
 if (process.env.NEXT_PUBLIC_LAB_MODE !== 'true') return res.status(404).end()
 res.setHeader('Cache-Control', 'no-store')
 return res.json({privateKey: fs.readFileSync('/lab/participant.key','utf8')})
}
''')
print('Applied local Wizard routing; browser signing is unchanged.')

# The official development UI injects an external demo even when discovery is local.
replace('components/Compliance/GetCompliance.tsx',
    "const offers = shownOffers.some(({ trustScope }) => trustScope === 'SILLY_GOOSE_COMPLIANCE')",
    "const offers = process.env.NEXT_PUBLIC_LAB_MODE === 'true' || shownOffers.some(({ trustScope }) => trustScope === 'SILLY_GOOSE_COMPLIANCE')")
