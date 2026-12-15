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

Board.place 返回 ID，Board.probe 检查整块占地。Board.route(a,b,out=0,inp=0,lifts=False) 用方向感知 A*，直行、转弯、升降代价分别为 1、2、8。按顺序单路搜索，无全局最优保证。过窄时调整机器布局或布线顺序。paste 和 route 失败会撤销本次新增实体。手动编辑 entries 后调用 refresh() 更新占地。

## 模型边界

- 默认检查第一座平台的局部网络。跨平台验收和未建模的建筑可能返回 UNKNOWN，确定失败优先。[液体网络](fluids.md)与传送带联合求解，需声明液体接口、颜色和速率。
- 每个连通分量用线性规划最大化出口总量。分合流可自由分配，成对机器的每个端口与机器周期绑定。饱和候选是排查线索。静态可行性不保证实际调度、启动和堵塞行为。
- 四象限形状仅验证给定样本。支持旋转、普通单层切割与交换、简单直堆、顶层染色、销钉和填晶。复杂重力、破碎或不确定的端口语义返回 UNKNOWN。不得标记 GAME_VERIFIED。
- 运行 `python -m unittest discover -s tests` 回归。
