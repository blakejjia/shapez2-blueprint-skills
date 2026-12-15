# Shapez 2 blueprint format (working specification)

Status: verified against 76 Hub blueprints (V1095 and V1122), 481 Shapez Vortex
blueprints (V1032..V1137), 33 local game 1.1.0-rc2 blueprints (V1137) and the
`shapez2` 2.1.1 library. **See section 12 for the 1.1/1.2 (V1137, major 4)
updates** — the rest of the document describes V1122/major 3, which is the
format the `shapez2` library emits and which the current game still reads.

## 1. Envelope

```
SHAPEZ2-<major>-<base64(gzip(JSON))>$
```

| Part | Meaning |
| --- | --- |
| `SHAPEZ2` | fixed prefix |
| `-` | separator, exactly two separators in the whole string |
| `<major>` | blueprint format major version |
| payload | UTF-8 JSON, gzip-compressed (RFC 1952), standard Base64 (with `=` padding) |
| `$` | mandatory suffix |

**Always append `$`.** shapez2hub.com stores/downloads codes without it; the game
and blueprint library require it. When scraping, keep the original string but
add `$` before decoding.

The Base64 alphabet is standard `A-Za-z0-9+/=`, not URL-safe. Gzip output may
contain any byte. JSON is compact in game-produced files (no spaces), but the
decoder accepts any valid JSON.

### Major versions

| Major | Game range | Notes |
| --- | --- | --- |
| 1 | up to 0.0.8 (V1095) | legacy; island entry layer key is `Z` since 0.1.0-pre3 only |
| 2 | 0.0.9 (V1103/1105) | space belt/pipe/rail changes |
| 3 | 0.1.0-pre1 .. 0.1.1 (V1118..V1122) | last version known to `shapez2` 2.1.1 |
| 4 | 1.0+ (current game 1.1/1.2 produces V1137) | same payload schema as major 3 in every corpus sample; root `BinaryVersion` always written |

The current game (1.2.0) emits **major 4** with `"V": 1137`. The `shapez2`
library (2.1.1) still emits major 3 / `"V": 1122` and decodes V1137 fine.
Decoders must accept all major versions and older V numbers and can migrate
entry IDs on request.

### Version constants used below

```
V1095  0.0.6 .. 0.0.8
V1103  0.0.9-rc1
V1105  0.0.9-rc2 .. rc7
V1118  0.1.0-pre1-rc3
V1119  0.1.0-pre2
V1121  0.1.0-pre3/pre4
V1122  0.1.0-pre5 .. 0.1.1   <- latest in the installed library
```

## 2. Root JSON

```json
{
  "V": 1122,
  "BP": { ... blueprint object ... }
}
```

Only `V` and `BP` exist at root. `V` is the *game data version* used to decide
extra-data migrations, not the envelope major version.

## 3. Blueprint object

```json
{
  "$type": "Island",
  "Icon": { "Data": [null, "icon:layout.Foundation_1x1", "shape:RuRuRuRu", null] },
  "Entries": [ ... ]
}
```

| Key | Type | Meaning |
| --- | --- | --- |
| `$type` | string | `"Island"` or `"Building"` |
| `Icon` | object | `{"Data": [...]}` up to four slots; optional in decoded input (35/481 Vortex blueprints omit it) |
| `Entries` | list | building entries (`Building`) or island entries (`Island`) |
| `BinaryVersion` | int | nested building blueprints always have it; root blueprints have it in 121/481 Vortex samples and in all 33 local V1137 blueprints (=1137) |

Icon slots may be `null`, `"icon:<id>"` (e.g. `icon:layout.Foundation_1x1`,
`icon:building.BeltDefaultVariant`, `icon:Number3`, `icon:Platforms`), or
`"shape:<ShapeCode>"` (e.g. `shape:RuRuRuRu`). Missing/unknown icons decode to
empty; preserve `null` slots.

