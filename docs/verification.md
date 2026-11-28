# 検証記録

2026-11-28 JST。Loire資材を基軸に再構成。

- 成功：固定コミットのWizard・Dispatcher・Loire fixture取得、Wizardパッチ適用、LoireのPKI生成、9サービスのCompose設定検査。
- 成功：9コンテナ起動、Dispatcherビルド、Wizard TypeScript型検査。
- 成功：Loire直接／Dispatcher経由の両方で正常201、改ざん・住所欠落・未信頼CAは400。返却署名・issuer・idを独立検証。
- 成功：未知のLEIをNotaryが400で拒否。架空の20桁ゼロは200、署名とモックのevidence URLを確認。
- 成功：ブラウザからParticipant入力、Notary発行、ブラウザ署名、Dispatcher経由の提出、成功表示、ZIP取得。画面に`Issued through /dispatcher`を確認し、Dispatcherログにも`GX_LOIRE_COMPLIANCE / standard-compliance`への転送を確認。
- 成功：ダウンロード4件（LegalPerson / Issuer / LegalRegistrationNumber / Compliance）のPS256署名とissuerを独立検証。Complianceの型は`gx:ParticipantComplianceCredential`。
- 成功：公式Get compliance画面でローカルDispatcherのLoireを発見。オンボーディングの送信先はラボパッチでDispatcherへ変更。
- 未確認：新規cloneからの全手順、AMD64、外部Wallet・OID連携。

以前のBasic Compliance中心の構成のビルド・単体試験結果は、この構成の実証ではないため流用しない。

環境：Windows ARM64 / WSL Ubuntu 24.04 / Docker 28.4.0 / Compose 2.39.2 / cryptography 41.0.7。
既存Dockerネットワーク枠不足を避け、今回の検証では空き経路を確認した上で`LAB_SUBNET=10.253.188.0/24`、`LAB_MOCK_SUBNET=10.253.189.0/24`を指定。
