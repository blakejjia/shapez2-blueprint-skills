# Shapez 2 CAD V3 implementation plan and agent handoff

**Next task — V3.12, game calibration and regression records.** V3.0 through V3.11 are implemented locally and uncommitted. Preserve the entire working tree. The original checkpoints below are historical context.

## V3.11 handoff · 2026-12-15

The user reported successful game tests of the earlier CAD03 paint and CAD04 stack blueprints. No timed measurement of sustained throughput was supplied. The new designs are separate, statically verified candidates. They have not been installed or tested in game.

| Phase | Delivered | Limits |
| --- | --- | --- |
| V3.8 | [Native solver](scripts/cad_router.cpp), [Python integration](scripts/cad_native.py), parallel seed trials, historical congestion, legal rip-up polishing and 3D exchange flow | Fixed-pair routing is heuristic. Compiler and standard library can affect shuffle order. Python fallback has a smaller practical search scope. |
| V3.9 | [Module library](scripts/cad_modules.py) generates lateral and reflected paint banks, straight, bent and twin stacker arrays. Each module is checked with test ports, LP capacity and a shape probe. | Paint capacity is checked dry in the module fixture and jointly with fluid in final acceptance. Bent stackers have static coverage only. |
| V3.10 | [Generic placement](scripts/cad_place.py) uses conflict coordinates to re-place one module. [Paired search](scripts/cad_synthesis.py) alternates local repairs with array spacing, direction and type changes. | Repairs freeze other module placements. The affected bundle is routed again. Coupled paint rails move together. |
| V3.11 | Infer a mirrored interface and repetition count from the spec, match side inputs against shape samples, route one half, reflect and verify both. | Two physical levels, paired north-to-south families, same-layer external pairing. The generator encodes topology rules learned from the game-tested designs. It cannot derive arbitrary production recipes. |

Reproduce with `python scripts/bp.py explore references/paired-stack-spec.json` and `python scripts/bp.py explore references/paired-paint-spec.json`. See [options](references/cad.md). The [isolated regression](tests/test_synthesis.py) copies only engine files, building/island/speed/icon catalogs and acceptance specs to a fresh directory. No blueprint, route data or dedicated generator is available there. Both cases passed 5760 items/min with 32 lanes out. The stack design used 192 machines, 76 lifts and 3384 occupied cells. Paint used 128 machines, 580 pipes and 3260 occupied cells. These are observed results on local MinGW g++ 16.2, not optimization guarantees. The two independent replay and viewer exports passed. The full suite has 79 tests, including compiler-dependent tests.

For V3.12 keep the original user-tested outputs separate from synthesized candidates. Capture exact blueprint hashes, game version, input probes, warm-up interval, measured throughput and stalls. Useful follow-ups include asymmetric port assignments, additional paint manifold shapes, and the open 1×2 painting benchmark.

## V3.7 handoff · 2026-12-15

The suite has **69 passing tests**. [Placement](scripts/cad_place.py) enumerates transformed footprints using conflict bitsets, minimum remaining values, forward checking and best-first search with greedy dives. [Design exploration](scripts/cad_design.py) synthesizes parallel banks from the spec or compares supplied plans. See the [CLI and schema](references/cad.md) and [tests](tests/test_design.py). Only a round-tripped static PASS can win. The small-instance tests compare placement enumeration to brute force on 50 seeded cases.

| Reproduction | Static result |
| --- | --- |
| `place references/place-plan.json --spec references/macro-spec.json` | The local search rejects the wrong shape contract, then verifies the mirrored module at 90/min. |
| `explore references/rotation-spec.json` | 2160/min, 12 full lanes on three isolated layers, zero lifts. |
| `explore references/tree-spec.json` | 180/min across four 45/min lanes. Opposing painter faces share one source. |
| `explore references/design-paint-spec.json --search references/design-options.json` | 180/min on one lane. Two verified placements per two-layer topology. Balanced uses 62 cells and rail uses 68. Both single-layer searches end at their routing budget. |
| `explore references/design-benchmark-spec.json` | UNKNOWN. The two topology searches each tried 32 complete placements. Neither met the full spec. |

