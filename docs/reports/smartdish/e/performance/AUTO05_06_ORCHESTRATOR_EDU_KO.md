# AUTO05/06 상위 개발 오케스트레이터
- Current actual PERF06 CI46598530813 immutable, no cancel/rerun. Separate branch from eef14ddc7f058710b84b76f21cf70b96edd7eaff.
- WHY: existing per-run finalizer stopped at receipt; persistent event admission and routing needed.
- WHAT: exact repository/branch/workflow/SHA/run/attempt/terminal job and SHA256/ZIP receipt validation. Green requires strict paired independent B/raw/safety receipts; red routes read-only diagnosis; unknown/cancelled HOLD. No main or motion authority.
- TEST: seven L0 cases + actual historical RED receipt replay; bounded bootstrap bridge awaits only existing run; not a new physical mission or recurring polling service.
- LIMIT: bridge currently classifies only; actual successor dispatch, candidate registration and persistent cursor commit require subsequent implementation. GitHub workflow_run/workflow_dispatch require default branch registration; separate infrastructure-only PR proposed, no product main merge. No paid AI call.
