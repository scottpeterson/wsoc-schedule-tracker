#!/bin/bash
# Entry point for launchd on the Mac (once a day since 2026-10-27).
# With a remote, the GitHub Actions workflow checks the schedules and commits. This job then
# only pulls the latest state and raises a macOS notification for each new change event.
# Without a remote (local-only use), this job checks, builds, and notifies on the Mac.
set -u
cd "$(dirname "$0")" || exit 1
PY=/opt/homebrew/bin/python3
if git rev-parse --is-inside-work-tree >/dev/null 2>&1 && git remote get-url origin >/dev/null 2>&1; then
  # Rebase onto the cloud's latest commit. The rebase keeps local commits that are not
  # pushed yet. If the rebase fails, abort it and leave the conflict for a person.
  git pull -q --rebase origin main || { git rebase --abort 2>/dev/null; echo "[$(date '+%F %T')] pull failed, notifying from local state"; }
else
  $PY check_schedules.py
  $PY build_site.py
fi
$PY notify_new_events.py
