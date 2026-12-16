# 液体 CAD

先读 [示例布局](fluid-plan.json) 和 [验收规格](fluid-spec.json)。该例每层两台染色机共享一个液口，合计三层 270 件/分钟。它用于验证共享供液，未达到 12 根满带。

## 验收流程

```powershell
$d = New-Item -ItemType Directory (Join-Path $env:TEMP ([guid]::NewGuid()))
$s = "references/fluid-spec.json"
$f = "$d/paint.spz2bp"
python scripts/bp.py build references/fluid-plan.json --spec $s -o $f
python scripts/bp.py inspect $f --layer 0
python scripts/bp.py fluid $f --spec $s
python scripts/bp.py verify $f --spec $s --format json
python scripts/bp.py render $f --spec $s --mode fluid --layer 0 -o "$d/pipe.svg"
python scripts/bp.py view $f --spec $s -o "$d/pipe.html"
```

在 HTML 里选液体网络，点击染色机、管道或混色机查看各网的供液、负载和混色产出。混色机连接三张网，单元格只显示其中一个编号，详情列出全部。

每个液体收发口都要在 fluids 数组中声明 at 坐标、color 色码和可选 rate（默认 1800 L/min）。入口 rate 是供应上限，出口 rate 是要求的流量。纯液体模块设 inputs 和 outputs 为空数组，查看 fluid.output 与 fluid.target。顶层 color 为预期加工颜色，实际染色用管网推导的颜色。标准色支持 rgbcmyw。未声明液口不会通过。不同颜色禁止直接并管。特殊混色模式未覆盖。

## 设计和定位

- place 别名包括 fluid_in、fluid_out、pipe、tee、cross、painter、mixer。JSON 指令 {"op":"pipe","from":"red","to":"P","in":2} 在同层空地铺最短管路。已有管道不会被自动拆改。用 tee 或 cross 明确设计支路后分别接线。跨层需要手放垂直管。Python 可用 cad_fluid.route_pipe(board,a,b,out=0,inp=0)。
- inspect 的 fluid_ports 列出端口名、坐标和方向。out 和 in 按此顺序从 0 编号。方向 0/1/2/3 为东南西北。未旋转普通染色机液口依次向东、南、西，镜像后为东、北、西。混色机前两个为独立入口，第三个为出口。
- FLUID_NO_SOURCE / FLUID_NO_LOAD 先查端面朝向、断管和所属网络。FLUID_CONFLICT 表示同一管网多种颜色。FLUID_COLOR 表示加工或输出颜色错误。FLUID_LIMIT 对比无液路约束时的皮带上限。FLUID_UNDER 表示供给出口达不到目标。installed_demand 表示机器全开所需的量，used 为当前静态解的负载。at_limit 是定位线索。
- 普通管道双向且不限流。每个连通网的总消耗不得超过外部供给加混色产出。染色每件 10 L，水晶每件 20 L。混色机两入口各占产出一半，满载各 450 L/min，产出 900 L/min。混合物料和液体出口的静态优化按每 10 L 等价 1 件加权，所有目标均满足才通过。
- 按仓库建筑几何、样本和 Wiki 建模，未做游戏实测。水晶机按侧格后向入口，混色机按两个后向入口和前向出口。其他端口朝向、特殊管件、泵、阀、罐、跨平台输送和换色暂态需另行核实。流量为静态可行值，错误颜色和缺失规格时不可据此交付。

规则参考 [Pipe](https://shapez2.wiki.gg/wiki/Pipe)、[Painter](https://shapez2.wiki.gg/wiki/Painter)、[Crystal Generator](https://shapez2.wiki.gg/wiki/Crystal_Generator)、[Color Mixer](https://shapez2.wiki.gg/wiki/Color_Mixer) 和 [Fluids](https://shapez2.wiki.gg/wiki/Fluids)。

## Automatic fluid trees

Use [tree-plan.json](tree-plan.json) with [tree-spec.json](tree-spec.json). Two mirrored painter pairs share one receiver. Build with the spec so routing sees the layer policies and declared colors.

```json
{"op":"pipe_tree","sources":["red"],"consumers":["P","Q","P1","Q1"],"layers":[0,1],"allow_vertical":true}
```

List every non-pipe terminal in this volume, including already connected painters. A painter exposes all equivalent faces. Use separate trees for mixer inputs `{"id":"M","socket":"a"}` and `{"id":"M","socket":"b"}`. The mixed output uses `{"id":"M","socket":"mix"}` as a source. Module fluid names identify a volume, so any equivalent face may be used. Point-to-point `pipe` still selects a specific socket index.

Python `board.pipe_tree([src], [painter, (mixer, "a")], layers=[0,1], allow_vertical=True)` returns changed IDs, including upgrades. Vertical routing defaults off. Set `allow_fluid_layer_sharing=False` to keep terminal levels together while allowing detours. Strict layer isolation also disables vertical routing. Repeated calls can return an empty list. A failed search raises ValueError and leaves the board unchanged. Only planar pipes in requested components can gain new faces.

Rates and colors belong in the spec. Run build, verify, fluid and view as above. A connected tree can still fail supply, mixing, shape or belt checks. The example needs 1800 L/min for 180 items/min. Halving the source gives 90 items/min and FLUID_LIMIT.
