# -*- coding: utf-8 -*-

""" #+begin_org
* ~[Summary]~ :: CS commands for cbmWalkOrder --- walkOrder_* verbs that apply cbm_* verbs to a platform's
  CBM tree in the order its cbmWalkOrder.spcs declares.
#+end_org """

####+BEGIN: b:py3:cs:file/dblockControls :classification "cs-u"
""" #+begin_org
* [[elisp:(org-cycle)][| /Control Parameters Of This File/ |]] :: dblk ctrls classifications=cs-u
#+end_org """
####+END:

if 'csInfo' not in globals(): import typing ; csInfo: typing.Dict[str, typing.Any] = { 'moduleName': ['loadAs'], }
csInfo['version'] = '202612300001'
csInfo['status']  = 'inDev'

import typing
import pathlib
import subprocess
import sys

from bisos import b
from bisos.b import cs
from bisos.b import b_io

from bisos.capability import cbmWalkOrder_seedInfo as wo


###############################################################################
# Helpers
###############################################################################

def _orders() -> tuple[pathlib.Path, list[wo.WalkEntry], list[wo.WalkEntry]]:
    si = wo.cbmWalkOrderSeedInfo
    return wo.plantBase(), list(si.walkOrder or []), list(si.afterVerify or [])


def _entryRun(base: pathlib.Path, e: wo.WalkEntry, cmndName: str, place: str) -> int:
    """Apply cmndName to one entry; 0 when absent (skipped, said so)."""
    argv = wo.entryArgv(base, e, cmndName)
    if argv is None:
        print(f"walkOrder {place}: {e.path} absent here, skipped", flush=True)
        return 0
    print(f"walkOrder {place}: {e.path} {cmndName} --- {e.why}", flush=True)
    return subprocess.run(argv, cwd=str(wo.entryDir(base, e)), check=False).returncode


def _entriesRun(
        base: pathlib.Path,
        entries: list[wo.WalkEntry],
        cmndNames: list[str],
        title: str,
) -> int | None:
    """Each entry in order, repeats included, each of cmndNames on it. The first failing rc stops it
    (as the walk did before the order); None when all ran."""
    for i, e in enumerate(entries, 1):
        for cmndName in cmndNames:
            rc = _entryRun(base, e, cmndName, f"{title} {i}/{len(entries)}")
            if rc != 0:
                print(f"walkOrder {title}: {e.path} {cmndName} failed rc={rc}; stopped", flush=True)
                return rc
    return None


def _done(cmndOutcome: b.op.Outcome, rc: int | None, results: str) -> b.op.Outcome:
    if rc is not None:
        return b_io.eh.badOutcome(cmndOutcome)
    return cmndOutcome.set(opError=b.op.OpError.Success, opResults=results)


def commonParamsSpecify(
        csParams: cs.param.CmndParamDict,
) -> None:
    pass


###############################################################################
# walkOrder_list --- the order, with what each entry is here
###############################################################################

class walkOrder_list(cs.Cmnd):
    """Print the walk order: each entry's place, kind (leaf, branch, absent), path and why."""
    cmndParamsMandatory = []
    cmndParamsOptional = []
    cmndArgsLen = {'Min': 0, 'Max': 0}

    @cs.track(fnLoc=True, fnEntry=True, fnExit=True)
    def cmnd(
        self,
        rtInv: cs.RtInvoker,
        cmndOutcome: b.op.Outcome,
        argsList: typing.Optional[list[str]] = None,
    ) -> b.op.Outcome:
        callParamsDict = {}
        if self.invocationValidate(rtInv, cmndOutcome, callParamsDict, argsList).isProblematic():
            return b_io.eh.badOutcome(cmndOutcome)
        base, walkOrder, afterVerify = _orders()
        print(wo.orderText(base, walkOrder, afterVerify))
        return cmndOutcome.set(opError=b.op.OpError.Success, opResults=len(walkOrder))


###############################################################################
# walkOrder_leaves --- every leaf the order reaches, once, in order
###############################################################################

class walkOrder_leaves(cs.Cmnd):
    """Print every leaf the walk order reaches, each once, at its first place."""
    cmndParamsMandatory = []
    cmndParamsOptional = []
    cmndArgsLen = {'Min': 0, 'Max': 0}

    @cs.track(fnLoc=True, fnEntry=True, fnExit=True)
    def cmnd(
        self,
        rtInv: cs.RtInvoker,
        cmndOutcome: b.op.Outcome,
        argsList: typing.Optional[list[str]] = None,
    ) -> b.op.Outcome:
        callParamsDict = {}
        if self.invocationValidate(rtInv, cmndOutcome, callParamsDict, argsList).isProblematic():
            return b_io.eh.badOutcome(cmndOutcome)
        base, walkOrder, afterVerify = _orders()
        leaves = wo.orderLeaves(base, walkOrder + afterVerify)
        for leaf in leaves:
            print(leaf)
        return cmndOutcome.set(opError=b.op.OpError.Success, opResults=len(leaves))


###############################################################################
# walkOrder_forward --- a cbm_* verb over the order, repeats included
###############################################################################

