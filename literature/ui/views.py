"""Views for the opt-in front end."""

import json
import logging
from functools import cached_property

from crispy_forms.layout import Hidden
from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.core.exceptions import ValidationError
from django.db.models import (
    Case,
    CharField,
    Count,
    F,
    IntegerField,
    Prefetch,
    Q,
    Value,
    When,
)
from django.db.models.functions import Concat
from django.http import Http404, HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.crypto import get_random_string
from django.utils.decorators import method_decorator
from django.utils.http import (
    content_disposition_header,
    url_has_allowed_host_and_scheme,
)
from django.utils.translation import get_language, ngettext
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.decorators.csrf import csrf_protect
from django_tomselect.autocompletes import AutocompleteModelView
from mvp.views import (
    MVPDeleteView,
    MVPDetailView,
    MVPFormView,
    MVPListView,
    PageWidth,
)
from mvp_tables.views import MVPTableView

from literature.choices import IdentifierType, ItemType, NameRole
from literature.converters import to_csl_json
from literature.duplicates import find_matches
from literature.importers import get_format
from literature.models import Item, ItemName, Name
from literature.ui import kinds
from literature.ui.citations import STYLES, CitationFormatter
from literature.ui.contributors import (
    name_text,
    spelling_q,
)
from literature.ui.editor import EditorConfig, EditorState, csl_state
from literature.ui.exports import ItemExport
from literature.ui.fieldgroups import COMMON_TYPES, FieldLabels
from literature.ui.filters import ItemFilterSet, ItemTableFilterSet
from literature.ui.forms import (
    ConfirmImportForm,
    ImportForm,
)
from literature.ui.importing import (
    FORMAT_EXTENSIONS,
    ImportReport,
    leaving_out,
    read_entries,
)
from literature.ui.lookup import look_up, split_paste
from literature.ui.lookup.reasons import ENTRY_UNREADABLE
from literature.ui.lookup.service import Found
from literature.ui.picker import item_label
from literature.ui.preferences import CitationPreferences
from literature.ui.reference_page import ReferencePage
from literature.ui.refill import differences
from literature.ui.scopes import (
    JOURNAL,
    facet_url,
    scope_summary,
)
from literature.ui.staging import StagedUpload
from literature.ui.tables import ItemTable
from literature.validators import validate_doi

#: The most references one search answers with.
SEARCH_LIMIT = 20

#: The most characters of a search the view reads; the rest is dropped.
SEARCH_TEXT_LIMIT = 200

#: What the catalogue calls itself wherever a reader is shown its name. Set here
#: because renaming the model would also rename it in the admin and migrations.
CATALOGUE_TITLE = _("Publications")

#: The same word mid-sentence, a message of its own because lowercasing is wrong
#: for languages that capitalise their nouns.
CATALOGUE_NAME_PLURAL = _("publications")

#: CRUD action to namespaced URL name, shared by every view: under this app's
#: ``app_name`` a bare ``reverse("item-list")`` raises ``NoReverseMatch``.
CRUD_VIEWS = {
    "list": "literature:{model_name}-list",
    "detail": "literature:{model_name}-detail",
    "create": "literature:{model_name}-create",
    "update": "literature:{model_name}-update",
    "delete": "literature:{model_name}-delete",
    "import": "literature:{model_name}-import",
}

#: The model permission each write page asks for. Importing creates
#: references, so it asks for the same permission as adding one.
ADD_PERMISSION = "literature.add_item"
CHANGE_PERMISSION = "literature.change_item"
DELETE_PERMISSION = "literature.delete_item"


class HasPermission:
    """A ``show_<action>_action`` flag that draws a link only for users holding *permission*.

    django-mvp calls a callable flag with the request user. Hiding the link is
    courtesy only: the page it points at checks the same permission itself.

    Args:
        permission: The permission to check, such as ``"literature.add_item"``.
    """

    def __init__(self, permission):
        self.permission = permission

    def __call__(self, user):
        """Return whether *user* holds the permission.

        Args:
            user: The signed-in user.

        Returns:
            ``True`` if the user holds the permission.
        """
        return user.has_perm(self.permission)


class CatalogueListMixin:
    """The card-list configuration ``ItemListView`` and ``ContributorDetailView`` share.

    Subclassing ``ItemListView`` directly would hand the contributor page a
    search box and filters it must not have.
    """

    model = Item
    page_title = CATALOGUE_TITLE
    breadcrumbs = [{"text": CATALOGUE_TITLE}]
    # The reference component in a card, so a project's own pages show a reference the same way.
    list_item_template = "literature/ui/item_list_item.html"

    # A directory entry shows nothing without its show_<action>_action flag. No
    # create_form_class, so Add renders a plain link rather than a modal.
    directory: list[str] = ["create"]
    show_create_action = HasPermission(ADD_PERMISSION)
    crud_views = CRUD_VIEWS

    def get_queryset(self):
        """Prefetch what the reference component reads, for a constant query count."""
        return (
            super()
            .get_queryset()
            .prefetch_related("item_names__name", "item_dates", "item_identifiers")
        )

    def get_model_info(self):
        """Name the collection ``CATALOGUE_NAME_PLURAL``, not the model's own name."""
        return {
            **super().get_model_info(),
            "verbose_name_plural": CATALOGUE_NAME_PLURAL,
        }

    def get_context_data(self, **kwargs):
        """Add how many references match, across every page."""
        context = super().get_context_data(**kwargs)
        paginator = context.get("paginator")
        context["result_count"] = (
            paginator.count if paginator else len(context["object_list"])
        )
        return context