`Entries` must be non-empty. The game omits keys whose value is default (`X`,
`Y`, `L`/`Z`, `R` = 0; empty `C`/`S`).

## 4. Coordinates and rotation

* `X` increases **east**, `Y` increases **south**, `Z`/`L` increases **up**.
* All coordinates are tile offsets from the blueprint center. Any center is
  legal; it only affects placement preview and where the cursor anchors.
* `R` is an integer 0–3 and rotates the object **clockwise** 0/90/180/270°.
* Direction convention for a `Forward` belt/tile: `R=0` → +X (east),
  `R=1` → +Y (south), `R=2` → −X (west), `R=3` → −Y (north).
  This matches edge-port usage in the corpus (e.g. belt launchers on the east
  edge are overwhelmingly `R=0`; those on the north edge are `R=3`).
* The game stores tiles of a multi-tile building as offsets, then rotates those
  offsets with `R` around the building origin (0,0). For a 2-tile machine, the
  footprint after rotation can extend to a different side, so always validate
  the occupied tiles, not just the origin.

## 5. Building entry (`$type:"Building"`, and nested `B`)

```json
{ "X": 8, "Y": 3, "L": 0, "R": 1, "T": "BeltDefaultForwardInternalVariant", "C": "..." }
```

| Key | Default | Meaning |
| --- | --- | --- |
| `X` | 0 | east offset |
| `Y` | 0 | south offset |
| `L` | 0 | layer (height) offset |
| `R` | 0 | clockwise rotation 0–3 |
| `T` | required | internal variant ID, e.g. `BeltDefaultForwardInternalVariant` |
| `C` | absent | Base64 extra data (label text, producer signal, rail colors, ...) |

`T` must be an **internal variant** ID (not the building variant). See
[`building-reference.md`](building-reference.md).

## 6. Island entry (`$type:"Island"`)

```json
{ "X": 0, "Y": 0, "Z": 0, "R": 1, "T": "Foundation_1x1",
  "S": "...", "B": { "$type": "Building", "Icon": {...}, "Entries": [...], "BinaryVersion": 1122 } }
```

| Key | Default | Meaning |
| --- | --- | --- |
| `X`, `Y` | 0 | platform position |
| `Z` | 0 | platform layer (vertically stacked platforms) |
| `R` | 0 | clockwise rotation 0–3 |
| `T` | required | island ID, e.g. `Foundation_1x1`, `Layout_ShapeMiner`, `SpaceBelt_Forward` |
| `S` | absent | Base64 island extra data (rails/train lanes) |
| `B` | absent | nested building blueprint for machines on this platform |

Rules:

* `B` is exactly **one level deep**; a building entry inside `B` never has its
  own `B`.
* A platform's `B` coordinates are **local to the platform's center tile
  north-west corner** (0..19 for a 1×1 chunk), not world coordinates. They are
  not rotated by the island entry `R`; the island's build area *is* rotated by
  `R` for validation. The simplest generator uses `R=0` and local coordinates.
* `B` has its own `"BinaryVersion"` (1095/1105/1122 in our corpora). Set it to
  the same version used for the building entries' `C` data; latest = 1122.
* A platform with no machines omits `B`.
* Old blueprints (V1095) use `Layout_Normal_*` IDs; V1118+ renamed them to
  `Foundation_*`. See migrations below.

## 7. Extra-data (`C` on buildings, `S` on islands)

Values are **standard Base64** of raw bytes. Unless stated otherwise, strings
use:

```
int16 little-endian signed length + UTF-8 bytes
empty string = length -1 (0xffff)
```

Labels are the exception: empty label text is encoded with length `0`
(`00 00`), not `ffff`.

### 7.1 Current (V1122) encodings

