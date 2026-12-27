"""Check a proposed GUI point against a narrow Chinese request grammar.

The result describes target agreement only. No desktop access or action policy.
"""
from dataclasses import dataclass
from typing import Optional, Tuple
import unicodedata

Box = Tuple[int, int, int, int]
_PREFIXES = tuple(a + b for a in ("", "请", "请帮我", "帮我")
                  for b in ("", "点击", "点一下")) + ("我想点击", "我想点一下")


@dataclass(frozen=True)
class Target:
    name: str
    bbox: Box


@dataclass(frozen=True)
class Decision:
    reason: str
    target: Optional[Target] = None

    @property
    def matched(self):
        return self.target is not None


def _clean(text):
    return (type(text) is str and 0 < len(text) <= 128
            and text.isprintable() and text == text.strip()
            and all(unicodedata.category(c) not in {"Cf", "Mn", "Me"}
                    and ord(c) not in {0x115F, 0x1160, 0x3164, 0xFFA0, 0x2800}
                    for c in text))


def _comparison_key(name):
    # Only used to veto lookalikes. Never grant a match via normalization.
    return "".join(unicodedata.normalize("NFKC", name).casefold().split())


def _display_key(name):
    """Recognize wrapped ribbon labels and a left-to-right sheet title."""
    if not 0 < len(name) <= 128:
        return None
    if name.startswith("\u202a") and name.count("\u202c") == 1:
        title, suffix = name[1:].split("\u202c")
        if not _clean(title) or (suffix and not suffix.startswith("  -  ")):
            return None
        name = title + suffix
    elif "\n" in name:
        name = name.replace("\r\n", "").replace("\n", "")
    else:
        return None
    return _comparison_key(name) if _clean(name) else None


def _box(value):
    return (isinstance(value, (list, tuple)) and len(value) == 4
            and all(type(n) is int for n in value)
            and value[0] < value[2] and value[1] < value[3])


def check(query, nodes, x, y, *, previous=None, size=None):
    """Use window-local integer pixels, half-open boxes and a fresh node list.

    If supplied, previous must be the Target from a successful earlier check.
    Missing enabled state, multiple hits and malformed observations fail closed.
    """
    if not _clean(query):
        return Decision("unsupported_request")
    request = query
    for polite in ("请帮我", "帮我", "请"):
        if request.startswith(polite):
            request = request[len(polite):]
            break
    if request.startswith(("找到", "不要", "别点", "别按", "禁止点击", "勿点")):
        return Decision("preview_only")
    if request.startswith("我想") and not request.startswith(("我想点击", "我想点一下")):
        return Decision("preview_only")
    if type(x) is not int or type(y) is not int or x < 0 or y < 0:
        return Decision("invalid_point")
    if size is not None and not (isinstance(size, (tuple, list)) and len(size) == 2
                                 and all(type(n) is int for n in size)
                                 and x < size[0] and y < size[1]):
        return Decision("out_of_bounds")
    if not isinstance(nodes, (tuple, list)):
        return Decision("invalid_snapshot")
    if previous is not None and not isinstance(previous, Target):
        return Decision("invalid_previous")
    possible = {_comparison_key(query[len(p):]) for p in _PREFIXES if query.startswith(p)}
    hits, matches = [], []
    for node in nodes:
        if not isinstance(node, dict) or not _box(node.get("bbox")):
            return Decision("invalid_snapshot")
        name = node.get("name")
        if type(name) is not str or type(node.get("enabled")) is not bool:
            return Decision("invalid_snapshot")
        box = tuple(node["bbox"])
        target = Target(name, box)
        left, top, right, bottom = box
        if left <= x < right and top <= y < bottom:
            hits.append(target)
        if node["enabled"] and not _clean(name):
            key = _display_key(name)
            if not key or key in possible:
                return Decision("invalid_snapshot")
            continue
        if node["enabled"] and any(query == p + name for p in _PREFIXES):
            matches.append(target)
        elif node["enabled"] and _comparison_key(name) in possible:
            return Decision("ambiguous")
    if not matches:
        return Decision("no_target")
    if len(matches) != 1:
        return Decision("ambiguous")
    match = matches[0]
    if len(hits) != 1 or hits[0] != match:
        return Decision("point_conflict")
    if previous is not None and match != previous:
        return Decision("target_changed")
    return Decision("matched", match)
