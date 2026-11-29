"""Read a Cubit mesh through ``import cubit`` and write an ELF/MAGIC ``.meg``.

The supported route is an *external* Python process that imports Cubit's
``cubit`` module itself (``load_cubit``); the elf-mcp server and Cubit's
embedded Python never run this.  Run it as a script or call
``export_meg_from_file``.  Where Cubit is unavailable use the IEMesh route
(``elf_iemesh_compile``).  Pure Python, no compiled plugin.

    python -I -B cubit_to_meg.py model.cub5 out.meg --dim T --labels 1:MMB,2:none

The Cubit calls (``get_block_id_list``, ``get_block_name``,
``get_block_<type>``, ``get_connectivity``, ``get_nodal_coordinates``,
``get_nodeset_*``) are exercised in tests only against a stub; they have not
yet been run against a licensed Cubit session.
"""

from __future__ import annotations

import argparse
import importlib
import os
import sys
from typing import Mapping, Sequence

from .meg_writer import (MegBlock, MegError, MegMesh, _as_axes, blocks_to_mesh,
                         check_coil_directions, coil_report,
                         orient_coil_current, prefix_from_block_name,
                         write_meg)

# (cubit getter suffix, connectivity type, neutral shape, dims it may appear in)
_ELEMENTS = (
    ("hexes", "hex", "hex8", "T"),
    ("tets", "tet", "tet4", "T"),
    ("wedges", "wedge", "wedge6", "T"),
    ("pyramids", "pyramid", "pyramid5", "T"),
    ("quads", "quad", "quad4", "KR"),
    ("tris", "tri", "tri3", "KR"),
)


# 3D labels that are surface (plate) elements in MAGIC: MMT4T quad / MMT3T tri
# (reference 2.5.1; the plate thickness comes from THIN in the .mai).
_PLATE_LABELS_T = frozenset({"MMT"})

# Cubit entity that owns a block's elements when the block was made from
# geometry ("block N add volume V"): (getter listing the entities, per-entity getter prefix)
_OWNERS = (("get_block_volumes", "get_volume_"), ("get_block_surfaces", "get_surface_"))


# Extra direct getters per element type.  On Cubit 2026.8 there is no
# ``get_block_quads``: quads added one by one ("block N add face F") are listed
# by ``get_block_faces`` (live probe 4bb002c: face 5 -> quad connectivity, while
# the same number as a tri is a different element), tris by ``get_block_tris``.
_DIRECT_ALIASES = {"quads": ("get_block_quads", "get_block_faces")}


def _block_element_ids(cubit, bid, suffix: str) -> list[int]:
    """Element ids of one type in a block: direct members plus geometry members.

    ``get_block_<type>`` lists elements added one by one.  Real Cubit 2026.8
    returned nothing for blocks defined from volumes or surfaces, so the
    block's volumes/surfaces are asked as well (``get_volume_<type>``,
    ``get_surface_<type>``) and the two sets are united.  A session without a
    call is skipped, and so is an owner kind that cannot be listed for this
    block; but a failing per-entity query raises ``MegError`` (block, owner,
    element type) so a block is never exported partially.
    """
    ids: set[int] = set()
    for name in _DIRECT_ALIASES.get(suffix, (f"get_block_{suffix}",)):
        getter = getattr(cubit, name, None)
        if getter:
            ids.update(int(i) for i in getter(bid))
    for owners, per in _OWNERS:
        lister = getattr(cubit, owners, None)
        get = getattr(cubit, f"{per}{suffix}", None)
        if lister is None or get is None:
            continue
        try:
            entities = list(lister(bid))
        except Exception:      # owner kind not applicable to this block/session
            continue
        for ent in entities:
            try:
                ids.update(int(i) for i in get(ent))
            except Exception as exc:
                raise MegError(
                    f"block {bid}: {per}{suffix}({ent}) failed "
                    f"({type(exc).__name__}: {exc}); refusing a partial block") from exc
    return sorted(ids)


