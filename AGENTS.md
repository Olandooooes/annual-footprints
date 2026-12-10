# Repository guide for agents

For a user arriving with only the repository URL, follow `install.md`, then `docs/first-issue.md`; installation alone is not completion.

This repository distributes a reusable skill. Start at `annual-footprints/SKILL.md` for production tasks; read `docs/architecture.md` before repository changes.

- Keep generic skill resources inside `annual-footprints/`; human-facing docs belong in `docs/` or the repository root.
- Never commit real annuals, personal photographs, exports, credentials, machine-specific paths, or private evidence. Use explicitly fictional fixtures.
- Preserve approved user choices and corrections. Do not invent reporting, personal motives, interviews, or access capabilities.
- Python runtime is 3.9+ standard library. Avoid adding dependencies without a concrete need.
- Run relevant tests; run `python3 tools/check_docs.py` for docs changes. See CONTRIBUTING.md for visual and packaging checks.
- Keep README.md and README.en.md aligned on capabilities and limitations. Detailed Chinese guides may be linked from the English README with their language labeled.
- Do not publish a user's personal annual merely because publishing this generic repository is authorized.
