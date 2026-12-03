# Gaia-X Danube hands-on 

[Loireハンズオン](https://github.com/takuma-8trees/gaia-x-loire-hands-on/tree/dae19c8)を土台に、Dispatcher対応の公式WizardとDispatcherを接続するラボです。
詳しくはNTT DATA TECHの該当記事をご覧ください。

## 参考元

- [Loireハンズオン（dae19c8）](https://github.com/takuma-8trees/gaia-x-loire-hands-on/tree/dae19c8)
- [公式Wizard](https://gitlab.com/gaia-x/lab/wizards/compliance-wizard/-/tree/25f62dd0df576d53498f83cf45520a7054db52bf)
- [公式Dispatcher](https://gitlab.com/gaia-x/lab/gaia-x-danube-components/gx-compliance-dispatcher/-/tree/46fdaab278d6fa5e6516fe57ec254325a583218e)
- [公式Compliance（fixture取得元）](https://gitlab.com/gaia-x/lab/compliance/gx-compliance/-/tree/1574cd8d503f0b7046690850fe36d1c672a94e04)

取得先と固定コミットは [src/upstream.lock.json](src/upstream.lock.json) を参照してください。

## 既存ソフトウェアの利用範囲

Loireハンズオンの構成・テスト資材を引き継ぎ、公式Wizard、Dispatcher、Loireのサービスを組み合わせます。公式Wizardはローカル向けに変更します。本リポジトリはGaia-X公式配布物ではありません。

## 本リポジトリでの変更・追加内容

- `run/patch-wizard.py`：Dispatcherへの接続、DID解決、テスト鍵読み込みなどのローカル向け変更。ブラウザ署名処理は維持。
- `run/setup.py`、`run/configure.py`、`docker-compose.yml`、`src/Dockerfile.node`：固定ソース取得・ラボ構成と起動用資材。
- `src/loire/`、`src/lei-mock/`：Loireハンズオン由来の資材。
- `run/check.py` 等：ラボ動作確認。検証記録は [docs/verification.md](docs/verification.md) を参照。

学習用のローカル環境であり、公式認証や本番運用を目的としません。

## ライセンス

本リポジトリの独自実装および公式Wizardの改変用スクリプトは、原則として [Eclipse Public License 2.0 (EPL-2.0)](LICENSE) の下で提供します。Loireハンズオン由来の資材も、著作権者が許諾できる部分は本リポジトリではEPL-2.0で提供します。第三者由来のコード、fixture、依存ソフトウェアにはそれぞれの元のライセンスおよび著作権表示を維持します。
