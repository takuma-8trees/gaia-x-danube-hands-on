# Gaia-X Danube hands-on

DanubeのBasic Complianceへ、ローカルで署名したVC/VPを提出するハンズオンです。直接提出とDispatcher経由を比較し、返却Credentialの署名を独立して検証します。記事は含めません。

> **検証状況（2026-11-28）**：公式3サービスのソースビルドとローカル生成処理の単体試験は成功しています。Dockerのネットワーク枠不足、その後のWSL接続障害で起動・API通し検証は未完了です。以下のHTTP結果は確認すべき期待値です。動作確認済みリリースのタグは付けていません。

## Tech Stack

| 部品 | 固定版 | 役割 |
|---|---|---|
| gx-basic-functions | 1.2.0 | DID解決、JWT署名検証、SHACL検証 |
| basic-compliance-engine | 1.0.1 | 検証を呼び出し、結果のVCをPS256署名して返す |
| gx-compliance-dispatcher | 1.2.0 + ラボ用パッチ | `GX_BASIC_COMPLIANCE`をBasic Complianceへ転送 |
| gaia-x-meta-registry | 固定コミット | エコシステム記述・スキーマをローカルで参照 |
| Node.js / Caddy | Composeにdigest固定 | 公式ソースのビルド・実行、APIとDIDの公開 |
| Python 3 + cryptography | 検証環境は41.0.7 | 試験用PKI・VC/VP生成、API試験、返却署名の独立検証 |

公式ソースのコミットは[`src/upstream.lock.json`](src/upstream.lock.json)に固定しています。`src/upstream/`へ初期化時に取得します。既存のDownloadsディレクトリやLoireラボには依存しません。

```mermaid
flowchart LR
  P[Python: Issuer / Holder試験ドライバ] --> G[Caddy localhost:18888]
  G --> D[Dispatcher]
  D --> C[Basic Compliance]
  G --> C
  C --> B[Basic Functions]
  B --> I[Caddy: Issuer / Holder DID over HTTPS]
  B --> S[Gaia-X context / ontology / SHACL]
  G --> M[Meta-Registryの静的ファイル]
```

常駐コンテナは4つです。Meta-RegistryとDIDはCaddyが公開します。Meta-Registryは資料として参照し、Dispatcherによる動的な検証先発見には接続していません。

## 前提

- LinuxまたはWSL2、Docker EngineとCompose v2、Git、Python 3。
- Ubuntuでは`python3-venv`と`python3-cryptography`を準備してください。cryptographyがなければsetupがvenv内へ41.0.7をインストールします。
- 初回はGitLab・Docker Hub・npmへ接続します。検証時もGaia-Xのdevelopment context / ontology / SHACL等を取得するためインターネット接続が必要です。
- ホストの公開ポートは`127.0.0.1:18888`のみ。試験用CAのOSへのインストールやhosts編集は不要です。
- 検証状況は[`docs/verification.md`](docs/verification.md)を参照してください。

## 1. 取得・初期化・起動

```sh
git clone https://github.com/takuma-8trees/gaia-x-danube-hands-on.git
cd gaia-x-danube-hands-on
sh run/setup.sh
sh run/up.sh
```

`setup.sh`が公式ソース取得、Dispatcherパッチ適用、鍵・証明書・DID・テストVP生成を行います。`up.sh`がソースからビルドし、起動を待ちます。初回ビルドは数分かかります。

ポートやComposeプロジェクト名を変える場合は、起動前に以下を指定し、以降も同じ値を使います。

```sh
export LAB_PORT=18889
export COMPOSE_PROJECT_NAME=gaiax-danube-second
```

## 2. 触ってみる

| 入口 | URL |
|---|---|
| Basic Functions Swagger UI | http://localhost:18888/basic-functions/docs |
| Dispatcher Swagger UI | http://localhost:18888/dispatcher/docs |
| Meta-Registry原本 | http://localhost:18888/meta-registry/README.md |
| エコシステム記述 | http://localhost:18888/meta-registry/docs/ecosystems/ |

Swagger UIは公式APIの操作画面です。専用Wizardは追加していません。

```sh
# 有効なscopeを確認
curl -fsS http://localhost:18888/dispatcher/api/ecosystem-compliance/

# IssuerのDIDと証明書内公開鍵の整合性を確認
curl -fsS 'http://localhost:18888/basic-functions/api/did/did%3Aweb%3Aissuer.did.local/verification'

# VPを再生成。有効期間は1時間
.venv/bin/python run/fixtures.py

# Basic Complianceへ直接提出
curl --fail-with-body -sS \
  'http://localhost:18888/basic-compliance/validateAndSignVcFromVp?vcid=urn:uuid:manual-direct' \
  -H 'Content-Type: application/vp+jwt' -H 'Accept: application/vc+jwt' \
  --data-binary @.lab/presentation.vp.jwt

# 同じVPをDispatcher経由で提出
curl --fail-with-body -sS \
  'http://localhost:18888/dispatcher/api/ecosystem-compliance/GX_BASIC_COMPLIANCE?vcid=urn:uuid:manual-dispatcher' \
  -H 'Content-Type: application/vp+jwt' -H 'Accept: application/vc+jwt' \
  --data-binary @.lab/presentation.vp.jwt
```

