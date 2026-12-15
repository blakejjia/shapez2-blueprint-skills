# Blueprint Covers / Icons

Every blueprint JSON in Shapez 2 has a cover field:

```json
{
  "Icon": {
    "Data": [
      "icon:Number3",
      "icon:building.RotatorOneQuadVariant",
      "icon:RotateCW",
      null
    ]
  }
}
```

- `Icon.Data` has up to **4 slots** (always keep 4 entries when present; use `null` for unused slots).
- Each slot is one of:
  - `null` — empty
  - `"icon:<IconId>"` — a regular icon from `references/data/icons.json`
  - `"shape:<ShapeCode>"` — a shape preview, e.g. `"shape:RuRuRuRu"`
- The same `Icon` structure exists on root `Island` blueprints and nested `Building` blueprints; covers are usually set on the root `Island` blueprint.
- Never invent an unknown IconId; check `references/data/icons.json`.

## Cover convention for this skill (easy to read)

Use slot 1 for the **number of building layers**, slot 2 for **what the blueprint does**, and slot 3 for an optional direction/operation modifier:

| Slot | Purpose | Examples |
|---|---|---|
| 1 | Layer count | `icon:Number3` = 3 layers, `icon:Number2` = 2 layers |
| 2 | Machine / function icon | `icon:building.RotatorOneQuadVariant`, `icon:building.StackerStraightVariant`, `icon:building.PainterDefaultVariant`
| 3 | Direction / modifier | `icon:RotateCW`, `icon:RotateCCW`, `icon:MoveLayerUp`, `icon:MoveLayerDown` |
| 4 | Optional extra | `null` normally |

Examples used by the 3-layer template pack:

| Blueprint | Cover (`Icon.Data`) |
|---|---|
| 3层顺转 (Rotate CW 90°) | `["icon:Number3", "icon:building.RotatorOneQuadVariant", "icon:RotateCW", null]` |
| 3层逆转 (Rotate CCW 90°) | `["icon:Number3", "icon:building.RotatorOneQuadCCWVariant", "icon:RotateCCW", null]` |
| 3层转180 | `["icon:Number3", "icon:building.RotatorHalfVariant", null, null]` |
| 层级转变 (lift) | `["icon:Number3", "icon:building.Lift2LayerVariant", "icon:MoveLayerUp", null]` |
| 3层堆叠 | `["icon:Number3", "icon:building.StackerStraightVariant", null, null]` |
| 3层左右分开 (Cutter) | `["icon:Number3", "icon:building.CutterDefaultVariant", null, null]` |
| 3层染色 (Painter) | `["icon:Number3", "icon:building.PainterDefaultVariant", null, null]` |
| 3层顶针 (Pin Pusher) | `["icon:Number3", "icon:building.PinPusherDefaultVariant", null, null]` |
| 3层左右交换 (Swapper) | `["icon:Number3", "icon:building.HalvesSwapperDefaultVariant", null, null]` |
| 3层混色 (Color Mixer) | `["icon:Number3", "icon:building.MixerDefaultVariant", null, null]` |
| 3层垃圾桶 (Trash) | `["icon:Number3", "icon:building.TrashDefaultVariant", null, null]` |

## Using covers in the runtime

- Python builder: `IslandBuilder(version=1137, icon=["icon:Number3", "icon:building.RotatorOneQuadVariant", "icon:RotateCW", None])`
- Recipe JSON: `{"icon": ["icon:Number3", "icon:building.RotatorOneQuadVariant", "icon:RotateCW", null], ...}`
- The runtime preserves `Icon` on decode/encode; missing/unknown icons show as empty in-game, so validate IDs against the list.
- The generator `scripts/build_3layer_templates.py` sets covers for every 3-layer template (and `--icons-only` updates covers of already-installed files without touching their buildings).
