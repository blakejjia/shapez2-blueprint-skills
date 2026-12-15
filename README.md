# Shapez 2 blueprint skills — research notes

Goal: research Shapez 2 blueprints and build a reusable skill in this repo that
can generate requested blueprints on demand (final shape: a `SKILL.md` plus
self-contained scripts/references, using only the Python standard library).

Status as of 2026-12-14: research corpus complete, format reverse-engineered,
skill data catalog generated. The skill runtime itself (`SKILL.md`,
`scripts/shapez2_bp.py`) is the next step.

## Corpus collected

| Location | Contents | Size |
| --- | --- | --- |
| `research/catalog.json`, `research/strings/`, `research/blueprints/`, `research/page_text/` | 76 shapez2hub.com blueprints (31 × V1095, 45 × V1122; 74 Island, 2 Building root). Raw codes lack the trailing `$` used by the game. | ~5 MB |
| `research/raw_pages/` | raw HTML from the Hub (not committed; scraper regenerates) | 31 MB |
| `research/wiki/` | 153 shapez2.wiki.gg pages as wikitext + `_index.json` | 1 MB |
| `research/vortex/catalog.json`, `research/vortex/strings/`, `research/vortex/analysis.json` | **all 481** Shapez Vortex blueprints (`https://shapez.soren.codes`), metadata + raw codes + decoded analysis. 397 Island, 84 Building; 1,258,348 leaf entries. | ~14 MB |
| `research/vortex/blueprints/` | decoded root JSON per Vortex blueprint (not committed; `research/tools/process_vortex.py` regenerates) | 147 MB |
| `research/local_blueprints/` | 33 blueprint-library `.spz2bp` files saved by the local game 1.1.0-rc2 (all major 4 / V1137); originals untouched, names anonymized with `_index.json` | 0.13 MB |
| `research/gamedata_current/translations-en.json` | full English localization extracted from the installed game 1.1.0-rc2 `resources.assets` | 3.9 MB |
| `research/building_catalog_dump.txt`, `research/docs/` | building/island dump and derived reference tables | small |

Tools (`research/tools/`):

* `scrape_hub.py` — shapez2hub.com scraper.
* `fetch_wiki.py` — wiki.gg wikitext fetcher.
* `scrape_vortex.py` — resumable Shapez Vortex scraper using the SvelteKit
  `__data.json` devalue feeds (`/blueprint/search/__data.json?page=N` and
  `/blueprint/<id>/__data.json`). Tags are returned as IDs (strings) or
  `{name}` objects; both are handled.
* `process_vortex.py` — parses every Vortex code with gzip/base64/json and runs
  `shapez2.blueprints.decodeBlueprint(..., migrate=False)` leniently, writing
  `research/vortex/analysis.json`.
* `build_catalog.py` — generates the skill's `references/data/*.json` and
  `references/buildings.md` / `references/islands.md` from game-derived data.

## Key findings

### Format

* Envelope: `SHAPEZ2-<major>-<base64(gzip(JSON))>$` (standard Base64, `$`
  mandatory; Hub omits `$`).
* Latest format emitted by the current game (1.1.0-rc2 / 1.2.0): **major 4**,
  `"V": 1137`, root `BinaryVersion: 1137`. `shapez2` 2.1.1 emits major 3 /
  `V: 1122` and still decodes V1137 unchanged. All versions share the same
  payload schema; V1137 simply adds the new content IDs below.
* Root JSON: `{"V": int, "BP": {...}}`; `BP` keys `$type` ("Island"|"Building"),
  `Icon: {"Data": [...]}` (optional; 4 slots normally, nulls allowed),
  `Entries`, optional `BinaryVersion` (always present in V1137 game output).
  Exactly one level of nesting: island entry `B` is a Building BP whose entries
  never contain `B`.
* Entry keys: building `X,Y,L,R,T,C`; island `X,Y,Z,R,T,S,B`. Defaults omitted:
  `X=Y=L=Z=R=0`, absent `C`/`S`/`B`/`Icon`.
* Coordinates: X east (+), Y south (+), Z/L up (+). `R` is 0–3 clockwise;
  forward (`R=0`) = East (+X), 1 = South (+Y), 2 = West (−X), 3 = North (−Y).
* Multi-tile buildings: internal variant tiles are offsets rotated around the
  building origin by `R`, then added to `X/Y/L`.
