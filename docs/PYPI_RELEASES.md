# PyPI releases

Each distribution has its own Trusted Publisher under owner `wispsy`, repository
`hidden-moves`, workflow `release.yaml`. Keep the exact environment and tag suffix:

| Distribution | Version | Release tag | Environment |
| --- | --- | --- | --- |
| hidden-moves | 0.2.0 | v0.2.0 | pypi |
| hidden-moves-mcp | 0.2.1 | v0.2.1-mcp | pypi-mcp |
| hidden-moves-openai | 0.2.0 | v0.2.0-openai | pypi-openai |
| hidden-moves-github-projects | 0.2.0 | v0.2.0-github-projects | pypi-github-projects |
| hidden-moves-workspace | 0.2.0 | v0.2.0-workspace | pypi-workspace |

## Publication order

Verify Function Sequence 0.2.0 on the index first. Publish the capability core,
then MCP and function-tool adapters, then Projects and workspace. Hypnosis adopts
the verified core/workspace and Function Sequence releases before old composition
repositories and PyPI projects are removed. Verify Expose MCP 0.1.0 on
PyPI before publishing the migrated Hidden Moves MCP adapter. Do not upload the source-only example
provider or create forwarding/reservation distributions.

## Candidate and artifact identity

Prepare a focused PR and require passing platform and installed-package checks.
The development Function Sequence source profile returns to its verified index
requirement before final publication. Create a GitHub release at the exact reviewed
main commit using the matching tag. Tags and existing uploaded files are immutable.

`release.yaml` selects one package, validates tag/version and metadata, builds its
wheel/source archive, checks artifact isolation and tests the actual installed
interfaces. Core qualification includes selected composites and the provider
workflow host. Ordinary domain clients are checked before optional integrations.
MCP tests use local transports; function-tool tests make no model API call.

Only the publish job receives `id-token: write`; it downloads the selected verified
artifact and uses that package's environment. After publication, compare both PyPI
SHA256 digests against the workflow artifact and receipt, install the exact index
version in a fresh environment, and record observed behavior. Existing older
Hidden Moves release tags and files retain their original identity.

[Wispsy Releases](https://github.com/orgs/wispsy/projects/31) tracks index publication
and downstream adoption separately from source readiness. Backpack Store retains
its own independent release process and dependency contract.

## Recover an unpublished immutable tag

If qualification fails before upload, fix and review the workflow on main. Use
`release.yaml`'s manual `release_tag` input to qualify the existing published stable
GitHub release. The workflow checks out that original tag, verifies ancestry and
package identity, and uses the same package environment. Do not move the tag or
replace an uploaded file. MCP and function-tool source installs run their actual
suites with an explicitly installed example provider.
