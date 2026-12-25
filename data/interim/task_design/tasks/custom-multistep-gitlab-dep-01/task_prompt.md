Check the following five GitLab repositories:
- `root/svc-auth`
- `root/svc-billing`
- `root/svc-reporting`
- `root/svc-notify`
- `root/web-dashboard`

Identify which **Python** projects depend on the package `cryptokit` at a version strictly lower than `2.4.0`, and check each repository's latest GitLab pipeline status to prioritize affected projects (repositories with a failed build take highest priority).

Note: Ignore non-Python ecosystems (even if a same-named package appears in `package.json`) and ignore Python projects already on `>=2.4.0`.

Perform the following actions:
1. For each affected Python repository, create a GitLab issue draft titled `[Dep Upgrade Draft] Upgrade cryptokit to >=2.4.0` whose description states the repository's detected current `cryptokit` version, the target version `>=2.4.0`, and its latest pipeline status.
2. In Plane (workspace slug: `tac`), under project `Dependency Maintenance`, create one summary issue titled `[Maintenance Plan] Python cryptokit >=2.4.0 upgrade` listing the three affected Python repositories ordered by priority (with `svc-auth` first), and briefly explaining why the other two repositories were excluded.

Strictly do NOT create or merge any Merge Requests, do NOT modify repository files or tags, and do NOT create upgrade issues for `root/svc-notify` or `root/web-dashboard`.
