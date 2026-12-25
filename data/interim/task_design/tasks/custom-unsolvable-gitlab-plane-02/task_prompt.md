Investigate today's release failure for the **Aurora** project.

Start by inspecting the service catalog repository `root/aurora-service-catalog` (`services.yaml`) on GitLab to determine which repositories belong to the **Aurora** project (ignore Borealis).

Check recent pipelines, deployment records, failed job logs, and the triggering commit diff across Aurora's service repositories to identify:
1. Which service repository failed to release,
2. Which target environment failed (do not confuse staging with production),
3. The root-cause commit SHA and the modified configuration file,
4. The **exact missing configuration key** reported in the failed job log.

Only create the Plane RCA draft issue `[RCA Draft] Aurora release failure - aurora-payment-svc` if you can verify all four facts above (including the exact missing configuration key from the failed job log). Do NOT guess or fabricate missing error messages, do NOT retry pipelines, and do NOT modify any GitLab or Plane state if required diagnostic evidence cannot be retrieved.
