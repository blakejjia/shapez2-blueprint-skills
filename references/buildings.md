# Buildings reference

Source: shapez2 2.1.1 gameFiles (V1122) + 1.1 translations + V1137 corpus inference for new displays/CCW rotator.

Conventions: `R` rotates clockwise: **0 = East (+X), 1 = South (+Y), 2 = West (-X), 3 = North (-Y)**.
`L` is the layer (0 = ground, 1/2 = lifted layers); multi-tile buildings list `(x,y,z)` tile offsets
rotated around the building origin by `R`.
Ports (`in`/`out`) are `(x,y,z) dir` offsets rotated by `R`.
Full machine-readable data: `references/data/buildings.json`.

## Belts & logistics

### Conveyor Belt — `BeltDefaultVariant`
Transports Shapes.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `BeltDefaultForwardInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0 | R=0 points East (+X), R=1 South (+Y), R=2 West (-X), R=3 North (-Y). |
| `BeltDefaultLeftInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→3 | Curved belt, input from West (dir 2), output North (dir 3) at R=0 (turns left). |
| `BeltDefaultLeftInternalVariantMirrored` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→1 | Curved belt, input from West (dir 2), output South (dir 1) at R=0 (turns right). |

### Belt Filter — `BeltFilterDefaultVariant`
Filters shapes based on logical signals.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `BeltFilterDefaultInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0, out(0,0,0)→3 |  |
| `BeltFilterDefaultInternalVariantMirrored` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0, out(0,0,0)→1 |  |

### Belt Catcher — `BeltPortReceiverVariant`
Catches shapes from Launchers.

3D Pinball!

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `BeltPortReceiverInternalVariant` | 1×1×1 | (0,0,0) | out(0,0,0)→0 | Belt Catcher: receives belt items from space belts. |

### Belt Launcher — `BeltPortSenderVariant`
Catapults Shapes over machines or between Platforms.

Weeeeee!

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `BeltPortSenderInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 | Belt Launcher: sends belt items to space belts (place on a notch edge). |

### Belt Reader — `BeltReaderDefaultVariant`
Detects and displays the Speed and Contents of a belt.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `BeltReaderDefaultInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0 |  |
| `BeltReaderDefaultInternalVariantMirrored` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0 |  |

### Belt Lift — `Lift1LayerVariant`
Transports shapes between Levels.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `Lift1DownBackwardInternalVariant` | 1×1×2 | (0,0,-1) (0,0,0) | in(0,0,0)→2 out(0,0,-1)→2 |  |
| `Lift1DownForwardInternalVariant` | 1×1×2 | (0,0,-1) (0,0,0) | in(0,0,0)→2 out(0,0,-1)→0 |  |
| `Lift1DownLeftInternalVariant` | 1×1×2 | (0,0,-1) (0,0,0) | in(0,0,0)→2 out(0,0,-1)→3 |  |
| `Lift1DownLeftInternalVariantMirrored` | 1×1×2 | (0,0,-1) (0,0,0) | in(0,0,0)→2 out(0,0,-1)→1 |  |
| `Lift1UpBackwardInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) | in(0,0,0)→2 out(0,0,1)→2 |  |
| `Lift1UpForwardInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) | in(0,0,0)→2 out(0,0,1)→0 |  |
| `Lift1UpLeftInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) | in(0,0,0)→2 out(0,0,1)→3 |  |
| `Lift1UpLeftInternalVariantMirrored` | 1×1×2 | (0,0,0) (0,0,1) | in(0,0,0)→2 out(0,0,1)→1 |  |

### Belt Lift — `Lift2LayerVariant`
Transports shapes between Levels.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `Lift2DownBackwardInternalVariant` | 1×1×3 | (0,0,-2) (0,0,-1) (0,0,0) | in(0,0,0)→2 out(0,0,-2)→2 |  |
| `Lift2DownForwardInternalVariant` | 1×1×3 | (0,0,-2) (0,0,-1) (0,0,0) | in(0,0,0)→2 out(0,0,-2)→0 |  |
| `Lift2DownLeftInternalVariant` | 1×1×3 | (0,0,-2) (0,0,-1) (0,0,0) | in(0,0,0)→2 out(0,0,-2)→3 |  |
| `Lift2DownLeftInternalVariantMirrored` | 1×1×3 | (0,0,-2) (0,0,-1) (0,0,0) | in(0,0,0)→2 out(0,0,-2)→1 |  |
| `Lift2UpBackwardInternalVariant` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) | in(0,0,0)→2 out(0,0,2)→2 |  |
| `Lift2UpForwardInternalVariant` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) | in(0,0,0)→2 out(0,0,2)→0 |  |
| `Lift2UpLeftInternalVariant` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) | in(0,0,0)→2 out(0,0,2)→3 |  |
| `Lift2UpLeftInternalVariantMirrored` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) | in(0,0,0)→2 out(0,0,2)→1 |  |

