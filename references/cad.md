# Shapez 2 CAD 使用手册

所有命令在仓库根目录运行。Python 标准库即可。先把设计目标写成独立 JSON，保存草稿和诊断结果到临时目录。生成文件采用独占创建，重试请用新文件名。

## 从零设计与验收

以下示例每层 **一根单带**，三层合计 540 件/分钟。它放置两台旋转机并自动布线，然后复制两次。标准三层四根带的验收文件另见 [rotation-spec.json](rotation-spec.json)，总目标 2160 件/分钟。

```powershell
$d = New-Item -ItemType Directory (Join-Path $env:TEMP ([guid]::NewGuid()))
$s = "references/cad-spec.json"
$f = "$d/demo.spz2bp"
python scripts/bp.py build references/cad-plan.json -o $f --spec $s
python scripts/bp.py verify $f --spec $s --format json
python scripts/bp.py view $f --spec $s -o "$d/review.html"
python scripts/bp.py render $f --mode throughput --spec $s --layer 1 -o "$d/load.svg"
```

[验收规格](cad-spec.json) 的 platform 和 layers 指定平台与允许的层。inputs、outputs 中每组有 side（E/S/W/N）、lanes（每层单根带数），可用 layers 覆盖该组层集合。rate 默认每根 180 件/分钟，所有入口与出口共用。preserve_layer 禁止跨层，allow_trash 默认关闭，闭环始终报错。默认探针 CrRgSbWy，operation 可用 identity、cw、ccw、half、east、west、pin、paint、crystal，后两者另设 color。组内 shape 可传一个形状码或每根带的形状码数组，东西边按 y 升序，南北边按 x 升序。多种输入、切割、交换和堆叠应明确给出每个输出的 shape。用不同颜色和形状区分输入，以检查接反和串线。对多个样本分别运行 verify。

退出码 0 表示该静态规格通过，1 表示有确定错误，2 表示未知或参数错误。结构无效时不导出。结构有效的草稿即使验收未通过也会写到 -o 以便诊断。无规格的 build、route 和 repair 仅编辑，不能作为验收。compact 最多展示 20 条诊断，json 含完整 issues、flows、shapes 和 saturated_candidates，markdown 适合阅读。保留 warnings。旧 bp_agent.py check 仅作辅助，UNDER 默认退出 1。

## 层级约束

`layers` 列出允许占用的楼层。每个建筑的全部占地都要满足，包括升降机中间层和水晶机上层。接口组的 `layers` 可指定更少的楼层。下面的设置允许传送带内部借用 L1，要求物料从 L0 进、L0 出。

```json
{
  "platform": "Foundation_1x1",
  "layers": [0, 1],
  "inputs": [{"side":"W","lanes":1,"layers":[0]}],
  "outputs": [{"side":"E","lanes":1,"layers":[0]}],
  "operation": "identity",
  "preserve_io_layer": true,
  "allow_internal_lifts": true,
  "allow_vertical_pipes": false,
  "allow_fluid_layer_sharing": false
}
```

- `preserve_layer` 默认关闭。开启时禁止跨层物料端口和垂直管道，优先于单独的允许选项。
- `preserve_io_layer` 默认关闭。开启时从每个物料出口反查所有能到达它的入口。任一来源层不同就报 `IO_LAYER`，即使该路径在当前静态解中流量为零。跨层堆叠等有意混层的工艺应关闭该项。
- `allow_internal_lifts`、`allow_vertical_pipes` 默认开启，分别控制物料升降机和垂直管。违反限制报 `CROSS_LAYER`。
- `allow_fluid_layer_sharing` 默认开启。关闭时，同一管网上的收发口和机器必须同层，否则报 `FLUID_LAYER_SHARING`。单纯借层绕行后返回不算共享。

## 查询与修复

