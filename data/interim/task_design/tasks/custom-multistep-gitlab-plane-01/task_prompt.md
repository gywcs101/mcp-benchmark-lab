In GitLab, locate the project `root/core-gateway` and inspect its milestones to find `Release-2.4`.

Find all **opened** issues in `root/core-gateway` assigned to milestone `Release-2.4` that carry the label `blocker` (ignore closed issues and issues without the `blocker` label).

For each matching issue, read its issue details and discussion comments to find the `Root-Cause-Owner` username and the `Impact-Component` value noted in the discussions.

Then, in Plane (workspace slug: `tac`), locate the project `Release Readiness`. For each matching GitLab blocker issue, create a corresponding Plane issue in the `Todo` state with:
- Title: `[Blocker] <GitLab issue title>`
- Assignee: the `Root-Cause-Owner` user from the GitLab discussion
- Description: must include the GitLab issue `web_url` and the exact `Impact-Component` string from the discussion.

Do not create Plane issues for closed GitLab issues or issues lacking the `blocker` label, and do not modify any existing Plane issues.
