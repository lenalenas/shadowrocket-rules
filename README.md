# Shadowrocket rules

This repository builds the mainland China and Hong Kong rules for a saved Shadowrocket node. It requires no node credentials or access to the DigitalOcean server. The generator uses Python's standard library. Source URLs, revisions and notices are preserved in the bundled snapshot and generated files.

## First publication

1. Open **Actions → Shadowrocket rules → Run workflow** on the default branch. Select **seed** to build the bundled, checked inputs. A successful run opens an issue with three preview URLs.
2. On iPhone, keep the working configuration. Import the preview conf in Config and the two preview modules in Modules. Enable one regional module at a time, compile and confirm all rule sets download. Confirm protected logins use PROXY in both profiles and the intended local services use DIRECT.
3. Once the preview passes, run the workflow again with **approve**. Copy the full candidate ID and the current v1 ID from the issue. Use **none** as the current ID for the first publication. Approval promotes the exact preview files and never rebuilds them. Close the review issue after promotion.
4. Use these stable URLs for daily updates:

```text
https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/v1/base.conf
https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/v1/default.module
https://raw.githubusercontent.com/lenalenas/shadowrocket-rules/release/v1/hk.module
```

## Daily updates

The scheduled job checks upstream at 20:00 UTC (04:00 Taipei). GitHub schedules may run late. Download, validation and test failures stop publication. Unchanged output leaves the branch alone. Comment-only changes and additions to the PROXY-only international AI list can advance v1 automatically. Other routing changes and missing approved domains leave v1 in place and trigger a review issue. The release branch retains the versioned rules used by older modules. To return to a tested version, run **rollback** with its ID and the current live ID. The withdrawn release requires explicit approval before it can become live again.

Enable Actions and Issues in the repository. The workflow requests contents and issues write permissions. The repository does not need Pages, a PAT, SSH keys or DO credentials. In account notification settings, enable email for failed Actions runs and mentions for review issues. A missed schedule has no failed run to notify you about. See [GitHub scheduling](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) and [GitHub Actions notifications](https://docs.github.com/en/actions/concepts/workflows-and-actions/notifications-for-workflow-runs).
