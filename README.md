# Home 3D Walkthrough

**[Live walkthrough](https://home-walkthrough-dg-2026.mellybih.chatgpt.site/)** · **[Start the handoff](docs/HANDOFF.md)**

Editable Blender sources, textures, reference photos, and a portable three.js website.
The current checkpoint is **Sites v31, November 26, 2026 (America/Chicago)**.
It opens in **Bailey v3 at night**. Caillou's Plan and Bailey v1/v2 remain selectable.

## Start here

For Claude or another coding assistant: read [CLAUDE.md](CLAUDE.md),
[AGENTS.md](AGENTS.md), then [docs/HANDOFF.md](docs/HANDOFF.md).
The handoff explains each source model, scripts, controls, known limits, and publishing.

## Run the existing website (no Blender required)

Install Git + Git LFS and Node.js 22.12 or newer. Then:

```sh
git lfs install
git clone https://github.com/ArchAerialData/home-3d-walkthrough.git
cd home-3d-walkthrough
git lfs pull
npm ci --prefix web
npm run web:dev
```

Open the local address printed by Vite. The verified assets are included in
`web/public/assets/`. To build the static website without regenerating them:

```sh
npm run web:bundle
```

Deploy `web/dist/` to any static host. No database, server, API key, or ChatGPT
account is needed to run the viewer. The existing Sites publication is a separate
hosting account/resource; GitHub pushes do not automatically publish it.

## Full asset staging and tests

Python 3.11+ supports restoration/tests; use Python 3.13 for Blender tooling.
Run commands from the repository root:

```sh
npm ci
npm ci --prefix web
python -m pip install -r requirements-dev.txt
npm run handoff:restore
npm run web:build
npm run web:test
python -m pytest -q
```

`handoff:restore` checks and restores the 53 verified generated inputs required by
asset staging. It never overwrites a different local build. Read the handoff before
rebuilding native geometry: earlier pipeline stages can overwrite newer work.

## Included

- Production Blender 5.3 models and original model/texture sources, stored in Git LFS.
- Original HTML and eight patio reference photos; estimated outdoor dimensions.
- Four presentations, animated doors, walking/orbit, day/night, detailed patio and neighborhood.
- Drivable Lexus with opening doors, first-person/chase cameras, touch/keyboard controls.
- Animated Captain Toad with roaming, door use, summon/banish, sounds, impacts and short carjacking prank.
- Current verified web assets, build-input snapshot, source attribution and release evidence.

## Important limits

Keep work lightweight: this PC experienced crashes during intensive rendering.
Avoid automatic full-house rendering/stress suites. Real iPhone/Android performance
qualification is still outstanding. Outdoor geometry is an estimated mock-up, not a survey.

Third-party models and textures retain their own licenses; see adjacent `SOURCE.md`
files and `web/public/THIRD-PARTY-NOTICES.txt`. This repository does not grant a new
blanket license over the house imagery, branded artwork, or third-party characters.

The prior long README is retained as [historical documentation](docs/historical-readme.md).
Its older release numbers and Caillou-only UI statements are historical, not current.
