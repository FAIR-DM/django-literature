"""Tests for ``literature/ui/forms.py``."""

from django import forms
from django.test import override_settings

from literature.importers import available_formats
from literature.ui.forms import ConfirmImportForm, ImportForm


class TestImportForm:
    def test_offers_exactly_the_configured_formats(self):
        # Not a hard-coded pair: whatever LITERATURE["BIB_FORMATS"]
        # resolves to, and nothing else.
        choices = dict(ImportForm().fields["format"].choices)
        expected = {
            name: format_class.label
            for name, format_class in available_formats().items()
        }
        assert choices == expected

    def test_the_choices_are_built_when_the_form_is_instantiated(self):
        # A format configured after import time still appears: the
        # choices must be read from available_formats() in __init__, not
        # frozen on the class at import time.
        with override_settings(
            LITERATURE={"BIB_FORMATS": ["literature.importers.bibtex.BibTeXFormat"]}
        ):
            choices = dict(ImportForm().fields["format"].choices)
        assert list(choices) == ["bibtex"]

    def test_both_fields_are_required(self):
        assert ImportForm().fields["format"].required
        assert ImportForm().fields["file"].required

    def test_a_form_submitted_with_neither_is_invalid_with_a_reason_on_each(self):
        form = ImportForm(data={}, files={})
        assert not form.is_valid()
        assert "format" in form.errors
        assert "file" in form.errors

    def test_the_form_is_multipart(self):
        # The file control cannot post without it.
        assert ImportForm().is_multipart()

    def test_carries_a_skip_preview_control_unticked_by_default_and_not_required(self):
        # Previewing is the default path; ticking this is the only
        # way to skip it, and a blank form is not itself invalid for lacking
        # a tick (a checkbox left unticked, not one left unanswered).
        field = ImportForm().fields["skip_preview"]
        assert field.required is False
        assert field.initial is False


class TestConfirmImportForm:
    # Nothing on the page may name the staged file: its token and format live in the
    # reader's session, and the preview id reaches nothing unless it matches.

    def test_carries_no_file_field(self):
        assert "file" not in ConfirmImportForm().fields

    def test_carries_no_token_field(self):
        assert "token" not in ConfirmImportForm().fields

    def test_names_nothing_the_staged_file_can_be_found_by(self):
        # The blanket "no fields at all" this replaced was a proxy for the
        # rule, and stopped tracking it once a field that reaches nothing
        # was added. This asserts the rule.
        forbidden = {"file", "token", "name", "filename", "path", "format", "resource"}
        assert forbidden.isdisjoint(ConfirmImportForm().fields)

    def test_carries_which_preview_was_shown_and_which_entries_to_leave_out(self):
        assert set(ConfirmImportForm().fields) == {"preview", "skip"}

    def test_the_preview_field_is_hidden_and_not_required(self):
        # Not required: a confirmation arriving without it is refused by the
        # view as naming no preview, which is the same answer as naming the
        # wrong one — never a field error on a page with nothing to correct.
        field = ConfirmImportForm().fields["preview"]
        assert isinstance(field.widget, forms.HiddenInput)
        assert not field.required


class TestConfirmImportFormSkip:
    def test_reads_the_ticked_positions_as_whole_numbers(self):
        form = ConfirmImportForm({"skip": ["2", "0"]})
        assert form.is_valid()
        assert form.cleaned_data["skip"] == {0, 2}

    def test_nothing_ticked_leaves_nothing_out(self):
        form = ConfirmImportForm({})
        assert form.is_valid()
        assert form.cleaned_data["skip"] == set()

    def test_a_value_that_is_not_a_position_is_dropped_and_the_rest_kept(self):
        form = ConfirmImportForm(
            {"skip": ["1", "x", "-3", "", "\u00b2", "\u0663", "9" * 5000]}
        )
        assert form.is_valid()
        assert form.cleaned_data["skip"] == {1}
