# -*- coding: utf-8 -*-

""" #+begin_org
* ~[Summary]~ :: cbaMaterializer --- the Materializer qualifier: which branch of which sys/cbm tree
  requests a materialization. A CBM leaf passes it to its CBS as --materializer; a CBS that declares
  materializers (cba_seed.setup) checks it and passes it to its assemble, whose variant it selects.
  Also the binding of an rpyc performer, from the materializer and the platform's character.
  Terms: modelAndTerminology panel, Materializer and CapabilityQualifier.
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

if 'csInfo' not in globals(): import typing ; csInfo: typing.Dict[str, typing.Any] = { 'moduleName': ['loadAs'], }
csInfo['version'] = '202612280001'
csInfo['status']  = 'inDev'

import typing
import pathlib

from bisos.b import cs


###############################################################################
# Materializer
#
# Its value is <bxo>:<realm>[/<subRealm>...]/<machinery>, read from the leaf's path: the first component
# after sys/cbm is the realm, the leaf's parent is the machinery (capabilityType: induct, sysd, hereWeb,
# hereMail, rpyc), and any components between are sub-realms:
#   .../bro_rawBisosPlatform/sys/cbm/site/rpyc/siteRegistrarsPerf      ->  bro_rawBisosPlatform:site/rpyc
#   .../bro_rawBisosPlatform/sys/cbm/platform/virt/sysd/dockerProc     ->  bro_rawBisosPlatform:platform/virt/sysd
# A CBS run directly, not from a leaf, has the materializer "direct", whose realm is collective.
###############################################################################

DIRECT = "direct"
DIRECT_REALM = "collective"


def commonParamsSpecify(
        csParams: cs.param.CmndParamDict,
) -> None:
    csParams.parDictAdd(
        parName='materializer',
        parDescription="The branch of the CBM tree that requests this materialization: <bxo>:<realm>[/<subRealm>...]/<machinery>",
        parDataType=None,
        parDefault=None,
        parChoices=[],
        argparseShortOpt=None,
        argparseLongOpt='--materializer',
    )


def materializerOf(
        plantDir: pathlib.Path,
) -> str:
    """The materializer of a CBM leaf, from its resolved directory; DIRECT when it is not under sys/cbm with at
    least a realm and a machinery above the leaf."""
    parts = pathlib.Path(plantDir).resolve().parts
    for i in range(1, len(parts) - 3):
        if parts[i] == "sys" and parts[i + 1] == "cbm":
            return f"{parts[i - 1]}:{'/'.join(parts[i + 2:-1])}"
    return DIRECT


def parse(
        materializer: str | None,
) -> tuple[str | None, str, str | None]:
    """(bxo, realm, capabilityType): the machinery, the branch's last component. None and DIRECT give
    (None, collective, None). The sub-realms between: subRealmsOf."""
    if not materializer or materializer == DIRECT:
        return (None, DIRECT_REALM, None)
    bxo, _, branch = materializer.partition(":")
    components = branch.split("/")
    if not bxo or not components[0] or not all(components):
        raise ValueError(f"materializer={materializer}: not <bxo>:<realm>[/<subRealm>...]/<machinery>")
    return (bxo, components[0], components[-1] if len(components) > 1 else None)


def subRealmsOf(
        materializer: str | None,
) -> tuple[str, ...]:
    """The sub-realms of a materializer: platform/virt/sysd -> (virt,); site/rpyc -> ()."""
    parse(materializer)
    if not materializer or materializer == DIRECT:
        return ()
    return tuple(materializer.partition(":")[2].split("/")[1:-1])


def realmOf(
        materializer: str | None,
) -> str:
    return parse(materializer)[1]


###############################################################################
# The binding of an rpyc performer: (perfIpAddr, accessControl) for its SAP (bisos.b.cs.ro csPerformer)
#
#   Generic-Public                 loopback, whatever the materializer: no real site; regression testing
#   Sited, collective              loopback: the platform's own
#   Sited, site, Inner Rim         the site's network: not yet (its address source and access control)
#   Sited, site, any other abode   loopback: never a public or roaming interface
###############################################################################

LOOPBACK = ("127.0.0.1", "loopback")
INNER_RIM_ABODES = ("Rim_inner", "Shield")


def rpycPerfBinding(
        materializer: str | None,
        character: dict[str, typing.Any] | None = None,
) -> tuple[str, str]:
    """Raises ValueError where the binding is not decided yet."""
    if character is None:
        from bisos.platform import platformBxo
        character = platformBxo.character()
    if character is None:
        raise ValueError("no Platform-BXO character at /bisos/platform")
    if character['kind'] == "Generic-Public":
        return LOOPBACK
    if realmOf(materializer) != "site":
        return LOOPBACK
    abode = character['container'].get('abode')
    if abode in INNER_RIM_ABODES:
        raise ValueError(f"{character['kind']}, abode {abode}, materializer {materializer}: "
                         "binding the site's network is not implemented yet")
    return LOOPBACK
