"""Optional C++17 grid router. Geometry and acceptance stay in Python."""

import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

from cad import ports, step
from cad_geometry import compile_paths, match


class Congestion(ValueError):
    def __init__(self, report):
        self.report = report
        super().__init__(str(report))


@cache
def compiler():
    return shutil.which("g++") or shutil.which("clang++")


@cache
def executable():
    if not compiler():
        raise RuntimeError("Native routing requires a C++17 compiler")
    temp = TemporaryDirectory(prefix="shapez-router-")
    binary = Path(temp.name) / ("route.exe" if os.name == "nt" else "route")
    args = [
        compiler(),
        "-std=c++17",
        "-O3",
        str(Path(__file__).with_name("cad_router.cpp")),
        "-o",
        str(binary),
    ]
    if os.name == "nt":
        args.append("-static")
    try:
        proc = subprocess.run(
            args, capture_output=True, text=True, timeout=90, check=False
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Native compiler timed out") from exc
    if proc.returncode:
        raise RuntimeError(proc.stderr[:500])
    return binary, temp


def negotiated(
    b,
    nets,
    levels,
    lifts,
    *,
    seeds=(8, 22, 43),
    steps=900,
    workers=3,
    lift_cost=15,
    polish=4,
):
    if not seeds or any(type(v) != int or not 0 <= v < 2**31 for v in seeds):
        raise ValueError("Invalid router seeds")
    if (
        any(type(n) is not int for n in (workers, steps, polish, lift_cost))
        or not 1 <= workers <= 32
        or not 1 <= steps <= 100000
        or not 0 <= polish <= 100
        or not 0 <= lift_cost <= 100000
    ):
        raise ValueError("Invalid router budget")
    xmin, xmax, ymin, ymax = b.bounds
    width = xmax - xmin + 3
    height = ymax - ymin + 3
    plane = width * height

    def index(p):
        x, y, z = p
        return z * plane + (y - ymin + 1) * width + x - xmin + 1

    def point(v):
        return (v % width + xmin - 1, (v % plane) // width + ymin - 1, v // plane)

    cells = bytearray(b"0" * (plane * (max(levels) + 1)))
    for xy in b.area:
        for z in levels:
            p = (*xy, z)
            if b.free(p):
                cells[index(p)] = 49
    links = []
    for j, (a, o, c, i) in enumerate(nets):
        p, d = ports(b.entries[a])[1][o]
        q, f = ports(b.entries[c])[0][i]
        u, v = step(p, d), step(q, f)
        if u == q and v == p:
            continue
        if not b.free(u) or not b.free(v):
            raise Congestion(
                {"blocked": j, "hot": [t for t in (u, v) if not b.free(t)]}
            )
        links.append((u, v, d, (f + 2) % 4))
    if not links:
        return {"passes": 0, "backend": "direct"}
    body = (
        cells.decode()
        + "\n"
        + "".join(f"{index(u)} {index(v)}\n" for u, v, _, _ in links)
    )
    binary, _ = executable()

    def run(seed):
        header = f"{width} {height} {max(levels) + 1} {len(links)} {steps} {seed} {lift_cost} {polish} {int(lifts)}\n"
        try:
            result = subprocess.run(
                [str(binary)],
                input=header + body,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return None, {"seed": seed, "timeout": 120, "hot": []}
        if result.returncode:
            raise RuntimeError(
                f"Native solver error {result.returncode}: {result.stderr[:200]}"
            )
        first, *rows = result.stdout.splitlines()
        status, value, *hot = first.split()
        if status == "blocked":
            a, c, *_ = links[int(value)]
            return None, {"seed": seed, "blocked": int(value), "hot": [a, c]}
        if status == "conflicts":
            return None, {
                "seed": seed,
                "conflicts": int(value),
                "hot": [point(int(v)) for v in hot],
            }
        if status != "ok" or len(rows) != len(links):
            raise ValueError("Invalid solver response")
        entries = []
        used = set()
        for row, (u, v, d, f) in zip(rows, links):
            path = [point(int(i)) for i in row.split()]
            if path[0] != u or path[-1] != v:
                raise ValueError("Wrong path endpoints")
            for p in path:
                if p in used or p[2] not in levels or not b.free(p):
                    raise ValueError("Router overlap")
                used.add(p)
            if len(path) == 1:
                entries.append(match(u, [(d + 2) % 4], [f]))
                continue
            # Merge consecutive one-level steps into a single two-level lift.
            pts = (
                [u]
                + [
                    q
                    for p, q, r in zip(path, path[1:], path[2:])
                    if not p[:2] == q[:2] == r[:2]
                ]
                + [v]
            )
            entries.extend(compile_paths([{"points": pts, "entry": d, "exit": f}]))
        lifts_used = sum(e["T"].startswith("Lift") for e in entries)
        return entries, {
            "seed": seed,
            "passes": int(value),
            "cells": len(used),
            "lifts": lifts_used,
        }

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(run, seeds))
    legal = [r for r in results if r[0] is not None]
    if not legal:
        raise Congestion(
            min((r for _, r in results), key=lambda r: r.get("conflicts", 10**9))
        )
    entries, info = min(legal, key=lambda pair: (pair[1]["lifts"], pair[1]["cells"]))
    b.paste(entries)
    return {**info, "backend": "native", "trials": [r for _, r in results]}
