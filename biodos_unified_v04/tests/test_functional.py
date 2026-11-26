# -*- coding: utf-8 -*-
"""機能検証(正解が構成上わかっているケースで、検索機能が仕様どおり動くかを確認)。性能評価ではない。 実行: python -m unittest discover -s tests -v"""
import sys, os, json, csv, copy, tempfile, unittest, itertools, threading, urllib.request, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from biodos import netio, core, structural_cases as SC
from biodos.index import Index
from biodos.expert import evaluate, EXPECT
import openpyxl

IFFL = [netio.design_from_iffl(c) for c in SC.enumerate_cases()]
MOTIF = ("motif(t,[protein(px,[degradation_rate(0.023),init_value_variance(0.05),constant_production(0.001)])<==1:::[maximum_production(0.001)]@mul_sigmoid<<[py([hill_coefficient(-2.0),dissociation_constant(0.05)]),pz([hill_coefficient(-2.0),dissociation_constant(0.05)])],"
         "protein(py,[degradation_rate(0.023),init_value_variance(0.05),constant_production(0.001)])<==1:::[maximum_production(0.001)]@mul_sigmoid<<[px([hill_coefficient(-2.0),dissociation_constant(0.05)]),pz([hill_coefficient(-2.0),dissociation_constant(0.05)])],"
         "protein(pz,[degradation_rate(0.023),init_value_variance(0.05),constant_production(0.001)])<==1:::[maximum_production(0.001)]@mul_sigmoid<<[px([hill_coefficient(-2.0),dissociation_constant(0.05)]),py([hill_coefficient(-2.0),dissociation_constant(0.05)])]])")

def renamed(d, new_id="r"):
    m = {n: "n%d" % i for i, n in enumerate(reversed(list(d["nodes"])))}
    nodes = {m[n]: v for n, v in reversed(list(d["nodes"].items()))}
    return netio.make_design(new_id, nodes, [(m[s], m[t], e, x) for s, t, e, x in reversed(d["edges"])], {(m[k[0]], m[k[1]]): v for k, v in d["params"].items()}, d["family"])

