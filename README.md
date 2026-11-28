# Gaia-X Danube hands-on — Wizard → Dispatcher → Loire

[Loireハンズオン](https://github.com/takuma-8trees/gaia-x-loire-hands-on/tree/dae19c8)を土台に、Dispatcher対応の公式WizardとDispatcherを接続するラボです。記事は含めません。Meta-Registryはサービスとして配置しません。

2026-11-28、WSL Ubuntu 24.04 / ARM64でAPI正常・異常系、Wizard一貫操作、ダウンロード署名検証を確認済みです。新規cloneでも起動・API試験を再確認しました。[検証記録](docs/verification.md)

## Tech Stack

```mermaid
flowchart LR
  U[ブラウザ] --> W[公式Wizard・ラボ向け調整]
  W -->|対応Extensionの一覧取得・VP提出| D[Dispatcher]
  D -->|GX_LOIRE_COMPLIANCE| L[Loire Extension]
  W -->|登録番号VCの取得| N[Notary]
  N --> M[LEI照会モック]
  L --> R[Registry]
  L --> G[Memgraph]
  D --> S[Redis]
```

Caddyがブラウザ向け入口とHTTPSのDID公開を担当します。常駐コンテナはWizard・Dispatcher・Loire・Notary・Registry・Memgraph・LEIモック・Redis・Caddyの9つです。Basic Compliance Engineや別のBasic Functionsは追加していません。

| 部品 | 固定した版・参照 |
|---|---|
| Wizard | 公式開発版 `25f62dd0df576d53498f83cf45520a7054db52bf` |
| Dispatcher | 公式 `46fdaab278d6fa5e6516fe57ec254325a583218e` |
| Loire / Notary / Registry | v2.16.0 / v2.11.0 / v2.14.0、イメージdigest固定 |
| Memgraph / Caddy / Node | 3.9.0 / 2.8 / 22-alpineに由来するdigest固定 |
| Redis | 7.4-alpineに由来するdigest固定 |
| LEIモック | 架空の20桁ゼロのみ応答。外部照会なし |

Dispatcherは以下の設定でLoireへ転送します。環境変数によるルーティングであり、Ecosystem Trust Profileを読み込んで動的に判断する実装ではありません。

```env
TRUST_SCOPES=["GX_LOIRE_COMPLIANCE"]
GX_LOIRE_COMPLIANCE_URL=http://compliance:3000/api/credential-offers
```

Meta-RegistryとLoireのRegistryは別です。前者は今回配置せず、後者はLoireの証明書・信頼確認に必要なので残しています。OID機能は無効です。Redisは固定版Dispatcherが初期化する内部状態管理用の補助サービスです。

## 前提と起動

Linux / WSL2、Docker Engine、Docker Compose **2.20以降**（include対応）、Git、Python 3が必要です。Ubuntuでは`python3-venv`と`python3-cryptography`を用意してください。cryptographyがなければsetupがvenv内へ41.0.7を導入します。

GitLab・Docker Hub・GitLab Registry・npmと、Gaia-Xのcontext / ontology / SHACL等へのネットワーク接続が必要です。LEI照会はモックへ閉じています。

```sh
git clone https://github.com/takuma-8trees/gaia-x-danube-hands-on.git
cd gaia-x-danube-hands-on
sh run/setup.sh
sh run/up.sh
```

setupが公式ソース取得、Wizard調整、試験用PKI・DID・信頼設定・Compose生成を行います。元のLoireリポジトリを別途cloneする必要はありません。起動後、http://localhost:18888 を開きます。HTTPS API用の18887番もloopbackへ公開します。hostsやOSの信頼ストアの編集は不要です。

ポートを変える場合はsetupの前に`GAIA_HTTP_PORT`と`GAIA_HTTPS_PORT`を設定してください。Dockerの自動サブネット枠が不足する環境では、既存ネットワーク・LAN・VPNと重ならないCIDRを確認し、`LAB_SUBNET`と`LAB_MOCK_SUBNET`を指定してsetupを実行します。設定は生成Composeに保存されます。既存ネットワークの削除は不要です。

## Wizardで試す

ラボ用の参加者鍵を使い、架空組織のParticipant Compliance Credentialを作成します。

1. **Participant compliance → Next → Fill in manually → Next → Start**と進みます。自分の鍵を使う選択を維持します。
2. 組織名に`Example Lab Organization (fictional)`、登録番号種別に`leiCode`、番号に`00000000000000000000`を入力します。住所の国は両方Franceです。
3. ラボ用途のTerms & Conditionsの内容を確認して次へ進みます。
4. 署名方法にPrivate keyを選び、**Load generated LAB key (test only)**で生成した参加者鍵を読み込みます。Issuerは`did:web:gx.localhost:participant`、verification methodは`did:web:gx.localhost:participant#key-1`です。
5. **I want to use my own Credential IDs**を有効にして、Legal Personを`https://gx.localhost/participant/participant.json`、Terms & Conditionsを`https://gx.localhost/participant/terms.json`、Complianceを`https://gx.localhost/participant/compliance.json`にします。DID欄からフォーカスを外すと公開鍵が解決されます。Next → Sign → Nextと進み、Compliance Checkで提出します。ラボではこの提出もDispatcherを通ります。
6. **Issued through /dispatcher**と成功結果を確認し、**Download all credentials**でZIPを取得します。[検証記録](docs/verification.md)に実測範囲を記載しています。

![Dispatcher経由で取得したParticipant Credential](docs/images/wizard-dispatcher-success.png)

公式WizardのGet compliance画面にもDispatcherのExtension一覧が表示される構成です。今回は`GX_LOIRE_COMPLIANCE`だけを有効にしています。管理された外部WalletやOID4VPフローは使いません。

## API経路を比較する

```sh
# Dispatcherが公開する対応Extension
curl -fsS http://localhost:18888/dispatcher/api/ecosystem-compliance/extensions

# Wizardが取得したローカルClearing House情報
curl -fsS http://localhost:18888/api/clearing-houses

# Notary発行 → 参加者署名 → 正常・異常系を両経路で検査
sh run/check.sh
```

試験スクリプトは、ローカルNotaryからLEIのVCを取得して署名を検証し、VPを生成します。Loire直接提出とDispatcher経由の双方で、正常VP、署名改ざん、住所欠落、未信頼CAを試験します。正常応答はHTTP 201、異常応答は400を期待し、返却JWTのPS256署名・issuer・idも独立検証します。実測結果と未確認事項は[検証記録](docs/verification.md)で区別します。

生成鍵は`.runtime/private/`、DIDは`.runtime/public/`、検証結果は`.runtime/evidence/`に保存します。Pythonは試験ドライバであり、常駐Issuerではありません。UI操作時の参加者署名はブラウザ内で行います。

ZIPを`.runtime/evidence/wizard-download/`へ展開して`.venv/bin/python src/loire/verify-download.py`を実行すると、UIから取得した4つのJWTも検証できます。

## 停止・再開

```sh
sh run/down.sh
sh run/up.sh
```

停止しても鍵や成果物は残ります。証明書の有効期間は30日です。新しい鍵でやり直す場合は停止後に`.runtime/`を別名へ退避してsetupを再実行してください。ソースやWizardパッチの更新時は、新規cloneから初期化してください。

診断には`sh run/compose.sh ps`、`sh run/compose.sh logs --tail 100`を使います。初回のWizard依存導入は`sh run/compose.sh exec wizard tail -n 30 /tmp/npm-install.log`で確認できます。生成Composeには秘密鍵が含まれるため、`config`や`inspect`の出力は公開しないでください。

## ディレクトリと改変範囲

```text
docker-compose.yml          生成済みComposeをinclude
src/upstream.lock.json      Wizard・Dispatcher・fixtureの固定コミット
src/upstream/               初期化で取得する公式ソース（Git対象外）
src/loire/                  Loire資材のPKI・構成生成と試験ドライバ
src/lei-mock/               登録番号照会モック
src/Dockerfile.node         Dispatcherのビルド
run/                       セットアップ・Wizard調整・構成・起動・検査・停止
.runtime/                  生成設定・鍵・DID・結果（Git対象外）
```

`src/loire/`はLoire資材の`dae19c8`を基に、保存先とポート、Dispatcher経由の試験を調整しています。Wizardの変更は`run/patch-wizard.py`に集約し、接続先・ラボ用DID解決・試験鍵読み込み・ラボ表示を追加します。公式ブラウザ署名処理とLoire・Dispatcherの検証／ルーティングコードは変更していません。

開発版Wizardの標準オンボーディングはLoireへ直接提出します。今回のパッチは、その提出をWizard自身のDispatcher用関数へ接続するものです。公式版をそのまま起動するだけで全画面がDispatcher経由になる、という意味ではありません。

## 検証の境界

公式GXDCHの認証を取得する環境ではありません。試験用CA・ローカルの信頼リスト・架空番号を使います。Notaryの照会先だけをモックにし、VCの署名・発行とLoireの検証は実装を通します。試験証明書のEV policy OIDは実際のEV認証を意味しません。

Meta-Registryとの動的連携、ETP評価、公式信頼リスト配布、実法人確認、外部Walletは範囲外です。外部のdevelopmentスキーマは可変です。

取得する公式ソースは各LICENSEを保持します。自作資材は[LICENSE](LICENSE)に従います。Loire系イメージとNode・Redis・Caddy・Memgraphのライセンスは各配布元に従います。
