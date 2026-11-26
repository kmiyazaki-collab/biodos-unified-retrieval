# -*- coding: utf-8 -*-
"""ローカル完結のWeb画面(標準ライブラリのみ。127.0.0.1にのみバインド。外部への送信なし)。
 画面: ファイル選択(JSON/CSV/motif)→検索→一覧(判定レベル・類似度・根拠・パラメータ差)→行をクリックで相違点と関連する数式候補を表示。"""
import json, os, tempfile, html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from . import netio, core
from .index import Index

PAGE = """<!doctype html><meta charset=utf-8><title>BioDOS 統合検索 v0.4</title>
<style>body{font-family:sans-serif;margin:24px;max-width:1100px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;padding:5px 8px;vertical-align:top;font-size:14px}
th{background:#e8eef7}tr.r:hover{background:#f4f8ff;cursor:pointer}.det{background:#fafafa;font-size:13px}.warn{background:#fff3cd;padding:8px;margin:8px 0}small{color:#555}</style>
<h2>BioDOS 設計ネットワーク 同一・類似検索 v0.4</h2>
<div class=warn>類似度は<b>構造的類似性</b>です。生物学的な機能の同等性は確認されていません(専門家評価は未取り込み)。論文の式との対応は<b>候補</b>(確定済みは0件)です。</div>
<p><input type=file id=f accept=".json,.csv,.motif,.txt"> 上位 <input id=k type=number value=10 style="width:50px">
 範囲 <select id=fam><option value="">全構造(横断)</option><option>iffl</option><option>motif</option><option>file</option></select>
 <label><input type=checkbox id=fx> 数式情報を併用</label> <button onclick=go()>検索</button> <span id=st></span></p>
<div id=out></div>
<script>
async function go(){const f=document.getElementById('f').files[0];if(!f){alert('ファイルを選択してください');return}
 st.textContent='検索中...';const t=await f.text();
 const r=await fetch('/api/search',{method:'POST',body:JSON.stringify({name:f.name,text:t,top:+k.value,family:fam.value,formula:fx.checked})});
 const j=await r.json();st.textContent='';if(j.error){out.innerHTML='<p style=color:#b00020>'+j.error+'</p>';return}
 let h='<p>クエリ: '+j.query.id+'(辺 '+j.query.n_edges+' / ノード '+j.query.n_nodes+')</p><table><tr><th>#<th>ID<th>判定<th>類似度<th>パラメータ差<th>根拠</tr>';
 j.results.forEach((x,i)=>{h+='<tr class=r onclick=det('+i+')><td>'+(i+1)+'<td>'+x.id+'<td>'+x.level_ja+'<td>'+x.similarity+(x.combined!==undefined?'<br><small>数式込み '+x.combined+'</small>':'')+'<td>'+(x.param_distance??'')+'<td>'+x.reasons.slice(0,3).join('<br>')+'</tr><tr id=d'+i+' class=det style=display:none><td colspan=6>'+(x.reasons.join('<br>'))+'</tr>'});
 out.innerHTML=h+'</table><h3>クエリに関連する論文式の候補(正例のみ・符号は未確定)</h3>'+(j.papers.map(p=>'<p><b>辺 '+p.edge+' ('+p.effect+')</b> '+(p.confirmed.length?'確定: '+p.confirmed.map(c=>c.title).join(', '):'確定済み対応なし')+'<br>'+p.candidates.map(c=>'・['+c.label+'] '+c.title+' (形の一致 '+c.score+')').join('<br>')+'</p>').join('')||'<p>辺なし</p>')}
function det(i){const e=document.getElementById('d'+i);e.style.display=e.style.display=='none'?'':'none'}
</script>"""

def make_handler(ix, r7_dir):
    state = {}
    def fx():
        if "f" not in state:
            from .papers import FormulaSupport; state["f"] = FormulaSupport(r7_dir=r7_dir)
        return state["f"]
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, code, body, ctype):
            self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            if self.path == "/": self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path == "/api/status": self._send(200, json.dumps(dict(designs=len(ix))).encode(), "application/json")
            else: self._send(404, b"not found", "text/plain")
        def do_POST(self):
            if self.path != "/api/search": return self._send(404, b"not found", "text/plain")
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                ext = os.path.splitext(req["name"])[1].lower()
                with tempfile.TemporaryDirectory() as td:
                    p = os.path.join(td, "q" + ext); open(p, "w", encoding="utf-8").write(req["text"]); q = netio.load_any(p)
                q["id"] = "クエリ:" + os.path.basename(req["name"])
                f = fx() if req.get("formula") else None
                res = ix.search(q, top=int(req.get("top", 10)), family=req.get("family") or None, formula=f, exclude_self=False)
                papers = []
                if True:
                    try:
                        for (s, t), v in fx().design_support(q, 3).items():
                            papers.append(dict(edge=f"{s}→{t}", effect=v["effect"], confirmed=v["confirmed"], candidates=[{k: c[k] for k in ("title", "label", "score")} for c in v["candidates"]]))
                    except Exception as e: papers = []
                out = dict(query=dict(id=q["id"], n_edges=len(q["edges"]), n_nodes=len(q["nodes"])), results=res, papers=papers)
                self._send(200, json.dumps(out, ensure_ascii=False).encode("utf-8"), "application/json")
            except (netio.FormatError, KeyError, ValueError, json.JSONDecodeError) as e:
                self._send(200, json.dumps(dict(error=html.escape(f"{type(e).__name__}: {e}"))).encode("utf-8"), "application/json")
    return H

def serve(db, port=8765, r7_dir=None):
    ix = Index(db); srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(ix, r7_dir))
    print(f"http://127.0.0.1:{port}/  (索引 {len(ix)} 件。Ctrl+Cで終了)"); srv.serve_forever()