```powershell
python scripts/bp.py inspect $f --layer 0 --region 3 6 12 9
python scripts/bp.py cell $f --at 4 8 0
python scripts/bp.py neighbors $f --at 4 8 0
python scripts/bp.py can-place $f --type cw --at 7 6 0 --dir 0
python scripts/bp.py free-rect $f --size 3 2 --layer 1
python scripts/bp.py components $f
python scripts/bp.py trace $f --id 0
python scripts/bp.py backtrace $f --id 5
python scripts/bp.py render $f --mode trace --id 0 --layer 0 --region 2 6 17 9 -o "$d/path.svg"
```

坐标为 x y layer，方向 0/1/2/3 对应东南西北。区域含两端。节点 ID 是当前文件中建筑的零基下标，重建后重新查询。edges 为 [源 ID, 输出端口号, 目标 ID, 输入端口号]，端口号从零开始。missing 为 [ID, 是否输出, 端口号, 坐标, 方向]。SVG 可选 layout、connectivity、throughput、validation、trace。HTML 离线查看器可切层、选择诊断、追踪上下游。

断线时先查看 NO_FEED / DEAD_END 的 neighbor。对单格空缺或完全孤立且方向错误的带运行以下命令。自动修复只处理唯一配对，仍需检查新问题。

```powershell
python scripts/bp.py repair $f --spec $s -o "$d/fixed.spz2bp"
python scripts/bp.py diff "$d/fixed.spz2bp" --before $f --spec $s
```

较长缺口使用 `route <file> --id 1 --out-port 0 --to 2 --in-port 0 -o <new>`，换成断点对应的真实 ID。可加 --lifts。UNDER 时沿 backtrace 检查同一连通分量的饱和候选，调整并联数量或分流位置。SHAPE 时从输出向前查找首个错误变换。修复应修改源设计并重新生成，保留旧版对比。

## 三维传送带与交汇点

已知走廊时用 `belt_path` 指定拐点，CAD 根据建筑目录的真实端口选择直带、弯带、升降机、镜像和旋转。首尾坐标都是待放置的格子，已有机器和收发口留在路径之外。每一段只改变一个坐标。相同 x、y 的楼层变化会编译成一台升降机，跨两层时中间格也必须空闲。

```python
from cad import Board
b = Board()
b.belt_path([(3,8,0), (6,8,0), (6,8,1), (6,12,1)])
b.junction((10,9,0), inputs=["west"], outputs=["north","south"])
```

路径的 entry、exit 表示物料行进方向，默认取首末水平段方向。只有垂直段时两项都必须提供。junction 的 inputs、outputs 表示端口所在的外侧方向，西侧输入对应向东行进。JSON 可用以下指令。

```json
{"op":"belt_path","points":[[7,8,0],[7,8,1]],"entry":"east","exit":"north"}
```

```json
{"op":"junction","id":"split","at":[10,9,0],"inputs":["west"],"outputs":["north","south"]}
```

同一网络的多条完整路线放在一次 `b.belt_paths(paths)` 或 JSON 的 `belt_paths` 中。每条可为坐标列表，或带 points、entry、exit 的对象。共用的干线只铺一次，分岔与汇合处自动匹配二路、三路或 T 形零件。独立调用不会改写已有建筑。平面交叉、升降机上分岔、越界或碰撞会使本次操作整体失败。需要跨线时显式画出上升、横移、下降。

[示例设计](bridge-plan.json) 包含一个分流器、两台转弯升降机和一个合流器。[验收规格](bridge-spec.json) 要求 L0 进出，允许借用 L1。可在临时目录生成并校验。

```powershell
$f = Join-Path $env:TEMP "$([guid]::NewGuid()).spz2bp"
python scripts/bp.py build references/bridge-plan.json --spec references/bridge-spec.json -o $f
python scripts/bp.py verify $f --spec references/bridge-spec.json
```

## 模块与布线

[设计示例](cad-plan.json) 使用 place、route、reserve、repeat。reserve 的 cells 是禁止布线和放置的坐标数组。repeat 复制此前整个布局，先沿局部 X 轴镜像，再绕原点顺时针旋转 rotation 个四分之一圈，最后平移 offset + k × stride。count 是新增副本数。镜像使用目录的 mirroredId，并交换顺转和逆转。复制后重新检查工艺。

