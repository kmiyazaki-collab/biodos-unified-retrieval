# Data provenance and reproducibility boundaries

**Publication status:** This distribution contains software and project-generated data. It does not contain copyrighted source article PDFs, the project's original literature-summary workbooks, or the native BioRuleEngine software.

| Dataset | Original source | Derived data included | Limits |
|---|---|---|---|
| Literature paper records | BioDOS project researchers' earlier manual work with 272 scientific papers (109 judged useful, 163 not useful to BioDOS); bibliography and index refer to original articles | `data_release/literature_records_classification.csv`, `pdf_index_papers.csv`, `record_id_prefix_mapping.csv` | Labels do not indicate experimental success/failure; copyrighted article PDFs not included |
| Reference networks | Text reading of 272 papers and parsing of project-recorded equations, derived in this study | `literature_networks_used_for_scoring.json`, `regulatory_edges_of_literature_networks.csv`, `networks_from_project_equations.json` | 81 informative reference networks from 70 papers (67 text + 14 equations; 69 positive + 12 negative). Generated text-derived edges have not all been expert verified. |
| IFFL designs | BioRuleEngine Q1–Q4 demonstration rules as reformulated from the IFFL example | 24 reconstructed design records in index and `evaluation_designs_4839.json` | Q2–Q4 only: 2, 12, 10 designs; Q1 gives zero; reconstructed, not native BRE execution |
| Toggle-switch motif designs | Project-produced simulation workbook with 8,192 recorded runs | Original workbook in `data_release/original_files/`; 4,476 deduplicated designs in index/JSON | 16,384 Init/Mod motifs (two per run); does not imply 4,476 topological structures |
| BRE examples | 20 project-produced BRE example-result Excel files | Original workbooks in `data_release/original_files/bre_example_results/`; 339 extracted motifs in TSV/JSON | BRE engine itself not distributed |
| Textbook proxy motifs | Published textbook cited as manuscript reference [24]; graphs transcribed for this study | Code and evaluation results in `biodos_unified_v04/eval/` and `results/` | Nine proxy candidates, not designs output from BioDOS |

Reproduction scripts, derived counts and limitations: `README_release.md` and `biodos_unified_v04/docs/EVALUATION_DESIGNS.md`. Matching refers to *signed regulatory graph structure* and must not be interpreted as proof of biological or experimental functional similarity.

**Access identifiers:** This package is the original deposit and has no pre-existing dataset DOI/accession. Once published on Zenodo, cite the assigned version-specific DOI, and include its URL in the BMC Bioinformatics submission's Data Availability statement.
