"""Finding a reference by an identifier. Nothing here is public API.

``look_up`` answers one line for a user and ``split_paste`` splits a paste into
the lines to look up.
"""

from literature.ui.lookup.recognise import split_paste
from literature.ui.lookup.service import look_up

__all__ = ["look_up", "split_paste"]