复杂布局用 Python，在 scripts 目录可导入以下模块。

```python
from cad import Board, Graph, bp
from cad_verify import verify
from bp import build, read

module = build(read("references/cad-plan.json"))
floor = [e for e in module.entries if e.get("L", 0) == 0]
board = Board()
ids = board.paste(floor, count=3, stride=(0, 0, 1))
report = verify(Board(bp.decode(bp.encode(board.root))), read("references/cad-spec.json"))
assert report["status"] == "PASS", report["issues"]
```

Board.place 返回 ID，Board.probe 检查整块占地。Board.route(a,b,out=0,inp=0,lifts=False,layers=None) 用方向感知 A*。直行、转弯、直升降和转向升降代价分别为 1、2、8、9。开启 lifts 后会搜索直行、左转、右转及回转升降机。用 layers=[0,1] 限制搜索范围，JSON route 同名参数，命令行用 --lifts --route-layers 0 1。默认允许全部三层。按顺序单路搜索，无全局最优保证。过窄时调整机器布局或布线顺序。paste 和 route 失败会撤销本次新增实体。手动编辑 entries 后调用 refresh() 更新占地。

## 模型边界

- 默认检查第一座平台的局部网络。跨平台验收和未建模的建筑可能返回 UNKNOWN，确定失败优先。[液体网络](fluids.md)与传送带联合求解，需声明液体接口、颜色和速率。
- 每个连通分量用线性规划最大化出口总量。分合流可自由分配，成对机器的每个端口与机器周期绑定。饱和候选是排查线索。静态可行性不保证实际调度、启动和堵塞行为。
- 四象限形状仅验证给定样本。支持旋转、普通单层切割与交换、简单直堆、顶层染色、销钉和填晶。复杂重力、破碎或不确定的端口语义返回 UNKNOWN。不得标记 GAME_VERIFIED。
- 运行 `python -m unittest discover -s tests` 回归。

## V3.3 feasibility

```powershell
python scripts/bp.py feasible references/tree-spec.json --format json
python scripts/bp.py feasible references/tree-spec.json --candidate "$d/tree.spz2bp"
```

The first command returns UNKNOWN (exit 2) when bounds leave the problem open. The second can return FEASIBLE (0) after static PASS on a concrete candidate. A rejected candidate alone leaves general feasibility open. PROVEN_INFEASIBLE and MACRO_INFEASIBLE return 1. Inspect the named bounds and their demand, capacity and required flag. Every belt lane and fixed fluid position competes for a physical side slot per layer. Fluid declarations give an optimistic supply ceiling because direction is unknown before placement. Shared pipe trunks have unlimited capacity.

An optional top-level `planning` object is for feasible only. Omit it from the acceptance spec and candidate check. Use `single_pass:true` only when every output item must pass once through the reported machine family with one input item per requested output. This makes feed, machine area, fluid and opposite-edge transport bounds binding. Otherwise these are estimates. Axis cuts count available cells across a row or column at 180 items/min each. The calculation assumes an unrotated platform.

```json
{"planning":{"single_pass":true,"reserved":[[8,8,0]],"packing":[[[[7,8,0]],[[9,8,0]]],[[[7,8,0],[7,9,0]]]],"budget":10000}}
```

Packing chooses one absolute footprint per group, excluding reservations and fixed fluid positions. A placement witness covers only these footprints. Exhausting all combinations proves MACRO_INFEASIBLE for that list alone. Budget exhaustion leaves packing unknown.

## V3.4 modules and V3.5 bundles

Run [macro-plan.json](macro-plan.json) with [macro-spec.json](macro-spec.json) using the same build and verify commands. The mirrored clockwise module produces the counterclockwise sample at 90/min.

