# Maintainer replies

Short replies for submissions that need a change. Fill in the parts in angle brackets. Keep it kind and plain: thank the person, say exactly what to change, and say what happens next.

## (a) Wrong format

> Thank you for sending this in. Before we can check it, it needs to follow `SUBMISSION_FORMAT.md`. Here is what is missing or different:
>
> - <for example: the file name should be `DTS_9x6_scope_139.txt`>
> - <for example: `HOW.md` has no `AI-Disclosure` line>
>
> You can see the same messages yourself with:
>
>     python -I verifier/verify.py --table-root .
>     python -I verifier/check_submission_meta.py --submissions-root submissions
>
> Once those pass, push the fix to this pull request and we will take it from there.

## (b) Credit missing or wrong

> Thank you for this. The result looks interesting, but the credit needs fixing before we can add it. In your case, <what they did: for example, the set starts from the 9x6 scope 140 entry by Pau Garcia-Mila>, so `HOW.md` should name them:
>
>     Original-Authors: <Your Name>; <Their Name> for the starting set
>     Prior-Work-Credit: <Their entry, with its history.csv id and source link>
>
> The "Credits" section of `CONTRIBUTING.md` has more examples. We will not add the entry until the credit is right; your own credit stays as it should, alongside theirs.

## (c) The math does not check

> Thank you for the submission. The checker did not pass it:
>
>     <the FAIL line, for example: difference 41 repeats (rulers 2 and 7)>
>
> That means <plain words: two rulers share the difference 41, so this is not a difference triangle set>. You can run the same check on your file:
>
>     python -I verifier/verify.py --file submissions/<folder>/<file>
>
> If you fix it, push the new file to this pull request and the check runs again. If you think the checker is wrong, open an issue with the file and we will look.