Prefix commands with `python scripts/bp.py`. Add `-o` with a fresh temporary path to export. The four successful cases passed independent verify, plan replay and HTML export. Both paint cases passed the fluid CLI. No in-game tests yet.

Suggested next milestone V3.8 is game calibration. Measure sustained throughput after warm-up, output samples, stalls and paint use on the rotation and two paint designs. Record game version, speed tiers, exact plan and measurement interval. Keep static and in-game outcomes separate. Continue the dense benchmark with additional production topologies and routing feedback. Existing automatic banks cover a limited set of equal, opposing interfaces. They do not implement general recipe synthesis or prove global optimality.

## V3.5 handoff · 2026-12-15

Run the baseline below with `"bridge", "fluid", "tree", "macro"`. The suite now has **56 passing tests**. Run `bp.py feasible <spec> --candidate <blueprint>` after each export. No in-game validation has been reported.

| Phase | Implementation and evidence | Remaining scope |
| --- | --- | --- |
| V3.2 | [Fluid trees](scripts/cad_tree.py) and [example](references/tree-plan.json). CLI build, verify, fluid and view pass. Four painters on two levels use 1800 L/min for 180 items/min. At 900 L/min the test measures 90 and FLUID_LIMIT. Existing bridge and fluid examples retain 180 and 270. | Explicit terminal membership. Weighted path search can miss layouts requiring earlier branches to move. |
| V3.3 | [Bounds](scripts/cad_feasible.py) and optional explicit packing. The 1×2 benchmark remains UNKNOWN. | Unrotated platforms. Single-pass bounds require a declared topology. No automatic macro enumeration. |
| V3.4 | [Modules](scripts/cad_macro.py) and [netlist](references/macro-plan.json). Tests check mirrored operation, transformed sockets, reservations and down-lift reconstruction. | Contracts are declarations. Verify production with the final spec. Unsupported transforms fail before commit. |
| V3.5 | [Bundles](scripts/cad_bundle.py). The [regression fixture](tests/test_roadmap.py) fails in one pass and succeeds in two. Another fixture checks that only explicit exchange may change pairings. | Fixed-pair retry is heuristic. Interchangeable flow is planar only. |

The V3.6 search works directly with named modules and transforms. V3.3 `planning.packing` remains a separate lightweight check for explicit footprint lists.

## Workspace checkpoint · 2026-12-15

- Last pushed baseline at handoff was `85d398d` on `master`. V3.0 and V3.1 were implemented locally and **uncommitted**. A checkout of that commit alone lacks both phases. Check `git status -sb` and `git log -1 --oneline` before editing. Preserve existing work, including the unrelated change to `.gitignore`.
- Check for [geometry compiler](scripts/cad_geometry.py), [geometry tests](tests/test_geometry.py), [platform tests](tests/test_platform.py) and both bridge JSON files. These were untracked at handoff. If missing, recover the working changes before building on them.
- Baseline in this workspace was **40 passing unittest cases**. This is static validation. No in-game verification has been reported.
- Read [SKILL.md](SKILL.md), [CAD guide](references/cad.md), [fluid guide](references/fluids.md) and [speed ratios](references/speeds.md). Keep generated blueprints and previews outside the repository. Use temporary files for experiments.

## Reproduce the baseline

Run from the repository root in PowerShell. Use Python 3.10+ and the standard library. Substitute `python` for the local interpreter if needed.

```powershell
$py = ".venv/Scripts/python.exe"
& $py -m unittest discover -s tests
$d = New-Item -ItemType Directory (Join-Path $env:TEMP ([guid]::NewGuid()))
foreach ($case in "bridge", "fluid") {
    $spec = "references/$case-spec.json"
    $bp = "$d/$case.spz2bp"
    & $py scripts/bp.py build "references/$case-plan.json" --spec $spec -o $bp
    & $py scripts/bp.py verify $bp --spec $spec
    & $py scripts/bp.py view $bp --spec $spec -o "$d/$case.html"
}
& $py scripts/bp.py fluid "$d/fluid.spz2bp" --spec references/fluid-spec.json
& $py scripts/bp_agent.py estimate --platform Foundation_1x2 --layers 2 --in-lanes 16 --out-lanes 16 --machine painter
```

