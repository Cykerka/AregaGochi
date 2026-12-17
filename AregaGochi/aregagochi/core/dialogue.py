"""Opening lines and extended scene scripts, keyed by stable numeric ID."""
from aregagochi.core.content import section, valid_lines

OPENING = {int(k): v for k, v in section("opening").items()
           if k.isdecimal() and len(k) <= 3 and isinstance(v, str)}
EXTENDED = {int(k): tuple(v) for k, v in section("extended").items()
            if k.isdecimal() and len(k) <= 3 and valid_lines(v) and (k != "191" or len(v) >= 2)}
