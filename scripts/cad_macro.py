"""Local modules with physical port identities independent of placement."""

from copy import deepcopy

from cad import CAT, CCW, CW, Board, bp, ports, pos, tiles
from cad_fluid import sockets
from cad_geometry import match, point
from cad_shapes import transform


def instantiate(
    board, module, offset=(0, 0, 0), rotation=0, mirror=False, layers=(0, 1, 2)
):
    if sorted(layers) != [0, 1, 2] or rotation not in range(4):
        raise ValueError("Expected layer permutation and quarter turns")
    local = Board({"BP": {"$type": "Building", "Entries": []}})
    for e in module.get("parts", []):
        local.place(e["type"], point(e["at"]), e.get("dir", 0))
    for paths in module.get("networks", []):
        local.belt_paths(paths)

    def xyz(p):
        x, y, z = p
        x, y = bp.rotate_offset_cw(x, -y if mirror else y, rotation)
        return point((x + offset[0], y + offset[1], layers[z] + offset[2]))

    def direction(d):
        return (rotation + (-d if mirror else d)) % 4

    def mapped(group):
        return [(xyz(p), direction(d)) for p, d in group]

    b = deepcopy(board)
    reserved = {xyz(point(p)) for p in module.get("reserved", [])}
    if any(not b.free(p) for p in reserved):
        raise ValueError("Reservation conflict")
    b.reserved.update(reserved)
    ids = []
    for e in local.entries:
        t = e["T"]
        ins, outs = map(mapped, ports(e))
        if t.startswith("Lift"):
            p, d = ins[0]
            q, f = outs[0]
            part = match(p, [d], [f], q[2] - p[2])
            i = b.place(part["T"], p, part["R"])
        else:
            if mirror:
                t = CAT.building(t)["ports"].get("mirroredId") or {
                    CW: CCW,
                    CCW: CW,
                }.get(t, t)
            i = b.place(t, xyz(pos(e)), direction(e["R"]))
        new = b.entries[i]
        if not t.startswith("Lift") and set(tiles(new)) != {xyz(p) for p in tiles(e)}:
            raise ValueError(f"Unsupported footprint transform {t}")
        if tuple(map(set, ports(new))) != (set(ins), set(outs)) or set(
            sockets(new)
        ) != {(n, xyz(p), direction(d)) for n, p, d in sockets(e)}:
            raise ValueError(f"Unsupported port transform {t}")
        ids.append(i)
    exposed = {}
    for name, row in module["ports"].items():
        p = xyz(point(row["at"]))
        d = direction(bp.parse_direction(row["face"]))
        i = b.occ[p]
        if i not in ids:
            raise ValueError(name)
        kind = row["kind"]
        if kind == "fluid":
            socket = next(
                (n for n, q, f in sockets(b.entries[i]) if (q, f) == (p, d)), None
            )
            if not socket:
                raise ValueError(name)
            ref = (i, socket)
        else:
            group = ports(b.entries[i])[{"in": 0, "out": 1}[kind]]
            ref = (i, group.index((p, d)))
        exposed[name] = dict(row, at=p, face=d, ref=ref)
    contract = deepcopy(module.get("contract", {}))
    if mirror and "operation" in contract:
        op = contract["operation"]
        contract["operation"] = {"cw": "ccw", "ccw": "cw"}.get(op, op)
    if "capacity" in contract and contract["capacity"] <= 0:
        raise ValueError("Invalid module capacity")
    if "input_shape" in contract:
        contract["output_shape"] = transform(
            contract["operation"], contract["input_shape"], color=contract.get("color")
        )
    for port in exposed.values():
        if port["kind"] != "fluid":
            key = "input_shape" if port["kind"] == "in" else "output_shape"
            if key in contract:
                port.setdefault("shape", contract[key])
            if "capacity" in contract:
                port.setdefault("capacity", contract["capacity"])
            if "shape" in port:
                transform("identity", port["shape"])
            if port.get("capacity", 180) <= 0:
                raise ValueError("Invalid belt capacity")
    board.entries[:] = b.entries
    board.refresh()
    board.reserved.update(reserved)
    return {
        "ids": ids,
        "occupied": sorted(p for p, i in b.occ.items() if i in ids),
        "reserved": sorted(reserved),
        "ports": exposed,
        "contract": contract,
    }
