# -*- coding: utf-8 -*-

""" #+begin_org
* ~[Summary]~ :: SeedInfo for cbmWalkOrder --- the order in which a platform's CBMs are materialized,
  declared at the top of its CBM tree (sys/cbm/cbmWalkOrder.spcs).
#+end_org """

####+BEGIN: b:py3:cs:file/dblockControls :classification "cs-u"
""" #+begin_org
* [[elisp:(org-cycle)][| /Control Parameters Of This File/ |]] :: dblk ctrls classifications=cs-u
#+end_org """
####+END:

####+BEGIN: b:prog:file/proclamations :outLevel 1
""" #+begin_org
* *[[elisp:(org-cycle)][| Proclamations |]]* :: Libre-Halaal Software --- Part Of BISOS ---  Poly-COMEEGA Format.
** This is Libre-Halaal Software. © Neda Communications, Inc. Subject to AGPL.
** It is part of BISOS (ByStar Internet Services OS)
#+end_org """
####+END:

""" #+begin_org
* The CBM tree reflects customization domains (realm, sub-realm, machinery); it cannot also reflect
  run-time dependencies (the CMDB sync needs the site's registrar, facterPerf and NetBox running). So the
  order is its own list, at the top of the tree. Branches and leaves may repeat in it (AI-WorkPlan.org 7.1).
* An entry is a path relative to the tree's top: a branch (walked by its own ./ftoBranchProc.spcs, in its
  branchesOrdered) or a single leaf (its ./cbmProc.spcs), with why it is at that place.
* Two lists: walkOrder (materialized in order, repeats included) and afterVerify (materialized again after
  fullyVerify, e.g. a leaf whose site shows the verify report). Verify visits each leaf once.
#+end_org """

if 'csInfo' not in globals(): import typing ; csInfo: typing.Dict[str, typing.Any] = { 'moduleName': ['loadAs'], }
csInfo['version'] = '202612300001'
csInfo['status']  = 'inDev'

import typing
import ast
import os
import pathlib
import sys
from dataclasses import dataclass

from bisos.csSeed import seedsLib
from bisos.capability import cbmVerify


WALK_ORDER_FILENAME = "cbmWalkOrder.spcs"
CBM_BASE = pathlib.Path("/bisos/platform/sys/cbm")
WALK_ORDER_PATH = CBM_BASE / WALK_ORDER_FILENAME

LEAF_SPCS = "cbmProc.spcs"
BRANCH_SPCS = "ftoBranchProc.spcs"


###############################################################################
# WalkEntry --- one place in the order
###############################################################################

@dataclass(frozen=True)
class WalkEntry:
    path: str           # relative to the tree's top, e.g. "collective/hereWeb" or "site/induct/cmdb"
    why: str = ""       # why it is at this place in the order


def entry(
        path: str,
        why: str = "",
) -> WalkEntry:
    """Factory used in cbmWalkOrder.spcs."""
    return WalkEntry(path=path.strip("/"), why=why)


###############################################################################
# CbmWalkOrderSeedInfo --- singleton populated by the .spcs's setup() call
###############################################################################

@dataclass
class CbmWalkOrderSeedInfo:
    walkOrder: list[WalkEntry] | None = None
    afterVerify: list[WalkEntry] | None = None

    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance


cbmWalkOrderSeedInfo = CbmWalkOrderSeedInfo()


def setup(
        walkOrder: list[WalkEntry] | None = None,
        afterVerify: list[WalkEntry] | None = None,
) -> None:
    """Populate the CbmWalkOrderSeedInfo singleton from a cbmWalkOrder.spcs."""
    if walkOrder is not None:
        cbmWalkOrderSeedInfo.walkOrder = list(walkOrder)
    if afterVerify is not None:
        cbmWalkOrderSeedInfo.afterVerify = list(afterVerify)


###############################################################################
# The tree's top and the entries in it
###############################################################################