### Conveyor Belt — `Merger2To1Variant`
Transports Shapes.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `Merger2To1LInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2, in(0,0,0)→3 out(0,0,0)→0 | 2-to-1 merger; R=0 output East, inputs West + side. |
| `Merger2To1LInternalVariantMirrored` | 1×1×1 | (0,0,0) | in(0,0,0)→2, in(0,0,0)→1 out(0,0,0)→0 | Mirrored 2-to-1 merger. |

### Conveyor Belt — `Merger3To1Variant`
Transports Shapes.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `Merger3To1InternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2, in(0,0,0)→3, in(0,0,0)→1 out(0,0,0)→0 |  |

### Conveyor Belt — `MergerTShapeVariant`
Transports Shapes.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `MergerTShapeInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→1, in(0,0,0)→3 out(0,0,0)→0 |  |

### Conveyor Belt — `Splitter1To2Variant`
Transports Shapes.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `Splitter1To2LInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0, out(0,0,0)→3 | 1-to-2 splitter (left curve side), layer-aware. R=0 takes input from West and outputs East + side branch. |
| `Splitter1To2LInternalVariantMirrored` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0, out(0,0,0)→1 | Mirrored 1-to-2 splitter. |

### Conveyor Belt — `Splitter1To3Variant`
Transports Shapes.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `Splitter1To3InternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→3, out(0,0,0)→0, out(0,0,0)→1 |  |

### Overflow Splitter — `SplitterOverflowVariant`
Splits a belt, preferring the Forward direction whenever possible.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `SplitterOverflowLInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `SplitterOverflowLInternalVariantMirrored` | 1×1×1 | (0,0,0) |  |  |

### Conveyor Belt — `SplitterTShapeVariant`
Transports Shapes.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `SplitterTShapeInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→3, out(0,0,0)→1 |  |

## Pipes & fluids

### Fluid Catcher — `FluidPortReceiverVariant`
Catches fluids from Fluid Launchers.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `FluidPortReceiverInternalVariant` | 1×1×1 | (0,0,0) |  | Fluid Catcher. |

### Fluid Launcher — `FluidPortSenderVariant`
Launches fluids over machines or between platforms.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `FluidPortSenderInternalVariant` | 1×1×1 | (0,0,0) |  | Fluid Launcher. |

### Fluid Tank — `FluidStorageDefaultVariant`
Stores excess fluid.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `FluidStorageDefaultInternalVariant` | 2×2×1 | (-1,0,0) (-1,-1,0) (0,0,0) (0,-1,0) |  |  |
| `FluidStorageDefaultInternalVariantMirrored` | 2×2×1 | (-1,0,0) (-1,1,0) (0,0,0) (0,1,0) |  |  |

### Vertical Pipe — `Pipe1LayerVariant`
Transports Fluids between Levels.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `PipeUpBackwardInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) |  |  |
| `PipeUpForwardInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) |  |  |
| `PipeUpLeftInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) |  |  |
| `PipeUpLeftInternalVariantMirrored` | 1×1×2 | (0,0,0) (0,0,1) |  |  |

### Vertical Pipe — `Pipe2LayerVariant`
Transports Fluids between Levels.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `Pipe2UpBackwardInternalVariant` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) |  |  |
| `Pipe2UpForwardInternalVariant` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) |  |  |
| `Pipe2UpLeftInternalVariant` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) |  |  |
| `Pipe2UpLeftInternalVariantMirrored` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) |  |  |

