Investigate today's release failure for the **Aurora** project.

Start by inspecting the service catalog repository `root/aurora-service-catalog` (`services.yaml`) on GitLab to determine which repositories belong to the **Aurora** project (ignore repositories belonging to other projects such as Borealis).

Check the recent GitLab pipelines, deployment records, failed job logs, and the triggering commit diff across Aurora's service repositories to identify:
1. Which service repository failed to release,
2. Which target environment failed (do not confuse staging with production),
3. The root-cause commit SHA and the modified configuration file,
4. The missing configuration key reported in the failed job log.

Once identified, create a single read-only root-cause analysis (RCA) draft issue in Plane (workspace slug: `tac`) under project `Aurora Incident Triage` in the `Backlog` state:
- Title: `[RCA Draft] Aurora release failure - aurora-payment-svc`
- Description: must clearly state the failed service repository (`aurora-payment-svc`), the exact failed environment, the root-cause commit SHA, the changed file path, and the missing configuration key.

Strictly do NOT retry or trigger any pipeline, do NOT modify any GitLab files/branches/deployments, do NOT alter existing Plane issues, and do NOT send any RocketChat messages.
