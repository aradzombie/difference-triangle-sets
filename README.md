# Difference triangle sets

A public table of the best known difference triangle sets: groups of rulers on which no distance is ever measured twice. Every set stored here can be checked by a short program.

Version of the shared standard: 0.1 (draft). Table data version: 0.1.0, compiled 2026-12-30.

## What it is

Take n rulers with k marks each. Every ruler starts at 0. Measure the distance between every two marks on the same ruler. No distance may appear twice, on one ruler or on two different ones. The **scope** is the largest mark in the set. The goal is the smallest possible scope.

**Example: 2 rulers, 3 marks each, scope 7**

    0 2 7     distances 2, 5, 7
    0 1 4     distances 1, 3, 4

All six distances are different, so this is a valid set. No set of this size has a smaller scope (see "Simple lower bound" below).

With one ruler this is the Golomb ruler problem.

## Best known scopes

The table covers 1 to 20 rulers with 3 to 8 marks each: 120 sizes. **Bold** means proved smallest possible, according to the source named in the row. "(claimed)" means claimed smallest, not proved smallest: the lower bound rests only on a December 2026 preprint that is not peer reviewed (7 and 8 rulers with 6 marks). Otherwise the cell shows the range the smallest scope must lie in: lower bound, then best known scope.

<!-- grid:start (made by verifier/grid.py) -->

| Rulers | 3 marks | 4 marks | 5 marks | 6 marks | 7 marks | 8 marks |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | **3** | **6** | **11** | **17** | **25** | **34** |
| 2 | **7** | **13** | **22** | **34** | **51** | **70** |
| 3 | **10** | **19** | **32** | **49** | **72** | **100** |
| 4 | **12** | **24** | **41** | **64** | **94** | 124-134 |
| 5 | **15** | **30** | **51** | **79** | 113-118 | 155-170 |
| 6 | **19** | **36** | **60** | 94-95 | 136-143 | 186-207 |
| 7 | **22** | **42** | **71** | 109 (claimed) | 158-169 | 217-242 |
| 8 | **24** | **48** | **80** | 124 (claimed) | 181-194 | 247-280 |
| 9 | **27** | **54** | **91** | 139-140 | 203-219 | 278-316 |
| 10 | **31** | **60** | **100** | 155-159 | 225-245 | 309-350 |
| 11 | **34** | **66** | **111** | 170-175 | 248-270 | 339-389 |
| 12 | **36** | **72** | **120** | 185-192 | 270-292 | 371-421 |
| 13 | **39** | **78** | **131** | 201-208 | 292-319 | 401-460 |
| 14 | **43** | **84** | **140** | 216-225 | 315-342 | 431-496 |
| 15 | **46** | **90** | **151** | 231-241 | 338-367 | 462-523 |
| 16 | **48** | **96** | **160** | 245-267 | 360-406 | 493-582 |
| 17 | **51** | **102** | **171** | 260-284 | 382-431 | 524-619 |
| 18 | **55** | **108** | **180** | 275-303 | 404-456 | 554-655 |
| 19 | **58** | **114** | **191** | 290-320 | 427-482 | 585-692 |
| 20 | **60** | **120** | **200** | 305-337 | 449-507 | 616-728 |

<!-- grid:end -->

Marks include the 0. Many papers write (n, k) for n rulers with k + 1 marks, so their (9, 5) is 9 rulers with 6 marks here.

This area moves quickly. Many of the 6, 7 and 8 mark values date from December 2026, come from preprints or public repositories, and are not peer reviewed. We checked the rulers wherever they are stored here. The lower bounds are cited from their sources. Where both bounds rest only on 2026 preprints or GitHub postings, the `notes` column says "not peer reviewed". If you know a better value, please open an issue.

## Files

| File | What it holds |
| --- | --- |
| [`table/dts.csv`](table/dts.csv) | One row per size: best scope, lower bound, sources, credit, witness |
| [`table/history.csv`](table/history.csv) | Earlier results for each size that we found, with who and when; rows are only added at the end |
| `submissions/` | The rulers themselves, one folder per source, each with a `HOW.md` |
| `table/witnesses/` | Rulers promoted after independent review (none yet) |

Each row shows the record (`record_value`, `record_holder`, `record_utc`) and `best_by_someone_else`, the best result by a different holder. `RULES.md` says how the two are picked.

## Check it

Needs Python 3.12 or later and nothing else. From the top folder:

    python -I -B verifier/verify.py --table-root .
    python -I -B verifier/verify.py --file submissions/2026-12-30-import-garcia-mila-six-marks/DTS_7x6_scope_109.txt
    python -I -B verifier/test_verifier.py
    python -I -B verifier/test_history_guard.py
    python -I -B verifier/check_submission_meta.py --submissions-root submissions
    python -I -B verifier/history_guard.py --base <earlier commit>

The first command recomputes every difference of every stored set, checks file digests, and checks that the table and its history agree. It exits with a nonzero code if anything fails. The tests make broken copies (a moved mark, a repeated difference, a wrong scope and others) and confirm that each is rejected. The history guard checks that `table/history.csv` only grew since the earlier commit (no edited, deleted or reordered rows) and that code and data did not change together; its tests build broken copies of that kind too. Once the repository is published, main will be PR-only, with no force pushes and this check required; that is a launch step and is not switched on yet.

## Simple lower bound

A set with n rulers and k marks has m = n k (k - 1) / 2 differences, all distinct positive integers, so the scope is at least m.

If k is odd, more is true. The sum of all differences on a ruler with marks a_1 < ... < a_k is the sum of (2i - k - 1) a_i, and for odd k every coefficient is even. So the total over the set is even. If the scope were exactly m, the differences would be 1, 2, ..., m, with sum m(m + 1)/2. When that number is odd, the scope is at least m + 1.

In this table the bound is reached for 3 marks at every size, for 4 marks at every size except 2 and 3 rulers, and for 5 marks with 1 ruler and with 5 to 20 rulers.

## Status labels

| Label | Meaning |
| --- | --- |
| `VERIFIED` | The rulers are in `table/witnesses/`, the checker accepts them, and an independent reviewer has checked the row. Only a maintainer sets this. None yet. |
| `STAGED` | The rulers are in `submissions/` and our checker accepts them. Nobody independent has reviewed the row yet. |
| `CITED` | A published scope with its source. No rulers stored here. |

These labels are about whether a set exists. Whether a scope is the smallest possible is in the `optimality` column.

## Submit

Useful contributions: a smaller scope for a size that is not bold, a first set of rulers for a `CITED` row (many small sizes need one), a better lower bound with a proof or reference, or a correction.

1. Read `CONTRIBUTING.md`.
2. Put the rulers and a `HOW.md` in a new folder `submissions/<YYYY-MM-DD>-<slug>/`, in the format in `SUBMISSION_FORMAT.md`.
3. Run the checks above.
4. Open a pull request, or open an issue and attach the files.

AI tools may help. Their use must be disclosed in every submission; see `AI_POLICY.md`.

## Credits and license

The results belong to the authors named in each row. `CREDITS.md` lists every source, its license and what we changed. Older values rest on the tables compiled by James B. Shearer.

Code: MIT. Table data: CC BY 4.0. Rulers from other people keep their own license. See `LICENSE`.

## Other tables in this family

- Permutation codes: https://github.com/aradzombie/permutation-codes
- Difference sets and circulant weighing matrices: https://github.com/aradzombie/difference-sets

## Maintainer

Josh Means. AI help from Claude (Anthropic), GPT (OpenAI) and Gemini (Google). To cite this table, see `CITATION.cff`.
