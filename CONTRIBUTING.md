# Contributing

Thank you for adding to the table. The steps below take you from a new result to a submission.

## 1. Check the live table

Open `table/dts.csv` and look for your parameter set. If the row already has a better scope, there is nothing to add. An equal scope is welcome when the row has no witness yet. If your result improves a row, say so in your submission and name the row.

## 2. Make the witness file

Make the witness file in the format in `SUBMISSION_FORMAT.md`. The witness is the actual object (not only its size) so that anyone can check it. Put it in a new folder `submissions/<YYYY-MM-DD>-<slug>/`, named as the format says.

## 3. Write `HOW.md`

Add a `HOW.md` next to the witness. It starts with the `Key: value` header lines listed in `SUBMISSION_FORMAT.md` (`Submitter`, `Original-Authors`, `Source-Reference`, `Prior-Work-Credit`, `Reuse-Rights`, `AI-Tools-Used`, `AI-Disclosure`, `Verifier-Command` and the others), then a blank line and notes on how to reproduce the result. Do not add `Status`, `Reviewer` or `Verifier-Revision`; the checker rejects them, because only a maintainer sets those.

## 4. Run the checker yourself

Python 3.12 or later, no other packages:

    python -I verifier/verify.py --file submissions/<YYYY-MM-DD>-<slug>/<witness file>
    python -I verifier/verify.py --table-root .
    python -I verifier/check_submission_meta.py --submissions-root submissions

Fix anything they report before you submit. These are the same checks the automatic check runs.

## 5. Submit

Either:

- Open a pull request and fill in the template (`.github/PULL_REQUEST_TEMPLATE.md`); or
- Open an issue and attach the witness file and `HOW.md`.

A pull request that changes `verifier/` must not also change `table/` or `submissions/`. Keep code changes and data changes in separate pull requests.

## What happens next

1. The automatic check runs the checker on your files.
2. A maintainer reads your submission and reviews it.
3. A second person who is not the submitter checks it independently. Only then can a maintainer mark the row `VERIFIED`. Until then it stays at the label it came in with (see `RULES.md`).
4. The table is updated, and your name is credited as `submitter`.

## AI-use disclosure

If you used any AI tool at any step (finding the result, writing code, writing the witness, writing text), say so in `HOW.md` and in the pull request: which tool and version if known, and what it did. Set `AI-Tools-Used` to `yes` and describe it in `AI-Disclosure`. If you used none, write `AI-Tools-Used: no` and `AI-Disclosure: None`. The exact rules are in `AI_POLICY.md`. A submission with no disclosure goes back for correction. Using AI help is allowed; hiding it is not.

Two AI models agreeing is not independent checking. A person who did not submit the row confirms it.

## Credit

Name the original authors of any result you did not find yourself, and the source. Do not put your name where theirs belongs. See `CREDITS.md`.

## Corrections and retractions

If you think a row is wrong, open an issue with: the row, what is wrong, and a way to see it (a failing check, a counter-example, or a reference). If you want a row you submitted to be withdrawn, open an issue and say so. A maintainer marks it `RETRACTED`, keeps a history entry, and logs the reason, date, old digest and replacement (`RULES.md`). Rows are not silently deleted.

## License

By submitting you agree that your code is MIT and your data and witness files are CC BY 4.0, as set out in `LICENSE`.