class ItemListView(CatalogueListMixin, MVPListView):
    """The catalogue list (FS-006, #55)."""

    filterset_class = ItemFilterSet
    # The search and filters are the toolbar the filter form's layout draws.
    template_name = "literature/ui/item_list_page.html"

    empty_state_heading = _("Nothing in the catalogue yet")
    empty_state_message = _("References imported or created will appear here.")

    directory: list[str] = ["create", "import"]
    show_import_action = HasPermission(ADD_PERMISSION)

    def get_url_kwargs(self, action):
        """Resolve "import" as collection-level, like the "list"/"create" default."""
        # A list view's empty self.kwargs would otherwise leave directory.import_url unresolved.
        if action == "import":
            return {}
        return super().get_url_kwargs(action)


class ItemTableView(MVPTableView):
    """The catalogue as a table (FS-009, #87).

    ``urls.py`` points the ``item-list`` route at it by default
    (docs/adr/0033-the-catalogue-view-is-chosen-by-a-setting.md).
    """

    model = Item
    table_class = ItemTable
    breadcrumbs = [{"text": CATALOGUE_TITLE}]

    # 24 matches the card list; with no page size the table renders every row.
    paginate_by = 24

    page_title = CATALOGUE_TITLE

    # The same toolbar as the card list, with Import beside it.
    template_name = "literature/ui/item_table_page.html"
    directory: list[str] = ["create", "import"]
    show_create_action = HasPermission(ADD_PERMISSION)
    show_import_action = HasPermission(ADD_PERMISSION)
    crud_views = CRUD_VIEWS
    filterset_class = ItemTableFilterSet

    # No order_by: MVPTableViewMixin raises ImproperlyConfigured if it finds one.

    def get_url_kwargs(self, action):
        """Resolve "import" as collection-level, like the "list"/"create" default."""
        if action == "import":
            return {}
        return super().get_url_kwargs(action)

    empty_state_heading = _("Nothing in the catalogue yet")
    empty_state_message = _("References imported or created will appear here.")

    def get_queryset(self):
        """Prefetch what the credited-names and issued cells read."""
        # No "issued" annotation: ItemFilterSet.filter_queryset() already adds it.
        return (
            super()
            .get_queryset()
            .prefetch_related(
                Prefetch(
                    "item_names",
                    queryset=ItemName.objects.filter(
                        role__in=(NameRole.AUTHOR, NameRole.EDITOR)
                    ).select_related("name"),
                    to_attr="contributors",
                ),
                "item_dates",
            )
        )

    def get_model_info(self):
        """Name the collection ``CATALOGUE_NAME_PLURAL``, not the model's own name."""
        return {
            **super().get_model_info(),
            "verbose_name_plural": CATALOGUE_NAME_PLURAL,
        }

    def get_active_filters(self, filterset):
        """Leave the hidden ``sort`` field, the table's own ordering, out of the count."""
        active = super().get_active_filters(filterset)
        active.pop("sort", None)
        return active


class AddOrChangePermissionMixin(PermissionRequiredMixin):
    """Admit anyone who may add a reference or change one, and no one else."""

    def has_permission(self):
        """Return whether the user holds the add or the change permission."""
        user = self.request.user
        return user.has_perm(ADD_PERMISSION) or user.has_perm(CHANGE_PERMISSION)


class EditorMixin:
    """The page where a reference is entered or corrected, whole, on one page.

    The page keeps the reference in one value and posts it back as one value: as JSON
    with ``{"state": {...}}``. The form field ``state`` is read too, for a script or a
    test that posts a form; the page's own form has no such field. Nothing is written
    unless every part is valid.
    """

    template_name = "literature/ui/item_form.html"
    page_width = PageWidth.WIDE
    list_view_title = CATALOGUE_TITLE
    show_list_action = True
    crud_views = CRUD_VIEWS

    #: Show the line of help under each field. Off for a team that knows the fields
    #: well.
    show_help_text = True

    #: Where the live citation sits: ``"footer"`` (a bar along the foot of the page) or
    #: ``"rail"`` (a column beside the form).
    preview_position = "footer"

    #: django-mvp leaves a margin under the page, which would hold the footer bar off
    #: the bottom of the window once the page is scrolled to its end.
    page_class = "!mb-0"

    #: What a problem-laden post sent back, set only while that page is drawn.
    posted_state: dict | None = None
    posted_errors: dict | None = None

    def editor_context(self, state, item=None):
        """Return the context the editor page reads.

        Args:
            state: The state the page opens with.
            item: The reference being corrected, or ``None`` when adding one.

        Returns:
            The context entries, except the ones that differ between adding and editing.
        """
        item_labels = dict(ItemType.choices)
        return {
            "item": item,
            "editor_state": state,
            "editor_errors": self.posted_errors or {},
            "editor_config": EditorConfig.build(),
            "show_help_text": self.show_help_text,
            "preview_position": self.preview_position,
            "common_types": [
                {
                    "value": value,
                    "label": str(item_labels[value]),
                    "icon": kinds.icon(value),
                    "variant": kinds.variant(value),
                }
                for value in COMMON_TYPES
            ],
            "styles": STYLES,
            "style": CitationPreferences.style_for(self.request.user),
            "name_suggestions_url": reverse("literature:item-name-suggestions"),
            "preview_url": reverse("literature:item-citation-draft"),
        }

    def submit(self, item=None):
        """Check what was posted and save it, or say what is wrong.

        Args:
            item: The reference being corrected, or ``None`` when adding one.

        Returns:
            The response to send: JSON for a post of JSON, a redirect to the saved
            reference for a form post. ``None`` when a form post has problems; the
            page is drawn again with them, and everything typed, in
            ``posted_state`` and ``posted_errors``. A JSON post that carries
            ``"quick": true`` is an add made in place from the find box, so no
            message is left for the next page.
        """
        sends_json = self.request.content_type == "application/json"
        if sends_json:
            try:
                payload = json.loads(self.request.body or "{}")
            except (ValueError, RecursionError):
                payload = {}
            is_dict = isinstance(payload, dict)
            quick = is_dict and payload.get("quick") is True
            state = EditorState.from_value(payload.get("state") if is_dict else None)
        else:
            quick = False
            state = EditorState.from_post(self.request.POST.get("state", ""))
        errors = EditorState.validate(state)
        saved = None
        if not errors:
            try:
                saved = EditorState.save(state, item)
            except ValidationError as error:
                errors = {"": " ".join(error.messages)}
        if errors:
            if sends_json:
                return JsonResponse({"ok": False, "errors": errors}, status=400)
            self.posted_state, self.posted_errors = state, errors
            return None
        if not quick:
            messages.success(
                self.request,
                _("Saved.") if item else _("Added to the catalogue."),
            )
        if sends_json:
            return JsonResponse(
                {
                    "ok": True,
                    "pk": saved.pk,
                    "url": saved.get_absolute_url(),
                    "title": saved.title,
                }
            )
        return redirect(saved.get_absolute_url())


