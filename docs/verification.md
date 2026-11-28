# 検証記録

2026-11-28 JST。Loire資材を基軸に再構成。

- 成功：固定コミットのWizard・Dispatcher・Loire fixture取得、Wizardパッチ適用、LoireのPKI生成、9サービスのCompose設定検査。
- 成功：9コンテナ起動、Dispatcherビルド、Wizard TypeScript型検査。
- 成功：Loire直接／Dispatcher経由の両方で正常201、改ざん・住所欠落・未信頼CAは400。返却署名・issuer・idを独立検証。
- 成功：未知のLEIをNotaryが400で拒否。架空の20桁ゼロは200、署名とモックのevidence URLを確認。
- 成功：ブラウザからParticipant入力、Notary発行、ブラウザ署名、Dispatcher経由の提出、成功表示、ZIP取得。画面に`Issued through /dispatcher`を確認し、Dispatcherログにも`GX_LOIRE_COMPLIANCE / standard-compliance`への転送を確認。
- 成功：ダウンロード4件（LegalPerson / Issuer / LegalRegistrationNumber / Compliance）のPS256署名とissuerを独立検証。Complianceの型は`gx:ParticipantComplianceCredential`。
- 成功：公式Get compliance画面でローカルDispatcherのLoireを発見。オンボーディングの送信先はラボパッチでDispatcherへ変更。
- 成功：コミット`117fa1e`を新規cloneし、別鍵・別Composeプロジェクト・HTTP18898/HTTPS18897でsetup、ビルド、9コンテナ起動、WizardのExtension発見、両API経路の正常／異常系まで完走。
- 成功：Get compliance画面から外部のSilly Gooseデモを除外し、ローカルLoireのみ表示することを再起動後に確認。
- 未確認：新規clone側での画面一貫操作（画面とZIPの実証は最初の独立ラボで実施）、AMD64、外部Wallet・OID連携。

以前のBasic Compliance中心の構成のビルド・単体試験結果は、この構成の実証ではないため流用しない。

環境：Windows ARM64 / WSL Ubuntu 24.04 / Docker 28.4.0 / Compose 2.39.2 / cryptography 41.0.7。
既存Dockerネットワーク枠不足を避け、今回の検証では空き経路を確認した上で`LAB_SUBNET=10.253.188.0/24`、`LAB_MOCK_SUBNET=10.253.189.0/24`を指定。

新規clone側は`10.253.190.0/24`と`10.253.191.0/24`を使用。検証後はそのComposeプロジェクトだけをdownし、通常のラボ（18888）は起動したまま残した。

| 試験 | Loire直接 | Dispatcher経由 |
|---|---|---|
| 正常VP | 201・PS256署名／issuer／id一致 | 201・PS256署名／issuer／id一致 |
| 署名後の改ざん | 400・signature verification failed | 同左 |
| legalAddress欠落 | 400・SHACL MinCount | 同左 |
| 未信頼CA | 400・Invalid Certificate | 同左 |

Notaryは未知番号400、モック番号200。ローカルモックの照会ログと発行VCのevidence URLで、実GLEIFへの照会ではないことを確認した。

証拠：`.runtime/evidence/direct/`、`.runtime/evidence/dispatcher/`、`.runtime/evidence/wizard-signatures.json`（非公開）。画面は[`images/wizard-dispatcher-success.png`](images/wizard-dispatcher-success.png)。秘密鍵・生のVC/VP・生成Composeはリポジトリに含めない。
