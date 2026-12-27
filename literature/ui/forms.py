"""The forms the import pages share (FS-014, #103)."""

import re

from django import forms
from django.utils.translation import gettext_lazy as _

from literature.importers import available_formats


class ImportForm(forms.Form):
    """Choose a configured format and a file to run it through (FS-014 US-1, #103).

    Not a ``ModelForm``: the format resolves the file into entries and items, as
    the front end has no reading path of its own.
    """

    format = forms.ChoiceField(
        label=_("Format"),
        help_text=_("The bibliographic file syntax to read the upload as."),
    )
    file = forms.FileField(
        label=_("File"),
        help_text=_("The bibliography file to import."),
    )
    skip_preview = forms.BooleanField(
        label=_("Skip the preview and import immediately"),
        help_text=_("Import the file in one step, without a preview to confirm first."),
        required=False,
        initial=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Read here, not at class definition, so a format configured later appears.
        self.fields["format"].choices = [
            (name, format_class.label)
            for name, format_class in available_formats().items()
        ]


#: A position in a file: plain digits, few enough to be a count of entries.
POSITION_RE = re.compile(r"[0-9]{1,6}")


class PositionsField(forms.MultipleChoiceField):
    """Zero-based positions of entries in a file, read as a set of integers.

    Anything that is not a position is dropped rather than refused, so a mangled value
    never voids the entries the person did tick.
    """

    def to_python(self, value):
        """Keep the values that are whole numbers."""
        return [
            item for item in super().to_python(value) if POSITION_RE.fullmatch(item)
        ]

    def valid_value(self, value):
        """Accept any position: the page offers only the entries it listed."""
        return bool(POSITION_RE.fullmatch(value))

    def clean(self, value):
        """Return the positions as a set of integers."""
        return {int(position) for position in super().clean(value)}


class ConfirmImportForm(forms.Form):
    """Carry out the import a preview described (FS-014 US-5, US-8, #103).

    The staged file's token and format live in the reader's own session, so
    nothing on the page can name someone else's upload. The one field names which
    preview the page showed; the view imports only where it matches the session's
    value, which stops a stale page from carrying out a later preview.

    ``skip`` holds the positions of the entries the person ticked to leave out, which
    the
    preview flagged as already in the catalogue.
    """

    preview = forms.CharField(widget=forms.HiddenInput, required=False)
    skip = PositionsField(required=False)
