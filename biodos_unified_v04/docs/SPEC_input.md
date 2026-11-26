# 入力ファイル仕様(v0.4)
## 対応(確認済み: テストと実データで動作を確認)
### 1. 標準JSON `.json` (format = "biodos-network/1")
```json
{"format":"biodos-network/1","id":"q3_01","family":"iffl",
 "nodes":[{"id":"X","role":"X","plugs":[{"site":"luxR_bs","effect":"act"}],"attrs":{"degradation":0.02}}, ...],
 "edges":[{"src":"X","dst":"Z","effect":"act","site":"luxR_bs"}, ...],
 "params":[{"src":"px","dst":"py","hill_n":-2.0,"K":0.05}]}
```
- 必須: format, nodes[].id, edges[].src/dst/effect。 role, plugs, site, attrs, params は任意。
- effect: act / rep(別名 activate, repress, +, -, 促進, 抑制 も可)。
- role と plugs を全ノードが持つ場合のみ、役割・部品の違いも同一性に使う。片方でも欠ければ構造と作用・部位のみで比較(結果の根拠に「注意」を表示)。
- ノードID・並び順・辺の順序・空白は同一性に影響しない。同じ(src,dst)の複数辺は未対応(エラー)。
### 2. エッジリストCSV `.csv`
列: `src,dst,effect` 必須。 `site,hill_n,K,src_role,dst_role` 任意。UTF-8(BOM可)。孤立ノードは表現できない。節点の速度定数(分解・生産)は持てない。
### 3. motif項テキスト `.motif` / `.txt`
BioRuleEngineが出力する `motif(名,[protein(...)<==...])` 形式1つ。対応: protein・単一の生産項。 small_molecule・複数生産項はエラーで停止(黙って無視しない)。
## 未対応・未確認(推測で対応済みとしない)
- **SEKINEシミュレータに渡す Parameter.csv**: 逆変換は未実装。順変換(motif→Parameter.csv)も、サンプルとの照合は20行中2行(タンパク質行)のみ一致で、空行の書式に差がある。
- **「数値計算に渡すCSV/JSON」の実ファイル**: 実行ログExcelのInFile/OutFile/ResultFile欄は24,576行すべて空で、実物を確認できていない。仕様が分かり次第、`netio.py` にローダを追加する。
- `.bre` 設計ルール自体の読み込み(解の列挙はBREミニインタプリタ `../biodos_search/bre_mini.py` で別途可能。本パッケージには未統合)。
