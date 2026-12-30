# Credits

Credit is kept in separate fields for every row (`original_authors`, `lb_source`, `ub_source`, `digitized_by`, `submitter`, `ai_tools_used`, `import_ai_help`, `reviewer`, `notes`). Collecting numbers is not the same as finding them: the results belong to the people named in the rows and in `table/history.csv`. None of them has reviewed or endorsed this repository.

## Sources of rulers (stored here, open license)

| Source | License | Sizes used | What we changed |
| --- | --- | --- | --- |
| 16 sets generated for this project by GPT (OpenAI) with a paired-position search. The scopes are classical: T. Skolem (1957, 1958), R. O. Davies (1959), E. S. O'Keefe (1961). | CC BY 4.0 | 3 marks, 1 to 16 rulers | nothing |
| Pau Garcia-Milà, Five marks and one missing distance, v1.0, https://doi.org/10.5281/zenodo.25168208 | CC BY 4.0 | 5 marks, 5 to 15 rulers | header lines, file names |
| Tyler Satchel Orden, Optimal difference triangle sets for k = 4, version 9, https://doi.org/10.5281/zenodo.25180008 | CC BY 4.0 | 5 marks, 16 to 20 rulers | header lines, file names |
| Yuhao Liu, A Computer-Assisted Lower Bound and an Explicit Scope-95 Witness for m(6,5), https://doi.org/10.5281/zenodo.22079671 | CC BY 4.0 | 6 marks, 6 rulers | rows copied from the PDF, header lines |
| Pau Garcia-Milà, Optimal (7,5) and (8,5) difference triangle sets, v1.1, https://doi.org/10.5281/zenodo.25544649 | CC BY 4.0 | 6 marks, 7 to 9 rulers | header lines, file names |
| Foundation-0/math0, GitHub contributor ahrazzle, https://github.com/Foundation-0/math0 (commit e416252) | Apache-2.0 | 30 sets with 6, 7 or 8 marks | header lines, file names |

## Sources of numbers only (no rulers copied)

| Source | Used for |
| --- | --- |
| James B. Shearer's IBM Research pages on difference triangle sets (upper bounds, last update 2004-07-02; list of optimal sets). The pages are gone, so we read Internet Archive captures. No license stated. | Best scopes up to 15 rulers as of 2004, who found them, proved optima |
| J. B. Shearer, Improved LP lower bounds for difference triangle sets, Electron. J. Combin. 6 (1999) #R31, https://doi.org/10.37236/1463. No open license stated in the paper. | Lower bounds; optima for 5x6 and 3x8 |
| M. Shehadeh, W. Kingsford, F. R. Kschischang, New Difference Triangle Sets by an FPGA-Based Search Technique, arXiv:2502.19517v2; J. Combin. Des. 34 (2026) 37-50, https://doi.org/10.1002/jcd.22009. arXiv non-exclusive license. | Scopes in its Table I |
| M. Shehadeh, F. R. Kschischang, A. Y. Sukmadji, W. Kingsford, Higher-Order Staircase Codes, arXiv:2312.13415 | 12x5 and 13x5 |
| G. Ge, Y. Miao, X. Sun, J. Combin. Des. 18 (2010) 415-449 (cited through arXiv:2502.19517) | 4 marks, 16 to 20 rulers |
| fly-ctrl, Difference triangle bounds, v1.0.0, https://github.com/fly-ctrl/difference-triangle-bounds; VerifyHash, https://github.com/verifyhash/combinatorial-designs (MIT) | Earlier December 2026 records, in `history.csv` |
| T. S. Orden, A structured search for (n,4) difference triangle sets, aiXiv:2612.01072 | Literature review for five marks |
| BeatArXiv, Alexander Richard Towell, https://github.com/beatarxiv/beatarxiv (commit 34b5012). Its `LICENSING.md` does not cover the submitted rulers (`papers/*/submissions/`), so none is stored here. | Best scopes for 10x6 to 15x6, 12x7, 14x7, 15x7 and 7x8; lower bounds for 13x6 to 15x6, 15x7 and 12x8; earlier December 2026 records, in `history.csv` |

The older papers named in `history.csv` are cited as Shearer's page lists them. We did not read each one.

## AI help

- Claude (Anthropic) collected the numbers, converted the rulers, and wrote the checker, the tests and the table-specific documents.
- GPT (OpenAI) generated the 16 three-mark examples, wrote the first checker and drafted `RULES.md` and `AI_POLICY.md`.
- Gemini (Google) drafted `SUBMISSION_FORMAT.md`, the metadata checker, the CI file and the rule for the two holders.
- `ai_tools_used` says `yes` when the source itself says so, and `unknown` otherwise. We do not guess.

## Maintainer

Josh Means, with AI help from Claude (Anthropic), GPT (OpenAI) and Gemini (Google).

If your work is missing, misdated or miscredited here, please open an issue.
