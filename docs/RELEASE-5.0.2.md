# Slopward 5.0.2 · Try it in one paste

Can an AI shorten an announcement while keeping its no-walk-ins rule? Use the [practice task](TRY.md) in a fresh chat, then compare the result with the checklist. To use your own task, copy [SLOPWARD.txt](../SLOPWARD.txt) instead.

## What changed

- The GitHub example and offline **Copy Slopward + example** button combine the same prompt and fictional brief. The regular copy path still supports focused modules.
- If the browser denies clipboard access, the page selects the text for manual copying. No analytics or sign-up were added.
- GitHub Actions use full upstream commit references with version comments. Review these pins when updating workflows. Discovery stays opt-in.
- Windows users can redirect the prompt to UTF-8 text. Local link and repair checks handle short Windows temporary-directory names without accepting symlink or traversal proposals.
- The original prompt, MIT attribution, evaluation records and examples remain intact. The [pilot](EVALUATION.md) did not establish an advantage over the baseline.

## Files

For the offline page, extract the complete versioned ZIP and open **START.html**. The accompanying SHA256SUMS file verifies the release ZIP, not GitHub's separate automatic source archives. The Python toolkit remains optional.

See the [release checklist](RELEASE-CHECKLIST.md) for local and hosted checks. This note does not report hosted CI results or a new model evaluation.
