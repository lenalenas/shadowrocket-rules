# Shadowrocket repository instructions

## Codex Cloud

At the start of a Cloud task, fetch `origin/main` for this repository. If the fetch succeeds, the current branch is `main`, the worktree is clean, and `HEAD` is an ancestor of `origin/main`, run `git merge --ff-only origin/main`. Otherwise, keep the current checkout and report its branch, commit, and the reason the update was skipped.

## Integration and release

Keep one owner for the integrated candidate. Seek independent review of unsettled designs while alternatives are still open. Scope implementation review to the changed behavior and expand it to other consumers when a shared contract changes. Give each delegated reviewer a distinct question and a common revision; isolate concurrent writers. Before merge, have a reviewer who did not author the change review the integrated candidate. Resolve known in-scope findings. For substantive edits after review, obtain focused review of the edits and rerun affected checks. Verify applicable requirements and affected checks on the revision to be merged. Before merging a pull request, wait for the automatic Codex review that opening it triggers to finish on the commit to be merged, and resolve its findings as for any other review. The pull request’s owner reads each Codex finding and decides whether to accept it, reject it with a reason in its thread, or bring it to the user as a design question. The owner makes small fixes itself. To have Codex review a new revision, the owner comments `@codex review` on the pull request. Use GPT-6.2 Astra with medium reasoning whenever model selection is available. Report the model and reasoning effort only when verified. If a host-dependent check remains open, agree on its disposition with the user before merge. Report separately what was merged, installed and verified in use.

## Routing and publication

For routing changes, test the generated base configuration on its own for mainland China and with the Hong Kong module enabled for Hong Kong. Check that OpenAI, Claude, and their listed sign-in and verification hosts use the proxy in both modes.

For publication changes, verify that a failed upstream download or validation leaves the last successful release available at the existing subscription URLs.