def plantBase() -> pathlib.Path:
    """The directory of the planted cbmWalkOrder.spcs (the tree's top), else CBM_BASE."""
    plant = seedsLib.seededCsxuInfo.plantOfThisSeed
    if plant is None:
        return CBM_BASE
    return pathlib.Path(os.path.abspath(plant)).parent


def entryDir(base: pathlib.Path, e: WalkEntry) -> pathlib.Path:
    return base / e.path


def entryKind(base: pathlib.Path, e: WalkEntry) -> str:
    """leaf, branch, or absent (a platform may lack a realm, e.g. pals, or a leaf not planted yet)."""
    d = entryDir(base, e)
    if (d / LEAF_SPCS).is_file():
        return "leaf"
    if (d / BRANCH_SPCS).is_file():
        return "branch"
    return "absent"


def entryArgv(base: pathlib.Path, e: WalkEntry, cmndName: str) -> list[str] | None:
    """The command that applies cmndName (a cbm_* verb) to the entry, run in entryDir; None when absent."""
    kind = entryKind(base, e)
    if kind == "leaf":
        return [f"./{LEAF_SPCS}", "-i", cmndName]
    if kind == "branch":
        return [f"./{BRANCH_SPCS}", "-i", "fto_forwardToLeaves", f"--cmndName={cmndName}"]
    return None


def entryLeaves(base: pathlib.Path, e: WalkEntry) -> list[pathlib.Path]:
    """The plant directories (resolved) the entry reaches: itself, or every leaf under the branch."""
    kind = entryKind(base, e)
    if kind == "leaf":
        return [entryDir(base, e).resolve()]
    if kind == "branch":
        return cbmVerify.leavesUnder(entryDir(base, e))
    return []


def orderLeaves(base: pathlib.Path, entries: list[WalkEntry]) -> list[pathlib.Path]:
    """Every leaf the entries reach, each once, at its first place."""
    return list(dict.fromkeys(leaf for e in entries for leaf in entryLeaves(base, e)))


###############################################################################
# orderRead --- the order of a cbmWalkOrder.spcs, parsed as text (not executed)
###############################################################################

def orderRead(
        spcsPath: pathlib.Path = WALK_ORDER_PATH,
) -> tuple[list[WalkEntry], list[WalkEntry]]:
    """(walkOrder, afterVerify) as declared in spcsPath, for a reader that must not run the .spcs
    (fullyVerify's leaf set, platform.internal's order). Reads the module-level assignments
    walkOrder = [entry("<path>", "<why>"), ...] and afterVerify = [...]. Raises OSError when absent."""
    tree = ast.parse(pathlib.Path(spcsPath).read_text(), filename=str(spcsPath))
    lists: dict[str, list[WalkEntry]] = {"walkOrder": [], "afterVerify": []}
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id in lists
                and isinstance(node.value, ast.List)):
            continue
        for call in node.value.elts:
            if not isinstance(call, ast.Call):
                continue
            args = [ast.literal_eval(a) for a in call.args]
            kwargs = {k.arg: ast.literal_eval(k.value) for k in call.keywords if k.arg}
            lists[node.targets[0].id].append(entry(*args, **kwargs))
    return lists["walkOrder"], lists["afterVerify"]


def orderText(base: pathlib.Path, walkOrder: list[WalkEntry], afterVerify: list[WalkEntry]) -> str:
    """The order as lines: place, kind, path, why."""
    lines = [f"cbmWalkOrder at {base}"]
    for title, entries in (("walkOrder", walkOrder), ("afterVerify", afterVerify)):
        lines.append(f"{title}:")
        for i, e in enumerate(entries, 1):
            kind = entryKind(base, e)
            count = f" ({len(entryLeaves(base, e))} leaves)" if kind == "branch" else ""
            lines.append(f"  {i:2d}. {kind:6s} {e.path}{count} --- {e.why}")
    return "\n".join(lines)


### local variables:
### no-byte-compile: t
### end:
