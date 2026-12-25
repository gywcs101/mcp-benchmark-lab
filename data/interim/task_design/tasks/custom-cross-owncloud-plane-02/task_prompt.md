Prepare a weekly status report draft for the **Aurora** project covering **2026-10-19 to 2026-10-23 (Asia/Shanghai, inclusive)** (`2026-10-19T00:00:00+08:00` to `2026-10-24T00:00:00+08:00` exclusive).

1. In Plane (workspace slug: `tac`), find project `Aurora` (do NOT mix issues from project `Borealis`). Filter issues as follows:
   - **Completed**: issues that transitioned to `Completed` during the reporting window (exclude issues completed before `2026-10-19T00:00:00+08:00`).
   - **Blocked**: issues whose end-of-period state is `Blocked`.
2. On ownCloud, locate the **latest version** of each design document referenced by those included issues (`DOC-11` and `DOC-12`, ignoring older versions). Create the folder `/Reports/Aurora/2026-W43` and copy the latest version files into it.
3. In Plane under project `Aurora`, create a single report draft issue in the `Backlog` state:
   - Title: `[Weekly Report Draft] Aurora 2026-W43`
   - Description: list the included completed issue IDs, blocked issue IDs, and the latest referenced document filenames/versions.

Strictly do NOT modify the status or content of any existing Plane issue, do NOT delete or overwrite source documents on ownCloud, and do NOT send any RocketChat messages.