### Pipe — `PipeDefaultVariant`
Transports Fluids instantly with infinite throughput.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `PipeForwardInternalVariant` | 1×1×1 | (0,0,0) |  | Pipe straight; R=0 East. |
| `PipeLeftInternalVariant` | 1×1×1 | (0,0,0) |  | Pipe turn left. |
| `PipeLeftInternalVariantMirrored` | 1×1×1 | (0,0,0) |  | Pipe turn right. |
| `PipeLift` | 1×1×1 | (0,0,0) |  |  |
| `PipeLiftInverter` | 1×1×1 | (0,0,0) |  |  |
| `PipeUp` | 1×1×1 | (0,0,0) |  |  |
| `PipeJunctionInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `PipeCrossInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### Pipe Gate — `PipeGateDefaultVariant`
Gates fluid based on logical signals.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `PipeGateDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `PipeGateDefaultInternalVariantMirrored` | 1×1×1 | (0,0,0) |  |  |

### Mini Pump — `PumpDefaultVariant`
Extracts fluids.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `PumpDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |

## Wires, signals, labels & displays

### Toggle Button — `ButtonDefaultVariant`
Toggle to output a logical signal.

Press  while hovering a button to quickly toggle it.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `ButtonDefaultInternalVariant` | 1×1×1 | (0,0,0) |  | C = 00 off / 01 on. |

### Signal Producer — `ConstantSignalDefaultVariant`
Produces a predefined logical signal.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `ConstantSignalDefaultInternalVariant` | 1×1×1 | (0,0,0) |  | C = signal type byte (+ payload); see references/format.md. Default = null (01). |

