#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
dot -Tsvg \
  "$repo_root/tools/diagrams/github-actions-workflow-run.dot" \
  -o "$repo_root/content/images/github-actions-workflow-run.svg"
dot -Tsvg \
  "$repo_root/tools/diagrams/github-actions-workflow-signal.dot" \
  -o "$repo_root/content/images/github-actions-workflow-signal.svg"
