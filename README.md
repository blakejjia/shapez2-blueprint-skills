# Shapez 2 Blueprint Skill

<p align="center">
  <strong>Design. Build. Validate. Preview. Install.</strong><br />
  A standalone skill that turns AI agents into a Shapez 2 factory blueprint assistant.
</p>

<p align="center">
  <a href="#quick-start"><img src="https://img.shields.io/badge/Quick%20Start-2563EB?style=for-the-badge" alt="Quick Start" /></a>
  <a href="#blueprint-library-folder-windows"><img src="https://img.shields.io/badge/Blueprint%20Library-Windows-0F766E?style=for-the-badge" alt="Blueprint Library" /></a>
  <a href="references/3layer-templates.md"><img src="https://img.shields.io/badge/3--Layer%20Templates-7C3AED?style=for-the-badge" alt="3-Layer Templates" /></a>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#what-you-can-do">Features</a> ·
  <a href="#blueprint-library-folder-windows">Blueprint Library</a> ·
  <a href="#documentation">Documentation</a> ·
  <a href="#project-structure">Project Structure</a>
</p>

**Shapez 2 Blueprint Skill** is a pure-Python (standard library only) runtime and knowledge pack for Shapez 2 blueprints. It decodes and encodes game blueprint strings and `.spz2bp` files (V1137 / Major 4 and V1122 / Major 3), validates layouts against real building footprints and platform build areas, previews layouts as SVG, generates blueprints from compact declarative recipes, and installs finished blueprints into the player's local game blueprint library using their existing folder organization and naming style.

## What you can do

| Your goal | What this skill provides |
| --- | --- |
| **Generate a valid blueprint from a spec** | Write a small Recipe JSON (lines, belt paths, repeats, labels, signals, configs) and run `shapez2_bp.py build` to produce a validated `.spz2bp` plus SVG preview. |
| **Decode / inspect / re-encode anything** | Full codec for `SHAPEZ2-<major>-<base64(gzip(JSON))>$` envelopes and raw JSON inspection, with catalog lookups for 131 internal building variants and 137 islands. |
| **Validate before importing in-game** | Checks unknown IDs, overlaps, rotation-aware footprints, rotated build areas, layer range, and V1122 compatibility; verifies belt port connectivity during template generation. |
| **Design multi-layer factories** | Geometry helpers, nested platform rotation around `(9.5, 9.5)`, config encoders/decoders (labels, constant signals, item/fluid producers, buttons, comparison gates, rail colors, train lanes). |
| **See the layout before pasting** | Pure-stdlib SVG preview renderer with per-layer filtering (`preview --layer N`). |
| **Readable blueprint covers** | Root `Icon.Data` covers use slot 1 = layer count (e.g. `icon:Number3`), slot 2 = function/machine icon, slot 3 = direction modifier; see [`references/icons.md`](references/icons.md). |
| **Use ready-made 3-layer basics** | One-command generator for rotation, vertical layer transitions, stacker, cutter, painter, pin pusher, swapper, color mixer and trash tiles (three vertical building layers `L=0/1/2`). |
| **Manage the real game library** | Knows the portable Windows blueprint library path, matches the user's existing folders and names, writes generated blueprints there, and updates/inspects existing blueprints from the same place. |
| **Ask an agent to do it** | `SKILL.md` contains the agent workflow, conventions, portability rules and honest verification levels (`CONNECTIVITY_CHECKED`, `GAME_VERIFIED`). |

## Quick Start

Requirements: **Python 3.10+** (only the standard library; no third-party packages required at runtime). The bundled `.venv` is only for research tooling and is optional.

```bash
# 1. Explore the building / platform catalog
python scripts/shapez2_bp.py buildings --search splitter --json
python scripts/shapez2_bp.py islands --search Foundation --json

# 2. Build a blueprint from a Recipe JSON (output into a working folder, not the skill repo)
python scripts/shapez2_bp.py build recipe.json -o out.spz2bp --preview out.svg --json

# 3. Validate a blueprint file or code
python scripts/shapez2_bp.py validate out.spz2bp --json

# 4. Inspect / decode / encode / preview
python scripts/shapez2_bp.py inspect out.spz2bp
python scripts/shapez2_bp.py decode out.spz2bp -o raw.json
python scripts/shapez2_bp.py preview out.spz2bp -o out.svg --layer 1

# 5. Install the basic 3-layer template pack into the game library
python scripts/build_3layer_templates.py --dry-run
python scripts/build_3layer_templates.py

# 6. Run the unit tests
python -m unittest discover -s tests
```