* Islands: 20×20 chunk = `ISLAND_SIZE=20`. Build areas are rotated around
  `(9.5, 9.5)` by island `R`. Nested building coordinates are stored in that
  rotated frame. Helper transform for placing a building given in unrotated
  platform-local coords `(x,y,local_r)` on island rotation `R`:
  `stored_xy = rotateCW((x,y), R, center=(9.5,9.5))`,
  `stored_R = (local_r + R) % 4`.
  Validation in `shapez2` rotates the build area by `R` around `(9.5,9.5)` and
  checks each nested tile (with `0 <= z < 20`).
* `shapez2` 2.1.1 bug: `IslandBlueprint.encode()` writes `"Icons"` instead of
  `"Icon"`; write the JSON dict directly instead.
* Config (`C`, Base64 raw bytes) schemas (all verified in the corpus):
  * `LabelDefaultInternalVariant`: int16 LE length + UTF-8 (empty = `00 00`);
  * `ConstantSignalDefaultInternalVariant`: type byte — 0 empty, 1 null,
    2 conflict, 3 int32 LE, 4 false(0), 5 true(1), 6 `01 01`+len16+shape code,
    7 `01`+color char;
  * `SandboxItemProducerDefaultInternalVariant`: `00` or `01 01`+len16+shape;
  * `SandboxFluidProducerDefaultInternalVariant`: `00` or `01`+color char;
  * `ButtonDefaultInternalVariant`: `00`/`01`;
  * `LogicGateCompareInternalVariant(+Mirrored)`: 1 `=`, 2 `>=`, 3 `>`, 4 `<`,
    5 `<=`, 6 `!=`;
  * `ControlledSignalReceiverInternalVariant(+Mirrored)`: `00 00 00 02`;
  * `WireGlobalTransmitterReceiverInternalVariant`: channel byte (0/1) +
    `00 00 02`; `ControlledSignalTransmitterInternalVariant` sender has no C;
  * Rail islands (`S`): count byte + 4-byte LE colour bitmask per connection
    (y=64,m=32,c=16,w=8,r=4,g=2,b=1);
  * `Layout_TrainUnloader_*` / `Layout_TrainTransfer_*` (`S`): int32 LE count +
    int32 LE disabled lane indices (`00000000` = none);
  * port launchers/catchers carried 5-byte channel data only in legacy V1095;
    current format omits `C` for ports.
* Shape codes: layers separated by `:`; each layer has quadrants as 2-char pairs
  (part + color), e.g. `CuCuCuCu` (uncolored circle), `RuRuRuRu`. Quad part
  codes `C,R,S,W,P,c`; colors `u,r,g,b,c,m,y,w` (+ `k` observed in 1.1).
* New color code `k` appears in V1137 fluid signal payloads; `shapez2` 2.1.1
  rejects it.

### Content differences in current (1.1/1.2) game

* Not in `shapez2` 2.1.1 gameFiles (which are V1122):
  * buildings: `Display2x2InternalVariant(+Mirrored)`,
    `Display3x3InternalVariant(+Mirrored)`, `VirtualRotatorCCWInternalVariant`
    (variants `Display2x2Variant`, `Display3x3Variant`,
    `VirtualRotatorCCWVariant`; `DisplayDefaultVariant` is "Display (1x1)").
  * islands: `Layout_TrainSpacerStraightShape` (seen in V1137 corpus),
    `Layout_TrainSpacerStraightFluid`, `Layout_TrainSpacerBentShape`,
    `Layout_TrainSpacerBentFluid` (from 1.1 translations).
* Footprints inferred from the V1137 corpus (zero overlaps / all inside build
  areas across every occurrence):
  * `VirtualRotatorCCWInternalVariant`: `(0,0,0)`.
  * 2x2 display: normal `(0,0),(1,0),(0,-1),(1,-1)`; mirrored
    `(0,0),(1,0),(0,1),(1,1)` (z=0).
  * 3x3 display: normal `x=0..2, y=-2..0`; mirrored `x=0..2, y=0..2` (z=0).
  * train spacers: assumed 1×1, no build area (same as rail nodes).
* `research/gamedata_current/translations-en.json` (game 1.1.0-rc2) lists 68
  building variants and 94 island-layout names; `shapez2` 2.1.1 has 64 / 133
  islands (all variants it lacks are the 4 above; it has extra flipped/space
  rail variants absent from translations).
