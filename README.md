# BioDOS Unified Retrieval System v0.4.3

**Research software and reproducibility materials — 2026-11-26 distribution.**

Companion materials to the submitted manuscript:

*Hierarchical identity assessment and structural similarity retrieval for biomolecular network designs, with graded prioritization against literature-derived networks* (Miyazaki, Kodama, Yamamura and Kiga), submitted to *BMC Bioinformatics*.

This is a **prototype for exploratory retrieval and literature-linked candidate prioritization**, not a validated prediction of experimental success. The positive/negative paper labels indicate judged *usefulness of the papers to BioDOS*, not experimental success/failure of their networks.

## Dataset provenance and scope

The dataset was produced within the BioDOS collaborative research project, not downloaded as a single external benchmark. The project researchers previously reviewed and labelled 272 scientific papers (109 positive, 163 negative). Text-based reading of those papers and rule-based recovery of recorded equations yielded candidate regulatory graphs; the scoring reference includes **81 networks from 70 papers** (67 text-derived and 14 equation-derived; 69 positive and 12 negative networks). Expert validation of every extracted edge has **not** yet been performed.

The evaluated designs comprise **4,839 designs in six distinct signed-topology structures**: 24 IFFL designs reconstructed from BRE Q2–Q4 demonstration rules; 4,476 distinct parameterised motifs deduplicated from 8,192 computational runs; and 339 motifs extracted from 20 BRE example result workbooks. The IFFL Q1–Q4 rules demonstrate the need for new transcription-factor parts and were **not** intended to export the common simulation-ready network-file format. The 24 IFFL designs were reconstructed by two implementations, **not** by running the native BRE engine. Nine additional textbook-derived motifs are used as proxy candidates and are not BioDOS outputs.

No copyrighted full-paper PDFs, original project literature-summary workbooks, or the BioRuleEngine application itself are distributed here. Bibliographic paper indices and project-generated, redistributable derivatives are included; the 20 BRE result workbooks and the 8,192-run Excel log **are included**, consistent with the directory listing below. This package is **not** a claim that all source-paper networks have been independently verified.

## Directory guide

- `biodos_unified_v04/biodos/`, `biodos_cli.py`: prototype source and local interface.
- `biodos_unified_v04/eval/`: evaluation scripts used to assess retrieval, edits, literature matching and prioritisation.
- `biodos_unified_v04/tests/`: 12 automated functional tests.
- `biodos_unified_v04/results/`: current evaluation outputs; the obsolete `previous_before_scope272/` archive is excluded from this review-ready distribution.
- `biodos_unified_v04/data/biodos.sqlite`: index of 24 IFFL and 4,476 log-derived designs.
- `biodos_unified_v04/data/bre_example_motifs_339.tsv`: 339 example-derived motifs; no BRE executable required.
- `data_release/evaluation_designs_4839.json`: the complete 4,839-design released dataset.
- `data_release/literature_networks_used_for_scoring.json`, `regulatory_edges_of_literature_networks.csv`, `networks_from_project_equations.json`: literature-derived networks and regulatory edges.
- `data_release/literature_records_classification.csv`, `pdf_index_papers.csv`, `record_id_prefix_mapping.csv`: classification, paper identity/source indexes and supplement-to-dataset ID mapping. These are project-derived records; article PDFs themselves are absent.
- `data_release/original_files/toggle_switch_3seibun_full_opt_seed2_no_test.xlsx`: original 8,192-run simulation log.
- `data_release/original_files/bre_example_results/`: all **20** original example-result Excel workbooks.
- `biodos_unified_v04/independent_reading/`: materials for the exploratory text-reading comparison; not an expert-confirmed ground truth.
- `biodos_unified_v04/docs/EVALUATION_DESIGNS.md`: counts and reconstruction details; `tools/verify_regeneration.py` verifies derivations against included original Excel files.
- `DATA_PROVENANCE.md`: provenance, limits, and mapping of materials to manuscript.
- `SHA256SUMS.txt`: checksums of all files in this distribution (excluding itself).

## Run with Python

Developed with Python 3.13. The pinned package versions are in `requirements.txt`. The core evaluation can run offline without BRE itself or the copyrighted source PDFs.

```bash
python -m venv .venv
# Activate your environment (Windows: .venv\Scripts\activate; macOS/Linux: source .venv/bin/activate)
python -m pip install -r requirements.txt
cd biodos_unified_v04
python -m unittest discover -s tests -v
USE_PAPERS=1 python eval/demo_prioritize.py
python eval/eval_leave_one_out.py
python biodos_cli.py search --db data/biodos.sqlite --file data/samples/iffl_q3_01_renamed_reordered.json --top 5
```

On Windows PowerShell, use `$env:USE_PAPERS='1'; python eval/demo_prioritize.py` in place of the Unix environment-variable prefix. A fast example for rebuilding the source-derived dataset is given in `biodos_unified_v04/docs/EVALUATION_DESIGNS.md`. From `biodos_unified_v04/` you can verify both original Excel source sets with:

```bash
LOG_XLSX=../data_release/original_files/toggle_switch_3seibun_full_opt_seed2_no_test.xlsx BRE_EXAMPLES='../data_release/original_files/bre_example_results/*/*_results.xlsx' python tools/verify_regeneration.py
```

The original R7 project summary Excel workbooks are **not** present. Scripts requiring those private originals need `BIODOS_R7` to point to copies the operator is authorised to access; the scoring and retrieval checks above use released derived materials instead. Results depend on software/library versions and should not be interpreted as biological validation.

## Licensing and citation

Source code: **MIT** (`LICENSE`). Materials in `data_release/`: **CC BY 4.0** (`LICENSE_data_CC-BY-4.0.txt`). The MIT license does **not** override the CC BY 4.0 designation for the data. Cite this release (Zenodo version DOI once assigned) and the accompanying paper when available. `CITATION.cff` provides initial citation metadata. No Zenodo DOI or GitHub URL is asserted in this prerelease package.

See `PUBLICATION_GUIDE_JA.md` for GitHub / Zenodo publication and journal-submission steps.