class ItemCreateView(PermissionRequiredMixin, EditorMixin, MVPFormView):
    """Enter a reference by hand (FS-008, #74).

    ``?type=<value>`` starts the page with that type chosen and one empty author row;
    without it the page starts with the tiles for choosing a type.
    """

    model = Item
    form_class = forms.Form
    permission_required = ADD_PERMISSION
    page_title = _("Add a reference")

    def get_context_data(self, **kwargs):
        """Add the editor's state, errors and configuration."""
        context = super().get_context_data(**kwargs)
        item_type = self.request.GET.get("type", "")
        if item_type not in ItemType.values:
            item_type = ""
        state = self.posted_state
        if state is None:
            state = EditorState.empty(item_type)
            if item_type:
                state["contributors"] = [
                    EditorState.blank_contributor(FieldLabels.roles_for(item_type)[0])
                ]
        context.update(self.editor_context(state))
        context["mode"] = "edit" if (item_type or self.posted_state) else "start"
        context["cancel_url"] = reverse("literature:item-list")
        context["delete_url"] = ""
        context["page_title"] = self.page_title
        return context

    def post(self, request, *args, **kwargs):
        """Save the posted reference, or draw the page again with what is wrong."""
        return self.submit() or self.render_to_response(self.get_context_data())


#: The session keys carrying a staged file's identity from preview to confirm. They
#: never reach the page, so a request can only confirm what its own session staged.
IMPORT_TOKEN_SESSION_KEY = "literature_import_token"  # noqa: S105 — a session key name, not a secret
IMPORT_FORMAT_SESSION_KEY = "literature_import_format"

#: Which preview a confirmation is confirming; previewing again supersedes it. Unlike
#: the token this is safe to render, as alone it authorises nothing.
IMPORT_PREVIEW_SESSION_KEY = "literature_import_preview"

#: Where each reference manager keeps its export, so the start page can say how to get
#: a file.
EXPORT_HELP = [
    (_("Zotero"), _("File → Export Library…, then BibTeX or RIS")),
    (_("Mendeley"), _("Select references → File → Export…, then BibTeX")),
    (_("EndNote"), _("File → Export…, Output style: RefMan (RIS)")),
    (
        _("Google Scholar"),
        _("Settings → Bibliography manager → Show links to import into BibTeX"),
    ),
]


class ItemImportView(PermissionRequiredMixin, MVPFormView):
    """Choose a format and a file (FS-011, #103).

    ``model = Item`` although the form is not a ``ModelForm``: ``MVPFormView``
    raises ``ImproperlyConfigured`` with no model, and the breadcrumb belongs
    under the catalogue.
    """

    model = Item
    form_class = ImportForm
    template_name = "literature/ui/import_start.html"
    permission_required = ADD_PERMISSION
    list_view_title = CATALOGUE_TITLE
    show_list_action = True
    crud_views = CRUD_VIEWS
    page_title = _("Import references")

    def get_context_data(self, **kwargs):
        """Add the formats."""
        context = super().get_context_data(**kwargs)
        formats = list(context["form"].fields["format"].choices)
        context["formats"] = formats
        context["export_help"] = EXPORT_HELP
        available = {choice[0] for choice in formats}
        context["format_extensions"] = json.dumps(
            {
                extension: name
                for extension, name in FORMAT_EXTENSIONS.items()
                if name in available
            }
        )
        return context

    def dispatch(self, request, *args, **kwargs):
        """Sweep abandoned stagings before every entry to this view."""
        StagedUpload().sweep()
        return super().dispatch(request, *args, **kwargs)

    def discard_staging(self):
        """Drop whatever this session had staged, and return the staging.

        Both submission paths supersede an earlier preview, which this session
        can no longer reach, so nothing should hold its file any longer.

        Returns:
            The ``StagedUpload`` used, ready to stage the next file.
        """
        staging = StagedUpload()
        superseded = self.request.session.get(IMPORT_TOKEN_SESSION_KEY)
        if superseded:
            staging.discard(superseded)
        for key in (
            IMPORT_TOKEN_SESSION_KEY,
            IMPORT_FORMAT_SESSION_KEY,
            IMPORT_PREVIEW_SESSION_KEY,
        ):
            self.request.session.pop(key, None)
        return staging

    def form_valid(self, form):
        """Import directly if previewing is skipped, else stage the file to preview."""
        format_name = form.cleaned_data["format"]
        format_class = get_format(format_name)

        if form.cleaned_data["skip_preview"]:
            # Otherwise an earlier preview would stay confirmable.
            self.discard_staging()
            upload = form.cleaned_data["file"]
            result = format_class().import_file(upload)
            upload.seek(0)
            context = self.get_context_data(form=form)
            context["report"] = ImportReport(result, read_entries(format_class, upload))
            # Rendered directly, not redirected to, so the reader sees the report.
            return render(self.request, "literature/ui/import_report.html", context)

        staging = self.discard_staging()

        token = staging.save(form.cleaned_data["file"])
        preview_id = get_random_string(22)
        self.request.session[IMPORT_TOKEN_SESSION_KEY] = token
        self.request.session[IMPORT_FORMAT_SESSION_KEY] = format_name
        self.request.session[IMPORT_PREVIEW_SESSION_KEY] = preview_id
        return redirect("literature:item-import-preview")