直接提出は`signedComplianceCredentialJwt`を含むJSON、Dispatcher経由はJWT文字列を返します。成功時はHTTP 201です。異なる`vcid`・時刻を持つため、JWT全体の文字列一致では比較しません。

## 3. 正常系・異常系と成果物を確認

```sh
sh run/check.sh
```

VPを更新し、次を検査します。失敗すると非ゼロで終了します。

- Meta-RegistryとIssuer DIDへのアクセス。
- 直接提出とDispatcher経由のHTTP 201。
- 返却JWTのPS256署名、issuer、指定したid、`gx:LabelCredential`型、参照Credential件数。
- 署名後に改ざんしたVP、住所を欠落させて正しく再署名したVPの拒否。

結果は`.lab/evidence/results.json`、返却VCの内容は`.lab/evidence/*.decoded.json`です。`.lab/credentials.json`で入力VCを確認できます。生成データはGit対象外です。

生成処理だけを試験する場合は`.venv/bin/python run/test_fixtures.py`を実行します。APIの通し検証を代替する試験ではありません。

## 4. 停止・再開

```sh
sh run/down.sh
# 再開
sh run/up.sh
sh run/check.sh
```

`down.sh`はこのComposeプロジェクトのみ停止します。鍵や成果物は`.lab/`に残ります。証明書は生成から30日間有効です。鍵を新しくしたい場合や期限切れ時は、停止して`.lab/`を別名へ退避し、setupを再実行してください。配布元コミットを変更する場合は、新規cloneから初期化してください。

診断には`sh run/compose.sh ps`と`sh run/compose.sh logs --tail 100`を使います。Composeには鍵を環境変数として渡すため、`config`や`inspect`の出力を公開しないでください。

Dockerが`all predefined address pools have been fully subnetted`を返す場合は、既存ネットワークやLAN・VPNと重ならないCIDRを確認し、`export LAB_SUBNET=<空いているCIDR>`を設定してください。ラッパーが`docker-compose.network.yml`を追加します。既存ネットワークの一括削除は不要です。再開・停止時にも同じ設定を使います。

## 対象範囲

この固定版のBasic Complianceは、署名、DIDの公開鍵と証明書の整合性、SHACLを確認します。`isTrusted=true`でのRegistry照会は呼ばず、公式信頼リストに基づく発行者の受け入れを実証する構成ではありません。Registryは配置せず、誤って外部Registryへ問い合わせない設定にしています。

入力は`Example Danube Lab (fictional)`と架空番号の試験データです。登録番号VCもローカルIssuerが署名します。Notary、GLEIF/VIESへの照会、実法人確認、公式GXDCHの認証取得は含みません。Loire、IMX、EUDIも対象外です。

返却署名はラボで生成した証明書の公開鍵で検証します。公式信頼基盤につながる証明書の検証や、発行主体の権限確認を意味しません。Meta-Registryは固定ソースですが、外部のdevelopmentスキーマは将来変わる可能性があります。

## ディレクトリ

```text
docker-compose.yml       4コンテナの配線
src/upstream.lock.json   公式ソースの固定コミット
src/upstream/            setupで取得（Git対象外）
src/patches/             DispatcherのBasic接続パッチ
src/Dockerfile.node      npm ciでビルド
src/Caddyfile            API・DID・Meta-Registryの公開
run/                    初期化・起動・生成・検証・停止
docs/verification.md    実測結果と未確認範囲
.lab/                   生成鍵・証明書・DID・VC/VP・検証結果（Git対象外）
```

## 出典と改変

公式ソースは[Gaia-X Danube components](https://gitlab.com/gaia-x/lab/gaia-x-danube-components)の4リポジトリから取得し、それぞれのLICENSEを保持します。対象ソースはEPL-2.0です。Dispatcherの改変は[`src/patches/dispatcher-basic.patch`](src/patches/dispatcher-basic.patch)で公開します。Basic FunctionsとBasic Complianceのアプリケーションコードは変更していません。ビルドは共通Dockerfileに置き換えています。

自作のハンズオン資材とDispatcherへの変更は、このリポジトリの[LICENSE](LICENSE)（EPL-2.0）で提供します。Node.js、Caddyと依存パッケージには各配布物のライセンスが適用されます。