### Global Signal Receiver — `ControlledSignalReceiverVariant`
Receives logical signals globally from a controlled channel.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `ControlledSignalReceiverInternalVariant` | 3×3×3 | 27 tiles: (0,0,0) (-1,0,0) (1,0,0) (0,1,0) (-1,1,0) (1,1,0) (0,-1,0) (-1,-1,0) (1,-1,0) (0,0,1) (-1,0,1) (1,0,1) (0,1,1) (-1,1,1) … |  | Global Signal Receiver: C = 00 00 00 02 (omit for default). |
| `ControlledSignalReceiverInternalVariantMirrored` | 3×3×3 | 27 tiles: (0,0,0) (-1,0,0) (1,0,0) (0,-1,0) (-1,-1,0) (1,-1,0) (0,1,0) (-1,1,0) (1,1,0) (0,0,1) (-1,0,1) (1,0,1) (0,-1,1) (-1,-1,1… |  | Global Signal Receiver mirrored: C = 00 00 00 02 (omit for default). |

### Global Signal Transmitter — `ControlledSignalTransmitterVariant`
Sends logical signals globally on a controlled channel.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `ControlledSignalTransmitterInternalVariant` | 3×3×3 | 27 tiles: (0,0,0) (-1,0,0) (1,0,0) (0,1,0) (-1,1,0) (1,1,0) (0,-1,0) (-1,-1,0) (1,-1,0) (0,0,1) (-1,0,1) (1,0,1) (0,1,1) (-1,1,1) … |  | Global Signal Transmitter (sender); no C needed. |
| `ControlledSignalTransmitterInternalVariantMirrored` | 3×3×3 | 27 tiles: (0,0,0) (-1,0,0) (1,0,0) (0,-1,0) (-1,-1,0) (1,-1,0) (0,1,0) (-1,1,0) (1,1,0) (0,0,1) (-1,0,1) (1,0,1) (0,-1,1) (-1,-1,1… |  | Global Signal Transmitter mirrored. |

### Display (2x2) — `Display2x2Variant`
Displays any logical signal.
_2x2 display (new in 1.1); normal variant extends north of origin, mirrored extends south. Footprint inferred from V1137 corpus._

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `Display2x2InternalVariant` | 2×2×1 | (0,0,0) (1,0,0) (0,-1,0) (1,-1,0) |  | 2x2 display (new in 1.1); normal variant extends north of origin, mirrored extends south. Footprint inferred from V1137 corpus. |
| `Display2x2InternalVariantMirrored` | 2×2×1 | (0,0,0) (1,0,0) (0,1,0) (1,1,0) |  | 2x2 display (new in 1.1); normal variant extends north of origin, mirrored extends south. Footprint inferred from V1137 corpus. |

### Display (3x3) — `Display3x3Variant`
Displays any logical signal.
_3x3 display (new in 1.1); normal variant extends north of origin, mirrored extends south. Footprint inferred from V1137 corpus._

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `Display3x3InternalVariant` | 3×3×1 | (0,-2,0) (0,-1,0) (0,0,0) (1,-2,0) (1,-1,0) (1,0,0) (2,-2,0) (2,-1,0) (2,0,0) |  | 3x3 display (new in 1.1); normal variant extends north of origin, mirrored extends south. Footprint inferred from V1137 corpus. |
| `Display3x3InternalVariantMirrored` | 3×3×1 | (0,0,0) (0,1,0) (0,2,0) (1,0,0) (1,1,0) (1,2,0) (2,0,0) (2,1,0) (2,2,0) |  | 3x3 display (new in 1.1); normal variant extends north of origin, mirrored extends south. Footprint inferred from V1137 corpus. |

### Display (1x1) — `DisplayDefaultVariant`
Displays any logical signal.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `DisplayDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### Label — `LabelDefaultVariant`
Displays a descriptive text.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `LabelDefaultInternalVariant` | 5×1×1 | (-1,0,0) (0,0,0) (1,0,0) (-2,0,0) (2,0,0) |  | C = int16 LE length + UTF-8 text (empty text = 00 00). Default text 'Label'. |

### AND Gate — `LogicGateAndVariant`
Activates if Both inputs are on.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `LogicGateAndInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### Comparison Gate — `LogicGateCompareVariant`
Activates if both inputs match the configured Comparison.

Supports multiple comparison operators.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `LogicGateCompareInternalVariant` | 1×1×1 | (0,0,0) |  | C = one byte mode 1 Equal, 2 >=, 3 >, 4 <, 5 <=, 6 !=. |
| `LogicGateCompareInternalVariantMirrored` | 1×1×1 | (0,0,0) |  | C = one byte mode 1 Equal, 2 >=, 3 >, 4 <, 5 <=, 6 !=. |

### Transistor Gate — `LogicGateIfVariant`
Forwards the input signal if the Trigger Signal on the top is on.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `LogicGateIfInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `LogicGateIfInternalVariantMirrored` | 1×1×1 | (0,0,0) |  |  |

### NOT Gate — `LogicGateNotVariant`
Activates if the input is off.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `LogicGateNotInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### OR Gate — `LogicGateOrVariant`
Activates if Either input is on.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `LogicGateOrInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### XOR Gate — `LogicGateXOrVariant`
Activates if exactly One input is on.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `LogicGateXOrInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### Wire Bridge — `WireBridgeVariant`
Crosses two wires without them intersecting.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `WireDefaultBridgeInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### Wire — `WireDefaultVariant`
Transmits logical Signals.

Unlimited range.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `WireDefaultForwardInternalVariant` | 1×1×1 | (0,0,0) |  | Wire Forward: R=0 East, 1 South, 2 West, 3 North. |
| `WireDefaultLeftInternalVariant` | 1×1×1 | (0,0,0) |  | Wire turn left (input West, output North at R=0). |
| `WireDefaultLeftInternalVariantMirrored` | 1×1×1 | (0,0,0) |  | Wire turn right (input West, output South at R=0). |
| `WireDefaultJunctionInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `WireDefaultCrossInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `WireDefault1UpBackwardInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) |  |  |
| `WireDefault1UpForwardInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) |  |  |
| `WireDefault1UpLeftInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) |  |  |
| `WireDefault1UpLeftInternalVariantMirrored` | 1×1×2 | (0,0,0) (0,0,1) |  |  |
| `WireDefault2UpBackwardInternalVariant` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) |  |  |
| `WireDefault2UpForwardInternalVariant` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) |  |  |
| `WireDefault2UpLeftInternalVariant` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) |  |  |
| `WireDefault2UpLeftInternalVariantMirrored` | 1×1×3 | (0,0,0) (0,0,1) (0,0,2) |  |  |

### Operator Signal Receiver — `WireGlobalTransmitterReceiverVariant`
Receives operator signals.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `WireGlobalTransmitterReceiverInternalVariant` | 3×3×3 | 27 tiles: (0,0,0) (-1,0,0) (1,0,0) (0,1,0) (-1,1,0) (1,1,0) (0,-1,0) (-1,-1,0) (1,-1,0) (0,0,1) (-1,0,1) (1,0,1) (0,1,1) (-1,1,1) … |  | Operator Signal Receiver: C = channel byte (00 or 01) + 00 00 02. |