Expected results are 180 items/min for the [bridge](references/bridge-plan.json), 270 items/min with 2700 L/min intake for the [shared paint example](references/fluid-plan.json), and 64 painters occupying 128 of 1000 cells with fit `UNKNOWN`. Each run needs a fresh output path. For verification, exit 0 means static PASS, 1 means FAIL, and 2 means UNKNOWN or invalid input. Inspect `--format json` for details.

## Completed work

| Phase | Behavior to preserve | Main files |
| --- | --- | --- |
| V3.0 | All four 1×2 rotations retain 500 cells per layer. Estimate uses total layer area. Speed checks group mirrored variants by family. Verification checks full footprints and separates strict layer isolation, endpoint preservation, lift use, vertical pipes and shared fluid networks. | [bp_agent.py](scripts/bp_agent.py), [cad_verify.py](scripts/cad_verify.py), [test_platform.py](tests/test_platform.py) |
| V3.1 | Catalog-driven belt geometry, 16 lift variants × 4 orientations, atomic `Board.belt_path`, grouped `belt_paths`, explicit `junction`, and layer-limited single-route A*. Only explicitly grouped paths may share trunks. | [cad.py](scripts/cad.py), [cad_geometry.py](scripts/cad_geometry.py), [bp.py](scripts/bp.py), [test_geometry.py](tests/test_geometry.py) |

## Original V3.2 brief · Build automatic fluid trees

**Current behavior.** [cad_fluid.py](scripts/cad_fluid.py) already provides physical sockets, bidirectional network discovery, color analysis, mixer accounting and point-to-point planar BFS. [cad_flow.py](scripts/cad_flow.py) jointly solves belt and fluid capacity. The missing piece is construction of multi-terminal networks. Reuse those models and keep existing `route_pipe` and JSON `pipe` compatible.

**Proposed interface.** Add `Board.pipe_tree` and JSON operation `pipe_tree` in [bp.py](scripts/bp.py). Resolve named plan IDs to board IDs. Accept explicit socket selection for mixers and automatic selection among equivalent painter faces. Keep rates and colors authoritative in the spec. The following is a design sketch, not an existing command.

```json
{
  "op": "pipe_tree",
  "sources": ["red_in"],
  "consumers": ["paint_a", "paint_b", "paint_c", "paint_d"],
  "layers": [0, 1],
  "allow_vertical": true
}
```

1. **Model terminals.** Use `sockets()` and `networks()` to identify already-connected terminals. Painter faces share one fluid volume. Mixer sockets a, b and mix remain distinct. Separate network requests must never silently join, even when colors match.
2. **Compile pipe geometry.** Accumulate required outward faces per cell. Match catalog rotations against `PARTS` and `sockets()` for straights, elbows, tees and crosses. Preserve existing connections when upgrading authorized pipe cells. Reject ambiguous or unsupported geometry.
3. **Grow a tree.** Start from known sources, collapse existing connectivity, then use multi-source shortest paths to attach remaining terminals. Prefer direct painter connections, then reusable pipes, then new cells. Penalize scarce routing corridors and vertical moves. Use deterministic tie-breaking. A heuristic failure does not prove infeasibility.
4. **Add vertical routing.** Respect allowed layers, reservations, every occupied tile, and the V3.0 fluid policies. Check intermediate cells of two-level pipes. Keep unsupported port semantics explicit.
5. **Make edits atomic.** Plan on a copy or record reversible edits. Preserve IDs for replaced pipes. On failure restore entries, occupancy and reservations, including any upgraded tee. Report unconnected terminals, blocking cells, changed IDs and likely conflicts.
6. **Verify the resulting design.** Rebuild networks, detect unintended joins, then encode, reload and run spec verification. Compare supply, color and throughput. Keep geometry success separate from production acceptance. Document the new API in [fluids.md](references/fluids.md) and add a runnable plan/spec pair.