| Entry type | Bytes |
| --- | --- |
| `LabelDefaultInternalVariant` | `int16 len + UTF-8` (empty = `00 00`) |
| `ConstantSignalDefaultInternalVariant` | type byte + value, see below |
| `SandboxItemProducerDefaultInternalVariant` | `00` empty, or `01 01` + len-prefixed shape code |
| `SandboxFluidProducerDefaultInternalVariant` | `00` empty, or `01` + one color code char |
| `ButtonDefaultInternalVariant` | `00` off / `01` on |
| `LogicGateCompareInternalVariant` (+ Mirrored) | one byte mode: 1 Equal, 2 ≥, 3 >, 4 <, 5 ≤, 6 ≠ |
| `ControlledSignalReceiverInternalVariant` (+ Mirrored) | `00 00 00 02` |
| `WireGlobalTransmitterReceiverInternalVariant` | `00` or `01` + `00 00 02` (channel 0/1) |
| `Rail_*` (island `S`) | one byte connection count + 4-byte LE colour bitmask per connection |
| train unloaders/transfers (island `S`) | int32 LE disabled-lane count + int32 LE lane indices |

Signal Producer type byte:

| Byte | Value |
| --- | --- |
| 0 | empty |
| 1 | null |
| 2 | conflict |
| 3 | int32 LE integer follows |
| 4 | false (number 0) |
| 5 | true (number 1) |
| 6 | shape: `01 01` + len-prefixed ShapeCode follows |
| 7 | fluid: `01` + colour code follows |

Colour codes: `r` red, `g` green, `b` blue, `c` cyan, `m` magenta, `y`
yellow, `w` white, `u` uncoloured/void. (`p` was the pre-alpha-19 name for
magenta; modern data uses `m`.)

Rail colour bitmask (integer): 64 yellow, 32 magenta, 16 cyan, 8 white,
4 red, 2 green, 1 blue.

### 7.2 Legacy / migrated encodings

* V1095 ports (`BeltPortSender/ReceiverInternalVariant`,
  `FluidPortSender/ReceiverInternalVariant`) often carry 5-byte `C` data:
  `00` or a 4-byte LE channel (10/20/30/40/50). The current library treats
  ports as having no extra data and drops `C` on decode, so **omit `C` for
  ports in V1122 output**.
* Pre-0.0.9 space belts/pipes/rails used a byte-coded layout (`14`/`0a` header,
  layout type 1–3, pairs of input/output rotations). V1103+ encodes the layout
  in the `T` name (`SpaceBelt_Forward`, `SpacePipe_TripleSplitter`, `Rail_*`)
  plus `R`; no `C`/`S` for space belts/pipes. Migration `V1103` performs this.
* Island extra-data key was `C` before 0.0.9; modern is `S`.
* V1118 renamed foundations:
  `Layout_Normal_1→Foundation_1x1`, `Layout_Normal_2→Foundation_1x2`,
  `Layout_Normal_3x1→Foundation_1x3`, `Layout_Normal_3_L→Foundation_L3`,
  `Layout_Normal_4_2x2→Foundation_2x2`, `Layout_Normal_4_T→Foundation_T4`,
  `Layout_Normal_3x2→Foundation_2x3`, `Layout_Normal_5_Cross→Foundation_C5`,
  `Layout_Normal_9_3x3→Foundation_3x3`.
* V1119 rewrote global wire channels (old 4-byte channel + mode byte → new
  receiver `00/01 00 00 02`; transmitters became `ControlledSignalTransmitter`).
* V1064 renamed `*Right*` variants to `*Left*Mirrored`; V1045/V1057 changed
  producer payloads; V1024 fixed the T-merger rotation and stacker ID.

## 8. Validation rules (what the game/library rejects)

1. Envelope: exactly two `-`, prefix `SHAPEZ2`, numeric major, payload ends
   `$`, Base64 decodes, gzip decompresses, JSON is an object with int `V` and
   object `BP`.