class ItemImportPreviewView(PermissionRequiredMixin, MVPFormView):
    """Rebuild the preview from the staged file on every GET (FS-011, #103, #221).

    A dry run, not a stored result: reloading re-reads the staged file and
    changes nothing. Each entry is shown as the reference it describes, and one the
    catalogue already holds is flagged. ``form_class`` is set only because
    ``MVPFormView`` wants one; the confirm control's hidden field is built from the
    session.
    """

    model = Item
    form_class = ConfirmImportForm
    template_name = "literature/ui/import_preview.html"
    permission_required = ADD_PERMISSION
    list_view_title = CATALOGUE_TITLE
    show_list_action = True
    crud_views = CRUD_VIEWS
    page_title = _("Review import")
    page_subtitle = ""
    # Read-only: a POST would otherwise fail on the missing success address with a server error.
    http_method_names = ["get", "head", "options"]

    def get(self, request, *args, **kwargs):
        """Re-run the dry run against the staged file and render its report."""
        context = self.get_context_data()
        token = request.session.get(IMPORT_TOKEN_SESSION_KEY)
        format_name = request.session.get(IMPORT_FORMAT_SESSION_KEY)
        staging = StagedUpload()
        handle = staging.open(token) if token else None

        if handle is None:
            # A direct visit, a restarted or confirmed session, or a swept file.
            context["nothing_staged"] = True
            return self.render_to_response(context)

        format_class = get_format(format_name)
        with handle:
            result = format_class().import_file(handle, dry_run=True)
            handle.seek(0)
            entries = read_entries(format_class, handle)

        report = ImportReport(result, entries, flag_duplicates=True)
        context["report"] = report
        context["flagged_positions"] = [str(at) for at in report.flagged_positions]
        preview_id = request.session.get(IMPORT_PREVIEW_SESSION_KEY)
        context["confirm_form"] = ConfirmImportForm(initial={"preview": preview_id})
        return self.render_to_response(context)


class ItemImportRestartView(PermissionRequiredMixin, View):
    """Discard the staged file and return to an empty import form (FS-011, #103)."""

    permission_required = ADD_PERMISSION

    def post(self, request, *args, **kwargs):
        """Discard the session's staged file and redirect to a fresh import form."""
        token = request.session.pop(IMPORT_TOKEN_SESSION_KEY, None)
        request.session.pop(IMPORT_FORMAT_SESSION_KEY, None)
        request.session.pop(IMPORT_PREVIEW_SESSION_KEY, None)
        if token:
            StagedUpload().discard(token)
        return redirect("literature:item-import")


class ItemImportConfirmView(PermissionRequiredMixin, View):
    """Carry out the import a preview described, then return to the catalogue.

    FS-011, #103. The staged file's token and format come from the reader's own
    session, never from the page. Every outcome, including one with nothing to
    confirm, returns to the catalogue through the messages framework.
    """

    permission_required = ADD_PERMISSION

    def get(self, request, *args, **kwargs):
        """Refuse a bare GET; confirming is a POST-only action."""
        return redirect("literature:item-import")

    def post(self, request, *args, **kwargs):
        """Import the staged file if this session's preview matches, else refuse."""
        form = ConfirmImportForm(request.POST)
        form.is_valid()
        submitted_preview = form.cleaned_data.get("preview", "")

        expected = request.session.get(IMPORT_PREVIEW_SESSION_KEY)
        if not expected or submitted_preview != expected:
            # A stale tab: leave the session's current preview in place.
            messages.warning(
                request,
                _(
                    "There was nothing to confirm. The staged file is no longer available."
                ),
            )
            return redirect("literature:item-list")

        token = request.session.pop(IMPORT_TOKEN_SESSION_KEY, None)
        format_name = request.session.pop(IMPORT_FORMAT_SESSION_KEY, None)
        request.session.pop(IMPORT_PREVIEW_SESSION_KEY, None)

        staging = StagedUpload()
        handle = staging.open(token) if token else None

        if handle is None:
            # Nothing staged, or already confirmed or swept.
            messages.warning(
                request,
                _(
                    "There was nothing to confirm. The staged file is no longer available."
                ),
            )
            return redirect("literature:item-list")

        # What the preview flagged and the person left ticked: not imported.
        left_out = form.cleaned_data.get("skip", set())
        format_class = leaving_out(
            get_format(format_name),
            left_out,
            _("Skipped: already in the catalogue."),
        )
        with handle:
            result = format_class().import_file(handle)
        staging.discard(token)

        report = ImportReport(result)
        skipped_as_held = len([e for e in result if e.index in left_out])
        parts = [
            ngettext(
                "%(count)d reference added",
                "%(count)d references added",
                report.created,
            )
            % {"count": report.created}
        ]
        if skipped_as_held:
            parts.append(
                _("%(count)d skipped as possible duplicates")
                % {"count": skipped_as_held}
            )
        if report.failed:
            parts.append(_("%(count)d couldn't be read") % {"count": report.failed})
        messages.success(request, ", ".join(parts) + ".")
        return redirect("literature:item-list")


