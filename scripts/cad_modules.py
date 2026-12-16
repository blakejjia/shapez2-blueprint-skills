"""Catalog-sized production modules with an isolated belt-flow test fixture."""

from functools import lru_cache
from math import ceil

from cad import Board, Graph, ports, step
from cad_flow import MACHINES, solve
from cad_geometry import match
from cad_shapes import process, transform


def empty():
    return Board({"BP": {"$type": "Building", "Entries": []}})


def validate(module):
    """Close exposed belts with test ports, then check capacity and sample propagation."""
    b = empty()
    instance = b.macro(module)
    probes = {"bottom": "CrRgSbWy", "top": "RuRuRuRu"}
    values = {}
    for name, port in instance["ports"].items():
        if port["kind"] == "fluid":
            continue
        d = port["face"]
        src = port["kind"] == "in"
        i = b.place(
            "input" if src else "output", step(port["at"], d), (d + 2) % 4 if src else d
        )
        if src:
            values[i, 0] = probes[name]
        else:
            target = i
    g = Graph(b)
    if g.missing:
        raise ValueError(g.missing)
    contract = module["contract"]
    rate = contract["capacity"]
    actual = solve(g, rate)[target]
    if actual + 1e-6 < rate:
        raise ValueError("Insufficient module flow")
    incoming = {(j, m): (i, n) for i, n, j, m in g.edges}
    todo = set(instance["ids"])
    while todo:
        ready = sorted(
            i
            for i in todo
            if all(incoming[i, k] in values for k in range(len(ports(b.entries[i])[0])))
        )
        if not ready:
            raise ValueError("Module cycle")
        for i in ready:
            e = b.entries[i]
            ins, outs = ports(e)
            args = [values[incoming[i, k]] for k in range(len(ins))]
            for k in range(len(outs)):
                values[i, k] = process(e["T"], args, k, "r")
            todo.remove(i)
    result = values[incoming[target, 0]]
    if result != transform(contract["operation"], probes["bottom"], probes["top"], "r"):
        raise ValueError("Unexpected module shape")
    return {"belt_rate": actual, "sample": result, "cells": len(instance["occupied"])}


@lru_cache(maxsize=128)
def generate(operation, variant, rate=180, reverse=False):
    """Local +Y transport. Rows of stackers or transverse banks of painters."""
    if not 0 < rate <= 180:
        raise ValueError("Invalid module rate")
    machine = {
        ("stack", "twin"): "StackerStraightInternalVariant",
        ("stack", "straight"): "StackerStraightInternalVariant",
        ("stack", "bent"): "StackerDefaultInternalVariantMirrored",
        ("paint", "paired"): "PainterDefaultInternalVariantMirrored",
    }[operation, variant]
    count = ceil(rate / MACHINES[machine]["max"])
    width = 2 * count + 1 if operation == "paint" else 3
    parts = []
    exposed = {}

    def add(x, y, z, t, d):
        parts.append({"type": t, "at": [x, y, z], "dir": d})

    def belt(x, y, z, ins, outs):
        e = match((x, y, z), ins, outs)
        add(x, y, z, e["T"], e["R"])

    def port(name, kind, x, y, z, d):
        exposed[name] = {"kind": kind, "at": [x, y, z], "face": d}

    if variant == "twin":
        # Two equal sub-banks with a shared T distributor and collector.
        sub = generate("stack", "straight", rate / 2)
        count = 2 * sub["contract"]["machines"]
        width, height = 7, sub["size"][1] + 2
        for dx in (0, 4):
            for e in sub["parts"]:
                x, y, z = e["at"]
                add(x + dx, y + 1, z, e["type"], e["dir"])
        for z, name in enumerate(("bottom", "top")):
            port(name, "in", 2, 0, z, 3)
            belt(2, 0, z, [3], [0, 2])
            for x, d in ((0, 0), (4, 2)):
                belt(x, 0, z, [d], [1])
                belt(1 + x // 2, 0, z, [d], [(d + 2) % 4])
        port("out", "out", 4, height - 1, 0, 1)
        belt(4, height - 1, 0, [0, 2], [1])
        for x, d in ((2, 0), (6, 2)):
            belt(x, height - 1, 0, [3], [d])
            belt(x + 1 if x == 2 else x - 1, height - 1, 0, [(d + 2) % 4], [d])
    elif operation == "stack":
        bent = variant == "bent"
        pitch = 2 if bent else 1
        height = pitch * count
        for z, name in enumerate(("bottom", "top")):
            port(name, "in", 0, 0, z, 3)
            for j in range(height - pitch + 1):
                belt(
                    0,
                    j,
                    z,
                    [3],
                    ([0] if j % pitch == 0 else [])
                    + ([1] if j < height - pitch else []),
                )
        for y in range(height):
            if y % pitch == 0:
                add(1, y, 0, machine, 0)
            else:
                belt(1, y, 0, [3], [0])
            if y >= pitch - 1:
                belt(
                    2,
                    y,
                    0,
                    ([2] if (y + 1) % pitch == 0 else []) + ([3] if y >= pitch else []),
                    [1],
                )
        port("out", "out", 2, height - 1, 0, 1)
    else:
        height = 5
        port("bottom", "in", 0, 0, 0, 3)
        port("out", "out", 0, 4, 0, 1)
        for x in range(2 * count - 1):
            outgoing = ([1] if x % 2 == 0 else []) + ([0] if x < 2 * count - 2 else [])
            belt(x, 0, 0, [2 if x else 3], outgoing)
            belt(x, 4, 0, [3 if d == 1 else d for d in outgoing], [2 if x else 1])
            if x % 2 == 0:
                for y in (1, 3):
                    belt(x, y, 0, [3], [1])
                add(x, 2, 0, machine, 1)
                port(f"paint{x // 2}", "fluid", x + 1, 2, 0, 0)
    if reverse:
        from cad import CAT

        for e in parts:
            e["at"][0] = width - 1 - e["at"][0]
            e["dir"] = (2 - e["dir"]) % 4
            e["type"] = CAT.building(e["type"])["ports"].get("mirroredId") or e["type"]
        for p in exposed.values():
            p["at"][0] = width - 1 - p["at"][0]
            p["face"] = (2 - p["face"]) % 4
    module = {
        "parts": parts,
        "ports": exposed,
        "size": [width, height],
        "contract": {"operation": operation, "capacity": rate, "machines": count},
    }
    module["check"] = validate(module)
    return module


def install(b, module, x, y, z=0):
    """Translate a prevalidated module. The caller owns the scratch board."""
    for e in module["parts"]:
        u, v, w = e["at"]
        b.place(e["type"], (x + u, y + v, z + w), e["dir"])
    return {
        k: b.occ[x + p["at"][0], y + p["at"][1], z + p["at"][2]]
        for k, p in module["ports"].items()
    }


def library(operation, rate=180):
    """Generate reusable JSON modules. Place with macro rotation 0..3."""
    variants = {"stack": ["straight", "bent", "twin"], "paint": ["paired"]}
    if operation not in variants:
        raise ValueError("Module library supports stack and paint")
    return {
        v + ("-reflected" if rev else ""): generate(operation, v, rate, rev)
        for v in variants[operation]
        for rev in (False, True)
    }