- Define local `parts`, optional `networks` (each a belt_paths group), `reserved` cells and named `ports` with local at, outward face and kind in, out or fluid. Place instances in items. Put connection operations in top-level nets, processed in order after placement. Refer to ports as `instance.name`.
- `board.macro(module, offset=(8,8,0), mirror=True, rotation=1, layers=[1,0,2])` reflects across local X, rotates clockwise, maps local layer indices and adds the offset. It recompiles belt lifts and checks transformed footprints and sockets before committing. The result includes IDs, occupied cells, reservations, ports and contract.
- A contract may declare capacity, operation, input_shape and color. Mirroring swaps cw and ccw. The output sample is calculated from the transformed operation. Ports may declare their own shape and capacity. Belt connections may request rate and shape. These checks compare declarations. Verify the exported layout to establish actual throughput and behavior.
- `board.bundle([(src, out_index, dst, in_index), ...], layers=[0,1], lifts=True, attempts=12)` returns IDs, pairings and passes. JSON bundle uses nets with from, to and optional out and in indices. Fixed pairs retry by ripping up the current pass, moving the blocked net first and penalizing contested cells. No prior board edits are ripped up. A failed search leaves the board unchanged.
- Only set `exchange:true` for genuinely interchangeable destinations. This uses unit vertex capacity on free cells. V3.8 adds connections between adjacent allowed layers when lifts are enabled. Check returned pairings in Python and use the final shape probes for acceptance.

## V3.6 自动布局与 V3.7 方案搜索

已有模块和接线意图时用 `place`。只有验收规格时用 `explore`。以下命令在临时文件夹内导出蓝图。

```powershell
$d = New-Item -ItemType Directory (Join-Path $env:TEMP ([guid]::NewGuid()))
python scripts/bp.py place references/place-plan.json --spec references/macro-spec.json -o "$d/turn.spz2bp"
$s = "references/design-paint-spec.json"
$r = python scripts/bp.py explore $s --search references/design-options.json -o "$d/paint.spz2bp" | ConvertFrom-Json
$r.ranked | Select-Object topology,layers,output,metrics
$r.unresolved | Select-Object topology,layers,stats,failures
python scripts/bp.py verify "$d/paint.spz2bp" --spec $s
python scripts/bp.py fluid "$d/paint.spz2bp" --spec $s
python scripts/bp.py view "$d/paint.spz2bp" --spec $s -o "$d/paint.html"
```

### 局部布局

参考 [place-plan.json](place-plan.json)。先执行固定的 `items`，再摆放 `variables`，最后执行 `nets` 中的 route、bundle、pipe 或 pipe_tree。局部重排时将不动的模块、线路和预留区保留在 items 中，把需要移动的模块放入 variables，把需重接的线路放入 nets。

- 每个变量提供唯一 id 和 module。可用 offsets 列出候选原点，默认枚举范围内的空格。transforms 是可选变换列表，默认只有原始方向。每项可提供 rotation、mirror 和 layers 排列。每个原点都尝试每种变换。
- preferred 是排序用的目标原点，省略时优先靠近相连的固定端口。变量 box 限制该模块的全部占地和预留区。全局 window 还限制新布线。两者均写作包含边界的 `[[xmin,ymin,zmin],[xmax,ymax,zmax]]`。
- 计算所有变换后的占地、预留区以及固定配对传送带端口两端必须空出的格子。相邻直连无需多留格子。用位集删除冲突候选，先放剩余选择最少的变量，优先接近目标位置且较少影响其他变量的候选。搜索会先尝试完成一套布局，再按距离下界比较其他分支。每套布局在独立棋盘上布线、编码、解码和验收。

### 自动探索

参考 [design-options.json](design-options.json)。默认只使用规格所列平台和层。platforms 显式列出可替换的平台，按列表逐个检查。所有固定液口坐标和产量要求保持不变。layer_sets 中每个集合必须是验收层的子集，只限制搜索，不会删除原有的每层接口要求。更换平台后以 winner.spec 作为复验规格。