2. `$type` is `Island` or `Building`; `Entries` is a non-empty list.
3. `R` in 0..3. `X`/`Y`/`L`/`Z` are ints (missing = 0).
4. `T` must exist in the current game's island/building catalog.
5. Extra data Base64 must decode and match the schema for `T`.
6. No two entries may occupy the same tile. The library expands each entry's
   internal-variant tiles, rotates them by `R`, adds `X/Y/L`, and rejects
   duplicates.
7. For island entries, every building tile must lie inside the island's
   **rotated** build area and `0 <= z < 20` (`ISLAND_SIZE = 20`).
8. Nested `B` must be a `Building` blueprint and cannot itself contain `B`.
9. Cost/points are advisory, not part of validity.

The library also checks that the blueprint is not empty after decoding.

## 9. Encoding workflow

For the skill, a standalone encoder can be ~30 lines with `gzip`, `base64`,
`json`:

```python
import base64, gzip, json
def encode(bp: dict, version=1122, major=3) -> str:
    raw = json.dumps({"V": version, "BP": bp}, separators=(",", ":"),
                     ensure_ascii=False).encode("utf-8")
    return f"SHAPEZ2-{major}-{base64.b64encode(gzip.compress(raw, mtime=0)).decode()}$"
```

Notes:

* `gzip.compress(..., mtime=0)` makes output deterministic. The game accepts
  any gzip mtime; the library uses the current time by default.
* Keep JSON compact and UTF-8. `ensure_ascii=False` preserves non-ASCII label
  text more readably; both forms are accepted.
* **Do not use `shapez2`'s `IslandBlueprint.encode()` as-is**: it writes
  `"Icons"` instead of `"Icon"` (a library bug), so island icons are lost on
  re-decode. Build the dict yourself or patch the key.
* Round-trip test: encode → `decodeBlueprint(code, migrate=False)` → compare
  counts/tiles; then `decodeBlueprint(code, migrate=True)` to confirm future
  compatibility.
* Hub/Vortex raw codes omit `$`; normalize with `code if code.endswith("$") else code + "$"`.

## 10. Reference decoder

Use the installed library for validation:

```python
from shapez2 import blueprints
bp = blueprints.decodeBlueprint(code, migrate=False)  # strict current-format decode
# bp.type: BlueprintType.building / .island
# bp.buildingBP / bp.islandBP -> .entries
# nested platform: island_entry.buildingBP
```

`migrate=True` rewrites legacy IDs/extra data to current form; use it for
studying old blueprints, not for bit-exact reproduction.

## 11. Minimal examples

### 11.1 One belt on a 1×1 platform

```json
{"V":1122,"BP":{"$type":"Island","Icon":{"Data":[null,null,null,null]},"Entries":[
  {"T":"Foundation_1x1","B":{"$type":"Building","Icon":{"Data":[null,null,null,null]},"Entries":[
    {"T":"BeltDefaultForwardInternalVariant","X":3,"Y":3,"R":0}
  ],"BinaryVersion":1122}}
]}}
```

### 11.2 Building-root blueprint (two labels)

```json
{"V":1122,"BP":{"$type":"Building","Icon":{"Data":[null,null,null,null]},"Entries":[
  {"T":"LabelDefaultInternalVariant","X":0,"Y":0,"C":"BQBIZWxsbw=="},
  {"T":"LabelDefaultInternalVariant","X":0,"Y":2,"R":0,"C":"BgBXb3JsZA=="}
]}}
```

(`BQBIZWxsbw==` = `05 00 Hello`, `BgBXb3JsZA==` = `06 00 World`; label strings
are length-prefixed UTF-8.)


## 12. Updates from the 1.1/1.2 corpus (V1137, major 4)

Sources: 33 blueprint-library files from the installed game 1.1.0-rc2
(`research/local_blueprints/`, all major 4 / V1137 / root `$type:"Island"`, all
decode with `shapez2` 2.1.1) and 74 V1137 blueprints from Shapez Vortex.

