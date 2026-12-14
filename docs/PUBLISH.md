# Publish Slopward on GitHub

The package contains repository source, documentation, examples, and GitHub workflow files. It does not create a remote repository, publish a release, or deploy a site. Complete [the release checklist](RELEASE-CHECKLIST.md) before publishing.

## 1. Prepare the folder

Extract the release ZIP. Work inside the extracted `slopward` directory, where `README.md`, `SLOPWARD.txt`, `VERSION`, and `slopward.py` are directly visible. These contents belong at the repository root; uploading only the ZIP would leave GitHub without the README, issue forms, and workflows.

Review the files and image captions. The before/after examples are authored illustrations of intended improvements, not measured model results. Keep that distinction when sharing them. Local conversations, credentials, review evidence, and runtime databases do not belong in the public repository.

Run the read-only checks from [the checklist](RELEASE-CHECKLIST.md). An unchanged release should not need regeneration. If you deliberately edit the source, follow [CONTRIBUTING.md](../CONTRIBUTING.md) to regenerate outputs and refresh the manifest first.

## 2. Choose a publication method

### Git and GitHub CLI

Install Git and GitHub CLI, then run `gh auth login` locally. Configure your own Git author identity if Git requests it. From the extracted repository root:

```bash
git init
git add .
git diff --cached --stat
git diff --cached --check
git commit -m "Initialize Slopward"
git branch -M main
gh repo create slopward --public --source=. --remote=origin --push
```

Use your GitHub no-reply address if you do not want your personal email in public commit history. Verify the authenticated account and confirm a new public repository is appropriate. Review the staged changes before committing. The last command creates a **public** repository under your authenticated account and pushes the commit. Choose `--private` if you need a private review first. If the name is taken, choose another available repository name; the product can still be called Slopward. GitHub CLI documents these options in [`gh repo create`](https://cli.github.com/manual/gh_repo_create).

For an existing repository, clone it, create a branch, and copy the intended release files into that checkout. Preserve unrelated files and inspect the diff. Run validation, commit, push the branch, and open a pull request. Do not initialize a replacement repository or force-push over existing history.

### GitHub's web uploader

1. Create an empty repository in your GitHub account. Choose the desired visibility and avoid generating an extra README, license, or ignore file.
2. Use **Add file → Upload files** to upload the extracted contents, preserving their folder structure. Include `.github`, `.editorconfig`, `.gitattributes`, and `.gitignore`.
3. Upload in batches when necessary. GitHub currently allows up to 100 files per upload and 25 MiB per file; this source package needs multiple batches. If the browser cannot preserve the complete folder structure or include the configuration files, use Git or GitHub Desktop.
4. Check that `README.md` is at the root, the PNGs render, and `.github/workflows/validate.yml` exists. Complete all batches before assessing the final validation run; intermediate commits may be incomplete.

See [GitHub's upload documentation](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository). Browser uploads do not apply `.gitattributes`; the supplied source already uses its intended line endings.

## 3. Configure the repository

Suggested About description:

> A copyable AI review prompt for preserving facts, voice and constraints, with optional Python checks and evaluation tools.

Suggested topics: `ai`, `prompt-engineering`, `quality`, `writing`, `evaluation`, `developer-tools`.

Enable Issues if you want the included bug, quality, and repository suggestion forms. Enable private vulnerability reporting and supply a real private contact route for conduct reports. The included community documents intentionally do not invent a maintainer address. Review repository permissions and select required checks only after the first Actions run exposes the actual check names.

No owner-specific badges, deployment URL, funding account, or CODEOWNERS identity is prefilled. Add those only when the real repository and responsible people are known.

## 4. Understand the workflows

| Workflow | Trigger | Result |
| --- | --- | --- |
| Slopward validation | Push, pull request, or manual run | Linux/Windows checks with Python 3.10 and 3.12; no repository writes |
| Slopward release artifacts | Manual run only | Validates and builds a ZIP plus `SHA256SUMS`, then attaches them to the run for 30 days |
| Slopward discovery | Manual run, or opted-in weekly schedule | Bounded public discovery; uploads review files and caches the public registry |

The validation log reports skipped optional checks. Node, FFmpeg, and FFprobe are used only if available; a successful run does not establish coverage of an absent tool. These workflows do not run live Docker adapters or establish prompt effectiveness.

The manual workflows must exist on the default branch before GitHub shows **Run workflow**. Open **Actions**, choose the workflow, select the branch, and run it. This follows [GitHub's manual workflow guidance](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

### Release files

Run **Slopward release artifacts** on the reviewed commit. Download the run artifact, extract it, and inspect the versioned source ZIP and `SHA256SUMS`. The workflow has read-only repository permissions: it creates no tag, GitHub Release, or Pages deployment. Use [the release checklist](RELEASE-CHECKLIST.md) to publish a reviewed release separately. Actions artifacts expire; attach the files to a GitHub Release when you want a durable public download.

You can build the same files locally:

```bash
python scripts/package_release.py --output-dir dist
```

### Optional discovery

Discovery runs manually without extra configuration. For automatic weekly discovery, set the repository Actions variable `SLOPWARD_ENABLE_SCHEDULED_DISCOVERY` to the exact value `true`. Without it, scheduled jobs are skipped, including in newly copied repositories. Remove the variable or change its value to disable the schedule. When enabled, the schedule is Monday at 02:17 UTC; GitHub controls scheduling and execution availability.

The default profile uses repository search. Leave `include_code` off unless the workflow token supports that optional search. Inspect `discovery-report.json` for gaps and pending work before using results. The public SQLite registry cache can be evicted; save a downloaded artifact when continuity matters. Discovery does not automatically curate candidates, install tools, or commit results.

## 5. Optional website

For a no-install GitHub demo, link to [the one-paste example](TRY.md). The start page opens locally as `START.html`. The bundled catalog opens locally as `docs/index.html`. If you choose to enable GitHub Pages from the default branch's `/docs` folder, that publishes the catalog, not the root start page. Review the files in that folder before enabling it and use only the URL GitHub actually assigns. No site is deployed by this package.

## Verification status

Local checks and source review prepare the files for publication. A remote GitHub Actions run, repository settings, issue form rendering, and any Pages deployment still need to be observed in the actual destination repository. Do not describe them as verified until they have run there.
