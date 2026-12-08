# Workflow diagrams

The GitHub Actions workflow diagrams on the
[workflow replacement page](../../content/pages/github-actions-workflow-run.md)
are generated from Graphviz source files:

- `github-actions-workflow-run.dot` shows the workflow choices.
- `github-actions-workflow-signal.dot` shows the three-workflow signal pattern.

The generated SVGs live in `content/images/`. Edit the `.dot` files rather
than editing the SVGs directly.

## Regenerate locally

Install Graphviz, then run this command from the repository root:

```bash
tools/diagrams/generate-github-actions-workflow-run.sh
```

The script regenerates both SVGs:

- `content/images/github-actions-workflow-run.svg`
- `content/images/github-actions-workflow-signal.svg`

## Regenerate with GitHub Actions

The **Regenerate workflow diagram** workflow can be started manually from the
repository's Actions page. It installs Graphviz, regenerates both SVGs, and
opens a pull request if either generated file changes.