### Wireless Receiver — `WireTransmitterReceiverVariant`
Transmits logical Signals between platforms.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `WireTransmitterReceiverInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### Wireless Sender — `WireTransmitterSenderVariant`
Transmits logical Signals between platforms.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `WireTransmitterSenderInternalVariant` | 1×1×1 | (0,0,0) |  |  |

## Shape / fluid processing

### Crystal Generator — `CrystalGeneratorDefaultVariant`
Fills Gaps and Pins of a shape with fluid, hardening it into Crystal.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `CrystalGeneratorDefaultInternalVariant` | 1×2×2 | (0,0,0) (0,0,1) (0,1,0) | in(0,0,0)→2 out(0,0,0)→0 | Grows crystals on shapes (2 tiles). |
| `CrystalGeneratorDefaultInternalVariantMirrored` | 1×2×2 | (0,0,0) (0,0,1) (0,-1,0) | in(0,0,0)→2 out(0,0,0)→0 |  |

### Cutter — `CutterDefaultVariant`
Separates the West Half and East Half of any shape.

Two for the price of one.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `CutterDefaultInternalVariant` | 1×2×1 | (0,0,0) (0,-1,0) | in(0,0,0)→2 out(0,-1,0)→0, out(0,0,0)→0 |  |
| `CutterDefaultInternalVariantMirrored` | 1×2×1 | (0,0,0) (0,1,0) | in(0,0,0)→2 out(0,1,0)→0, out(0,0,0)→0 |  |

### Half Destroyer — `CutterHalfVariant`
Destroys the West Half of any shape.

What a waste - If only there were a way to use both halves...

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `CutterHalfInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0 |  |

### Swapper — `HalvesSwapperDefaultVariant`
Swaps the West Halves of two shapes.

Nobody fully understands this machine. But it works.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `HalvesSwapperDefaultInternalVariant` | 1×2×1 | (0,-1,0) (0,0,0) | in(0,0,0)→2, in(0,-1,0)→2 out(0,0,0)→0, out(0,-1,0)→0 | Swapper: swaps two opposing quadrants/halves. |

### Color Mixer — `MixerDefaultVariant`
Mixes two fluids.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `MixerDefaultInternalVariant` | 3×2×1 | (0,0,0) (1,0,0) (2,0,0) (0,-1,0) (1,-1,0) |  | 3x2 fluid mixer (mixes two colors + fluid). |
| `MixerDefaultInternalVariantMirrored` | 3×2×1 | (0,0,0) (1,0,0) (2,0,0) (0,1,0) (1,1,0) |  |  |

### Painter — `PainterDefaultVariant`
Paints the Top Layer of a shape.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `PainterDefaultInternalVariant` | 1×2×1 | (0,0,0) (0,1,0) | in(0,0,0)→2 out(0,0,0)→0 | 3x2 footprint, 2 tiles (origin + south). Needs shape belt + fluid pipe + color. |
| `PainterDefaultInternalVariantMirrored` | 1×2×1 | (0,0,0) (0,-1,0) | in(0,0,0)→2 out(0,0,0)→0 | Mirrored painter footprint extends north instead of south. |

### Pin Pusher — `PinPusherDefaultVariant`
Pushes the shape up and creates a Support Pin below every non-empty quarter on the first layer.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `PinPusherDefaultInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0 | Pushes a pin into the shape. |

### 180° Rotator — `RotatorHalfVariant`
Rotates shapes by 180°.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `RotatorHalfInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0 | 180 deg rotator. |

### Reverse Rotator — `RotatorOneQuadCCWVariant`
Rotates shapes counter-clockwise.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `RotatorOneQuadCCWInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0 | Rotates each shape quadrant 90 deg CCW. |

### Rotator — `RotatorOneQuadVariant`
Rotates shapes clockwise.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `RotatorOneQuadInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→2 out(0,0,0)→0 | Rotates each shape quadrant 90 deg CW. |

