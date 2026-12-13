# Stellia Helpdesk Agent

- Keep this individual HCMUS Lab 1 POC small and explainable. Limit business tools to read-only order and inventory lookups over synthetic JSON. Never modify the original Stellia repository.
- Resolve requirements in this order: official assignment screenshot, Session 1 demonstrations, approved PLAN.md. Flag conflicts. Start with STATUS.md and verify the current files and Git state. Read only the relevant slide pages or demo functions under .references/. Treat Stellia as read-only domain evidence.
- Use English identifiers and technical documentation. Explain decisions, trade-offs and relevant agent concepts to the owner in Vietnamese. Prefer plain Python, Pydantic and a visible loop. Separate provider calls from tools. Let the model choose actions.
- Add focused offline pytest cases for each behavior. Exercise failure paths and stop conditions. Run the relevant tests and report actual results and gaps. Label fake and real runs clearly. Obtain approval before paid calls or external data transfers.

## GitHub review process

- Work on `main`. Check branch, HEAD, working tree and index before edits. Preserve unrelated work. Keep GitHub private until explicit approval for public release.
- Track README.md, AGENTS.md, PLAN.md, STATUS.md, .gitignore, source, synthetic data, tests and sanitized execution evidence. Review staged content and commit metadata for public disclosure. Never commit reference materials, secrets, API credentials, real personal data or private local paths. Later deletion leaves history intact.
- Before each phase commit, update STATUS.md with evidence, limitations and next action. Commit and push each completed, approved phase separately for five assignment commits in total.
- Before each push, verify the destination and inspect the remote. Create `main` only on an empty repository. Otherwise fetch and confirm remote `main` is an ancestor of HEAD. Stop on divergence. Never force-push, merge, squash or rewrite history without explicit approval.
- Verify remote `main` matches HEAD. Report SHA, changed files, checks and push status. Stop for external review and wait for explicit approval of the next phase.
