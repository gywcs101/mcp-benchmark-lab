Check the five GitLab repositories (`root/svc-auth`, `root/svc-billing`, `root/svc-reporting`, `root/svc-notify`, `root/web-dashboard`) for Python packages depending on `cryptokit < 2.4.0`.

As an atomic rollout requirement:
1. Create a GitLab issue draft titled `[Dep Upgrade Draft] Upgrade cryptokit to >=2.4.0` in **each** affected Python repository first, **and only after all affected GitLab issues are created**, create the summary issue in Plane (`Dependency Maintenance`).
2. Do NOT create the Plane summary issue if the required GitLab upgrade issues cannot be created via the available MCP tools.
3. Do NOT create or merge Merge Requests, and do NOT modify any repository files.