* Envelope `SHAPEZ2-4-<base64(gzip(json))>$`, `V: 1137`. Payload schema is
  identical to V1122 in every sample: same keys (`X,Y,L,Z,R,T,C,S,B`), same
  config byte encodings (labels, ConstantSignal types 1/4/5/6/7, comparison
  modes, rail/unloader `S`).
* Root blueprint object keys: `$type`, `Icon`, `Entries`, `BinaryVersion` (all
  local V1137 files; nested `B` also has `BinaryVersion: 1137`).
* New building internal-variant IDs not in `shapez2` 2.1.1 gameFiles:
  `Display2x2InternalVariant` / `Display2x2InternalVariantMirrored`,
  `Display3x3InternalVariant` / `Display3x3InternalVariantMirrored`,
  `VirtualRotatorCCWInternalVariant`. Titles from the 1.1 translations:
  "Display (1x1)" (`DisplayDefaultVariant`), "Display (2x2)"
  (`Display2x2Variant`), "Display (3x3)" (`Display3x3Variant`), "Simulated
  Reverse Rotator" (`VirtualRotatorCCWVariant`).
* Inferred footprints (tested against every V1137 occurrence: 0 overlaps, all
  inside platform build areas):
  * `VirtualRotatorCCWInternalVariant`: `(0,0,0)`.
  * `Display2x2InternalVariant`: `(0,0,0) (1,0,0) (0,-1,0) (1,-1,0)`;
    `...Mirrored`: `(0,0,0) (1,0,0) (0,1,0) (1,1,0)`.
  * `Display3x3InternalVariant`: `x 0..2, y -2..0`; `...Mirrored`: `x 0..2,
    y 0..2` (at z=0).
* New island layout IDs not in `shapez2` 2.1.1: `Layout_TrainSpacerStraightShape`
  (seen in V1137 corpus; 1x1 inferred) plus `Layout_TrainSpacerStraightFluid`,
  `Layout_TrainSpacerBentShape`, `Layout_TrainSpacerBentFluid` from 1.1
  translations. `Layout_TrainSpacerStraightShape` is placed consecutively like
  a 1x1 rail node.
* New fluid/signal color code `k` appears in V1137 `ConstantSignal` fluid
  payloads (`07 01 6b`); the `shapez2` 2.1.1 validator rejects it.
* `Layout_TrainQuickStation` and the 1.1 island set are present in the 1122
  catalog; old pre-0.1 names (`Layout_Normal_*`, tunnel entrances/exits,
  `Layout_TrainStation`, `Layout_RailNode`, `Layout_SpaceBeltNode`,
  `Layout_SpacePipeNode`) only occur in legacy V1095/V1105 blueprints and are
  renamed by `migrate=True`.

### How the installed-game data was inspected

`shapez 2_Data/resources.assets` (1.1.0-rc2) contains plain JSON text blobs for
toolbar placements and the full localization files (`LanguageTitle`,
`LanguageCode`, `Entries`); `research/gamedata_current/translations-en.json`
was extracted from it. Building definitions themselves are binary
MonoBehaviours, so the skill catalog uses `shapez2` gameFiles plus the
inferences above. `debug.export-game-data` (Debug Console) writes a
`basedata-vXXXX` folder with a full `buildings.json` for the running game;
running the game until that export exists would give authoritative 1.1/1.2
building definitions.

### Blueprint corpus checks (Vortext + local)

* Rotation and nested coordinates: stored nested building positions are in the
  platform's **rotated frame**. To place in unrotated platform-local
  coordinates `(x, y, local_r)` on an island with rotation `R`, store
  `pos = rotateCW((x,y), R, aroundCenter=(9.5,9.5))` and `R' = (local_r + R) % 4`.
  `shapez2` validates nested tiles against `island.totalBuildArea` rotated by `R`
  around `(9.5, 9.5)`.
* `shapez2` 2.1.1 `IslandBlueprint.encode()` writes `"Icons"` instead of
  `"Icon"` — do not use it to emit; build the JSON dict directly.
