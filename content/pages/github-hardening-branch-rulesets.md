Title: Protect the default branch with rulesets
license: https://www.apache.org/licenses/LICENSE-2.0

This page explains how to protect the default branch, the release branches and the release tags of a repository with GitHub rulesets declared in `.asf.yaml`. Every change to the default branch then goes through a pull request that someone other than its last pusher approved. Nobody can force-push to, or delete, the protected branches, and a release tag cannot be moved or deleted once it exists.

Without these rules, anyone who can push to the repository, or any credential that can push on their behalf, can put a commit on the default branch that nobody reviewed, rewrite its history, or move a release tag to another commit. Because the rulesets live in `.asf.yaml`, a change to the rules is itself a reviewed pull request. This is one of the changes listed in [Hardening your GitHub repositories](github-hardening.html).

<h2 id="why-safe">1. Why this is safe<a class="headerlink" href="#why-safe" title="Permanent link">&para;</a></h2>

After the change:

* A direct push to the default branch is refused, from a committer's machine or from a workflow token. A change reaches the branch only by merging a pull request.
* A pull request needs an approval from someone with write access. An approval given before a later push is dismissed, so the approved code is the code that is merged.
* The person who pushed last to a pull request cannot be the one who approves it. A reviewer who pushes a fix to someone else's pull request needs a second reviewer, and nobody can add a change after the approval without someone else approving it again.
* Nobody can force-push to, or delete, the default branch or a release branch, so published history stays as it was.
* A release tag cannot be moved to another commit or deleted. What was voted on and released stays what the tag points to.

What still works as before:

* Contributors open pull requests from forks or branches, and committers review and merge them with the same buttons.
* Release managers still create release branches and tags. Only updating or deleting an existing release tag is blocked. To repair a release tag that was created by mistake, ask Infra (step 6).
* Feature branches in the repository are not covered, so people can push and force-push to them as before.
* Dependabot and workflows that open pull requests still work, and their pull requests are reviewed like any other. If you also turn off "Allow GitHub Actions to create and approve pull requests" (see [Make the workflow token read-only](github-hardening-token-permissions.html)), a workflow can no longer open pull requests with `GITHUB_TOKEN`.

What it does not protect against: a reviewer who approves a harmful change without reading it, and workflows that run on branches the rulesets do not cover. Workflows on other branches can still use repository secrets, so keep credentials in deployment environments that only the protected branches can use (see [Move secrets into deployment environments](github-hardening-environments.html)).

<h2 id="who">2. Who does what<a class="headerlink" href="#who" title="Permanent link">&para;</a></h2>

Rulesets are declared in `.asf.yaml`, and the ASF tooling applies them when the change is merged to the default branch. No Infra ticket is needed unless the change does not apply.

| Step | Done by | How |
| --- | --- | --- |
| 1. Find the branches and tags to protect | Project | Look at the branches and tags of the repository |
| 2. Add the branch rulesets | Project | Pull request to `.asf.yaml` |
| 3. Add the tag ruleset | Project | Same pull request to `.asf.yaml` |
| 4. Optionally require signed commits | Project | Same pull request to `.asf.yaml` |
| 5. Merge and check that the rulesets were applied | Project | Commits mailing list and `gh api` calls below |
| 6. Fix a ruleset that does not apply, or repair a release tag | ASF Infra | INFRA Jira ticket, only if needed |

<h2 id="steps">3. Add the rulesets step by step<a class="headerlink" href="#steps" title="Permanent link">&para;</a></h2>

`.asf.yaml` accepts rulesets in two forms, described in the <a href="https://github.com/apache/infrastructure-asfyaml/blob/main/README.md#rulesets" target="_blank">.asf.yaml README</a>: a short form (the "convenience syntax") and the full form that GitHub's Rulesets API itself uses (the "raw payload"). The examples below use the full form. It is the only form that can let committers bypass a rule without naming a GitHub team: the short form can only bypass through `bypass_teams`, and the .asf.yaml tooling cannot read secret teams. A team it cannot read makes the whole rulesets update fail: none of the rulesets in the file are applied, and the error goes only to the mail described in step 5 (see [Avoid .asf.yaml settings that fail silently](github-hardening-asf-yaml-checks.html)). Never name a team in `.asf.yaml`.

