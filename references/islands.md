# Islands reference

Source: shapez2 2.1.1 gameFiles/islands.json + 1.1 translations + inferred 1.1 spacers.

Each rect is [x, y, width, height] in the island's own unrotated tile grid (20 tiles per chunk). For island rotation R, the build area is rotated CW by R around (9.5, 9.5). Nested building coordinates are stored in that rotated frame.

`buildAreas` rects are `[x, y, width, height]`; `tiles` are the island chunk offsets.
Islands with `hasBuildArea=false` hold no nested building blueprint (`B`).
Machine-readable data: `references/data/islands.json`.

## Island list

| Island ID | Title | Tiles | Unit cost | Build area | Notes |
| --- | --- | --- | --- | --- | --- |
| `Foundation_1x1` | Machine Platform | (0,0,0) | 1 | yes | 1 chunk; build area x2..17, y2..17 (main 14x14 at 3..16 plus 4 edge 4x1/1x4 notches). |
| `Foundation_1x1_Flipped` | 1x1 Foundation (Mirrored) | (0,0,0) | 1 | yes | Flipped (mirrored) 1x1 foundation; same footprint/build area. |
| `Foundation_1x2` | Machine Platform | (0,0,0) (1,0,0) | 2 | yes |  |
| `Foundation_1x2_Flipped` | 1x2 Foundation (Mirrored) | (0,0,0) (1,0,0) | 2 | yes | Flipped 1x2 foundation. |
| `Foundation_1x3` | Machine Platform | (-1,0,0) (0,0,0) (1,0,0) | 3 | yes |  |
| `Foundation_1x3_Flipped` | 1x3 Foundation (Mirrored) | (-1,0,0) (0,0,0) (1,0,0) | 3 | yes |  |
| `Foundation_1x4` | Machine Platform | (-1,0,0) (0,0,0) (1,0,0) (2,0,0) | 4 | yes |  |
| `Foundation_1x4_Flipped` | 1x4 Foundation (Mirrored) | (-1,0,0) (0,0,0) (1,0,0) (2,0,0) | 4 | yes |  |
| `Foundation_2x2` | Machine Platform | (0,0,0) (1,0,0) (0,1,0) (1,1,0) | 4 | yes |  |
| `Foundation_2x2_Flipped` | 2x2 Foundation (Mirrored) | (0,-1,0) (1,-1,0) (0,0,0) (1,0,0) | 4 | yes |  |
| `Foundation_2x3` | Machine Platform | (-1,0,0) (0,0,0) (1,0,0) (-1,1,0) (0,1,0) (1,1,0) | 6 | yes |  |
| `Foundation_2x3_Flipped` | 2x3 Foundation (Mirrored) | (-1,-1,0) (0,-1,0) (1,-1,0) (-1,0,0) (0,0,0) (1,0,0) | 6 | yes |  |
| `Foundation_2x4` | Machine Platform | (-1,0,0) (0,0,0) (1,0,0) (2,0,0) (-1,1,0) (0,1,0) (1,1,0) (2,1,0) | 8 | yes |  |
| `Foundation_2x4_Flipped` | 2x4 Foundation (Mirrored) | (-1,-1,0) (0,-1,0) (1,-1,0) (2,-1,0) (-1,0,0) (0,0,0) (1,0,0) (2,0,0) | 8 | yes |  |
| `Foundation_3x3` | Machine Platform | (-1,-1,0) (0,-1,0) (1,-1,0) (-1,0,0) (0,0,0) (1,0,0) (-1,1,0) (0,1,0) (1,1,0) | 9 | yes |  |
| `Foundation_3x3_Flipped` | 3x3 Foundation (Mirrored) | (-1,-1,0) (0,-1,0) (1,-1,0) (-1,0,0) (0,0,0) (1,0,0) (-1,1,0) (0,1,0) (1,1,0) | 9 | yes |  |
| `Foundation_C5` | Machine Platform | (0,-1,0) (-1,0,0) (0,0,0) (1,0,0) (0,1,0) | 5 | yes |  |
| `Foundation_C5_Flipped` | C5 Foundation (Mirrored) | (0,-1,0) (-1,0,0) (0,0,0) (1,0,0) (0,1,0) | 5 | yes |  |
| `Foundation_L3` | Machine Platform | (0,0,0) (1,0,0) (0,1,0) | 3 | yes |  |
| `Foundation_L3_Flipped` | L3 Foundation (Mirrored) | (0,-1,0) (0,0,0) (1,0,0) | 3 | yes |  |
| `Foundation_L4` | Machine Platform | (0,-1,0) (0,0,0) (1,0,0) (2,0,0) | 4 | yes |  |
| `Foundation_L4_Flipped` | L4 Foundation (Mirrored) | (0,0,0) (1,0,0) (2,0,0) (0,1,0) | 4 | yes |  |
| `Foundation_S4` | Machine Platform | (-1,0,0) (0,0,0) (0,1,0) (1,1,0) | 4 | yes |  |
| `Foundation_S4_Flipped` | S4 Foundation (Mirrored) | (0,-1,0) (1,-1,0) (-1,0,0) (0,0,0) | 4 | yes |  |
| `Foundation_T4` | Machine Platform | (-1,0,0) (0,0,0) (1,0,0) (0,1,0) | 4 | yes |  |
| `Foundation_T4_Flipped` | T4 Foundation (Mirrored) | (0,-1,0) (-1,0,0) (0,0,0) (1,0,0) | 4 | yes |  |
| `Layout_FluidMiner` | Asteroid Pump | (0,0,0) | 2 | yes | Fluid Miner: place a PumpDefaultInternalVariant on it. |
| `Layout_FluidMinerExtension` | Pump Booster | (0,0,0) | 2 | no |  |
| `Layout_HUB` | Vortex Platform | (-1,-1,0) (0,-1,0) (1,-1,0) (-1,0,0) (0,0,0) (1,0,0) (-1,1,0) (0,1,0) (1,1,0) (-1,-1,-1) (0,-1,-1) (1,-1,-1) (-1,0,-1) (0,0,-1) (1,0,-1) (-1,1,-1) (0,1,-1) (1,1,-1) | 0 | yes | The Hub platform (pre-placed in game; usually not part of blueprints). |
| `Layout_RailLiftDown1X1X2` | Rail | (0,0,0) (0,0,-1) | 0 | no |  |
| `Layout_RailLiftDown1X1X3` | Rail | (0,0,0) (0,0,-1) (0,0,-2) | 0 | no |  |
| `Layout_RailLiftDown2X1X2` | Long Rail Down | (0,0,0) (1,0,-1) | 0 | no |  |
| `Layout_RailLiftUp1X1X2` | Rail | (0,0,0) (0,0,1) | 0 | no |  |
| `Layout_RailLiftUp1X1X3` | Rail | (0,0,0) (0,0,1) (0,0,2) | 0 | no |  |
| `Layout_RailLiftUp2X1X2` | Long Rail Up | (0,0,0) (1,0,1) | 0 | no |  |
| `Layout_ShapeMiner` | Asteroid Miner | (0,0,0) | 2 | yes | Shape Miner: place an ExtractorDefaultInternalVariant on it (l 0). |
| `Layout_ShapeMinerExtension` | Miner Booster | (0,0,0) | 2 | no |  |
| `Layout_TrainCatcher` | Train Catcher | (0,0,0) | 0 | no |  |
| `Layout_TrainFillerWagonExtension` | Spacer Wagon Depot | (0,0,0) | 1 | no |  |
| `Layout_TrainFluidWagonExtension` | Fluid Wagon Depot | (0,0,0) | 3 | no |  |
| `Layout_TrainLauncher` | Train Launcher | (0,0,0) | 0 | no |  |
| `Layout_TrainLoader_Fluids` | Fluid Wagon Loader | (0,0,0) (0,-1,0) | 2 | no |  |
| `Layout_TrainLoader_Fluids_Flipped` | Fluid Loader (Mirrored) | (0,0,0) (0,1,0) | 2 | no |  |
| `Layout_TrainLoader_Shapes` | Shape Wagon Loader | (0,0,0) (0,-1,0) | 2 | no |  |
| `Layout_TrainLoader_Shapes_Flipped` | Shape Loader (Mirrored) | (0,0,0) (0,1,0) | 2 | no |  |
| `Layout_TrainProducer_Blue` | Blue Depot | (0,0,0) (1,0,0) | 5 | no |  |
| `Layout_TrainProducer_Cyan` | Cyan Depot | (0,0,0) (1,0,0) | 5 | no |  |
| `Layout_TrainProducer_Green` | Green Depot | (0,0,0) (1,0,0) | 5 | no |  |
| `Layout_TrainProducer_Magenta` | Magenta Depot | (0,0,0) (1,0,0) | 5 | no |  |
| `Layout_TrainProducer_Red` | Red Depot | (0,0,0) (1,0,0) | 5 | no |  |
| `Layout_TrainProducer_White` | White Depot | (0,0,0) (1,0,0) | 5 | no |  |
| `Layout_TrainProducer_Yellow` | Yellow Depot | (0,0,0) (1,0,0) | 5 | no |  |
| `Layout_TrainQuickStation` | Immediate Stop | (0,0,0) | 0 | no |  |
| `Layout_TrainRollerCoasterLoop` | Rail Loop | (0,0,0) (1,0,0) (-1,1,0) (0,1,0) | 0 | no |  |
| `Layout_TrainRollerCoasterLoop_Flipped` | Rail Loop (Mirrored) | (-1,-1,0) (0,-1,0) (0,0,0) (1,0,0) | 0 | no |  |
| `Layout_TrainShapeWagonExtension` | Shape Wagon Depot | (0,0,0) | 3 | no |  |
| `Layout_TrainTransfer_Fluid` | Fluid Wagon Transfer | (0,0,0) (0,-1,0) | 2 | no | S = int32 LE disabled lane count + lane indices. |
| `Layout_TrainTransfer_Fluid_Flipped` | Fluid Wagon Transfer (Mirrored) | (0,0,0) (0,1,0) | 2 | no | S = int32 LE disabled lane count + lane indices. |
| `Layout_TrainTransfer_Shape` | Shape Wagon Transfer | (0,0,0) (0,-1,0) | 2 | no | S = int32 LE disabled lane count + lane indices. |
| `Layout_TrainTransfer_Shape_Flipped` | Shape Wagon Transfer (Mirrored) | (0,0,0) (0,1,0) | 2 | no | S = int32 LE disabled lane count + lane indices. |
| `Layout_TrainTwister` | Rail Twister | (0,0,0) (1,0,0) (2,0,0) (3,0,0) (4,0,0) | 0 | no |  |
| `Layout_TrainUnloader_Fluids` | Fluid Wagon Unloader | (0,0,0) (0,-1,0) | 2 | no | S = int32 LE disabled lane count + lane indices. |
| `Layout_TrainUnloader_Fluids_Flipped` | Fluid Unloader (Mirrored) | (0,0,0) (0,1,0) | 2 | no | S = int32 LE disabled lane count + lane indices. |
| `Layout_TrainUnloader_Shapes` | Shape Wagon Unloader | (0,0,0) (0,-1,0) | 2 | no | S = int32 LE disabled lane count + lane indices (00 00 00 00 default). |
| `Layout_TrainUnloader_Shapes_Flipped` | Shape Unloader (Mirrored) | (0,0,0) (0,1,0) | 2 | no | S = int32 LE disabled lane count + lane indices. |
| `Layout_TrainWaitStation` | Wait Stop | (0,0,0) | 0 | no |  |
| `Rail_Forward` | Rail | (0,0,0) | 0 | no | Rail node; S = connection count byte + 4-byte LE color bitmask per connection. |
| `Rail_LeftFwdMerger` | Rail | (0,0,0) | 0 | no |  |
| `Rail_LeftFwdSplitter` | Rail | (0,0,0) | 0 | no |  |
| `Rail_LeftTurn` | Rail | (0,0,0) | 0 | no |  |
| `Rail_RightFwdMerger` | Rail | (0,0,0) | 0 | no |  |
| `Rail_RightFwdSplitter` | Rail | (0,0,0) | 0 | no |  |
| `Rail_RightTurn` | Rail | (0,0,0) | 0 | no |  |
| `Rail_TripleMerger` | Rail | (0,0,0) | 0 | no |  |
| `Rail_TripleSplitter` | Rail | (0,0,0) | 0 | no |  |
| `Rail_TripleSplitterFlipped` | Rail | (0,0,0) | 0 | no |  |
| `Rail_YMerger` | Rail | (0,0,0) | 0 | no |  |
| `Rail_YSplitter` | Rail | (0,0,0) | 0 | no |  |
| `Rail_YSplitterFlipped` | Rail | (0,0,0) | 0 | no |  |
| `SpaceBelt_Forward` | Space Belt | (0,0,0) | 0.5 | no | Space belt straight node; islands in space. Names: SpaceBelt_<Layout>; R + T encode routing. |
| `SpaceBelt_LeftFwdMerger` | Space Belt | (0,0,0) | 0.5 | no |  |
| `SpaceBelt_LeftFwdSplitter` | Space Belt | (0,0,0) | 0.5 | no |  |
| `SpaceBelt_LeftTurn` | Space Belt | (0,0,0) | 0.5 | no |  |
| `SpaceBelt_Lift1DownBackward` | Space Belt | (0,0,0) (0,0,-1) | 0.5 | no |  |
| `SpaceBelt_Lift1DownForward` | Space Belt | (0,0,0) (0,0,-1) | 0.5 | no |  |
| `SpaceBelt_Lift1DownLeft` | Space Belt | (0,0,0) (0,0,-1) | 0.5 | no |  |
| `SpaceBelt_Lift1DownRight` | Space Belt | (0,0,0) (0,0,-1) | 0.5 | no |  |
| `SpaceBelt_Lift1UpBackward` | Space Belt | (0,0,0) (0,0,1) | 0.5 | no |  |
| `SpaceBelt_Lift1UpForward` | Space Belt | (0,0,0) (0,0,1) | 0.5 | no |  |
| `SpaceBelt_Lift1UpLeft` | Space Belt | (0,0,0) (0,0,1) | 0.5 | no |  |
| `SpaceBelt_Lift1UpRight` | Space Belt | (0,0,0) (0,0,1) | 0.5 | no |  |
| `SpaceBelt_Lift2DownBackward` | Space Belt | (0,0,0) (0,0,-1) (0,0,-2) | 0.5 | no |  |
| `SpaceBelt_Lift2DownForward` | Space Belt | (0,0,0) (0,0,-1) (0,0,-2) | 0.5 | no |  |
| `SpaceBelt_Lift2DownLeft` | Space Belt | (0,0,0) (0,0,-1) (0,0,-2) | 0.5 | no |  |
| `SpaceBelt_Lift2DownRight` | Space Belt | (0,0,0) (0,0,-1) (0,0,-2) | 0.5 | no |  |
| `SpaceBelt_Lift2UpBackward` | Space Belt | (0,0,0) (0,0,1) (0,0,2) | 0.5 | no |  |
| `SpaceBelt_Lift2UpForward` | Space Belt | (0,0,0) (0,0,1) (0,0,2) | 0.5 | no |  |
| `SpaceBelt_Lift2UpLeft` | Space Belt | (0,0,0) (0,0,1) (0,0,2) | 0.5 | no |  |
| `SpaceBelt_Lift2UpRight` | Space Belt | (0,0,0) (0,0,1) (0,0,2) | 0.5 | no |  |
| `SpaceBelt_RightFwdMerger` | Space Belt | (0,0,0) | 0.5 | no |  |
| `SpaceBelt_RightFwdSplitter` | Space Belt | (0,0,0) | 0.5 | no |  |
| `SpaceBelt_RightTurn` | Space Belt | (0,0,0) | 0.5 | no |  |
| `SpaceBelt_TripleMerger` | Space Belt | (0,0,0) | 0.5 | no |  |
| `SpaceBelt_TripleSplitter` | Space Belt | (0,0,0) | 0.5 | no |  |
| `SpaceBelt_YMerger` | Space Belt | (0,0,0) | 0.5 | no |  |
| `SpaceBelt_YSplitter` | Space Belt | (0,0,0) | 0.5 | no |  |
| `SpacePipe_Forward` | Space Pipe | (0,0,0) | 0.5 | no | Space pipe straight node; names: SpacePipe_<Layout>; R + T encode routing. |
| `SpacePipe_LeftFwdMerger` | Space Pipe | (0,0,0) | 0.5 | no |  |
| `SpacePipe_LeftFwdSplitter` | Space Pipe | (0,0,0) | 0.5 | no |  |
| `SpacePipe_LeftTurn` | Space Pipe | (0,0,0) | 0.5 | no |  |
| `SpacePipe_Lift1DownBackward` | Space Pipe | (0,0,0) (0,0,-1) | 0.5 | no |  |
| `SpacePipe_Lift1DownForward` | Space Pipe | (0,0,0) (0,0,-1) | 0.5 | no |  |
| `SpacePipe_Lift1DownLeft` | Space Pipe | (0,0,0) (0,0,-1) | 0.5 | no |  |
| `SpacePipe_Lift1DownRight` | Space Pipe | (0,0,0) (0,0,-1) | 0.5 | no |  |
| `SpacePipe_Lift1UpBackward` | Space Pipe | (0,0,0) (0,0,1) | 0.5 | no |  |
| `SpacePipe_Lift1UpForward` | Space Pipe | (0,0,0) (0,0,1) | 0.5 | no |  |
| `SpacePipe_Lift1UpLeft` | Space Pipe | (0,0,0) (0,0,1) | 0.5 | no |  |
| `SpacePipe_Lift1UpRight` | Space Pipe | (0,0,0) (0,0,1) | 0.5 | no |  |
| `SpacePipe_Lift2DownBackward` | Space Pipe | (0,0,0) (0,0,-1) (0,0,-2) | 0.5 | no |  |
| `SpacePipe_Lift2DownForward` | Space Pipe | (0,0,0) (0,0,-1) (0,0,-2) | 0.5 | no |  |
| `SpacePipe_Lift2DownLeft` | Space Pipe | (0,0,0) (0,0,-1) (0,0,-2) | 0.5 | no |  |
| `SpacePipe_Lift2DownRight` | Space Pipe | (0,0,0) (0,0,-1) (0,0,-2) | 0.5 | no |  |
| `SpacePipe_Lift2UpBackward` | Space Pipe | (0,0,0) (0,0,1) (0,0,2) | 0.5 | no |  |
| `SpacePipe_Lift2UpForward` | Space Pipe | (0,0,0) (0,0,1) (0,0,2) | 0.5 | no |  |
| `SpacePipe_Lift2UpLeft` | Space Pipe | (0,0,0) (0,0,1) (0,0,2) | 0.5 | no |  |
| `SpacePipe_Lift2UpRight` | Space Pipe | (0,0,0) (0,0,1) (0,0,2) | 0.5 | no |  |
| `SpacePipe_RightFwdMerger` | Space Pipe | (0,0,0) | 0.5 | no |  |
| `SpacePipe_RightFwdSplitter` | Space Pipe | (0,0,0) | 0.5 | no |  |
| `SpacePipe_RightTurn` | Space Pipe | (0,0,0) | 0.5 | no |  |
| `SpacePipe_TripleMerger` | Space Pipe | (0,0,0) | 0.5 | no |  |
| `SpacePipe_TripleSplitter` | Space Pipe | (0,0,0) | 0.5 | no |  |
| `SpacePipe_YMerger` | Space Pipe | (0,0,0) | 0.5 | no |  |
| `SpacePipe_YSplitter` | Space Pipe | (0,0,0) | 0.5 | no |  |
| `Layout_TrainSpacerStraightShape` | Station Spacer | (0,0,0) | 1 | no | Train station spacer (new in 1.1); 1x1 footprint inferred (not in the 1122 catalog). |
| `Layout_TrainSpacerStraightFluid` | Station Spacer | (0,0,0) | 1 | no | Train station spacer (new in 1.1); 1x1 footprint inferred (not in the 1122 catalog). |
| `Layout_TrainSpacerBentShape` | Station Spacer | (0,0,0) | 1 | no | Train station spacer (new in 1.1); 1x1 footprint inferred (not in the 1122 catalog). |
| `Layout_TrainSpacerBentFluid` | Station Spacer | (0,0,0) | 1 | no | Train station spacer (new in 1.1); 1x1 footprint inferred (not in the 1122 catalog). |
