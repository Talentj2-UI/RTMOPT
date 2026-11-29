#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Export PAM-RTM / ESI ERF HDF5 (.hdf5 / .erfh5) to a simple binary cache for PrePoMax.

Supports SHELL (2D) and solid connectivities such as TETRA4 / HEXA8 / PENTA6.
"""
from __future__ import print_function
import os
import sys
import struct
import numpy as np

try:
    import h5py
except ImportError:
    sys.stderr.write("h5py is required. Install with: pip install h5py\n")
    sys.exit(2)

# Element family codes written into PPMRES04
FAMILY_SHELL = 1
FAMILY_TETRA = 2
FAMILY_HEXA = 3
FAMILY_WEDGE = 4
FAMILY_UNKNOWN = 0

SHELL_NAMES = set(["SHELL", "TRIA3", "TRI3", "TRIANGLE", "QUAD4", "QUAD", "TRIA6", "QUAD8"])
TETRA_NAMES = set(["TETRA4", "TETRA", "TET4", "TETRA10"])
HEXA_NAMES = set(["HEXA8", "HEX8", "HEXA", "HEXA20", "BRICK"])
WEDGE_NAMES = set(["PENTA6", "WEDGE6", "WEDGE", "PENTA15", "PRISM"])


def _as_str(x):
    if isinstance(x, bytes):
        return x.decode("utf-8", "ignore").strip("\x00")
    return str(x)


def _family_from_name(name):
    n = name.upper()
    if n in SHELL_NAMES or "SHELL" in n or "TRI" in n or "QUAD" in n:
        return FAMILY_SHELL
    if n in TETRA_NAMES or "TETRA" in n or "TET" == n[:3]:
        return FAMILY_TETRA
    if n in HEXA_NAMES or "HEX" in n:
        return FAMILY_HEXA
    if n in WEDGE_NAMES or "PENTA" in n or "WEDGE" in n or "PRISM" in n:
        return FAMILY_WEDGE
    return FAMILY_UNKNOWN


def _load_coords(root):
    # RTM stores coords under .../NONE0/data; post/CSMEXP use zone/erfblock
    direct = [
        "RTM/constant/entityresults/NODE/COORDINATE/NONE0/data",
    ]
    zoned = [
        "post/constant/entityresults/NODE/COORDINATE",
        "CSMEXP/constant/entityresults/NODE/COORDINATE",
    ]
    for p in direct:
        if p in root:
            g = root[p]
            return np.array(g["entid"][:], dtype=np.int32), np.array(g["res"][:], dtype=np.float32)
    for p in zoned:
        if p not in root:
            continue
        coord = root[p]
        for zname, zone in coord.items():
            block = zone["erfblock"] if "erfblock" in zone else (
                zone["data"] if "data" in zone else zone
            )
            if "entid" in block and "res" in block:
                return np.array(block["entid"][:], dtype=np.int32), np.array(block["res"][:], dtype=np.float32)
    raise RuntimeError("COORDINATE dataset not found")


def _read_conn_block(g, type_name):
    block = None
    if "ic" in g and "idele" in g:
        block = g
    elif "erfblock" in g and "ic" in g["erfblock"]:
        block = g["erfblock"]
    elif "data" in g and "ic" in g["data"]:
        block = g["data"]
    if block is None:
        return None
    ic = np.array(block["ic"][:], dtype=np.int32)
    idele = np.array(block["idele"][:], dtype=np.int32)
    pid = np.array(block["pid"][:], dtype=np.int32) if "pid" in block else np.ones_like(idele)
    family = _family_from_name(type_name)
    # Prefer attribute etypelem if present
    if hasattr(block, "attrs") and "etypelem" in block.attrs:
        family = _family_from_name(_as_str(block.attrs["etypelem"]))
    return ic, idele, pid, family, type_name


def _load_connectivity(root):
    """Load first available connectivity (SHELL or solid). Returns ic, idele, pid, family, type_name."""
    # Preferred explicit paths first
    preferred = [
        ("RTM/constant/connectivities/SHELL/data", "SHELL"),
        ("post/constant/connectivities/SHELL/erfblock", "SHELL"),
        ("post/constant/connectivities/SHELL", "SHELL"),
        ("post/constant/connectivities/TETRA4/erfblock", "TETRA4"),
        ("post/constant/connectivities/TETRA4", "TETRA4"),
        ("post/constant/connectivities/HEXA8/erfblock", "HEXA8"),
        ("post/constant/connectivities/HEXA8", "HEXA8"),
        ("CSMEXP/constant/connectivities/HEXA8/erfblock", "HEXA8"),
        ("CSMEXP/constant/connectivities/HEXA8", "HEXA8"),
        ("post/constant/connectivities/PENTA6/erfblock", "PENTA6"),
        ("post/constant/connectivities/PENTA6", "PENTA6"),
    ]
    for p, tname in preferred:
        if p in root:
            got = _read_conn_block(root[p], tname)
            if got is not None:
                return got

    # Scan all connectivity groups
    for base in ("post/constant/connectivities", "CSMEXP/constant/connectivities",
                 "RTM/constant/connectivities"):
        if base not in root:
            continue
        for tname in root[base].keys():
            got = _read_conn_block(root[base][tname], tname)
            if got is not None:
                return got
            # nested data/erfblock already handled in _read_conn_block
    raise RuntimeError("No element connectivity found (SHELL/TETRA4/HEXA8/...)")


def _iter_states(root):
    # Prefer post (RESULT) then CSMEXP (distortion/cure) then RTM
    for base in ("post/singlestate", "CSMEXP/singlestate", "RTM/singlestate"):
        if base in root:
            names = sorted(root[base].keys())
            for name in names:
                yield name, root[base][name]
            return


def _result_blocks(state_group):
    if "entityresults" not in state_group:
        return
    er = state_group["entityresults"]
    for etype in er.keys():
        for varname in er[etype].keys():
            var_group = er[etype][varname]
            for zname in var_group.keys():
                zone = var_group[zname]
                block = zone["erfblock"] if "erfblock" in zone else (
                    zone["data"] if "data" in zone else zone
                )
                if "entid" not in block or "res" not in block:
                    continue
                entid = np.array(block["entid"][:], dtype=np.int32)
                res = np.array(block["res"][:], dtype=np.float32)
                time = 0.0
                if "indexval" in block:
                    time = float(np.array(block["indexval"]).reshape(-1)[0])
                elif "index" in zone and "indexval" in zone["index"]:
                    time = float(np.array(zone["index"]["indexval"]).reshape(-1)[0])
                yield _as_str(etype), _as_str(varname), entid, res, time


def _constant_results(root):
    for base in (
        "post/constant/entityresults",
        "CSMEXP/constant/entityresults",
        "RTM/constant/entityresults",
    ):
        if base not in root:
            continue
        er = root[base]
        for etype in er.keys():
            for varname in er[etype].keys():
                if varname.upper() == "COORDINATE":
                    continue
                var_group = er[etype][varname]
                for zname in var_group.keys():
                    zone = var_group[zname]
                    block = zone["erfblock"] if "erfblock" in zone else (
                        zone["data"] if "data" in zone else zone
                    )
                    if "entid" not in block or "res" not in block:
                        continue
                    entid = np.array(block["entid"][:], dtype=np.int32)
                    res = np.array(block["res"][:], dtype=np.float32)
                    yield _as_str(etype), _as_str(varname), entid, res, 0.0


def _normalize_nodes(nodes, family):
    """Return node id list suitable for PrePoMax element constructors."""
    nodes = [int(x) for x in nodes]
    if family == FAMILY_SHELL:
        # Degenerate shell quad -> triangle
        if len(nodes) == 4 and nodes[2] == nodes[3]:
            return nodes[:3]
        if len(nodes) == 4 and nodes[0] == nodes[3]:
            return nodes[:3]
    # Solids: keep all nodes (TETRA4 has 4 distinct corners)
    return nodes


def export(hdf5_path, out_path):
    with h5py.File(hdf5_path, "r") as f:
        node_ids, coords = _load_coords(f)
        ic, idele, pid, family, type_name = _load_connectivity(f)
        sys.stderr.write("connectivity=%s family=%d nodes=%d elems=%d\n" %
                         (type_name, family, len(node_ids), len(idele)))

        states = []
        for sname, sgrp in _iter_states(f):
            fields = []
            state_time = None
            for etype, varname, entid, res, time in _result_blocks(sgrp):
                if state_time is None:
                    state_time = time
                fields.append((etype, varname, entid, res))
            if fields:
                states.append((float(state_time if state_time is not None else 0.0), fields))

        const_fields = list(_constant_results(f))
        skip_vars = set(["PERMEABILITY1", "PERMEABILITY2", "PERMEABILITY3", "COORDINATE",
                         "CONDUCTIVITY1", "CONDUCTIVITY2", "CONDUCTIVITY3"])
        const_fields = [(e, v, i, r, t) for e, v, i, r, t in const_fields if v.upper() not in skip_vars]
        if not states and const_fields:
            fields = [(e, v, i, r) for e, v, i, r, t in const_fields]
            states.append((0.0, fields))
        elif const_fields and states:
            existing = set((e.upper(), v.upper()) for e, v, _, _ in states[0][1])
            extras = []
            for e, v, i, r, t in const_fields:
                key = (e.upper(), v.upper())
                if key not in existing:
                    extras.append((e, v, i, r))
                    existing.add(key)
            if extras:
                t0, f0 = states[0]
                states[0] = (t0, f0 + extras)

    if not states:
        raise RuntimeError("No result states found in ERF file")

    # PPMRES04: adds element family code
    with open(out_path, "wb") as w:
        w.write(b"PPMRES04")
        w.write(struct.pack("<i", int(node_ids.shape[0])))
        for i in range(node_ids.shape[0]):
            w.write(struct.pack("<i", int(node_ids[i])))
            w.write(struct.pack("<fff", float(coords[i, 0]), float(coords[i, 1]), float(coords[i, 2])))

        w.write(struct.pack("<i", int(family)))
        w.write(struct.pack("<i", int(idele.shape[0])))
        for e in range(idele.shape[0]):
            nodes = _normalize_nodes(ic[e].tolist(), family)
            w.write(struct.pack("<i", int(idele[e])))
            w.write(struct.pack("<i", int(pid[e] if pid[e] > 0 else 1)))
            w.write(struct.pack("<i", len(nodes)))
            for n in nodes:
                w.write(struct.pack("<i", n))

        w.write(struct.pack("<i", len(states)))
        for time, fields in states:
            w.write(struct.pack("<f", float(time)))
            w.write(struct.pack("<i", len(fields)))
            for etype, varname, entid, res in fields:
                et = 0 if etype.upper() == "NODE" else 1
                name_b = varname.encode("utf-8")
                w.write(struct.pack("<i", len(name_b)))
                w.write(name_b)
                w.write(struct.pack("<B", et))
                if res.ndim == 1:
                    ncomp = 1
                    flat = res.astype(np.float32).reshape(-1, 1)
                else:
                    ncomp = int(res.shape[1])
                    flat = res.astype(np.float32)
                nent = int(entid.shape[0])
                w.write(struct.pack("<ii", ncomp, nent))
                w.write(entid.astype(np.int32).tobytes())
                w.write(flat.astype(np.float32).tobytes())


def main():
    if len(sys.argv) < 3:
        print("Usage: erf_export.py <input.hdf5|erfh5> <output.ppmcache>")
        sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    if not os.path.isfile(src):
        sys.stderr.write("File not found: %s\n" % src)
        sys.exit(1)
    export(src, dst)
    print("OK", dst)


if __name__ == "__main__":
    main()
