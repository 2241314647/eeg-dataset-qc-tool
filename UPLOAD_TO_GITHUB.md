# Upload To GitHub

Command execution was unavailable during the automation run, so local git initialization, commit, and GitHub upload could not be completed automatically.

From this project folder, run:

```bash
git init
git add .
git commit -m "Create EEG dataset QC tool"
```

If using GitHub CLI:

```bash
gh auth login
gh repo create 2241314647/eeg-dataset-qc-tool --public --source . --remote origin --push
```

If a remote already exists:

```bash
git remote -v
git push -u origin main
```

If your default branch is `master`, either push `master` or rename it:

```bash
git branch -M main
git push -u origin main
```