* Game data in `shapez 2_Data/resources.assets` (1.1.0-rc2, Unity Mono): toolbar
  placement JSONs and localization files are plain JSON blobs; building
  definitions are binary MonoBehaviours. The in-game `debug.export-game-data`
  Debug Console command exports a full `basedata-vXXXX/buildings.json` if ever
  needed.

### Skill catalog (already generated)

`research/tools/build_catalog.py` produced:

* `references/data/buildings.json` — 67 variants, 131 internal variants (tiles,
  size, belt input/output ports from the Shapez Vortex repo data, config notes,
  category); 4 variants patched for 1.1.
* `references/data/islands.json` — 137 islands (tiles, unit cost, build area
  rects, group, notes); 4 train spacers patched for 1.1.
* `references/buildings.md`, `references/islands.md` — human-readable tables.

### Corpus patterns (summary)

* Vortex version distribution: 1032×1, 1033×13, 1036×7, 1038×6, 1045×8,
  1089×1, 1095×166, 1105×58, 1122×147, 1137×74. 397 Island / 84 Building.
* `shapez2` 2.1.1 strict `migrate=False` decodes 420/481 Vortex codes; the 61
  failures are legacy IDs (`Layout_Normal_*`, `BeltDefaultRight*`, ... need
  `migrate=True`), V1137 new IDs, and color `k`. All 33 local V1137 files decode
  strict.
* Most common leaf building IDs across Vortex: `BeltDefaultForwardInternalVariant`
  (283,889), `PipeForwardInternalVariant` (148,677),
  `WireDefaultForwardInternalVariant` (104,387), `PipeJunctionInternalVariant`
  (62,679), `BeltPortReceiverInternalVariant` (50,491),
  `BeltDefaultLeftInternalVariant` (48,535), `BeltPortSenderInternalVariant`
  (48,428), `BeltDefaultLeftInternalVariantMirrored` (48,211).
* Nested platform convention: every island entry with `B` in Vortex has
  non-empty entries; 1,424 platform entries contain machines.
* Root key sets in Vortex: `$type,Entries` (35, Icon omitted),
  `$type,Entries,Icon` (325), `$type,BinaryVersion,Entries,Icon` (121).
* Hub blueprints demonstrate large modular factory tiles (FSB/USB platform
  series, planners, MAM modules) built as multi-chunk foundations with 2-3
  layers of nested machinery, labels, and config'd constant signals/comparison
  gates.

## Skill plan (next steps)

1. Write `scripts/shapez2_bp.py` (stdlib only): encode/decode envelope, catalog
   loader, geometry helpers (`rotate_cw`, `rotate_rect_cw`), config encoders
   (label, signal, item/fluid producer, button, comparison, receivers, rail
   colors, disabled train lanes), `BuildingBuilder` / `IslandBuilder` /
   `Platform.place` (local→stored rotation transform), full validation (T IDs,
   overlaps, rotated build areas, z range, config schemas), recipe JSON →
   blueprint, CLI (`decode`, `encode`, `validate`, `inspect`, `build`,
   `buildings`, `islands`).
2. Write `SKILL.md` (when/how to use, workflow, examples, gotchas) and
   `references/format.md`, `references/recipes.md`.
3. Test: round-trip Hub/Vortex/local codes; validate generated blueprints with
   `shapez2` lib where IDs are known (note: new 1.1 IDs fail lib catalog lookup
   by design); test splitter/merger tiles, platform + nested factory, labels,
   configs, rotated islands, legacy V1122 emission option.
4. Optional: get authoritative 1.1/1.2 building definitions (game debug export
   or binary extraction) to replace the 4 inferred entries.

## Notes

* Use `.venv\\Scripts\\python.exe` for research scripts (`shapez2` 2.1.1 is
  installed there); the final skill must not depend on it.
* Console encoding is GBK; set `$env:PYTHONIOENCODING='utf-8'` and use
  PowerShell here-strings (`@'...'@ | .\\.venv\\Scripts\\python.exe -`).
* `research/vortex/repo_buildings.json` / `repo_identifiers.json` are small
  files copied from the Shapez Vortex GitHub repo (`DontMash/shapez-vortex`)
  for port metadata; that repo's data is older (game 1095) but ports match.
