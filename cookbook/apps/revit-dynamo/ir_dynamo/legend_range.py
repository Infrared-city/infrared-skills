"""The legend range of a command: a mode of the SDK, or the user's own low and high.

``RANGE_MODES`` are explained in ``colors``. An own range is written ``0-20`` or, with a
negative number, ``-10..40``; it is kept as ``"low..high"``. Two results drawn with the same
own range can be compared by colour.
"""

from __future__ import annotations

import re
from typing import Any, Optional, Tuple

RANGE_MODES = ("trimmed", "exact", "platform")
DEFAULT_RANGE_MODE = "platform"
_NUMBER = r"-?\d+(?:\.\d+)?"
_OWN = re.compile(r"^(%s)(?:\.\.|-)(%s)$" % (_NUMBER, _NUMBER))


def own_range(text: Any) -> Optional[Tuple[float, float]]:
    """``(low, high)`` of ``"0-20"`` or ``"-10..40"``; None for any other text.

    Raises
    ------
    ValueError
        When the high end is not above the low end.
    """
    found = _OWN.match(str(text or "").strip())
    if not found:
        return None
    low, high = float(found.group(1)), float(found.group(2))
    if not high > low:
        raise ValueError("legend %s: the second number must be higher than the first." % text)
    return low, high


def parse_range_mode(text: Any) -> str:
    """``"trimmed"``, ``"exact"``, ``"platform"`` or ``"low..high"``; empty gives the default.

    Raises
    ------
    ValueError
        For any other text.
    """
    mode = str(text or "").strip().lower() or DEFAULT_RANGE_MODE
    own = own_range(mode)
    if own:
        return "%g..%g" % own
    if mode not in RANGE_MODES:
        raise ValueError(
            "legend must be one of %s or a range such as 0-20, not %r." % (", ".join(RANGE_MODES), text)
        )
    return mode