When a ruleset needs a bypass, use the Write repository role: `actor_type: RepositoryRole` with `actor_id: 4`. On an ASF repository only committers hold the Write role, and Infra grants it from the project's LDAP group, so the bypass follows committer changes without an update to `.asf.yaml`. GitHub rulesets cannot name individual users as bypass actors.

1. **Project:** Decide which branches and tags to protect. Always the default branch. Add the release branches (for example `v*-stable` or `release/*`) and the tag patterns your releases use (for example `v*`, `rel/*`, or one prefix per released component). Check the patterns against the existing names:

    ```bash
    git ls-remote --heads https://github.com/apache/<repo>.git
    git ls-remote --tags https://github.com/apache/<repo>.git
    ```

2. **Project:** Add two branch rulesets under `github.rulesets` in `.asf.yaml` on the default branch. The first requires a reviewed pull request on the default branch and blocks force-pushes and deletion there; it has no bypass at all. The second blocks force-pushes and deletion on the release branches:

    ```yaml
    github:
      rulesets:
        # Every change to the default branch goes through a pull request that someone other than
        # its last pusher approved. No bypass actors, so nobody can skip it.
        - name: "Require reviewed pull request on main"
          target: branch
          enforcement: active
          conditions:
            ref_name:
              include:
                - "~DEFAULT_BRANCH"
              exclude: []
          bypass_actors: []
          rules:
            - type: deletion
            - type: non_fast_forward
            - type: pull_request
              parameters:
                required_approving_review_count: 1
                dismiss_stale_reviews_on_push: true
                require_last_push_approval: true
                require_code_owner_review: false
                required_review_thread_resolution: false
        # No force-push and no deletion on the release branches.
        - name: "Protect release branches"
          target: branch
          enforcement: active
          conditions:
            ref_name:
              include:
                - "refs/heads/release/*"
              exclude: []
          bypass_actors: []
          rules:
            - type: deletion
            - type: non_fast_forward
    ```

    `~DEFAULT_BRANCH` follows the default branch if it is renamed. Other branch patterns start with `refs/heads/`. The release-branch ruleset has no `pull_request` rule, so committers can still push to a release branch directly, without review. If release branches need review, add a `pull_request` rule for them too, or keep them out of the environments that hold publishing credentials.

    Set `require_code_owner_review: true` if you have a `CODEOWNERS` file and want its owners to approve changes to the files they own, such as `.asf.yaml`, `.github/` and release scripts.

    Keep required CI checks in a separate ruleset, with the Write role as bypass, so that committers can still merge when CI is broken for a reason the pull request does not cause. See [Require CI checks and use auto-merge safely](github-hardening-required-checks.html).

    If `.asf.yaml` still has a `protected_branches` entry for a branch that a ruleset now covers, remove that entry in the same pull request. If no branch needs classic protection any more, set `protected_branches: ~`, which removes it from all branches. GitHub applies classic branch protection and rulesets together, and the strictest result wins, so a classic rule left in place blocks any bypass a ruleset allows.

3. **Project:** Add a tag ruleset for the release tags. It blocks moving (`update`) and deleting (`deletion`) a matching tag; creating a new tag still works. It has no bypass, so nobody can move or delete a release tag, not even a committer. If a tag was created by mistake, ask Infra to repair it (step 6):

    ```yaml
        - name: "Protect release tags"
          target: tag
          enforcement: active
          conditions:
            ref_name:
              include:
                - "refs/tags/v*"
                - "refs/tags/rel/*"
              exclude: []
          bypass_actors: []
          rules:
            - type: deletion
            - type: update
    ```

    Include release candidate tags as well: they record what was voted on. `protected_tags` is deprecated on GitHub and no longer applied by `.asf.yaml`, so use a tag ruleset instead.

4. **Project (optional):** Require signed commits on the default branch by adding a `required_signatures` rule to the first ruleset:

    ```yaml
            - type: required_signatures
    ```

    GitHub signs the merge and squash commits it creates when a pull request is merged in the web interface. But every commit that reaches the branch must carry a verified signature, and GitHub's documentation says that unsigned commits in a pull request can block a squash merge. A rebase merge keeps the pull request's own commits, so with this rule it works only when every one of those commits is already signed. Only turn this on when all committers and contributors sign their commits.

5. **Project:** Merge the pull request. The .asf.yaml tooling applies the rulesets within a few minutes. It reports errors by email to the committer who pushed and to the project's commits list, with the subject "Error while running github feature from main:.asf.yaml", not on the pull request. Check that list, and check the live rulesets as described in the next section.

6. **ASF Infra (only if needed):** If the rulesets do not appear and the error mail does not explain why, if a required check on the default branch now blocks every change to `.asf.yaml`, or if a release tag was created by mistake and has to be moved or deleted, open an <a href="https://issues.apache.org/jira/browse/INFRA" target="_blank">INFRA Jira ticket</a>. For example:

    > The rulesets declared in `.asf.yaml` on the default branch of `apache/<repo>` were not applied after commit `<sha>`: `gh api repos/apache/<repo>/rulesets` lists `<names>` but not `<missing names>`. The rulesets use the raw payload syntax with no teams; the only bypass is `actor_type: RepositoryRole`, `actor_id: 4`. Could you check the .asf.yaml run for this repository and tell us what failed?

    For a release tag created by mistake:

    > The release tag `<tag>` of `apache/<repo>` was created on the wrong commit by mistake, and nothing has been released from it. Our "Protect release tags" ruleset has no bypass, so we cannot fix it ourselves. Could you please delete the tag (or move it to `<sha>`)?

<h2 id="check">4. Check that it worked<a class="headerlink" href="#check" title="Permanent link">&para;</a></h2>

List the rulesets of the repository. Every `name` from `.asf.yaml` should be there with `"enforcement": "active"`:

```bash
gh api repos/apache/<repo>/rulesets --jq '.[] | [.name, .target, .enforcement] | @tsv'
```

Read one ruleset in full, including its rules, conditions and bypass actors, with its `id` from the list:

```bash
gh api repos/apache/<repo>/rulesets/<id>
```

Show the rules that apply to the default branch, from all rulesets together (replace `<default-branch>` with its name, for example `main`):

```bash
gh api repos/apache/<repo>/rules/branches/<default-branch> --jq '.[].type'
```

The output should include `deletion`, `non_fast_forward` and `pull_request` (and `required_signatures` if you added it). Do the same for a release branch name. Classic branch protection does not appear in these calls. Committers cannot open the repository settings, so check instead that `.asf.yaml` has no `protected_branches` entry for the branch. `gh api repos/apache/<repo>/branches/<branch> --jq .protection` may also show whether classic protection is enabled; if you are unsure, ask Infra.

Then try it: a direct `git push` to the default branch is refused with a message about repository rule violations, and a pull request shows that a review is required until someone other than its last pusher approves it. Anyone with read access can also see the active rulesets at `https://github.com/apache/<repo>/rules`, and every bypass is recorded in the repository's rule insights.

<h2 id="examples">5. Examples<a class="headerlink" href="#examples" title="Permanent link">&para;</a></h2>

* <a href="https://github.com/apache/airflow-ci-infra/blob/main/.asf.yaml" target="_blank">apache/airflow-ci-infra `.asf.yaml`</a>: a reviewed pull request ruleset on `main` with no bypass, last-push approval and code-owner review; a separate "Default Branch Protection" ruleset that blocks force-pushes and deletion on `main` and the release branches, which the Write role can bypass.
* <a href="https://github.com/apache/airflow-site-archive/blob/main/.asf.yaml" target="_blank">apache/airflow-site-archive `.asf.yaml`</a>: the same two branch rulesets, for a repository whose workflows sync content from and to a bucket.
* <a href="https://github.com/apache/airflow/blob/main/.asf.yaml" target="_blank">apache/airflow `.asf.yaml`</a>: a "Protect language SDK release tags" ruleset that blocks update and deletion of release tags, and CI rulesets that block force-pushes and deletion on `main` and the release branches.
* <a href="https://github.com/apache/magpie/blob/main/.asf.yaml" target="_blank">apache/magpie `.asf.yaml`</a>: a "Branch protection" ruleset in the convenience syntax, with no bypass, that blocks force-pushes and deletion on `main` and keeps its history linear, next to a required checks ruleset that the Write role can bypass, and `protected_branches: ~`. Its approval count is set to 0 for now; the comments in the file explain why and how to restore it.