class ItemUpdateView(PermissionRequiredMixin, EditorMixin, MVPDetailView):
    """Correct a reference that is wrong (FS-008, #74)."""

    model = Item
    permission_required = CHANGE_PERMISSION
    show_detail_action = True
    page_title = _("Edit reference")

    def get_page_title(self):
        """Title the page by what it does, not by the reference."""
        return self.page_title

    def get_queryset(self):
        """Prefetch the related rows the state reads."""
        return (
            super()
            .get_queryset()
            .prefetch_related("item_names__name", "item_dates", "item_identifiers")
        )

    def get_context_data(self, **kwargs):
        """Add the editor's state, errors and configuration."""
        context = super().get_context_data(**kwargs)
        state = self.posted_state or EditorState.from_item(self.object)
        context.update(self.editor_context(state, self.object))
        context["mode"] = "edit"
        context["cancel_url"] = self.object.get_absolute_url()
        context["delete_url"] = (
            reverse("literature:item-delete", kwargs={"pk": self.object.pk})
            if self.request.user.has_perm(DELETE_PERMISSION)
            else ""
        )
        context["page_title"] = self.page_title
        return context

    def post(self, request, *args, **kwargs):
        """Save the posted reference, or draw the page again with what is wrong."""
        self.object = self.get_object()
        response = self.submit(self.object)
        return response or self.render_to_response(
            self.get_context_data(object=self.object)
        )


class ItemDetailView(MVPDetailView):
    """The reference page (FS-006, #55)."""

    model = Item
    template_name = "literature/ui/item_detail.html"
    page_width = PageWidth.WIDE

    list_view_title = CATALOGUE_TITLE

    # Without this the breadcrumb's list link has no href.
    show_list_action = True

    directory: list[str] = ["update", "delete"]
    show_update_action = HasPermission(CHANGE_PERMISSION)
    show_delete_action = HasPermission(DELETE_PERMISSION)

    crud_views = CRUD_VIEWS

    def get_queryset(self):
        """Prefetch the related rows the page renders."""
        return (
            super()
            .get_queryset()
            .prefetch_related("item_names__name", "item_dates", "item_identifiers")
        )

    def get_page_title(self):
        """Title the page with the full title; ``str()`` cuts it at 80 characters."""
        return self.object.title or self.object.citation_key

    def get_context_data(self, **kwargs):
        """Add the page's worked-out parts and the citation the bar opens with."""
        context = super().get_context_data(**kwargs)
        item = self.object
        user = self.request.user
        context["reference"] = ReferencePage(item)
        context["year"] = item.year
        context["type_variant"] = kinds.variant(item.type)
        context["type_icon"] = kinds.icon(item.type)
        context["can_edit"] = user.has_perm(CHANGE_PERMISSION)
        context["can_delete"] = user.has_perm(DELETE_PERMISSION)
        style = CitationPreferences.style_for(self.request.user)
        context["style"] = style
        context["styles"] = STYLES
        context["citation"] = CitationFormatter().format(
            to_csl_json(item), style, get_language()
        )
        context["citation_url"] = reverse("literature:item-citation", args=[item.pk])
        context["style_url"] = reverse("literature:citation-style")
        return context


class CitationAnswerView(View):
    """A view that answers one reference, formatted in one style, as JSON."""

    def answer(self, csl, style):
        """Format *csl* in *style* and build the JSON answer.

        Args:
            csl: One reference as CSL JSON.
            style: One of the seven style identifiers.

        Returns:
            The citation as JSON: the style, the entry as markup and as text, the
            in-text form in both, and whether the style could draw the reference.
        """
        citation = CitationFormatter().format(csl, style, get_language())
        return JsonResponse(
            {
                "style": style,
                "html": citation.html if citation else "",
                "text": citation.text if citation else "",
                "in_text": citation.in_text if citation else None,
                "in_text_html": citation.in_text_html if citation else None,
                "drawn": citation is not None,
            }
        )


class ItemCitationView(CitationAnswerView):
    """Answer one stored reference, formatted in one of the seven styles, as JSON."""

    http_method_names = ["get"]

    def get(self, request, pk):
        """Return the citation of reference *pk* in the style named by ``?style=``.

        Args:
            request: The request; ``style`` is one of the seven identifiers.
            pk: The reference's primary key.

        Returns:
            The citation as JSON, 400 for any other style, or 404 for a missing
            reference.
        """
        style = request.GET.get("style")
        if style not in dict(STYLES):
            return HttpResponseBadRequest()
        item = get_object_or_404(Item, pk=pk)
        return self.answer(to_csl_json(item), style)


@method_decorator(csrf_protect, name="dispatch")
class ItemCitationDraftView(AddOrChangePermissionMixin, CitationAnswerView):
    """Answer a reference that is not saved yet, as the editor holds it, as JSON."""

    http_method_names = ["post"]

    def post(self, request):
        """Return the citation of the CSL JSON record in the request's body.

        Nothing is saved.

        Args:
            request: The request; its JSON body is ``{"style": ..., "csl": {...}}``.

        Returns:
            The citation as JSON in the shape ``ItemCitationView`` answers, or 400 for
            a body that is not JSON, a style outside the seven or a record that is not
            an object.
        """
        try:
            payload = json.loads(request.body or "{}")
        except (ValueError, RecursionError):
            return HttpResponseBadRequest()
        if not isinstance(payload, dict):
            return HttpResponseBadRequest()
        style = payload.get("style")
        csl = payload.get("csl")
        if style not in dict(STYLES) or not isinstance(csl, dict):
            return HttpResponseBadRequest()
        return self.answer(csl, style)


class LookupTextView(PermissionRequiredMixin, View):
    """A view that reads ``{"text": ...}`` from a JSON post for a user who may add."""

    http_method_names = ["post"]
    permission_required = ADD_PERMISSION

    def post(self, request):
        """Read the text the request holds and answer it.

        Args:
            request: The request; its JSON body is ``{"text": "..."}``.

        Returns:
            The answer as JSON, or 400 for a body that is not JSON, not an object or
            with no text.
        """
        try:
            payload = json.loads(request.body or "{}")
        except (ValueError, RecursionError):
            return HttpResponseBadRequest()
        text = payload.get("text") if isinstance(payload, dict) else None
        if not isinstance(text, str):
            return HttpResponseBadRequest()
        return JsonResponse(self.answer(request, text))

    def answer(self, request, text):
        """Return the JSON-ready answer for *text*.

        Args:
            request: The request.
            text: The text posted.

        Returns:
            The answer as a dict.
        """
        raise NotImplementedError