### What gets generated

- `.spz2bp` — the game's blueprint file, written to the blueprint library (or the path you pass with `-o` / `--out`).
- `.svg` — optional layout preview, kept in your working directory or a `--preview-dir`.
- **The skill folder itself stays clean of generated blueprints.**

## Blueprint Library Folder (Windows)

The game's default blueprint library on Windows is:

```
%USERPROFILE%\AppData\LocalLow\tobspr Games\shapez 2\blueprints
```

- **Portable by design:** never hardcode a username. Resolve it from `%USERPROFILE%` / `Path.home()` so it works on every Windows PC and user account.
- **Default destination:** generated `.spz2bp` files are written here, into the folder matching the user's existing organization and naming style.
- **Updates work from here too:** when the user asks to update, change, rename or inspect a blueprint, the skill reads and edits the files in this library folder while preserving unrelated files.
- **Only `.spz2bp` files** are stored in the library by default, matching the user's existing library; previews and scratch outputs stay elsewhere.

Typical library layout (the user's current folders are in Chinese):

```
blueprints/
├─ 常规/                 # basic single-purpose tiles (0/1层/2层/3层...)
│  ├─ 3层顺转.spz2bp
│  ├─ 3层逆转.spz2bp
│  ├─ 3层转180.spz2bp
│  ├─ 3层堆叠.spz2bp
│  ├─ 3层左右分开.spz2bp
│  ├─ 3层染色.spz2bp
│  ├─ 3层顶针.spz2bp
│  ├─ 3层左右交换.spz2bp
│  ├─ 3层混色.spz2bp
│  ├─ 3层垃圾桶.spz2bp
│  └─ 其他/
│     ├─ 2层加包.spz2bp ...
│     ├─ 层级转变 1_to_3.spz2bp
│     ├─ 层级转变 3_to_1.spz2bp
│     ├─ 层级转变 1_to_2.spz2bp (existing)
│     ├─ 层级转变 2_to_3.spz2bp
│     ├─ 层级转变 2_to_1.spz2bp (existing)
│     └─ 层级转变 3_to_2.spz2bp
├─ 复杂/
├─ 火车/
└─ 采矿/
```

Portable path snippet:

```python
from pathlib import Path
import os

library = (
    Path(os.environ.get("USERPROFILE") or Path.home())
    / "AppData" / "LocalLow" / "tobspr Games" / "shapez 2" / "blueprints"
)
```

## 3-Layer Basic Template Pack

The generator `scripts/build_3layer_templates.py` installs a basic 3-building-layer (`L=0/1/2`) template pack into the game library, matching the existing `常规` / `常规/其他` folders and Chinese naming style. Full interface maps and design notes are in [`references/3layer-templates.md`](references/3layer-templates.md).

| # | Blueprint | What it does |
| --- | --- | --- |
| 01–03 | `常规/3层顺转`, `3层逆转`, `3层转180` | 3-layer rotation tiles (1×1, 4 lanes/floor, 12 in/out, 8 rotators/floor) |
| 04–05 | `常规/其他/层级转变 1_to_3`, `3_to_1` | Direct layer jump L0↔L2 with Lift2 (4 lanes) |
| 06a–07b | `常规/其他/层级转变 1_to_2`, `2_to_3`, `2_to_1`, `3_to_2` | Stepwise layer transitions with Lift1 (4 lanes); existing `1_to_2` / `2_to_1` are preserved |
| 08 | `常规/1层堆叠` | 1-layer full-speed stacker (1×2): 1条=4 belts left (bottom L0) + 1条=4 belts right (top L1) → top 1条=4 belts (L0); 24 straight stackers (ratio 1:6) |
| 08b | `常规/2层堆叠` | 2-layer full-speed stacker (2×4): 2条=8 belts left (bottom L0) + 2条=8 belts right (top L1) → top 2条=8 belts (L0); 48 straight stackers (ratio 1:6) |
| 09 | `常规/3层左右分开` | 3-layer cutter: 2 cutters/floor, 2 in → 4 out per floor |
| 10 | `常规/3层染色` | 3-layer painter: shape belt + fluid pipe per floor |
| 11 | `常规/3层顶针` | 3-layer pin pusher (full-throughput 4 lanes/floor) |
| 12 | `常规/3层左右交换` | 3-layer swapper (2 swappers/floor, 4 in/4 out) |
| 13 | `常规/3层混色` | 3-layer color mixer (2 fluid inputs → 1 output per floor) |
| 14 | `常规/3层垃圾桶` | 3-layer trash (4 lanes/floor destroyed) |

> Full-speed rule: interfaces follow 4 full belts per layer × 3 layers (12 in / 12 out for 1-in-1-out machines) and machine counts follow [`references/speeds.md`](references/speeds.md) (e.g. 1 belt : 2 rotators, 1 belt : 4 cutters, 1 output belt : 6 straight stackers). 01–03, 11 and 14 are already full-speed; the remaining templates are being redesigned one by one.

## Documentation

| Document | Contents |
| --- | --- |
| [`SKILL.md`](SKILL.md) | Agent-facing instructions, workflow, portable library path rules, verification policy |
| [`references/format.md`](references/format.md) | Envelope, coordinates, rotations, nested platform frame, config byte formats, version notes |
| [`references/recipes.md`](references/recipes.md) | CLI commands, Recipe JSON schema, common building aliases |
| [`references/buildings.md`](references/buildings.md) | 131 internal building variants: footprints, tiles, belt ports |
| [`references/islands.md`](references/islands.md) | 137 islands: footprints, build areas, groups |
| [`references/speeds.md`](references/speeds.md) | All machine speeds, belt/fluid throughput ratios, mandatory full-speed rules |
| [`references/icons.md`](references/icons.md) | Blueprint cover/Icon schema, layer+function cover convention, icon ID list |
| [`references/agent-tools-and-formulas.md`](references/agent-tools-and-formulas.md) | Agent-friendly inspection workflow, `bp_agent.py` usage, feasibility/throughput/area formulas and suggestions |
| [`references/3layer-templates.md`](references/3layer-templates.md) | 3-layer template list, port/layer maps, design notes, regeneration rules |
| [`references/data/`](references/data/) | Machine-readable catalog JSON + single-floor base patterns |

## Project Structure

```text
shapez2-skills/
├─ SKILL.md                          # Agent-facing skill entry point
├─ README.md                         # This project README
├─ scripts/
│  ├─ shapez2_bp.py                  # Standalone stdlib runtime + CLI
│  └─ build_3layer_templates.py      # Installs 3-layer basics into game library
├─ references/
│  ├─ format.md, recipes.md          # Format + CLI/recipe references
│  ├─ buildings.md, islands.md       # Human-readable catalogs
│  ├─ 3layer-templates.md            # Template pack documentation
│  └─ data/                          # buildings.json, islands.json, 3layer_patterns.json
├─ tests/
│  └─ test_shapez2_bp.py             # Unit tests (codec, geometry, configs, validation, preview)
└─ research/                         # Reverse-engineering corpus and tooling (not generated outputs)
   ├─ blueprints/, vortex/, wiki/, docs/, tools/ ...
```

Generated `.spz2bp` files are intentionally **not** stored in this repository. They belong in the game's blueprint library (see above).

## Verification & Compatibility

- **Runtime tests:** `python -m unittest discover -s tests` — 10/10 passing.
- **Corpus checks:** all 33 game-saved local V1137 blueprints round-trip exactly; all 74 latest V1137 Shapez 2 Vortex blueprints round-trip and validate; all 107 local + Vortex V1137 blueprints validate with zero errors.
- **Template pack:** all 16 generated templates pass structural validation (overlaps, rotated build area, layer range) with zero warnings, and belt port connectivity is checked separately.
- **Verification levels:** generated files are `CONNECTIVITY_CHECKED` (structure/ports verified by tooling), not `GAME_VERIFIED` until imported and tested in-game.
- **Game versions:** default output is V1137 / Major 4 (Shapez 2 1.0/1.1/1.2). V1122 / Major 3 is legacy only (Shapez 2 1.1 branch / pre-1.0; Update 1.2 dropped pre-1.0 compatibility).

## Research Corpus

The `research/` folder holds the reverse-engineering material used to build the runtime references: 76 shapez2hub blueprints, all 481 Shapez Vortex blueprints, 153 wiki pages, game localization/dumps, scraper tools and analysis notes. It is reference data only; the skill runtime depends solely on `scripts/` and `references/`.
