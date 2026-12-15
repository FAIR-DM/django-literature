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
    "not_lookupable",
    _(
        "That doesn't look like a DOI, ISBN, PubMed or arXiv id, a web address, "
        "or a BibTeX or RIS entry."
    ),
)
NO_RECORD = Reason("no_record", _("No such record was found."))
#: What a registry's "no such record" reads as for each kind of identifier, with the
#: identifier in ``{value}``. Any other kind reads as :data:`NO_RECORD` does.
NO_RECORD_FOR = {
    "doi": _("No DOI {value} is registered."),
    "arxiv": _("No arXiv paper {value} was found."),
    "isbn": _("No book with ISBN {value} was found."),
    "pubmed": _("No PubMed record {value} was found."),
}
UNREACHABLE = Reason(
    "unreachable", _("The service could not be reached or did not answer.")
)
#: What "the service could not be reached or did not answer" reads as for each kind
#: of line, naming the service asked. Any other kind reads as :data:`UNREACHABLE` does.
UNREACHABLE_FOR = {
    "doi": _("The DOI service did not answer. Try again in a moment."),
    "arxiv": _("arXiv did not answer. Try again in a moment."),
    "isbn": _("Open Library did not answer. Try again in a moment."),
    "pubmed": _("PubMed did not answer. Try again in a moment."),
    "url": _("The page did not answer. Try again in a moment."),
}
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
