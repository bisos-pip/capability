# -*- coding: utf-8 -*-

""" #+begin_org
* ~[Summary]~ :: cba_groups --- the supplementary groups a capability brings, added to the platform accounts.
  A capability names its groups in its <name>Info.py (dockerProc: docker; kvm: libvirt, kvm); its assemble calls
  groupsAdd() after its sbom has installed the package that creates them, and its verify calls groupsCheck().
  Which accounts get them is bisos.banna platformAccts.capabilityGroupsAccts() (bisos, bystar), passed in by the
  caller. Membership is read from /etc/group, not from the current process: a process keeps the groups it
  started with, so a new member has the group only in what a new login starts (sudo -u, su -, ssh, sg, a new
  desktop session, a restarted user manager). Additive: no cba_* file is changed.
#+end_org """

####+BEGIN: b:py3:cs:file/dblockControls :classification "cs-u"
""" #+begin_org
* [[elisp:(org-cycle)][| /Control Parameters Of This File/ |]] :: dblk ctrls classifications=cs-u
#+BEGIN_SRC emacs-lisp
(setq-local b:dblockControls t) ; (setq-local b:dblockControls nil)
(put 'b:dblockControls 'py3:cs:Classification "cs-u") ; one of cs-mu, cs-u, cs-lib, bpf-lib, pyLibPure
#+END_SRC
#+RESULTS:
: cs-mu
#+end_org """
####+END:

####+BEGIN: b:prog:file/proclamations :outLevel 1
""" #+begin_org
* *[[elisp:(org-cycle)][| Proclamations |]]* :: Libre-Halaal Software --- Part Of BISOS ---  Poly-COMEEGA Format.
** This is Libre-Halaal Software. © Neda Communications, Inc. Subject to AGPL.
** It is part of BISOS (ByStar Internet Services OS)
** Best read and edited  with Blee in Poly-COMEEGA (Polymode Colaborative Org-Mode Enhance Emacs Generalized Authorship)
#+end_org """
####+END:

if 'csInfo' not in globals(): import typing ; csInfo: typing.Dict[str, typing.Any] = { 'moduleName': ['loadAs'], }
csInfo['version'] = '202612290001'
csInfo['status']  = 'inDev'

import grp
import os
import pwd
import subprocess
import typing


###############################################################################
# Capability groups
#
#   dockerProc  ["docker"]            for bisos and bystar
#   kvm         ["libvirt", "kvm"]    for bisos and bystar
###############################################################################


def _members(group: str) -> list[str] | None:
    """The supplementary members of group in /etc/group; None when the group does not exist."""
    try:
        return list(grp.getgrnam(group).gr_mem)
    except KeyError:
        return None


def _isMember(acctName: str, group: str, members: list[str]) -> bool:
    """A supplementary member, or the group is the account's primary group."""
    return acctName in members or pwd.getpwnam(acctName).pw_gid == grp.getgrnam(group).gr_gid


def _exists(acctName: str) -> bool:
    try:
        pwd.getpwnam(acctName)
        return True
    except KeyError:
        return False


def groupsAdd(
        groups: typing.Iterable[str],
        accts: typing.Iterable[str],
) -> list[str]:
    """Add each existing account of accts to each group of groups, where it is not a member (sudo gpasswd -a).
    Idempotent. Returns the problems: a group that does not exist (its package not installed), a failed add.
    An account absent from this host is skipped and reported, not a problem.
    """
    problems = []
    for group in groups:
        members = _members(group)
        if members is None:
            print(f"group {group}: does not exist")
            problems.append(f"group {group} missing")
            continue
        for acct in accts:
            if not _exists(acct):
                print(f"group {group}: {acct} absent here, skipped")
            elif _isMember(acct, group, members):
                print(f"group {group}: {acct} already a member")
            else:
                p = subprocess.run(["sudo", "gpasswd", "-a", acct, group], capture_output=True, text=True)
                if p.returncode == 0:
                    print(f"group {group}: {acct} added (effective in its next login)")
                else:
                    print(f"group {group}: adding {acct} failed: {p.stderr.strip()}")
                    problems.append(f"{acct} not added to {group}")
    return problems


def groupsCheck(
        groups: typing.Iterable[str],
        accts: typing.Iterable[str],
) -> list[str]:
    """Read-only: each existing account of accts is a member of each group of groups, by /etc/group.
    Returns the problems. When the current process's account is a member but the process lacks the group, says
    so (effective after its next login): not a problem.
    """
    problems = []
    me = pwd.getpwuid(os.getuid()).pw_name
    for group in groups:
        members = _members(group)
        if members is None:
            print(f"group {group}: does not exist")
            problems.append(f"group {group} missing")
            continue
        for acct in accts:
            if not _exists(acct):
                print(f"group {group}: {acct} absent here, not checked")
            elif not _isMember(acct, group, members):
                print(f"group {group}: {acct} not a member")
                problems.append(f"{acct} not in {group}")
            elif acct == me and grp.getgrnam(group).gr_gid not in os.getgroups():
                print(f"group {group}: {acct} a member; effective after its next login")
            else:
                print(f"group {group}: {acct} a member")
    return problems
