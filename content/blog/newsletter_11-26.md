title: Inside Infra November 2026 
date: '2025-11-26' 
permalink: newsletter1126 layout: post

## Welcome to Inside Infra for November, 2026

### Roundtable

November's Roundtable had two presentations and a lively discussion. Infra laid out a series of steps for **CI optimization**, and the discussion touched on other areas where projects may be able to make progress in reducing their draw on shared resources.

The Tooling team explained how, if your project is using **Apache Trusted Releases (ATR)**, and you have an SBOM that matches ATR's parameters, ATR can review it, suggest improvements, and then use it in the release process for your project's product.

Tooling also demonstrated the current state of the ATR review for license compliance and the health of dependencies.

The next Roundtable will be **December 2, 1800 UTC**. Note the time change for the next few months. 

Again, there will be two presentations:

- Infra, in a year-end tradition, will discuss and invite feedback on its goals for 2027 
- Apache Trusted Releases (ATR) is out of beta, and Tooling will reveal and discuss its new look

Details about joining a roundtable, and what goes on at one, are at <a href="infra.apache.org/roundtable.html" target="_blank">infra.apache.org/roundtable.html</a>.

### CI metrics for your project

Infra has a new CI-metrics dashboard: <a href="http://ci-metrics.apache.org/" target="_blank">ci-metrics.apache.org</a>. It provides information on project resource use and may expose patterns that indicate when resources are likely to be more available

### Optimizing your project's use of GitHub Actions

GitHub-hosted runners are a shared resource: every ASF project draws on the same pool, so the minutes one project saves shorten the queue for everyone else

The page <a href="https://infra.apache.org/github-actions-optimization.html" target="_blank">Optimizing GitHub Actions Workflows</a> builds on Apache Airflow's experiences and offers a series of steps a project can take to create more efficient builds and reduce their draw on our shared resources.

### GitHub and pull_request_target 

Starting December 2, 2026, GitHub Actions will block `pull_request_target` events by default in public repositories unless an applicable Actions event policy explicitly allows them. Affected workflows will not run.

To avoid disruptions, review the <a href="https://infra.apache.org/github-actions-policy.html" target="_blank">GitHub Actions policy</a> for a discussion of the recommended replacement for `pull_request_target`. If a workflow, or a specific workflow file, still needs pull_request_target, ask Infra to explicitly allow the event.

Private and internal repositories aren’t affected by this change.

### Infra 101

Switch from Git's  'protected_branches' to 'rulesets'. Git has deprecated protected branches, and rulesets have much greater granularity and protections. See <a href="https://github.com/apache/infrastructure-asfyaml#rulesets" target="_blank">github.com/apache/infrastructure-asfyaml#rulesets</a>. 

**More next month!**