@method_decorator(csrf_protect, name="dispatch")
class LookupSplitView(LookupTextView):
    """Split a paste into the lines to look up, fetching nothing."""

    def answer(self, request, text):
        """Return each line of the paste with what it was read as.

        Args:
            request: The request.
            text: The pasted text.

        Returns:
            ``{"items": [{"text", "kind", "label", "typed"}]}``; ``kind`` is empty for
            a line that is nothing to look up, and ``typed`` is the line as written.
        """
        return {
            "items": [
                {
                    "text": item.value,
                    "kind": item.kind,
                    "label": str(item.label),
                    "typed": item.typed,
                }
                for item in split_paste(text)
            ]
        }


@method_decorator(csrf_protect, name="dispatch")
class LookupView(LookupTextView):
    """Look one pasted item up and answer what it found, nothing stored.

    The editor's state is read from a record inside a transaction that is rolled back,
    so the converter's rows are written and then discarded.
    """

    def answer(self, request, text):
        """Return one result per outcome of looking *text* up.

        Args:
            request: The request.
            text: One identifier, address or pasted entry.

        Returns:
            ``{"results": [...]}``: for a record found, its source, type, citation,
            editor state and the stored references it matches; for a line that found
            nothing, the reason's code and sentence. Every string is text except
            ``citation_html``, which is already escaped markup.
        """
        style = CitationPreferences.style_for(request.user)
        results = []
        for outcome in look_up(text, request.user):
            result = self.found(outcome, style) if isinstance(outcome, Found) else None
            if result is None:
                reason = getattr(outcome, "reason", ENTRY_UNREADABLE)
                sentence = getattr(outcome, "sentence", reason.sentence)
                result = {"ok": False, "reason": reason.code, "message": sentence()}
            results.append(result)
        return {"results": results}

    def found(self, outcome, style):
        """Return the result for a record found, or ``None`` when it cannot be read.

        Args:
            outcome: The ``Found`` outcome.
            style: The user's citation style.

        Returns:
            The result, or ``None`` for a record the editor cannot be filled from.
        """
        csl = outcome.csl
        state = self.state_of(csl)
        if state is None:
            return None
        citation = CitationFormatter().format(csl, style, get_language())
        matches = find_matches([csl]).get(0, [])
        return {
            "ok": True,
            "source": str(outcome.source),
            "type": state["type"],
            "type_label": str(dict(ItemType.choices).get(state["type"], "")),
            "citation_html": citation.html if citation else "",
            "citation_text": citation.text if citation else "",
            "drawn": citation is not None,
            "state": state,
            "duplicates": [
                {
                    "title": item.title or item.citation_key,
                    "url": item.get_absolute_url(),
                    "year": item.year,
                }
                for item in matches
            ],
        }

    @staticmethod
    def state_of(csl):
        """Read *csl* into editor state, keeping an identifier the catalogue refuses.

        Args:
            csl: The record as CSL JSON.

        Returns:
            The state; when only the identifiers made the record unreadable, the state
            of the record without them with each one added as a plain row, for the
            editor to report against its field. ``None`` for a record still refused
            and for one that fails for any other reason, which the caller shows as a
            line that could not be read.
        """
        try:
            return csl_state(csl)
        except ValidationError:
            held = [kind for kind in IdentifierType.values if csl.get(kind)]
            if not held:
                return None
        except Exception:
            logging.getLogger(__name__).exception(
                "A found record could not be read into editor state"
            )
            return None
        try:
            state = csl_state({k: v for k, v in csl.items() if k not in held})
        except ValidationError:
            return None
        except Exception:
            logging.getLogger(__name__).exception(
                "A found record could not be read into editor state"
            )
            return None
        state["identifiers"] = [
            {"type": kind, "value": str(csl[kind])} for kind in held
        ]
        return state


@method_decorator(csrf_protect, name="dispatch")
class RefillView(PermissionRequiredMixin, View):
    """Check the form as it stands against the record its DOI names, storing nothing."""

    http_method_names = ["post"]
    permission_required = CHANGE_PERMISSION

    def post(self, request):
        """Look up the DOI the posted form holds and list how the record differs.

        Args:
            request: The request; its JSON body is ``{"state": {...}}``, the form
                as it stands with its unsaved changes.

        Returns:
            ``{"ok": true, "source", "rows"}`` for a record found, else
            ``{"ok": false, "message"}``; 400 for a body that is not JSON, not an
            object or with no state object.
        """
        try:
            payload = json.loads(request.body or "{}")
        except (ValueError, RecursionError):
            return HttpResponseBadRequest()
        posted = payload.get("state") if isinstance(payload, dict) else None
        if not isinstance(posted, dict):
            return HttpResponseBadRequest()
        form_state = EditorState.from_value(posted)
        doi = self.doi_of(form_state)
        if not doi:
            return JsonResponse(
                {
                    "ok": False,
                    "message": str(_("The form holds no valid DOI to check against.")),
                }
            )
        (outcome,) = look_up(doi, request.user)[:1]
        if not isinstance(outcome, Found):
            return JsonResponse({"ok": False, "message": outcome.sentence()})
        try:
            found_state = csl_state(outcome.csl)
        except ValidationError:
            return JsonResponse({"ok": False, "message": ENTRY_UNREADABLE.sentence()})
        return JsonResponse(
            {
                "ok": True,
                "source": str(outcome.source),
                "rows": differences(form_state, found_state),
            }
        )

    @staticmethod
    def doi_of(state):
        """Return the first valid DOI the form's identifiers hold.

        Args:
            state: The form's state.

        Returns:
            The DOI with the whitespace around it removed, or an empty string.
        """
        for row in state["identifiers"]:
            value = row["value"].strip()
            if EditorState.identifier_kind(row["type"]) != IdentifierType.DOI:
                continue
            try:
                validate_doi(value)
            except ValidationError:
                continue
            return value
        return ""


