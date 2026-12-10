# Annual Footprints

**Make the year into a personal annual worth reading.**

An agent skill for discovering stories in authorized records, selected photographs, and a person’s own account. It produces evidence-backed personal profiles with visible page boundaries and optional offline Chinese/English switching. Life, friendship, study, work, and making things all belong in the story.

[中文](README.md) · [Download](https://github.com/Olandooooes/annual-footprints/releases/latest) · [Fictional demo](docs/demo/index.html)

This is an independent personal-annual workflow, not an official TIME product. It uses an independent ANNUAL masthead and does not claim TIME affiliation or compliance with internal editorial standards.

## Documentation

[Quick start (中文)](docs/quickstart.md) · [Preparing materials (中文)](docs/materials.md) · [Workflow (中文)](docs/workflow.md) · [CLI (中文)](docs/cli.md) · [FAQ (中文)](docs/faq.md) · [Privacy (中文)](docs/privacy.md) · [Examples](examples/README.md)

## Who this is for

People with scattered photographs, notes, projects, and memories who want a readable annual about their whole life. An agent handles editorial judgment; the scripts render structured content. The deliverables are an offline `index.html` and a `review.md` for checking. Publishing a personal annual requires separate authorization.

## Start from this repository link

Send the URL together with “Install this skill and make my personal annual.” An agent with a terminal and local file access should follow [install.md (中文)](install.md), verify the installed copy, then follow [the first-issue guide (中文)](docs/first-issue.md). No social account or photographs are required: a real account of an experience can start a short issue. Chat-only hosts cannot install or generate local files.

## Invoke with an agent

After installation:

```text
Use $annual-footprints to make my personal annual for this year.
Start with records I have already authorized and my own account.
Find stories about my whole life, then preview a cover and build a paged,
offline bilingual edition. Use my preferred name; do not publish it without permission.
```

Or give an agent this repository URL and ask it to read the README, install the `annual-footprints/` skill, preserve any existing version, and begin.

## Install

Requires an agent that can read SKILL.md and work with local files. Rendering and tests use **Python 3.9+ and its standard library**. The bilingual toggle requires JavaScript in a modern browser; single-language reading does not.

```bash
git clone https://github.com/Olandooooes/annual-footprints.git
cd annual-footprints
python3 tools/install.py --target "$HOME/.codex/skills"
```

For another compatible host, use its skill directory, such as `$HOME/.agents/skills`. Discovery differs between products. `--replace` backs up an existing installation under `.backups` before replacing it. A release ZIP also contains an installable `annual-footprints/` folder.

## Editorial approach

The person determines the hierarchy. Friends, journeys, everyday care, hobbies, games, and learning can lead the issue; projects and awards do not automatically come first. Third-person narration is a perspective, not a substitute for reporting. Concrete scenes, choices, and verified quotations matter more than generic praise or repeated explanations of meaning. First-person essays are available when requested. No invented interviews, dialogue, or inner thoughts.

Use approved photographs first. Generate an editorial portrait only when necessary and explicitly authorized, disclose its nature, and preserve an approved cover across revisions. Keep photographs in their real proportions; group portraits should show people, and product screenshots should be readable. Pages have margins, folios, headers, and restrained red opening initials.

The agent supplies a complete translation; the renderer does not call a translation API. Switching covers headings, text, captions, alt text, and source notes, preserves reading position where possible, and remembers the language. Original screenshot pixels are unchanged. Quotation translations must not masquerade as English interviews.

## Sources and boundaries

Use only task-authorized material. Current platform routing focuses on WeChat Moments, Douyin, Xiaohongshu, and Bilibili. International-platform intake is deferred. A platform guide is not a bundled login, crawler, or promise of automatic full-account access. Availability depends on the host’s connectors, existing logins, exports, and authorization.

Included scripts clean existing offline Moments exports, normalize social records, merge updates, and render the annual. They do not extract WeChat keys, modify a client signature, read other people’s comments or private messages, or scan an entire disk. A cache is not a complete year. Private editions and explicitly approved sharing editions are separate; translations are filtered after sharing projection so hidden private text cannot ride inside a script.

## Run the fictional demo

```bash
python3 annual-footprints/scripts/render_magazine.py \
  annual-footprints/assets/demo-issue.json \
  --translations annual-footprints/assets/demo-en.json \
  --output /tmp/annual-footprints-demo
```

Open `index.html`. Every person, event, quotation, and source in this demo is fictional. The repository contains no real annual, personal photographs, account records, credentials, or private source material.

For real issues, the agent creates structured data using the [format reference](annual-footprints/references/issue-format.md), explicitly selects a media directory, and exports final text with `--list-text` for translation. Use a new output directory for each edition. The renderer does not automatically interview, translate, or fit unlimited text. Inspect desktop, mobile, and print layouts; split long text with `page_breaks` and use `media_page` for large images.

## Test and package

```bash
python3 -m unittest discover -s annual-footprints/scripts -p 'test_*.py' -v
python3 tools/package.py --output dist
```

Tests cover evidence and quotation validation, media path boundaries, public projection, private translation isolation, script hashes, pagination, and offline imports. They do not replace editorial judgment or visual inspection.

MIT License · Copyright 2026 Olandooooes.

## The production workflow

Authorize sources → select story candidates → verify and ask focused questions → draft the profile → approve a cover → paginate and translate → inspect the result → deliver a new version.

The agent chooses, verifies, translates, and inspects. Scripts clean selected exports, validate fields, project sharing scope, and render configured layouts. They do not interview, translate autonomously, guarantee perfect layout for unlimited text, or obtain every platform account.

## Repository map

| Directory | Purpose |
|---|---|
| `annual-footprints/` | Installable skill, references, assets, scripts and tests |
| `docs/` | Tutorials, reference guides, privacy, architecture and fictional demo |
| `examples/` | Runnable monolingual, bilingual and sharing examples |
| `tools/` | Installation, packaging and documentation checks |
| `.github/` | CI and issue / pull request templates |

See the [documentation hub (中文)](docs/README.md), [contribution guide (中文)](CONTRIBUTING.md), [security notes (中文)](SECURITY.md) and [changelog (中文)](CHANGELOG.md). Detailed guides are currently in Chinese; English capability and installation information is maintained on this page. Use fictional data in all public reports and contributions.