def _nodeset_name(cubit, nsid) -> str:
    """Name of a nodeset.

    Cubit 2026.8 has no ``get_nodeset_name``; ``get_exodus_entity_name("nodeset",
    id)`` returns it (observed live; ``get_entity_name`` returned empty).  Older
    sessions and the test stub may provide ``get_nodeset_name`` instead.
    """
    for call in (lambda: cubit.get_exodus_entity_name("nodeset", nsid),
                 lambda: cubit.get_nodeset_name(nsid)):
        try:
            name = call()
        except AttributeError:
            continue
        if name:
            return str(name)
    return ""


def mesh_from_cubit(
    cubit,
    dim: str = "T",
    labels: Mapping[int, str | None] | None = None,
    *,
    scale: float = 0.001,
    symmetry: Sequence[str] = (),
    space_nodeset_marker: str = "SPACE",
    coil_axes: Mapping[int, Sequence[float]] | None = None,
    orient_coils: bool = False,
) -> MegMesh:
    """Build a ``MegMesh`` from the current Cubit mesh.

    ``labels`` maps block id -> ELF prefix (``None`` skips the block, e.g.
    air).  A block missing from ``labels`` is labeled from its name prefix;
    if that fails the call raises, so nothing is silently dropped or defaulted.
    Mesh order must be 1; connectivity uses corner nodes.  Nodes of nodesets
    whose name contains ``space_nodeset_marker`` become ``MGR2`` nodes.

    Coil current direction: the positive current of an ``MCL8T`` element flows
    from its node 1 to node 5, and Cubit's connectivity order is arbitrary.
    ``coil_axes`` maps block id (= ELF material id) -> required current
    direction ``(x, y, z)``.  With ``orient_coils`` the node order is rotated to
    that direction; otherwise a mismatch raises ``MegError``.  Twisted coil
    elements always raise.  ``coil_report(mesh)`` shows the resulting directions.
    """
    labels = dict(labels or {})
    owner: dict[tuple[str, int], int] = {}
    blocks: list[MegBlock] = []
    used: list[int] = []
    unlabeled: list[str] = []
    for bid in cubit.get_block_id_list():
        if bid in labels:
            prefix = labels[bid]
        else:
            prefix = prefix_from_block_name(cubit.get_block_name(bid))
            if prefix is None:
                unlabeled.append(f"{bid}:{cubit.get_block_name(bid)!r}")
                continue
        if prefix is None:
            continue
        found = 0
        for suffix, ctype, shape, dims in _ELEMENTS:
            ids = _block_element_ids(cubit, bid, suffix)
            if not ids:
                continue
            found += len(ids)
            for i in ids:
                other = owner.setdefault((ctype, i), bid)
                if other != bid:
                    raise MegError(
                        f"{ctype} element {i} belongs to blocks {other} and {bid}; "
                        f"an element can be exported under one block only")
            plate = (dim == "T" and suffix in ("quads", "tris")
                     and prefix.upper() in _PLATE_LABELS_T)
            if dim not in dims and not plate:
                raise MegError(
                    f"block {bid} has {ctype} elements, not allowed in DIM {dim}")
            conn = [tuple(cubit.get_connectivity(ctype, i)) for i in ids]
            used.extend(n for c in conn for n in c)
            blocks.append(MegBlock(prefix.upper(), shape, conn, int(bid)))
        if not found:
            raise MegError(
                f"block {bid} ({prefix}) returned no elements; a block made with "
                f"'block {bid} add volume ...' may not report its mesh through "
                f"get_block_<type>: mesh the model first, or add the elements "
                f"explicitly ('block {bid} add hex <ids>')")
    if unlabeled:
        raise MegError(
            "blocks without an ELF label (pass labels={id: prefix or None}): "
            + ", ".join(unlabeled))
    nodes = {int(n): tuple(cubit.get_nodal_coordinates(int(n)))
             for n in sorted(set(used))}
    space: list[tuple[float, float, float]] = []
    marker = space_nodeset_marker.upper()
    for nsid in cubit.get_nodeset_id_list():
        if marker in _nodeset_name(cubit, nsid).upper():
            space += [tuple(cubit.get_nodal_coordinates(int(n)))
                      for n in cubit.get_nodeset_nodes_inclusive(nsid)]
    mesh = blocks_to_mesh(nodes, blocks, dim, scale=scale,
                          symmetry=symmetry, space_nodes=space)
    if coil_axes and orient_coils:
        mesh = orient_coil_current(mesh, coil_axes)
    check_coil_directions(mesh, coil_axes)
    return mesh


