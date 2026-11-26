# Evaluation designs and how they were generated

The priority-score experiments use 4,839 designs. They are released as data, so the experiments can be repeated without the original logs and without the BioRuleEngine (BRE) software.

| Group | Count | Where it is | How it was generated |
|---|---|---|---|
| IFFL designs (iffl24) | 24 | `data/biodos.sqlite`; also in `data_release/evaluation_designs_4839.json` | Reconstructed from the IFFL design conditions Q2–Q4 by two independent implementations (a BRE-syntax interpreter and a direct enumeration of the conditions); both gave the same 24 designs. This is not a native run of the BRE engine. |
| Log-derived motifs (toggle_log) | 4,476 | `data/biodos.sqlite`; also in the JSON file | The execution log of the three-component toggle-switch problem has 8,192 runs; each run records an Init and a Mod motif (16,384 motifs), which collapse to 4,476 distinct designs (`eval/run_excel.py`; the motif parser is `biodos/motif_io.py`). |
| BRE example designs (bre_example) | 339 | `data/bre_example_motifs_339.tsv` (id, motif text, source file name); also in the JSON file | The distinct, readable `motif(...)` strings in the `Execution Results` sheets of the 20 BRE example result files (`tools/export_evaluation_designs.py`, `biodos/evaldata.py`). |

Released files
- `data/bre_example_motifs_339.tsv` : the final input of the 339 designs. Used automatically by `eval/demo_prioritize.py`, `eval/eval_prioritize_variants.py` and `eval/eval_leave_one_out.py` when the environment variable `BRE_EXAMPLES` is not set.
- `data_release/evaluation_designs_4839.json` : all 4,839 designs in the system's standard format (nodes, roles, plugs, edges with effects and sites, Hill coefficient and K), with a `group` field.
- `tools/export_evaluation_designs.py` : regenerates both files from the original Excel files (set `BRE_EXAMPLES`; the 4,476 log-derived designs are already stored in `data/biodos.sqlite`).

Check: with `data/bre_example_motifs_339.tsv` only (no original Excel files), the demo (`USE_PAPERS=1 python3 eval/demo_prioritize.py`) and the leave-one-out evaluation reproduce `results/demo_prioritize_with_papers_scope272.txt` and `results/eval_leave_one_out_scope272.txt` exactly (4,839 designs, 6 structures).

Included as original files: `data_release/original_files/toggle_switch_3seibun_full_opt_seed2_no_test.xlsx` (the 8,192-run log) and `data_release/original_files/bre_example_results/*/*_results.xlsx` (the 20 BRE example result files). Not included: the BRE software.

## Regeneration from the original Excel files (included in this release)
1. Original log Excel (8,192 runs) → 16,384 motifs → 4,476 distinct designs: `biodos/build.py` (index construction; `biodos_cli.py` build with the log file) and `eval/run_excel.py` (restoration and checks). Distinct designs are identified by the SHA-256 of the motif text.
2. 20 BRE example result files → 339 distinct readable designs: `biodos/evaldata.py: extract_from_excels` and `tools/export_evaluation_designs.py`.
3. `tools/verify_regeneration.py` repeats both steps from the original files and compares them with the released data: `LOG_XLSX=data_release/original_files/toggle_switch_3seibun_full_opt_seed2_no_test.xlsx BRE_EXAMPLES='data_release/original_files/bre_example_results/*/*_results.xlsx' python3 -I tools/verify_regeneration.py` (run from `biodos_unified_v04/`, with paths prefixed by `../`). Result on 2026-11-22: 8,192 runs / 16,384 motifs / 4,476 designs match the index (SHA-256 and design ID); 339 designs match `data/bre_example_motifs_339.tsv` exactly.
