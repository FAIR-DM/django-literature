"""The fixed set of reasons a line finds nothing, each one a translatable sentence."""

from dataclasses import dataclass

from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _


@dataclass(frozen=True)
class Reason:
    """One reason a line finds nothing.

    Attributes:
        code: A stable code a caller can compare with and a page can return.
        message: The sentence shown to the person, translatable.
    """

    code: str
    message: Promise

    def sentence(self, **params: str) -> str:
        """Return the sentence in the active language.

        Args:
            **params: The values for any blanks the sentence carries, such as
                ``when`` in :data:`LIMIT_REACHED`.

        Returns:
            The sentence as text.
        """
        return str(self.message).format(**params)


NOT_LOOKUPABLE = Reason(
    "not_lookupable", _("This is not something the page can look up.")
)
NO_RECORD = Reason("no_record", _("No such record was found."))
UNREACHABLE = Reason(
    "unreachable", _("The service could not be reached or did not answer.")
)
PAGE_UNOPENED = Reason("page_unopened", _("The page could not be opened."))
NO_TITLE = Reason("no_title", _("The page has no title to cite."))
HOST_REFUSED = Reason(
    "host_refused", _("The address points at a host this site will not contact.")
)
ENTRY_UNREADABLE = Reason("entry_unreadable", _("The entry could not be read."))
FORMAT_UNREAD = Reason("format_unread", _("This site does not read that format."))
LIMIT_REACHED = Reason(
    "limit_reached", _("The lookup limit is reached; try again {when}.")
)
NO_DATA = Reason("no_data", _("The record has no citation data."))

REASONS = {
    reason.code: reason
    for reason in (
        NOT_LOOKUPABLE,
        NO_RECORD,
        UNREACHABLE,
        PAGE_UNOPENED,
        NO_TITLE,
        HOST_REFUSED,
        ENTRY_UNREADABLE,
        FORMAT_UNREAD,
        LIMIT_REACHED,
        NO_DATA,
    )
}