class ItemNameSuggestionsView(AddOrChangePermissionMixin, View):
    """Answer the spellings of stored names that start with what is being typed."""

    http_method_names = ["get"]

    #: The most spellings one answer holds.
    LIMIT = 10

    #: The fewest characters worth a lookup.
    MIN_CHARACTERS = 2

    def get(self, request):
        """Return up to ten spellings for the text in ``?q=``.

        A suggestion is spelling only, "Family, Given" or an organisation's name, never
        the id of a stored record: choosing one fills the row with text and links the
        reference to nothing.

        Args:
            request: The request.

        Returns:
            ``{"names": [...]}``, ordered, each spelling once.
        """
        text = request.GET.get("q", "")[:SEARCH_TEXT_LIMIT].strip()
        return JsonResponse({"names": self.spellings(text)})

    def spellings(self, text):
        """Return the distinct spellings of names starting with *text*.

        Args:
            text: What has been typed, stripped.

        Returns:
            The spellings in order, at most :attr:`LIMIT`; none until *text* holds
            :attr:`MIN_CHARACTERS` characters, so one letter never sorts the table.
        """
        if len(text) < self.MIN_CHARACTERS:
            return []
        family_and_given = Case(
            When(~Q(given=""), then=Concat("family", Value(", "), "given")),
            default=F("family"),
            output_field=CharField(),
        )
        spelling = Case(
            When(~Q(family=""), then=family_and_given),
            default=F("literal"),
            output_field=CharField(),
        )
        return list(
            Name.objects.filter(
                Q(family__istartswith=text) | Q(literal__istartswith=text)
            )
            .annotate(spelling=spelling)
            .order_by("spelling")
            .values_list("spelling", flat=True)
            .distinct()[: self.LIMIT]
        )


class ItemExportView(View):
    """Serve one reference as a BibTeX, RIS or CSL JSON file."""

    http_method_names = ["get"]

    def get(self, request, pk, kind):
        """Return reference *pk* as a download of the given *kind*.

        Anyone who can read the reference page can download it.

        Args:
            request: The request.
            pk: The reference's primary key.
            kind: One of the kinds ``ItemExport.kinds()`` lists.

        Returns:
            The file as an attachment named from the citation key, or 404 for a
            kind outside the three and for a missing reference.
        """
        if kind not in ItemExport.kinds():
            raise Http404("Unknown export kind.")
        item = get_object_or_404(Item, pk=pk)
        export = ItemExport(kind)
        response = HttpResponse(
            export.write(to_csl_json(item)), content_type=export.content_type
        )
        response["Content-Disposition"] = content_disposition_header(
            True, export.file_name(item.citation_key)
        )
        return response


@method_decorator(csrf_protect, name="dispatch")
class CitationStyleView(View):
    """Store the citation style a signed-in person chose."""

    http_method_names = ["post"]

    def post(self, request):
        """Store ``style`` for a signed-in person; do nothing for anyone else.

        Args:
            request: The request; ``style`` is one of the seven identifiers.

        Returns:
            204, or 400 for any other style. A failed save is not caught.
        """
        style = request.POST.get("style")
        if style not in dict(STYLES):
            return HttpResponseBadRequest()
        if request.user.is_authenticated:
            request.user.preferences.change("citation", style=style)
            request.user.preferences.save()
        return HttpResponse(status=204)


class ItemDeleteView(PermissionRequiredMixin, MVPDeleteView):
    """Remove a reference that does not belong (FS-008, #74)."""

    model = Item

    # Lists the cascading ItemName, ItemDate and ItemIdentifier rows before the reader commits.
    show_related_objects = True
    permission_required = DELETE_PERMISSION

    # The "list" and "detail" shorthands only resolve with their show_*_action flags set.
    success_url = "list"
    show_list_action = True
    show_detail_action = True
    crud_views = CRUD_VIEWS

    template_name = "literature/ui/item_confirm_delete.html"
    page_title = _("Delete reference")
    success_message = _("Reference deleted.")
    list_view_title = CATALOGUE_TITLE

    def get_back_url(self) -> str:
        """Decline and land back on the reference, not the catalogue."""
        # The reference page's delete link carries no ?back, so the base fallback would
        # strand a decline on the catalogue. The explicit annotations below keep
        # mypy's warn_return_any quiet: MVPDeleteView ships no py.typed.
        candidate: str | None = self.request.GET.get("back")
        if candidate and url_has_allowed_host_and_scheme(
            url=candidate,
            allowed_hosts={self.request.get_host()},
            require_https=self.request.is_secure(),
        ):
            return candidate
        detail_url: str | None = self.resolve_crud_url("detail")
        fallback: str = super().get_back_url()
        return detail_url or fallback


