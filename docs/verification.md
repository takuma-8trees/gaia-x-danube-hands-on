# 検証記録

記録日：2026-11-28 JST。

## 実行環境

- Windows ARM64 / WSL Ubuntu 24.04 / aarch64
- Docker Engine 28.4.0、Compose 2.39.2
- WSL Python cryptography 41.0.7
- 生成処理の単体試験：Windows側のPythonでも実施
- Node / Caddy：docker-compose.ymlに記載したdigest。確認したローカルNodeイメージはarm64

## 成功

1. GitLabから4つの公式ソースを固定コミットで取得。
2. DispatcherのGX_BASIC_COMPLIANCEアダプターパッチ適用。
3. setupによる鍵・証明書・DID・署名済みVP生成、Compose設定検査。
4. npm ciとTypeScriptビルド：Basic Functions、Basic Compliance、Dispatcherの3つとも成功。Dockerイメージ作成まで完了。
5. 生成処理の単体試験：VC/VP署名、改ざん拒否、DID内JWKと証明書の公開鍵一致、TLS SAN、秘密鍵の再利用、架空の組織名・番号への置換。
6. 配布リポジトリを別ディレクトリへ新規cloneし、Windows側で`run/setup.py`による公式4ソース取得とパッチ適用、`run/test_fixtures.py`の成功を再確認。Docker起動を含むREADME全手順の完走ではない。

## 未完了

`docker compose up`が次のホスト環境エラーでネットワーク作成に失敗。

```text
all predefined address pools have been fully subnetted
```

既存ネットワークは削除していない。任意の空きサブネットを`LAB_SUBNET`で指定するoverrideを追加したが、その後WSLが`Wsl/Service/0x8007274c`を返し、起動を再試行できなかった。

未確認：4コンテナの起動、API正常系・異常系、返却Credentialの実データ、Swagger画面操作、新規cloneからのREADME全手順完走、AMD64。

`run/check.py`のHTTP 201 / 400は期待値であり、今回の観測結果ではない。元のgxdch-v3ラボの結果をこの独立構成の実測として転記していない。

## 再開手順

1. WSLが応答することを確認する。
2. Docker既存ネットワークとLAN/VPNの経路を確認。自動割当枠が不足する場合のみ、空きCIDRを`LAB_SUBNET`へ指定する。
3. `sh run/setup.sh`、`sh run/up.sh`、`sh run/check.sh`を実行。
4. `.lab/evidence/`内の返却VC・検証結果を確認。
5. 新規cloneから同じ手順を繰り返し、この記録を更新する。

## 再現性の境界

公式ソース、npm lockfile、ベースイメージは固定。development context / ontology / SHACL等の外部取得資材は固定していない。リリース認証、公式信頼リスト、登録番号照会、Notaryは検証範囲に含まない。
