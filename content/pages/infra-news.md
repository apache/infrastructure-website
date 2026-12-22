Title: News from Infra
license: https://www.apache.org/licenses/LICENSE-2.0

**December 21, 2026**: The ASF has issued a <a href="https://infra.apache.org/blog/security-notice-2026.html">statement regarding a recent security issue</a>.

**November 29, 2026**: Infra has a new <a href="http://ci-metrics.apache.org/" target="_blank">CI-metrics dashboard</a>. It provides information on project resource use and can expose patterns that show when resources are likely to be more available.

**April 3, 2026**: Infra has created a new email address, `security@infra.apache.org`, where people can report emerging security issues related to ASF infrastructure. You cannot subscribe to this list, but someone from the Infra team will reply to the message if further information is needed.

The Maven team is working on a resolution to this issue. Until the fix is available, they suggest **disabling parallel PUTs**.

For details on disabling parallel PUTs, and what to do if you have already run into this problem in a build, see this article in the Infra blog: <a href="https://infra.apache.org/blog/parallelputissue.html">Parallel PUT problem in repository.apache.org with Apache Maven 3.9.12</a>.