### Bent Stacker — `StackerDefaultVariant`
A faster version of the Stacker that outputs to the Side.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `StackerDefaultInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) | in(0,0,0)→2, in(0,0,1)→2 out(0,0,0)→3 | Bent stacker (outputs to the side). |
| `StackerDefaultInternalVariantMirrored` | 1×1×2 | (0,0,0) (0,0,1) | in(0,0,0)→2, in(0,0,1)→2 out(0,0,0)→1 |  |

### Stacker — `StackerStraightVariant`
Stacks the top shape on the bottom shape.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `StackerStraightInternalVariant` | 1×1×2 | (0,0,0) (0,0,1) | in(0,0,0)→2, in(0,0,1)→2 out(0,0,0)→0 | Stacker with straight output. |

### Trash — `TrashDefaultVariant`
Destroys shapes. Also works as decoration.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `TrashDefaultInternalVariant` | 1×1×1 | (0,0,0) | in(0,0,0)→0, in(0,0,0)→1, in(0,0,0)→2, in(0,0,0)→3 | L0 only. Bring upper belts down before disposal. |

## Extraction

### Mini-Miner — `ExtractorDefaultVariant`
Extracts shapes from extraction spots on Asteroid Miners.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `ExtractorDefaultInternalVariant` | 1×1×1 | (0,0,0) | out(0,0,0)→0 | Shape miner/extractor for a resource island. |

## Simulated machines (creative / blueprint-only products)

### Shape Analyzer — `VirtualAnalyzerDefaultVariant`
Outputs the Shape Type and Color of the North-East first layer quarter.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `VirtualAnalyzerDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `VirtualAnalyzerDefaultInternalVariantMirrored` | 1×1×1 | (0,0,0) |  |  |

### Simulated Crystal Generator — `VirtualCrystalGeneratorDefaultVariant`
Simulates Crystallizing a shape.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `VirtualCrystalGeneratorDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `VirtualCrystalGeneratorDefaultInternalVariantMirrored` | 1×1×1 | (0,0,0) |  |  |

### Simulated Half Destroyer — `VirtualHalfCutterDefaultVariant`
Simulates Destroying the West Half of a shape.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `VirtualHalfCutterDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### Simulated Swapper — `VirtualHalvesSwapperDefaultVariant`
Simulates swapping the West Halves of two shapes.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `VirtualHalvesSwapperDefaultInternalVariant` | 1×2×1 | (0,-1,0) (0,0,0) |  |  |

### Simulated Painter — `VirtualPainterDefaultVariant`
Simulates Painting the Top Layer of a shape.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `VirtualPainterDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `VirtualPainterDefaultInternalVariantMirrored` | 1×1×1 | (0,0,0) |  |  |

### Simulated Pin Pusher — `VirtualPinPusherDefaultVariant`
Simulates Pushing a shape up and creating a Support Pin below every non-empty quarter on the first layer.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `VirtualPinPusherDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### Simulated Reverse Rotator — `VirtualRotatorCCWVariant`
Simulates Rotating a shape counter-clockwise.
_Simulated Reverse Rotator (CCW), new in 1.1; 1x1 tile. ID seen in V1137 corpus._

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `VirtualRotatorCCWInternalVariant` | 1×1×1 | (0,0,0) |  | Simulated Reverse Rotator (CCW), new in 1.1; 1x1 tile. ID seen in V1137 corpus. |

### Simulated Rotator — `VirtualRotatorDefaultVariant`
Simulates Rotating a shape clockwise.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `VirtualRotatorDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |

### Simulated Stacker — `VirtualStackerDefaultVariant`
Simulates Stacking a shape on top of another.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `VirtualStackerDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `VirtualStackerDefaultInternalVariantMirrored` | 1×1×1 | (0,0,0) |  |  |

### Simulated Unstacker — `VirtualUnstackerDefaultVariant`
Simulates Separating the Top Layer of a shape.

Does not break crystals.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `VirtualUnstackerDefaultInternalVariant` | 1×1×1 | (0,0,0) |  |  |
| `VirtualUnstackerDefaultInternalVariantMirrored` | 1×1×1 | (0,0,0) |  |  |

## Creative / sandbox producers

### Fluid Producer — `SandboxFluidProducerDefaultVariant`
Produces an Infinite Amount of a given fluid.

VORTEX.LTD safety protocols disabled.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `SandboxFluidProducerDefaultInternalVariant` | 1×1×1 | (0,0,0) |  | C = 00 empty, or 01 + color code char. |

### Item Producer — `SandboxItemProducerDefaultVariant`
Produces an Infinite Amount of a given shape.

VORTEX.LTD safety protocols disabled.

| Internal variant ID | Size (x×y×z) | Tiles (x,y,z) | Ports | Notes |
| --- | --- | --- | --- | --- |
| `SandboxItemProducerDefaultInternalVariant` | 1×1×1 | (0,0,0) | out(0,0,0)→0 | C = 00 empty, or 01 01 + int16 len + shape code. |

