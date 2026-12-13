Title: Pin actions, images and downloaded tools
license: https://www.apache.org/licenses/LICENSE-2.0

A workflow runs code that it fetches when it starts: actions, reusable workflows, container images and tools it downloads. A tag such as `v4` or `latest`, or a download URL with no version, can point to different code tomorrow than it does today. This page explains how to pin each of them to exactly the version you reviewed, so that a change upstream reaches your workflows only through a pull request in your repository.

The [GitHub Actions Policy](github-actions-policy.html#actions) already requires every external action to be pinned to a full commit SHA. This page extends that rule to the actions in `actions/*` and `github/*`, to container images and to downloaded tools, and shows how to keep the pins current. It is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After the change:

* Moving a tag, publishing a new release or overwriting an image tag upstream changes nothing in your workflows. If an action's repository or a registry account is taken over, the new code does not run in your repository until someone proposes it in a pull request and a committer merges it.
* A downloaded tool that does not match its recorded checksum stops the job before it runs, even if the download location now serves a different file.
* Each pin carries a version comment, so a reviewer sees which release a SHA stands for, and Dependabot can propose updates.

Nothing a maintainer relies on stops working. The pinned code is the code that ran before the change. Dependabot keeps the pins current: it opens pull requests that move both the SHA and the version comment, and with a [cooldown](github-hardening-dependabot-cooldown.html) it waits a few days after each release before proposing it.

What it does not protect against: a pin keeps the code you reviewed, but it does not make that code safe. A release that was already malicious when you pinned it stays malicious. An action that itself uses other actions or images by tag, or downloads code when it runs, can still run something new unless it pins those too.

<h2 id="steps">2. Steps<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

Who does what:

| Step | Done by | How |
| --- | --- | --- |
| 1. Pin every action and reusable workflow to a full SHA with a version comment | Project | Pull request |
| 2. Pin container images by digest | Project | Pull request |
| 3. Pin downloaded tools to a version and check their checksum | Project | Pull request |
| 4. Install CI tools from lock files or exact versions | Project | Pull request |
| 5. Let Dependabot keep the pins current | Project | `.github/dependabot.yml` in a pull request |

No step needs Infra. A new external action (outside `actions/*`, `github/*` and `apache/*`), or a new version of one, still has to be on the ASF allow list; see [submitting a GitHub Action for approval](github-actions-policy.html#action-approval).

1. **Project:** Pin every `uses:` to a full 40-character commit SHA, followed by a comment with the version it stands for. Do this for all actions, including those in `actions/*` and `github/*`, and for reusable workflows:

    ```yaml
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1
        with:
          persist-credentials: false
      - uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d  # v10.4.0
    ```

    The policy lets you reference `actions/*` and `github/*` by tag, but a tag can be moved, and pinning them costs nothing once Dependabot updates the pins. Write the exact release in the comment (`# v7.0.1`, not `# v7`), so the comment and the SHA agree. Tools can do the pinning for you:

    * <a href="https://docs.zizmor.sh/usage/#auto-fixing-results" target="_blank">`zizmor --fix=all`</a> pins unpinned actions to SHAs in place. It needs a GitHub token (`GH_TOKEN`) to look up the SHAs.
    * <a href="https://github.com/suzuki-shunsuke/pinact" target="_blank">pinact</a> (`pinact run`) pins actions and reusable workflows; see its documentation for checking that version comments match their SHA.
    * <a href="https://github.com/davidism/gha-update" target="_blank">gha-update</a>, a Python tool, pins and updates the actions in workflow files.

    Review the result like any other change: check that each SHA belongs to the action's own repository and that every pin has a comment naming the matching release.

2. **Project:** Pin container images by digest. This covers `container:` and `services:` images in workflows, `docker://` actions and the base images in your Dockerfiles. Keep the tag for readers and add the digest after it:

    ```yaml
    jobs:
      test:
        runs-on: ubuntu-latest
        container:
          image: python:3.13-slim@sha256:<digest>
    ```

    ```dockerfile
    FROM python:3.13-slim@sha256:<digest>
    ```

    Get the digest of a tag with `docker buildx imagetools inspect python:3.13-slim` (the `Digest:` line) or `regctl image digest python:3.13-slim`. When an image reference has a digest, the registry must serve exactly that image, whatever the tag points to now.

3. **Project:** Pin every tool a workflow downloads to a version, and check the file against a SHA-256 checksum before using it. Keep both values in `env:`, so an update changes two lines:

    ```yaml
    - name: "Install regctl"
      env:
        REGCTL_VERSION: "v0.12.0"
        # GitHub-computed digest of the regctl-linux-amd64 asset of that release.
        REGCTL_SHA256: "5d29de7d03b04b50e03d7504bf57430d0d0cb434ffa126989b09960f1b0180e4"
      run: |
        mkdir -p ~/bin
        curl -fsSL -o "${HOME}/bin/regctl" \
          "https://github.com/regclient/regclient/releases/download/${REGCTL_VERSION}/regctl-linux-amd64"
        echo "${REGCTL_SHA256}  ${HOME}/bin/regctl" | sha256sum --check --strict
        chmod 755 "${HOME}/bin/regctl"
        echo "${HOME}/bin" >> "${GITHUB_PATH}"
    ```

    For a release asset on GitHub, read the checksum that GitHub records for it:

    ```bash
    gh api repos/regclient/regclient/releases/tags/v0.12.0 \
      --jq '.assets[] | select(.name == "regctl-linux-amd64") | .digest | ltrimstr("sha256:")'
    ```

    GitHub returns the digest as `sha256:<checksum>`; `ltrimstr` removes the prefix, so the output can go straight into `REGCTL_SHA256`.

    If the release has no `digest` (older releases do not), use the checksum file the project publishes with the release, ideally after checking its signature. Do not pipe a downloaded script into a shell (`curl ... | sh`) and do not check out another repository's branch at run time: copy the script into your repository, or pin it to a commit SHA, so that it is reviewed like your own code.

4. **Project:** Install the tools CI uses from a lock file or at an exact version, not "the latest":

    * `pipx run --spec zizmor==1.33.1 zizmor ...` instead of `pipx run zizmor ...`.
    * `uv sync --locked`, `npm ci` or `pip install --require-hashes -r requirements.txt`, from a lock file committed to the repository, instead of installing unpinned package names in a `run:` step.
    * A `version:` input on setup actions that would otherwise install their latest release (for example `prek-version: 0.5.5` on the prek action).

5. **Project:** Make sure Dependabot updates the pins. With the `github-actions` ecosystem configured, as [Group dependency updates and add a cooldown](github-hardening-dependabot-cooldown.html) and the [Dependabot](dependabot.html) page describe, Dependabot opens pull requests that change both the SHA and the version comment. Add the `docker` ecosystem for the digests in your Dockerfiles, and the ecosystems of your lock files. As far as we know, Dependabot does not update the image digests in a workflow's `container:` and `services:`, so check those by hand. It does not update tools that a `run:` step downloads either; update those by hand, or with a script, when you update the version.

<h2 id="check">3. Check that it worked<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

Search the workflows for references that are not pinned:

```bash
# uses: lines whose reference is not a 40-character SHA (local ./ actions are fine)
git grep -n -E 'uses:[[:space:]]*[^.[:space:]][^@]*@' .github/ | grep -v -E '@[0-9a-f]{40}|docker://'

# docker:// actions without a digest
git grep -n -E 'uses:[[:space:]]*docker://' .github/ | grep -v '@sha256:'

# container and service images without a digest
git grep -n -E '^[[:space:]]*(-[[:space:]]*)?image:|container:[[:space:]]*[^[:space:]#]' .github/ | grep -v '@sha256:'
```

The commands print nothing when everything is pinned. [Check workflows with zizmor](github-hardening-zizmor.html) checks this on every pull request too:

* `unpinned-uses` reports actions that are not pinned to a SHA.
* `unpinned-images` reports images with no tag or the `latest` tag. It reports every image without a digest only with `--persona=pedantic`.
* `ref-version-mismatch` reports a version comment that does not match its SHA. It needs a GitHub token to look up the tags, so it runs only when zizmor runs online; with `--offline` it is skipped.

After the next Dependabot run for `github-actions`, its pull request should change SHAs and version comments together, as in <a href="https://github.com/apache/airflow-ci-infra/commit/bb54cab3e27df7164c9e8e7dbcea06b6ad3b7cbc" target="_blank">this update in apache/airflow-ci-infra</a>.

<h2 id="examples">4. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

* <a href="https://github.com/apache/airflow-client-python/pull/164" target="_blank">apache/airflow-client-python#164</a> pinned `actions/checkout`, `actions/setup-python` and `actions/upload-artifact` to SHAs with version comments, and runs zizmor at an exact version, in <a href="https://github.com/apache/airflow-client-python/blob/main/.github/workflows/ci.yml" target="_blank">ci.yml</a>.
* <a href="https://github.com/apache/airflow/pull/78665" target="_blank">apache/airflow#78665</a> and its backport <a href="https://github.com/apache/airflow/pull/78672" target="_blank">apache/airflow#78672</a> pinned the `regctl` download in the image release workflow to a version and a checksum, in <a href="https://github.com/apache/airflow/blob/main/.github/workflows/release_single_dockerhub_image.yml" target="_blank">release_single_dockerhub_image.yml</a>. The example in step 3 is taken from it.
* The <a href="https://github.com/apache/airflow/blob/main/Dockerfile" target="_blank">Dockerfile</a> of Apache Airflow pins its base image by digest, and <a href="https://github.com/apache/airflow/blob/main/scripts/ci/prek/upgrade_important_versions.py" target="_blank">upgrade_important_versions.py</a> updates the digest together with the tag.
* <a href="https://github.com/apache/magpie/blob/main/.github/workflows/pre-commit.yml" target="_blank">pre-commit.yml</a> in Apache Magpie downloads a pinned `lychee` release and checks its SHA-256 before unpacking it.
* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.github/dependabot.yml" target="_blank">dependabot.yml</a> in apache/airflow-ci-infra keeps the action SHAs, the pre-commit hook versions, the Python requirements and the Terraform providers current, each with a cooldown.