class T(unittest.TestCase):
    def test_iffl_counts_and_levels(self):
        c = collections.Counter(c["rule"] for c in SC.enumerate_cases()); self.assertEqual(dict(c), {"q2": 2, "q3": 12, "q4": 10})
        lv = collections.Counter(core.identity_level(a, b)[0] for a, b in itertools.combinations(IFFL, 2))
        self.assertEqual(dict(lv), {"network_identical": 14, "signed_topology": 167, "different": 95})   # 既存v0.3(別実装)の結果と一致

    def test_rename_reorder_is_same(self):
        for d in IFFL[:8]:
            self.assertEqual(core.identity_level(d, renamed(d))[0], "network_identical"); self.assertEqual(core.similarity(d, renamed(d))[0], 1.0)

    def test_file_vs_network_identity(self):
        with tempfile.TemporaryDirectory() as td:
            a, b, c = (os.path.join(td, n) for n in ("a.json", "b.json", "c.json"))
            netio.save_json(IFFL[0], a); open(b, "wb").write(open(a, "rb").read()); j = json.load(open(a)); j["id"] = "other"; json.dump(j, open(c, "w"), indent=3)
            A, B, C = map(netio.load_any, (a, b, c))
            self.assertEqual(core.identity_level(A, B)[0], "file_identical")          # バイト一致
            self.assertEqual(core.identity_level(A, C)[0], "network_identical")       # 記述(空白・id)は違うが同じネットワーク
            self.assertNotEqual(A["meta"]["sha256"], C["meta"]["sha256"])

    def test_three_formats_same_network(self):
        with tempfile.TemporaryDirectory() as td:
            d = netio.design_from_motif(MOTIF, "m"); jp = os.path.join(td, "m.json"); netio.save_json(d, jp)
            cp = os.path.join(td, "m.csv")
            with open(cp, "w", newline="") as f:
                w = csv.writer(f); w.writerow(["src", "dst", "effect", "hill_n", "K"]); [w.writerow([s, t, e, d["params"][(s, t)][0], d["params"][(s, t)][1]]) for s, t, e, _ in d["edges"]]
            mp = os.path.join(td, "m.motif"); open(mp, "w").write(MOTIF)
            J, Cc, M = map(netio.load_any, (jp, cp, mp))
            self.assertEqual(core.identity_level(M, J)[0], "network_identical")        # motif と JSON(属性込み)
            self.assertEqual(core.identity_level(M, Cc)[0], "design_same")             # CSVは節点の速度定数を持たない→パラメータ除く同一
            self.assertTrue(core.param_distance(M, J) == 0.0)

    def test_edit_operations(self):
        d = IFFL[2]; base = len(d["edges"])
        rm = netio.make_design("rm", d["nodes"], d["edges"][1:], family="iffl")
        ad = netio.make_design("ad", d["nodes"], d["edges"] + [("W", "X", "rep", "tetR_bs")], family="iffl")
        s = d["edges"][0]; fl = netio.make_design("fl", d["nodes"], [(s[0], s[1], "rep" if s[2] == "act" else "act", s[3])] + d["edges"][1:], family="iffl")
        for x in (rm, ad, fl):
            lv, _ = core.identity_level(d, x); self.assertEqual(lv, "different"); sim, ev, cost = core.similarity(d, x); self.assertTrue(0 < sim < 1); self.assertEqual(cost, 1); self.assertTrue(ev)
        self.assertTrue(any("作用が異なる" in e for e in core.similarity(d, fl)[1]))
        rm2 = netio.make_design("rm2", d["nodes"], d["edges"][2:], family="iffl")
        self.assertLess(core.similarity(d, rm2)[0], core.similarity(d, rm)[0])           # 編集が増えるほど類似度が下がる

    def test_cross_structure_search(self):
        ix = Index(); ix.add_many(IFFL + [netio.design_from_motif(MOTIF, "toggle")])
        r = ix.search(ix.designs["toggle"], top=3, family="iffl"); self.assertTrue(all(x["level"] == "different" and 0 < x["similarity"] < 1 and x["reasons"] for x in r))
        r = ix.search(IFFL[0], top=30); self.assertEqual(r[0]["level"], "network_identical"); self.assertIn("toggle", [x["id"] for x in r])

    def test_nearest_neighbour_exact_after_edit(self):
        """回帰テスト: 類似度キャッシュのキー衝突(v0.4開発中に頑健性評価で発見)で最近傍がずれた事例 q3_11 / q4_09"""
        ix = Index(); ix.add_many(IFFL)
        for cid in ("q3_11", "q4_09"):
            d = ix.designs[cid]; q = netio.make_design("q", d["nodes"], d["edges"][1:], family="iffl")
            best = min(core.similarity(q, x)[2] for x in IFFL)
            self.assertEqual(ix.search(q, top=1, exclude_self=False)[0]["edit_cost"], best)

    def test_param_distance_uses_best_alignment(self):
        """回帰テスト: 対称な構造(トグルスイッチ)でノード名の入れ替えだけ違う2設計は、同一と判定され、パラメータ距離も0(v0.4開発中に事例検索で発見)"""
        a = netio.design_from_motif(MOTIF, "a")
        sw = {"px": "py", "py": "px", "pz": "pz"}
        nodes = {sw[n]: v for n, v in a["nodes"].items()}
        nodes["px"]["attrs"] = dict(nodes["px"]["attrs"], max_production=1.0)         # 非対称な属性を与える
        a2 = netio.make_design("a2", {**a["nodes"], "px": dict(a["nodes"]["px"], attrs=dict(a["nodes"]["px"]["attrs"], max_production=1.0))}, a["edges"], a["params"], "motif")
        b2 = netio.make_design("b2", {**a2["nodes"], "px": a2["nodes"]["py"], "py": a2["nodes"]["px"]}, a["edges"], a["params"], "motif")
        self.assertEqual(core.identity_level(a2, b2)[0], "network_identical"); self.assertEqual(core.param_distance(a2, b2), 0.0)

    def test_invalid_files(self):
        with tempfile.TemporaryDirectory() as td:
            def w(name, text): p = os.path.join(td, name); open(p, "w").write(text); return p
            with self.assertRaises(netio.FormatError): netio.load_any(w("a.csv", "src,dst,effect\nA,B,maybe\n"))
            with self.assertRaises(netio.FormatError): netio.load_any(w("b.csv", "src,dst\nA,B\n"))
            with self.assertRaises(netio.FormatError): netio.load_any(w("c.json", json.dumps({"format": "x"})))
            with self.assertRaises(netio.FormatError): netio.load_any(w("d.xyz", ""))
            with self.assertRaises(netio.FormatError): netio.make_design("e", {"A": None}, [("A", "Z", "act", None)])

    def test_expert_import_with_synthetic_answers(self):
        """合成の回答(テスト用)。実際の専門家評価ではない。取り込み・集計の動作確認のみ。"""
        ix = Index(); ix.add_many(IFFL)
        pairs = [(IFFL[0], IFFL[1]), (IFFL[0], IFFL[2]), (IFFL[2], IFFL[10])]
        with tempfile.TemporaryDirectory() as td:
            sh, ky = os.path.join(td, "s.xlsx"), os.path.join(td, "k.xlsx")
            wb = openpyxl.Workbook(); ws = wb.active; ws.title = "判定"; ws.append(["番号", "図", "A", "B", "回答", "理由", "意見"])
            kb = openpyxl.Workbook(); ks = kb.active; ks.append(["番号", "A", "B", "自動"])
            for i, (a, b) in enumerate(pairs, 1):
                lv = core.identity_level(a, b)[0]; ans = {"network_identical": "同一", "signed_topology": "類似", "different": "異なる"}[lv] if i < 3 else "判断困難"
                ws.append([i, None, "", "", ans, None, None]); ks.append([i, a["id"], b["id"], lv])
            wb.save(sh); kb.save(ky)
            from biodos.expert import read_answers
            r = evaluate(read_answers(sh, ky), ix, os.path.join(td, "e.sqlite")); self.assertEqual((r["n"], r["n_judged"], r["n_agree"]), (3, 2, 2))

    def test_web_api(self):
        from biodos.web import make_handler
        from http.server import ThreadingHTTPServer
        ix = Index(); ix.add_many(IFFL); srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(ix, None)); threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as td:
                p = os.path.join(td, "q.json"); netio.save_json(renamed(IFFL[0], "qq"), p)
                req = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/api/search", json.dumps(dict(name="q.json", text=open(p).read(), top=3)).encode())
                j = json.load(urllib.request.urlopen(req)); self.assertEqual(j["results"][0]["level"], "network_identical")
                req = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/api/search", json.dumps(dict(name="q.xyz", text="")).encode()); self.assertIn("error", json.load(urllib.request.urlopen(req)))
        finally: srv.shutdown()

    def test_prioritize_degree_scoring(self):
        import networkx as nx
        from biodos import prioritize as P
        from biodos.netio import make_design
        tog = make_design("t", {n: {} for n in "abc"}, [(s, t, "rep", None) for s in "abc" for t in "abc" if s != t])
        def lit(label, edges, k=0):
            g = nx.DiGraph()
            for a, b, e in edges: g.add_edge(a, b, eff=e)
            return dict(label=label, paper=f"{label}{k}", where=f"{label}:{k}", graph=g, core={f"{a}>{b}": e for a, b, e in edges})
        mutual = [("u", "v", "rep"), ("v", "u", "rep")]; star = [("p", "q", "rep"), ("p", "r", "rep")]
        self.assertEqual(P.assess(tog, [lit("pos", mutual)])["score"], 0.5)
        self.assertEqual(P.assess(tog, [lit("neg", mutual)])["score"], -0.5)
        r = P.assess(tog, [lit("pos", mutual), lit("neg", mutual)]); self.assertEqual(r["score"], 0.0); self.assertTrue(r["flag"])
        # 正例15本と負例1本: 負例1本で打ち消されない
        r = P.assess(tog, [lit("pos", mutual, k) for k in range(15)] + [lit("neg", mutual)]); self.assertGreater(r["score"], 0.8)
        # 同じ論文の複数の系は1本と数える
        a, b = lit("pos", mutual), lit("pos", mutual); b["where"] = a["where"] + "#2"
        self.assertEqual(P.assess(tog, [a, b])["n_pos_papers"], 1)
        self.assertEqual(P.assess(tog, [lit("neg", star)])["neg_degree"], 0.333)   # 余分な辺があると一致度は下がる(2/6)
        self.assertEqual(P.assess(tog, [lit("pos", [("u", "v", "act")])])["score"], 0.0)  # 作用が違えば一致しない

if __name__ == "__main__": unittest.main()