### V3.2 acceptance tests

- Four full-speed painters share one 1800 L/min source and produce 180 items/min with adequate belts. Reducing supply to 900 caps output at 90. Check realized throughput and the fluid diagnostic.
- Adjacent compatible painter sockets require no redundant pipe. A second run on the same tree adds no duplicate parts.
- Test all tee orientations, a cross, mirrored painters, a vertical detour and a blocked intermediate layer. Reject unintended color joins and preserve isolated networks.
- Test mixer input isolation and a blocked route after an existing pipe was tentatively upgraded. Compare the entire board before and after failure.
- Preserve [existing fluid tests](tests/test_fluid.py), both smoke examples and the full suite. Exercise JSON build, verify, fluid report and viewer output. Record actual results and remaining limitations in this file.

## Original phase targets

| Phase | Deliverable | Acceptance condition |
| --- | --- | --- |
| V3.3 · Feasibility | Add `bp.py feasible <spec.json>`. Calculate machine and fluid budgets, competing side and layer allocations, necessary cut capacities and optional macro packing. Distinguish physical port counts from unlimited same-color pipe trunks. | Report evidence for each bound. Reject proven violations. Area alone cannot establish a fit. |
| V3.4 · Netlist and macros | Separate connection intent from placement. Represent named belt and fluid ports, occupied and reserved cells, transforms, capacity and shape contracts. | Rotate, mirror and exchange layers of a tested module. Recompile lifts and verify transformed port positions and operation semantics. |
| V3.5 · Multi-net routing | Add bundle routing with negotiated congestion and rip-up/retry. Use vertex-disjoint flow only for interchangeable endpoints. Preserve fixed pairings. | Route a fixture where sequential A* blocks a later connection. Validate every endpoint and restore the board on failure. |
| V3.6 · Placement | Search macro placements with pruning, then solve small local windows with the rest frozen. Keep any external solver optional. | Return a verified candidate or an explicit search scope, budget and result. Distinguish exhaustive macro failure from general impossibility. |
| V3.7 · Design exploration | Compare permitted platforms, layers and topologies using reproducible budgets and user priorities. | Rank verified candidates separately from unresolved ones. Preserve requested rates, footprint and layer constraints unless the user approves a change. |

For future feasibility reports use `PROVEN_INFEASIBLE` only for a demonstrated necessary-condition violation or complete proof, `MACRO_INFEASIBLE` for exhaustion of a specified macro set, `FEASIBLE` for a concrete statically verified layout, and `UNKNOWN` for timeouts or insufficient evidence. These are proposed search outcomes, separate from the existing verifier statuses.

## Long-term benchmark · 1×2 two-layer full-speed painting

Use an unrotated `Foundation_1x2`, L0 and L1 only. Interpret two inputs and two outputs **per layer** as two groups of four lanes in each direction. Each lane carries 180 items/min. Record whether fluid sharing and internal layer changes are allowed for each attempt.

| Quantity | Per layer | Total |
| --- | ---: | ---: |
| Belt inputs / outputs | 8 / 8 | 16 / 16 |
| Painters at 45 items/min | 32 | 64 |
| Finished items/min | 1440 | 2880 |
| Fluid intake L/min | 14400 | 28800 |
| Fluid receivers at 1800 L/min | 8 | 16 |
| Used / available external ports | 24 / 24 | 48 / 48 |

Try north inputs, south outputs, east and west fluid receivers. This saturates every port. Machine footprints use 12.8% of the available cells. **Feasibility remains open.** Neither a failed symmetric layout nor a nonplanarity argument about one fixed topology rules out every arrangement. Validate any solution through encode/decode and the full spec. Reserve `GAME_VERIFIED` for a reported in-game test.