class ContributorDetailView(CatalogueListMixin, MVPListView):
    """The contributor page (FS-006, #55; redesigned in #219).

    A contributor's page is the catalogue narrowed to what one name record is
    credited on, with the same search and filters as every list of references and a
    sidebar saying who this is in the catalogue. Names are never merged (ADR 0017,
    ADR 0031): records spelled exactly alike are counted in the sidebar and joined in
    only on request, with ``?same=1``.
    """

    template_name = "literature/ui/contributor_page.html"
    filterset_class = ItemFilterSet

    empty_state_heading = _("Not credited on anything yet")
    empty_state_message = _(
        "This contributor has no credited references in the catalogue."
    )

    @cached_property
    def contributor(self):
        """Return the contributor, resolved once per request before the queryset is built."""
        return get_object_or_404(Name, pk=self.kwargs["pk"])

    @cached_property
    def same_spelling(self):
        """Return the primary keys of the other name records spelled exactly alike."""
        others = Name.objects.filter(spelling_q(self.contributor))
        return list(others.exclude(pk=self.contributor.pk).values_list("pk", flat=True))

    @cached_property
    def including_same(self):
        """Return whether the reader asked to include the records spelled alike."""
        return self.request.GET.get("same") == "1"

    @cached_property
    def name_pks(self):
        """Return the name records this page lists the references of."""
        return [
            self.contributor.pk,
            *(self.same_spelling if self.including_same else []),
        ]

    def get_queryset(self):
        """Filter the catalogue to items crediting these names, deduplicated."""
        # distinct(): a contributor with two roles on one item has two ItemName rows.
        return (
            super().get_queryset().filter(item_names__name__in=self.name_pks).distinct()
        )

    def get_page_title(self):
        """Title the page with the contributor's own name, unsplit."""
        return name_text(self.contributor) or str(self.contributor)

    def get_breadcrumbs(self):
        """Link back to the catalogue, then name this contributor."""
        return [
            {"text": CATALOGUE_TITLE, "href": reverse("literature:item-list")},
            {"text": self.get_page_title()},
        ]

    def get_context_data(self, **kwargs):
        """Add what the page's heading and sidebar say about this contributor."""
        context = super().get_context_data(**kwargs)
        pks = self.name_pks
        scope = Item.objects.filter(item_names__name__in=pks)
        summary = scope_summary(scope)
        roles = dict(NameRole.choices)
        credited_as = (
            ItemName.objects.filter(name__in=pks)
            .values("role")
            .annotate(held=Count("item", distinct=True))
            .order_by("-held", "role")
        )

        # What the card needs travels on each item, as a list draws it from the item
        # alone.
        page = context["object_list"]
        role_labels = {}
        other_roles = ItemName.objects.filter(name__in=pks, item__in=page).exclude(
            role=NameRole.AUTHOR
        )
        for credit in other_roles.order_by("role"):
            role_labels.setdefault(credit.item_id, []).append(
                str(roles.get(credit.role, credit.role))
            )
        for item in page:
            item.highlighted_name_pks = pks
            item.highlighted_roles = role_labels.get(item.pk, [])

        if self.including_same and "filter" in context:
            context["filter"].form.helper.layout.append(Hidden("same", "1"))

        picker = {"scope": "contributor", "value": self.contributor.pk}
        picker_extra = {"same": "1"} if self.including_same else {}
        name = name_text(self.contributor)
        is_organisation = bool(self.contributor.literal and not self.contributor.family)
        context.update(
            {
                "contributor": self.contributor,
                "initials": "".join(
                    part[0]
                    for part in (self.contributor.given, self.contributor.family)
                    if part
                ).upper()
                or name[:1].upper(),
                "is_organisation": is_organisation,
                "kind_label": _("Organisation")
                if is_organisation
                else _("Contributor"),
                "summary": summary,
                "credited_as": [
                    {"label": roles.get(row["role"], row["role"]), "count": row["held"]}
                    for row in credited_as
                ],
                "has_co_contributors": ItemName.objects.filter(item__in=scope)
                .exclude(name__in=pks)
                .exists(),
                "has_journals": scope.filter(JOURNAL.q()).exists(),
                "co_contributors_url": facet_url("people", **picker, **picker_extra),
                "journals_url": facet_url("journal", **picker, **picker_extra),
                "same_spelling_count": len(self.same_spelling),
                "including_same": self.including_same,
            }
        )
        return context


class ReferenceAutocompleteView(AutocompleteModelView):
    """Answer a reference picker's search with the references that match.

    Matches the text against title, citation key, a contributor's family or
    literal name and a DOI, ranking a title or citation key that starts with
    the text first. Each result carries the reference's ``id`` and its
    ``label``.

    The route is open to everyone, as the catalogue list is
    (docs/adr/0022-the-front-ends-pages-are-open.md).
    """

    model = Item
    page_size = SEARCH_LIMIT
    value_fields = ["label"]
    virtual_fields = ["label"]
    allow_anonymous = True
    skip_authorization = True

    def setup(self, request, *args, **kwargs):
        """Cut the text to ``SEARCH_TEXT_LIMIT`` and hold the page to ``SEARCH_LIMIT``."""
        super().setup(request, *args, **kwargs)
        self.query = self.query.strip()[:SEARCH_TEXT_LIMIT]
        self.page_size = SEARCH_LIMIT

    def get(self, request, *args, **kwargs):
        """Refuse a NUL character before any query."""
        if "\x00" in self.query:
            return JsonResponse({"results": []}, status=400)
        return super().get(request, *args, **kwargs)

    def search(self, queryset, query):
        """Keep the references the catalogue's own search finds, and rank them."""
        # The search is ItemFilterSet's, so picker and catalogue agree on what a text finds
        # (docs/adr/0025-one-definition-of-what-the-catalogue-narrows-by.md).
        if not query:
            return queryset
        return (
            ItemFilterSet.base_filters["q"]
            .filter(queryset, query)
            .annotate(
                rank=Case(
                    When(
                        Q(title__istartswith=query)
                        | Q(citation_key__istartswith=query),
                        then=Value(0),
                    ),
                    default=Value(1),
                    output_field=IntegerField(),
                )
            )
        )

    def order_queryset(self, queryset):
        """Put a title or citation key that starts with the text first, then by title."""
        if self.query:
            return queryset.order_by("rank", "title", "pk")
        return queryset.order_by("title", "pk")

    @staticmethod
    def prepare_label(item):
        """Label a reference chosen in a field the way a search result is labelled."""
        return item_label(item)

    def hook_prepare_results(self, results):
        """Label each result, reading the page's references once."""
        items = Item.objects.prefetch_related("item_dates", "item_names__name").in_bulk(
            [result["id"] for result in results]
        )
        return [
            {"id": result["id"], "label": self.prepare_label(items[result["id"]])}
            for result in results
        ]
