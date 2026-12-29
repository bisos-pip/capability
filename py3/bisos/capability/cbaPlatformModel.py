# -*- coding: utf-8 -*-

""" #+begin_org
* ~[Summary]~ :: cbaPlatformModel --- the PlatformModel qualifier: on which detected PlatformModels a CBS may be
  materialized. A CBS declares glob patterns (cba_seed.setup(platformModels=[...])); cbs_materialize checks the
  model detected now (bisos.platform platformBxo.platformModelDetect) before anything is installed, and
  reports CapabilityDisqualified on a mismatch. Terms: modelAndTerminology panel, PlatformModel and
  CapabilityQualifier.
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

import typing


###############################################################################
# PlatformModel qualifier
#
#   dockerProc  ["pure", "host.*", "guest.*"]   not in a container
#   kvm         ["pure", "host.kvm"]            bare metal only
###############################################################################


def qualify(
        patterns: typing.Iterable[str],
        model: str | None = None,
) -> tuple[bool, str]:
    """(qualified, the model's value). model None: detected now. A model that cannot be detected does not qualify."""
    from bisos.platform import platformBxo
    if model is None:
        try:
            model = platformBxo.platformModelDetect().value
        except ValueError as exc:
            return (False, f"undetected ({exc})")
    return (platformBxo.modelMatches(model, patterns), model)
