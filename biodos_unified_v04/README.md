# BioDOS Unified Retrieval System v0.4.3 (review/public release)

See the repository root [`README_release.md`](../README_release.md) for the manuscript-aligned experiment scope, dataset provenance, installation, execution and license instructions.

Main code: `biodos/`; command-line interface: `biodos_cli.py`; automated functional tests: `tests/test_functional.py` (12 cases); evaluation scripts: `eval/`; experiment output logs: `results/`; design format: `docs/SPEC_input.md`; construction and validation of 4,839 designs: `docs/EVALUATION_DESIGNS.md`.

**Limitations:** This is an exploratory prototype. The graph-matching-based priority score is not a trained classifier, does not infer experimental success or biological equivalence, and cannot discriminate designs with the same signed topology. Extracted literature regulatory edges have not been fully verified by experts. The original BioRuleEngine program and proprietary article PDFs are not included. The original 8,192-run simulation workbook and 20 example-result Excel files **are included** under `../data_release/original_files/`.

This distribution intentionally excludes obsolete intermediate result sets and superseded internal project-status reports.
