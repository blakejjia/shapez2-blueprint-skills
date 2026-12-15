# Shapez 2 Blueprint Format Reference

## Envelope

```
SHAPEZ2-<major>-<base64(gzip(UTF-8 JSON))>$
```

- Always terminate with `$` (community sites like Shapez2Hub may omit `$`; `shapez2_bp.py` normalizes it automatically).
- **Default output:** Major `4`, `"V": 1137` (Shapez 2 1.0/1.1/1.2).
- **V1122 (legacy only):** Major `3`, `"V": 1122`. Rejects V1137-only buildings (`Display2x2*`, `Display3x3*`, `VirtualRotatorCCWInternalVariant`), V1137-only train spacer islands, and fluid color `k`. Note: Shapez 2 Update 1.2 dropped compatibility with pre-1.0 blueprints (V1122); only use this for the 1.1 branch. Current game versions (1.0/1.1/1.2) use the default V1137 output.

## Coordinates & Rotation

- `X` increases **East**, `Y` increases **South**, `L`/`Z` increases **Up**.
- `R` is clockwise `0..3`: `0` = East (+X), `1` = South (+Y), `2` = West (-X), `3` = North (-Y).
- **Nested platform coordinates (`B` inside an Island entry):** Stored in the platform's **rotated frame**. When placing a building at unrotated platform-local `(x, y)` with local rotation `local_r` on a platform with rotation `R`, `shapez2_bp.py` automatically transforms:
  - `(sx, sy) = rotateCW((x, y), R, center=(9.5, 9.5))`
  - `sr = (local_r + R) % 4`

## Extra Data (`C` on buildings, `S` on islands)

All extra data is standard Base64 of raw little-endian bytes:
- **Blueprint cover (`BP.Icon.Data`):** up to 4 slots of `null`, `"icon:<IconId>"`, or `"shape:<ShapeCode>"`; see `references/icons.md` and `references/data/icons.json` for the readable layer+function cover convention.
- **Label (`LabelDefaultInternalVariant`):** `int16 LE length + UTF-8` (empty = `00 00`).
- **Constant Signal (`ConstantSignalDefaultInternalVariant`):**
  - `00` empty, `01` null, `02` conflict
  - `03` + `int32 LE` integer
  - `04` false, `05` true
  - `06 01 01` + `int16 LE len + ShapeCode`
  - `07 01` + 1-byte fluid color (`r, g, b, c, m, y, w, u`; plus `k` in V1137)
- **Button:** `00` off / `01` on.
- **Compare Gate:** 1 byte mode (`1` ==, `2` >=, `3` >, `4` <, `5` <=, `6` !=).
- **Rail (`S`):** 1-byte count + `uint32 LE` color bitmask per connection.
- **Train Unloader/Transfer (`S`):** `int32 LE` disabled lane count + `int32 LE` lane indices.
