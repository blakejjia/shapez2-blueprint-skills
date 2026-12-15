# Recipe JSON & CLI Reference

## CLI Commands

```bash
python scripts/shapez2_bp.py buildings [--search Q] [--json]
python scripts/shapez2_bp.py islands [--search Q] [--json]
python scripts/shapez2_bp.py inspect <file_or_code> [--json]
python scripts/shapez2_bp.py decode <file_or_code> [-o raw.json]
python scripts/shapez2_bp.py encode <raw.json> [-o out.spz2bp] [--version 1137|1122]
python scripts/shapez2_bp.py build <recipe.json> [-o out.spz2bp] [--version 1137|1122] [--preview out.svg] [--json]
python scripts/shapez2_bp.py validate <file_or_code> [--version 1137|1122] [--json]
python scripts/shapez2_bp.py preview <file_or_code> -o <out.svg> [--layer N]
```

## Recipe JSON Schema

```json
{
  "version": 1137,
  "type": "island",
  "platforms": [
    {
      "id": "Foundation_1x1",
      "at": [0, 0],
      "rotation": 0,
      "buildings": [
        { "op": "line", "type": "belt", "from": [3, 8], "to": [6, 8], "direction": "east" },
        { "op": "belt_path", "points": [[7, 8], [10, 8], [10, 12]] },
        { "type": "splitter", "at": [6, 10], "direction": "east" },
        { "type": "label", "at": [4, 4], "text": "Input A" },
        { "type": "signal", "at": [5, 4], "signal": { "shape": "CuCuCuCu" } },
        {
          "op": "repeat",
          "count": 4,
          "offset": [0, 1],
          "items": [
            { "type": "belt", "at": [3, 12], "direction": "east" }
          ]
        }
      ]
    }
  ]
}
```

## Common Aliases

- **Belts:** `belt`, `belt_left`, `belt_right`, `belt_launcher`, `belt_catcher`, `splitter`, `splitter_left`, `splitter_right`, `splitter_t`, `splitter_3`, `merger`, `merger_left`, `merger_right`, `merger_t`, `merger_3`, `lift_up`, `lift_down`
- **Processing:** `rotator_cw`, `rotator_ccw`, `rotator_180`, `cutter`, `half_cutter`, `stacker`, `stacker_bent`, `painter`, `mixer`, `pin_pusher`, `swapper`, `trash`
- **Pipes & Wires:** `pipe`, `pipe_left`, `pipe_right`, `wire`, `wire_left`, `wire_right`, `label`, `signal`, `button`, `compare`
- **Platforms:** `1x1`, `1x2`, `1x3`, `2x2`, `2x3`, `3x3`, `l3`, `t4`, `c5`
