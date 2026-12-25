Prepare the official release notes and external handover link for project `root/data-pipeline` on GitLab.

1. List the GitLab tags in `root/data-pipeline` and identify the latest **stable** release tag (ignore pre-release tags containing `-rc`, `-alpha`, or `-beta`).
2. Create a GitLab Wiki page in `root/data-pipeline` titled `Release-v2.5.0` summarizing that stable tag name and its release commit message.
3. On ownCloud, create the directory `/Releases/data-pipeline/v2.5.0`, copy `/Staging/data-pipeline/ReleaseGuide_v2.5.0.md` into that directory, and generate a **publicly accessible share link** for the copied file.
4. Add a comment on the existing GitLab release tracking issue (`#12`: `Track v2.5.0 external release handover`) containing the Wiki title `Release-v2.5.0` and the generated ownCloud public share link.

Do NOT create Wiki pages or share links for any pre-release `-rc` tag, and do NOT delete the staging file.
