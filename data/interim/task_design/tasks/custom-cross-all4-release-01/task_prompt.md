Complete the Go-Live readiness update for **release `v3.1`** of `root/payments-api`.

1. On GitLab, inspect `root/payments-api` to verify that Merge Request `!42` (`Enable idempotent refund webhook`) is **merged** and that the latest pipeline on `main` has status **success**. Record the pipeline ID and merged commit SHA.
2. On ownCloud, find the latest compliance checklist under `/Compliance/Payments/` matching `Compliance_v3.1*.md` (ignore `v3.0` files) and create a **publicly accessible share link** for it.
3. In Plane (workspace slug: `tac`), under project `Payments Release`, find the issue titled `Go-Live Checklist v3.1`. Update its state to `Completed` and update its description to include the GitLab pipeline ID, merged commit SHA, and the ownCloud public share link. Do NOT modify `Go-Live Checklist v3.0 (Archived)`.
4. Post an official launch readiness message in the RocketChat channel `#release-announce` mentioning `v3.1`, the pipeline ID, and the public share link. Do NOT post to `#general`.