def export_meg_from_cubit(cubit, path, dim: str = "T", labels=None, *,
                          overwrite: bool = False, **kwargs):
    """Convenience: ``mesh_from_cubit`` then ``write_meg``; returns the path."""
    return write_meg(mesh_from_cubit(cubit, dim, labels, **kwargs), path,
                     overwrite=overwrite)


DEFAULT_CUBIT_BIN = r"C:\Program Files\Coreform Cubit 2026.8\bin"


def load_cubit(bin_dir: str | None = None):
    """Import Cubit's Python module in this external interpreter and init it.

    ``bin_dir`` defaults to ``$CUBIT_BIN`` then ``DEFAULT_CUBIT_BIN``.
    """
    bin_dir = bin_dir or os.environ.get("CUBIT_BIN") or DEFAULT_CUBIT_BIN
    if not os.path.isdir(bin_dir):
        raise MegError(f"Cubit bin directory not found: {bin_dir}")
    if bin_dir not in sys.path:
        sys.path.append(bin_dir)
    cubit = importlib.import_module("cubit")
    cubit.init(["cubit", "-noecho", "-nojournal", "-nographics"])
    return cubit


def export_meg_from_file(model_path, out_path, dim: str = "T", labels=None, *,
                         cubit=None, overwrite: bool = False, **kwargs):
    """Open a Cubit model (.cub5 etc.) in this process and write ``.meg``.

    ``cubit`` may be injected (tests); otherwise ``load_cubit()`` is used.
    The model must already be meshed with first-order elements.
    """
    cubit = cubit or load_cubit()
    cubit.cmd(f'open "{model_path}"')
    return export_meg_from_cubit(cubit, out_path, dim, labels,
                                 overwrite=overwrite, **kwargs)


def _parse_labels(text: str) -> dict:
    out: dict = {}
    for item in filter(None, (t.strip() for t in text.split(","))):
        bid, _, pre = item.partition(":")
        out[int(bid)] = None if pre.lower() in ("none", "skip", "") else pre.upper()
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Cubit mesh -> ELF/MAGIC .meg")
    ap.add_argument("model")
    ap.add_argument("out")
    ap.add_argument("--dim", default="T", choices=("T", "K", "R"))
    ap.add_argument("--labels", default="", help="1:MMB,2:none,...")
    ap.add_argument("--coil-axis", action="append", default=[],
                    help="BLOCK:AXIS required MCL8T current direction (node 1->5), e.g. 10:+z or 10:0,0,1; for a ring coil BLOCK:ring+z[@x,y,z] = counter-clockwise about that axis through the centre")
    ap.add_argument("--orient-coils", action="store_true",
                    help="reorder MCL8T nodes to the --coil-axis directions")
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args(argv)
    axes = {}
    for item in a.coil_axis:
        mid, sep, vec = item.partition(":")
        if not (sep and mid.isdecimal() and int(mid) not in axes):
            ap.error(f"expected a unique BLOCK:AXIS for --coil-axis, got {item!r}")
        v = vec.strip()
        try:
            if v.lower().startswith("ring"):
                ax, at, ctr = v[4:].partition("@")
                spec = {"circulate": {"axis": ax.strip() or "+z",
                                      "center": tuple(float(x) for x in ctr.split(",")) if at else (0.0, 0.0, 0.0)}}
            elif v.lower() in ("+x", "-x", "+y", "-y", "+z", "-z"):
                spec = v
            else:
                spec = tuple(float(x) for x in v.split(","))
            _as_axes({int(mid): spec})          # reject bad axes before Cubit starts
        except (MegError, ValueError) as exc:
            ap.error(f"bad --coil-axis {item!r}: {exc}")
        axes[int(mid)] = spec
    path = export_meg_from_file(a.model, a.out, a.dim, _parse_labels(a.labels),
                                overwrite=a.overwrite, coil_axes=axes or None,
                                orient_coils=a.orient_coils)
    from .meg_writer import read_meg
    for mid, r in sorted(coil_report(read_meg(path)).items()):
        print("coil MID %d: %d elements, current (node 1->5) %s" % (
            mid, r["elements"], tuple(round(x, 6) for x in r["direction"])))
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