- 自动生成要求每层输入与对侧输出单线数相同。支持 identity、cw、ccw、half、pin、east 和单色 paint。染色时自动模板把声明的液口当作同色接收口。rail 从一端分配物料，balanced 尽量从中间分配，单机染色时尝试镜像配对。拥挤时尝试分排摆放。两种结构在简单需求下可能相同。
- 更复杂的结构可用 plans 对象按名字传入完整的布局计划。提供 plans 后默认只搜索这些计划，也可同时指定 styles 列表来加入自动候选。每个计划使用自身指定的已许可平台。
- priority 按顺序比较数值，越小越好。默认依次为 platform_cells（平台单层面积）、layers（实际占用层数）、occupied（总占格）、lifts、pipes、belts、parts、turns。完全相同时保留先找到的结果。每个平台、层集合、拓扑组合只保留已验证方案中排名最高的一个。
- 每个组合默认最多尝试 5000 个节点、32 套完整布局，找到 1 个通过方案就停止。要比较同一结构的更多布局，可增加 solutions。domain_limit 默认每个变量最多 20000 个原点与变换组合。explore 的 --search 文件中用 budget 设置这些值。place 的 --search 文件直接写 nodes、routes、solutions、domain_limit、priority 等字段。预算按次数计，不保证墙钟耗时。

### 读报告

两个命令都输出 JSON。只有 FEASIBLE（退出码 0）会写入指定的新文件。winner.plan 可直接交给 build 重建。explore 的 ranked 只包含通过完整静态验收的方案。unresolved 中查看各组合的 domains、stats.stop、failures 或 reason。UNKNOWN（2）包括预算耗尽、模板不支持、布线或验收未通过。MACRO_INFEASIBLE（1）只说明给定候选集合无法完成占地和端口约束。PROVEN_INFEASIBLE（1）需要所有允许平台都有必要条件冲突。搜索没有全局最优保证。游戏实测仍需单独记录。

## V3.8?3.11 ????

?????????????????????????????????????????????????????????????????????????????????????????

```powershell
$d = New-Item -ItemType Directory (Join-Path $env:TEMP ([guid]::NewGuid()))
foreach ($op in "stack","paint") {
    $s = "references/paired-$op-spec.json"
    $out = "$d/$op.spz2bp"
    $r = python scripts/bp.py explore $s -o $out | ConvertFrom-Json
    if ($r.status -ne "FEASIBLE") { $r.unresolved; continue }
    $r.ranked[0].trace
    python scripts/bp.py verify $out --spec $s
    python scripts/bp.py view $out --spec $s -o "$d/$op.html"
}
python scripts/bp.py modules references/paired-stack-spec.json --format json
```

### ???????

`explore --search` ?????? JSON???????????????????

```json
{
  "styles": ["paired"],
  "budget": {"nodes": 128, "routes": 8, "solutions": 1},
  "router": {"backend": "auto", "seeds": [8,22,43], "workers": 3, "steps": 900, "lift_cost": 15, "polish": 4}
}
```

- auto ???? PATH ?? g++ ? clang++??????? C++17 ????? Python ?????????????????????? Python?????????????native ???? C++?python ???? A* ????? bundle ???? Python??????? `{"op":"bundle","backend":"native","router":{"seeds":[8,22,43]},"nets":[...],"lifts":true}`?exchange ?????????????
- ?????????workers ??????steps ???????????????????????????????????????? polish ???????????????? 120 ???????????????????????? priority ??????????????????? C++ ???????????????
- `modules` ????????? modules ???stack ? straight?bent?twin ????paint ? paired ????????? macro ????????????????????????????????????????????????????????
- ????????hot ????????????????????????????????????????????????????????????????????trace ??????????stats.repairs ???????????????????????
- paired ??? L0?L1 ?????????????????????????????????????????????????????????????????????????????????????????????????????????????????????????? plans ? place?
- ????? winner.plan ??????????? build ???????????????????????????????????????????????????????????????
