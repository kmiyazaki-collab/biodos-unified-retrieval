# 独立した読み直しの依頼文(ChatGPTに貼り付ける)

**重要**: 私(Claude)の読み取り結果は、ChatGPTに見せないでください。独立した読み取りにならなくなります。

## 手順
1. `paper_list.txt` にある論文のPDF(本文)を、ChatGPTに数本ずつ添付する(補遺は不要。ファイル名はそのまま)。
2. 下の依頼文を貼り付ける。
3. 返ってきた表を、`chatgpt_reading_edges.csv`(列: paper,circuit,source,target,effect,confidence)として保存する。
4. `python3 eval/compare_independent_reading.py chatgpt_reading_edges.csv` を実行する。

## 依頼文(日本語)
添付した論文について、本文に書かれている遺伝子制御回路の構造を読み取ってください。

- 対象は、2つ以上の遺伝子・タンパク質・RNAの間の制御関係(促進 act / 抑制 rep)です。外部から加える誘導物質や入力は、節点として入れてもかまいませんが、論文の主題の回路を優先してください。
- 論文に、そのような回路が書かれていない場合は、「no_network」と答えてください。無理に作らないでください。
- 図が読めない場合は、本文の記述だけを根拠にしてください。根拠にした英文を、そのまま短く引用してください。
- 1つの論文に複数の回路がある場合は、circuit列の番号を変えて、すべて書いてください。
- 自己制御(自分自身への矢印)は、書いてよいです(後で除きます)。
- 出力は、次のCSV形式の表だけにしてください(ヘッダ行付き)。

paper,circuit,source,target,effect,confidence,quote,page

- paper: 添付したPDFのファイル名(拡張子なし)
- circuit: 回路の番号(1,2,…)。no_networkの場合は空
- source,target: 節点名(論文の表記)
- effect: act または rep
- confidence: high / medium / low(本文に辺が明示されていればhigh)
- quote: 根拠の英文(短く)
- page: PDFの先頭からのページ番号

## Prompt (English)
For each attached paper, read the genetic regulatory circuit described in the text and output it as edges. Use only activation (act) and repression (rep) between two or more genes/proteins/RNAs. If a paper contains no such circuit, answer "no_network" for that paper; do not invent one. If you cannot read the figures, rely on the text only, and quote the English sentence you relied on. If a paper has several circuits, number them in the circuit column. Output only a CSV table with the header: paper,circuit,source,target,effect,confidence,quote,page.