class walkOrder_forward(cs.Cmnd):
    """Apply a cbm_* verb (arg1) to each entry of the walk order, repeats included."""
    cmndParamsMandatory = []
    cmndParamsOptional = []
    cmndArgsLen = {'Min': 1, 'Max': 1}

    @cs.track(fnLoc=True, fnEntry=True, fnExit=True)
    def cmnd(
        self,
        rtInv: cs.RtInvoker,
        cmndOutcome: b.op.Outcome,
        argsList: typing.Optional[list[str]] = None,
    ) -> b.op.Outcome:
        callParamsDict = {}
        if self.invocationValidate(rtInv, cmndOutcome, callParamsDict, argsList).isProblematic():
            return b_io.eh.badOutcome(cmndOutcome)
        cmndName = self.cmndArgsGet("0", self.cmndArgsSpec(), argsList)
        base, walkOrder, _ = _orders()
        return _done(cmndOutcome, _entriesRun(base, walkOrder, [cmndName], "forward"), cmndName)

    def cmndArgsSpec(self):
        cmndArgsSpecDict = cs.arg.CmndArgsSpecDict()
        cmndArgsSpecDict.argsDictAdd(
            argPosition="0",
            argName="cmndName",
            argChoices=[],
            argDescription="The cbm_* verb, e.g. cbm_control or cbm_status",
        )
        return cmndArgsSpecDict


###############################################################################
# walkOrder_materialize --- cbm_status then cbm_materialize, in order
###############################################################################

class walkOrder_materialize(cs.Cmnd):
    """Each entry of walkOrder in order, repeats included: cbm_status, then cbm_materialize (gated)."""
    cmndParamsMandatory = []
    cmndParamsOptional = []
    cmndArgsLen = {'Min': 0, 'Max': 0}

    @cs.track(fnLoc=True, fnEntry=True, fnExit=True)
    def cmnd(
        self,
        rtInv: cs.RtInvoker,
        cmndOutcome: b.op.Outcome,
        argsList: typing.Optional[list[str]] = None,
    ) -> b.op.Outcome:
        callParamsDict = {}
        if self.invocationValidate(rtInv, cmndOutcome, callParamsDict, argsList).isProblematic():
            return b_io.eh.badOutcome(cmndOutcome)
        base, walkOrder, _ = _orders()
        rc = _entriesRun(base, walkOrder, ["cbm_status", "cbm_materialize"], "materialize")
        return _done(cmndOutcome, rc, f"{len(walkOrder)} entries")


###############################################################################
# walkOrder_afterVerify --- cbm_materialize of the afterVerify entries
###############################################################################

class walkOrder_afterVerify(cs.Cmnd):
    """Each entry of afterVerify in order: cbm_materialize. fullyMaterialize runs it after fullyVerify."""
    cmndParamsMandatory = []
    cmndParamsOptional = []
    cmndArgsLen = {'Min': 0, 'Max': 0}

    @cs.track(fnLoc=True, fnEntry=True, fnExit=True)
    def cmnd(
        self,
        rtInv: cs.RtInvoker,
        cmndOutcome: b.op.Outcome,
        argsList: typing.Optional[list[str]] = None,
    ) -> b.op.Outcome:
        callParamsDict = {}
        if self.invocationValidate(rtInv, cmndOutcome, callParamsDict, argsList).isProblematic():
            return b_io.eh.badOutcome(cmndOutcome)
        base, _, afterVerify = _orders()
        rc = _entriesRun(base, afterVerify, ["cbm_materialize"], "afterVerify")
        return _done(cmndOutcome, rc, f"{len(afterVerify)} entries")


###############################################################################
# walkOrder_verify --- cbm_verify of every leaf, once
###############################################################################

class walkOrder_verify(cs.Cmnd):
    """cbm_verify of every leaf the order reaches, once: an entry whose leaves were all verified already
    (a repeat) is skipped. Read-only, so a failure does not stop it."""
    cmndParamsMandatory = []
    cmndParamsOptional = []
    cmndArgsLen = {'Min': 0, 'Max': 0}

    @cs.track(fnLoc=True, fnEntry=True, fnExit=True)
    def cmnd(
        self,
        rtInv: cs.RtInvoker,
        cmndOutcome: b.op.Outcome,
        argsList: typing.Optional[list[str]] = None,
    ) -> b.op.Outcome:
        callParamsDict = {}
        if self.invocationValidate(rtInv, cmndOutcome, callParamsDict, argsList).isProblematic():
            return b_io.eh.badOutcome(cmndOutcome)
        base, walkOrder, afterVerify = _orders()
        entries = walkOrder + afterVerify
        seen: set[pathlib.Path] = set()
        for i, e in enumerate(entries, 1):
            leaves = wo.entryLeaves(base, e)
            if leaves and seen.issuperset(leaves):
                print(f"walkOrder verify {i}/{len(entries)}: {e.path} verified already, skipped", flush=True)
                continue
            _entryRun(base, e, "cbm_verify", f"verify {i}/{len(entries)}")
            seen.update(leaves)
        return cmndOutcome.set(opError=b.op.OpError.Success, opResults=len(seen))


###############################################################################
# examples_csu
###############################################################################

def examples_csu() -> None:
    cmnd = cs.examples.cmndEnter

    cs.examples.menuChapter('=walkOrder_*= --- The CBM Walk Order (this tree\'s cbmWalkOrder.spcs)')

    cs.examples.menuSection('Read')
    cmnd('walkOrder_list',        comment="# the order: place, leaf|branch|absent, path, why")
    cmnd('walkOrder_leaves',      comment="# every leaf it reaches, once, in order")
    cmnd('walkOrder_forward', args="cbm_control", comment="# a cbm_* verb over the order")
    cmnd('walkOrder_verify',      comment="# cbm_verify of every leaf, once (sysCbmManage.cs -i fullyVerify: the report)")

    cs.examples.menuSection('Materialize (gated by each leaf)')
    cmnd('walkOrder_materialize', comment="# cbm_status, cbm_materialize: each entry in order, repeats included")
    cmnd('walkOrder_afterVerify', comment="# cbm_materialize of afterVerify (fullyMaterialize: after fullyVerify)")
    cs.examples.execInsert("sysCbmManage.cs -i fullyMaterialize   # walkOrder_materialize, fullyVerify, walkOrder_afterVerify")


### local variables:
### no-byte-compile: t
### end:
