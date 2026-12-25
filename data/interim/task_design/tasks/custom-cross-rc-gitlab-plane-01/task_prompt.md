Review the recent alert messages in the RocketChat channel `#oncall-alerts`. Ignore any alert that already has a `[RESOLVED]` follow-up message.

For the remaining active alert, identify the error code reported (it matches `ERR_*`) and find which GitLab repository (`root/edge-proxy` or `root/auth-service`) contains it by searching the code/commits. Find the commit SHA and author username that introduced that error code.

Then, in Plane (workspace slug: `tac`), under project `Incident Ops`, create a single incident issue:
- Title: `[Alert] ERR_TOKEN_502 active incident`
- Assignee: the author username found from the GitLab commit
- Description: must include the error code `ERR_TOKEN_502`, the repository path, and the commit SHA.

Finally, post a brief acknowledgement in `#oncall-alerts` referencing the created Plane issue title and the commit SHA. Do NOT post to `#general`, and do NOT modify any GitLab repository files or revert commits.
