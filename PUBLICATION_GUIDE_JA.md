# BioDOS v0.4.3: GitHub / Zenodo 公開・編集部への提出手順

## 公開前のチェック

1. このパッケージを原本として保存し、`README_release.md` と `DATA_PROVENANCE.md` を確認します。
2. コード、データの権利、共著者の了承、JST/所属機関の公開条件を確認します。第三者PDFとBRE本体は同梱していません。
3. `SHA256SUMS.txt` でファイル整合性を検証し、テストを実行します。
4. データの公開を行う前に、投稿時の Availability statement と後述の公開先を一致させます。

## GitHub に置く

1. https://github.com にログインして **New repository** を選び、例 `biodos-unified-retrieval` を作成します。公開するなら **Public**。ライセンス等の自動生成は不要（同梱済み）。
2. 配布ZIPを展開し、**中身をリポジトリ直下へ**アップロードします。ZIPそのものだけを登録しないでください。ファイル数が多い場合は GitHub Desktop または git CLI でフォルダを追加する方が確実です。
3. ローカルの展開済みフォルダで `git init`, `git add .`, `git commit -m "BioDOS v0.4.3 research release"` を行い、GitHub画面に示されたリモート登録・push手順に従います。既存のリモートがあればその案内を優先します。
4. GitHubリポジトリで `README_release.md`, `LICENSE`, `LICENSE_data_CC-BY-4.0.txt`, `data_release/`, `biodos_unified_v04/` が読めることを確認します。

## Zenodo DOIを付ける（GitHub連携）

1. https://zenodo.org にログインし、プロフィールの GitHub からGitHubアカウントを連携します。
2. **Sync now** → 対象リポジトリの連携を有効化します。**GitHubのReleaseを作る前に**設定してください。
3. GitHubで **Releases → Draft a new release** から `v0.4.3` タグでリリースを作成します。GitHubに登録した公開対象ファイルだけが対象になることを確認します。
4. Zenodoで自動取り込みされたリリースの公開ページとDOIを確認します。Zenodo版（特定バージョン）の DOI と GitHubのURLを保存してください。
5. DOI登録後、投稿システム上の Availability statement と原稿の記載を、実際のURL・DOIに更新します。実際のDOIが確定する前に架空の識別子を記載しないでください。

**別法：Zenodoへ直接アップロード**。コードとデータをまとめたZIPをZenodoの New upload に登録し、Resource typeをSoftwareまたはDatasetとして公開できます。GitHub連携による自動アーカイブと直接アップロードの**両方を同一版に対して行うと、重複DOI**が生じ得るため、どちらか一つの経路を選ぶことを推奨します。

## BMC Bioinformaticsへ

- 改訂した英文本文の `Availability of data and materials` に、入力データの元の収集・生成方法、提供範囲、GitHub URLとZenodo DOI（公開後）を明記します。
- 投稿システムのData Availability欄を、本文と同一にします。
- 編集部へのpoint-by-point responseでは、コードをGitHub/Zenodoで閲覧できることをURL付きで伝えます。
- 修正履歴・Wordコメント・ハイライトを除いたclean原稿を提出します。
- 本投稿の編集部からの修正期限は2026-12-05です。投稿IDは編集部メールで確認してください。
