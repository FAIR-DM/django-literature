"""Tests for the templates ``literature.ui`` ships."""

import html
import re
from pathlib import Path

import easy_icons
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory
from django.urls import reverse
from django_cotton import render_component
from partial_dates import PartialDate

from literature.choices import DateType, IdentifierType, NameRole
from literature.converters import to_csl_json
from literature.importers.results import Outcome
from literature.models import Item
from literature.ui import kinds
from literature.ui.citations import STYLES, CitationFormatter
from tests.factories import (
    ItemDateFactory,
    ItemFactory,
    ItemIdentifierFactory,
    ItemNameFactory,
    NameFactory,
)

APP_TEMPLATES_DIR = (
    Path(__file__).resolve().parents[2] / "literature" / "ui" / "templates"
)
TEMPLATES_DIR = APP_TEMPLATES_DIR / "literature" / "ui"
#: Included so the i18n and utility-class guards below also reach the toolbar
#: action components, which live outside ``TEMPLATES_DIR``.
COTTON_ACTIONS_DIR = APP_TEMPLATES_DIR / "cotton" / "page" / "list" / "actions"
#: The components a project uses on its own pages.
COTTON_LITERATURE_DIR = APP_TEMPLATES_DIR / "cotton" / "literature"
TEMPLATE_PATHS = (
    sorted(TEMPLATES_DIR.glob("*.html"))
    + sorted(COTTON_ACTIONS_DIR.glob("*.html"))
    + sorted(COTTON_LITERATURE_DIR.glob("*.html"))
)
PASSTHROUGH_BASE = APP_TEMPLATES_DIR / "base.html"


class TestTheBaseTemplateIsNoLongerOurs:
    # django-mvp 0.18 ships its own base.html; these keep the guarantee, not the file.

    def test_the_app_ships_no_base_template_of_its_own(self):
        assert not PASSTHROUGH_BASE.exists()

    def test_the_packaged_chain_resolves_for_a_project_with_no_base_template(
        self, settings
    ):
        settings.TEMPLATES = [{**settings.TEMPLATES[0], "DIRS": []}]
        from django.template.loader import get_template

        origin = get_template("base.html").origin.name
        assert origin.endswith("mvp/templates/base.html")

    def test_a_project_template_directory_still_wins(self, tmp_path, settings):
        # The politeness guarantee, unchanged: DIRS is searched before any app,
        # so a project that has its own base.html keeps it.
        (tmp_path / "base.html").write_text("the project's own shell")
        settings.TEMPLATES = [
            {**settings.TEMPLATES[0], "DIRS": [str(tmp_path)]},
        ]
        from django.template.loader import get_template

        assert get_template("base.html").origin.name == str(tmp_path / "base.html")


class TestPackagedChain:
    def test_the_reference_page_extends_the_packaged_detail_template(self):
        source = (TEMPLATES_DIR / "item_detail.html").read_text()
        assert '{% extends "detail_view.html" %}' in source

    def test_no_page_template_of_our_own_stands_in_for_a_packaged_one(self):
        # The card list and the contributor page render through
        # ``list_view.html``; neither has a template here.
        assert not (TEMPLATES_DIR / "base.html").exists()
        assert not (TEMPLATES_DIR / "item_list.html").exists()
        assert not (TEMPLATES_DIR / "contributor_detail.html").exists()


# Utility-class allowlist.
#
# django-mvp's own ``docs/utility-classes.md`` is the source of truth, but it
# ships only in the django-mvp *source repo*, not inside the installed
# package: ``pathlib.Path(mvp.__path__[0]).rglob('*utility*')`` returns
# nothing for django-mvp 0.17.0, so this test module cannot read it at test
# time. The allowlist below is that document's content, reproduced as data,
# read at django-mvp 0.17.0. Re-check it by hand against
# ``docs/utility-classes.md`` whenever django-mvp is bumped past 0.17.0.
#
# django-accounts-center shipping two workaround CSS rules is the evidence
# this mechanical check earns its keep: a class token outside the documented
# set can render correctly in dev against whatever stylesheet happens to be
# on disk and then break for a host that only ships the packaged one.

SCALE = ["0", "1", "2", "3", "4", "5", "6", "8", "10", "12"]


def expand(pattern: str) -> list[str]:
    """Expand every ``{a,b,c}`` or ``{1..12}`` group in a utility-classes.md pattern.

    A pattern with no group is already a literal class name.
    """
    match = re.search(r"\{([^{}]+)\}", pattern)
    if not match:
        return [pattern]
    options: list[str] = []
    for part in match.group(1).split(","):
        part = part.strip()
        if ".." in part:
            low, high = part.split("..")
            options.extend(str(n) for n in range(int(low), int(high) + 1))
        else:
            options.append(part)
    expanded: list[str] = []
    for option in options:
        expanded.extend(
            expand(pattern[: match.start()] + option + pattern[match.end() :])
        )
    return expanded


def expand_all(patterns: list[str]) -> set[str]:
    tokens: set[str] = set()
    for pattern in patterns:
        tokens.update(expand(pattern))
    return tokens


def scaled(prefixes: list[str], scale: list[str]) -> set[str]:
    return {f"{prefix}-{n}" for prefix in prefixes for n in scale}


# utility-classes.md's "responsive groups": bare, or behind md:/lg:/xl:.
RESPONSIVE_GROUP_PATTERNS = [
    "block",
    "inline-block",
    "inline",
    "flex",
    "inline-flex",
    "grid",
    "hidden",
    "flex-row",
    "flex-col",
    "flex-wrap",
    "flex-nowrap",
    "flex-1",
    "flex-auto",
    "flex-none",
    "grow",
    "grow-0",
    "shrink",
    "shrink-0",
    "items-{start,center,end,baseline,stretch}",
    "justify-{start,center,end,between,around,evenly}",
    "content-{start,center,end,between,around,evenly}",
    "self-{auto,start,center,end,stretch}",
    "grid-cols-{1..12}",
    "col-span-{1..12,full}",
    "w-{auto,full,screen,min,max,fit,1/2,1/3,2/3,1/4,3/4}",
    "h-{auto,full,screen,min,max,fit}",
    "max-w-{xs,sm,md,lg,xl,2xl,3xl,4xl,5xl,6xl,7xl,full,none,prose}",
    "min-w-{0,full}",
    "max-h-{full,screen}",
    "min-h-{0,full,screen}",
    "text-{left,center,right,justify}",
    "text-{xs,sm,base,lg,xl,2xl,3xl,4xl,5xl,6xl}",
    "static",
    "relative",
    "absolute",
    "fixed",
    "sticky",
    "inset-0",
    "inset-x-0",
    "inset-y-0",
    "top-{0,auto}",
    "right-{0,auto}",
    "bottom-{0,auto}",
    "left-{0,auto}",
    "overflow-{auto,hidden,visible,scroll}",
    "overflow-x-auto",
    "overflow-y-auto",
]

RESPONSIVE_ALLOWED = (
    expand_all(RESPONSIVE_GROUP_PATTERNS)
    | scaled(["gap", "gap-x", "gap-y"], SCALE)
    | scaled(["p", "px", "py", "pt", "pr", "pb", "pl"], SCALE)
    | scaled(["m", "mx", "my", "mt", "mr", "mb", "ml"], SCALE)
    | {"m-auto", "mx-auto", "my-auto"}
    # Not in utility-classes.md, but django-mvp's own table_view.html and
    # list_view.html push their toolbar actions to the end of the row with it,
    # so its prebuilt stylesheet carries both ms-auto and md:ms-auto.
    # item_table_page.html redraws that row.
    | {"ms-auto"}
)

# utility-classes.md's "base-only groups": never behind a responsive prefix.
BASE_ONLY_PATTERNS = [
    "z-{0,10,20,30,40,50,auto}",
    "border",
    "border-0",
    "border-2",
    "border-4",
    "border-8",
    "border-t",
    "border-r",
    "border-b",
    "border-l",
    "rounded-{none,sm,md,lg,xl,2xl,3xl,full}",
    "rounded-{t,r,b,l}-{sm,md,lg,xl,full}",
    "opacity-{0,25,50,75,100}",
    "font-{sans,serif,mono}",
    "font-{light,normal,medium,semibold,bold,extrabold}",
    "leading-{none,tight,snug,normal,relaxed,loose}",
    "tracking-{tight,normal,wide}",
    "truncate",
    "whitespace-nowrap",
    "break-words",
    "italic",
    "uppercase",
    "lowercase",
    "capitalize",
    "underline",
    "no-underline",
    "cursor-{pointer,not-allowed,default}",
    "transition",
    "select-none",
    "pointer-events-none",
    "align-middle",
    "duration-{150,200,300}",
    "object-{cover,contain,fill}",
    "list-{none,disc,decimal}",
]

BASE_ONLY_ALLOWED = expand_all(BASE_ONLY_PATTERNS)

# utility-classes.md's colour utilities: bg-/text-/border- over the daisyUI
# semantic palette, base only — plus hover:/focus-visible: state variants.
PALETTE = [
    "primary",
    "secondary",
    "accent",
    "neutral",
    "info",
    "success",
    "warning",
    "error",
    "primary-content",
    "secondary-content",
    "accent-content",
    "neutral-content",
    "info-content",
    "success-content",
    "warning-content",
    "error-content",
    "base-100",
    "base-200",
    "base-300",
    "base-content",
]

COLOUR_ALLOWED = {
    f"{prefix}-{colour}" for prefix in ("bg", "text", "border") for colour in PALETTE
}
STATE_ALLOWED = COLOUR_ALLOWED | {"opacity-75", "opacity-100", "underline"}

#: Classes, by template, the reference pages write beyond ``utility-classes.md``: the
#: approved look of the
#: reference card, the contributor, journal and publisher pages and the import pages,
#: which
#: django-mvp's documented set cannot draw (opacity tints, a card's rounded corners, a
#: progress bar's height). Each is compiled into a host's stylesheet through the
#: package's
#: own ``tailwind/index.css``, which scans these templates. Add a token here only for
#: a look
#: Sam has approved; ``is_allowed_utility_class`` itself stays strict.
APPROVED_LOOK_ALLOWED = {
    "abstract_fold.html": {
        "-ms-3",
        "bg-gradient-to-t",
        "from-base-200",
        "h-20",
        "leading-[1.7]",
        "max-w-[68ch]",
        "text-[1.0625rem]",
        "text-base-content/60",
        "text-base-content/90",
        "to-transparent",
        "tracking-wider",
        "whitespace-pre-line",
    },
    "complete_record.html": {
        "bg-warning/5",
        "border-dashed",
        "border-warning/40",
        "mt-0.5",
        "ps-8",
        "rounded-box",
        "text-base-content/70",
    },
    "detail_actions.html": {"contents"},
    "item_detail.html": {
        "-mt-1",
        "-mt-3",
        "align-baseline",
        "border-dashed",
        "break-all",
        "contents",
        "divide-base-300",
        "divide-y",
        "gap-y-0.5",
        "lg:grid-cols-[minmax(0,1fr)_21rem]",
        "lg:order-1",
        "lg:order-2",
        "lg:order-last",
        "lg:top-20",
        "link",
        "link-hover",
        "md:leading-[1.15]",
        "min-w-36",
        "ms-1",
        "order-0",
        "order-1",
        "order-2",
        "order-3",
        "order-5",
        "order-6",
        "order-7",
        "order-8",
        "order-9",
        "rounded-box",
        "sm:col-span-2",
        "sm:flex-col",
        "sm:flex-row",
        "sm:flex-wrap",
        "sm:grid-cols-[12rem_minmax(0,1fr)]",
        "sm:items-start",
        "sm:mb-0",
        "sm:w-auto",
        "tabular-nums",
        "text-[1.75rem]",
        "text-balance",
        "text-base-content/30",
        "text-base-content/50",
        "text-base-content/60",
        "text-base-content/70",
        "text-base-content/80",
        "tracking-wider",
        "w-14",
        "w-28",
        "whitespace-pre-line",
    },
    "contributor_page.html": {
        "avatar",
        "avatar-placeholder",
        "bg-info/5",
        "bg-primary/10",
        "border-info/40",
        "md:w-16",
        "rounded-box",
        "tabular-nums",
        "text-base-content/60",
        "w-14",
    },
    "filter_toolbar.html": {
        "text-base-content/70",
    },
    "import_preview.html": {
        "leading-5",
        "link",
        "link-primary",
        "-ms-2",
        "-mx-4",
        "backdrop-blur",
        "bg-base-100/95",
        "md:border",
        "md:rounded-t-box",
        "py-2.5",
        "rounded-box",
        "shadow-[0_-6px_20px_-8px_rgb(0_0_0/0.15)]",
        "tabular-nums",
        "text-base-content/60",
        "text-base-content/70",
        "text-base-content/80",
        "text-start",
        "transition-colors",
    },
    "import_report.html": {
        "text-base-content/70",
    },
    "import_rows.html": {
        "align-[-2px]",
        "break-all",
        "checkbox",
        "checkbox-sm",
        "checkbox-warning",
        "divide-base-300",
        "divide-y",
        "rounded-box",
        "tabular-nums",
        "text-base-content/40",
        "text-base-content/50",
        "text-base-content/60",
        "text-base-content/70",
        "text-end",
        "transition-opacity",
        "w-8",
    },
    "import_start.html": {
        "border-dashed",
        "break-all",
        "btn",
        "btn-sm",
        "md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]",
        "rounded-box",
        "sr-only",
        "text-base-content/60",
        "text-base-content/70",
        "text-base-content/80",
        "transition-colors",
    },
    "item_card.html": {
        "after:absolute",
        "after:inset-0",
        "after:rounded-box",
        "focus-within:border-primary/60",
        "gap-1.5",
        "group",
        "hover:border-primary/50",
        "hover:shadow-sm",
        "line-clamp-2",
        "pt-0.5",
        "px-1.5",
        "py-0.5",
        "rounded",
        "rounded-box",
        "tabular-nums",
        "text-base-content/40",
        "text-base-content/50",
        "text-base-content/60",
        "text-base-content/70",
        "text-base-content/80",
        "w-14",
    },
    "item_table_page.html": {
        "[&_form]:w-full",
        "mvp-table-toolbar",
    },
    "page_heading.html": {
        "gap-0.5",
        "text-base-content/60",
        "text-base-content/70",
        "tracking-wider",
    },
    "side_picker.html": {
        "-mx-2",
        "rounded-box",
        "tabular-nums",
        "text-base-content/60",
    },
    "type_bars.html": {
        "h-1.5",
        "rounded-box",
        "tabular-nums",
        "text-base-content/60",
    },
    "venue_index.html": {
        "border-dashed",
        "divide-base-300",
        "divide-y",
        "hover:bg-base-200/60",
        "rounded-box",
        "tabular-nums",
        "text-base-content/60",
        "text-base-content/70",
        "transition-colors",
    },
    "venue_page.html": {
        "avatar",
        "avatar-placeholder",
        "bg-secondary/10",
        "md:w-16",
        "rounded-box",
        "text-base-content/60",
        "w-14",
    },
    "editor_contributor_row.html": {
        "-top-3.5",
        "basis-full",
        "btn",
        "btn-ghost",
        "btn-square",
        "btn-xs",
        "cursor-grab",
        "gap-0.5",
        "indicator",
        "indicator-item",
        "input",
        "input-sm",
        "order-1",
        "order-2",
        "order-3",
        "rounded-field",
        "select",
        "select-sm",
        "sm:basis-auto",
        "sm:flex-1",
        "sm:flex-nowrap",
        "sm:inline",
        "sm:inline-flex",
        "sm:ms-0",
        "sm:order-1",
        "sm:order-2",
        "sm:p-1.5",
        "sm:ps-1",
        "sm:pt-0.5",
        "sr-only",
        "status",
        "status-primary",
        "tabular-nums",
        "text-end",
        "w-32",
        "w-5",
    },
    "editor_date.html": {
        "input",
        "label",
        "link",
        "link-hover",
        "sr-only",
        "tabular-nums",
    },
    "find_box.html": {
        "badge",
        "badge-ghost",
        "btn",
        "btn-primary",
        "btn-sm",
        "cursor-pointer",
        "field-sizing-content",
        "hover:badge-primary",
        "max-h-72",
        "min-h-12",
        "resize-none",
        "shadow-sm",
    },
    "find_result.html": {
        "alert",
        "alert-soft",
        "alert-warning",
        "badge",
        "badge-sm",
        "badge-soft",
        "btn",
        "btn-ghost",
        "btn-outline",
        "btn-primary",
        "btn-sm",
        "h-4",
        "link",
        "loading",
        "loading-spinner",
        "loading-xs",
        "mt-0.5",
        "w-11/12",
    },
    "refill_button.html": {
        "btn",
        "btn-primary",
        "btn-sm",
        "btn-soft",
    },
    "refill_dialog.html": {
        "alert",
        "alert-soft",
        "alert-success",
        "btn",
        "btn-ghost",
        "btn-primary",
        "checkbox",
        "checkbox-sm",
        "loading",
        "loading-sm",
        "loading-spinner",
        "modal",
        "modal-action",
        "modal-backdrop",
        "modal-bottom",
        "modal-box",
        "mt-0.5",
        "sm:max-w-2xl",
        "sm:modal-middle",
        "tracking-wide",
    },
    "editor_dialogs.html": {
        "badge",
        "badge-soft",
        "btn",
        "btn-ghost",
        "btn-primary",
        "gap-1.5",
        "h-32",
        "input",
        "input-sm",
        "max-h-40",
        "modal",
        "modal-action",
        "modal-backdrop",
        "modal-bottom",
        "modal-box",
        "rounded-field",
        "select",
        "select-sm",
        "sm:modal-middle",
        "sr-only",
        "textarea",
        "w-40",
    },
    "editor_field.html": {
        "field-sizing-content",
        "input",
        "label",
        "min-h-20",
        "textarea",
    },
    "editor_identifier_row.html": {
        "btn",
        "btn-ghost",
        "btn-sm",
        "btn-square",
        "input",
        "input-sm",
        "select",
        "select-sm",
        "w-28",
    },
    "editor_keywords.html": {
        "badge",
        "badge-soft",
        "bg-transparent",
        "gap-1.5",
        "input",
        "label",
        "min-h-10",
        "min-w-32",
        "opacity-60",
        "outline-none",
        "py-1.5",
    },
    "editor_more.html": {
        "badge",
        "badge-primary",
        "badge-sm",
        "badge-soft",
        "sm:col-span-6",
        "text-start",
        "toggle",
        "toggle-sm",
        "transition-transform",
    },
    "editor_problems.html": {
        "alert",
        "alert-error",
        "alert-soft",
        "link",
        "ps-5",
    },
    "editor_rail.html": {
        "btn",
        "btn-ghost",
        "btn-lg",
        "btn-primary",
        "btn-sm",
        "loading",
        "loading-sm",
        "loading-spinner",
        "menu",
        "menu-sm",
        "rounded-box",
        "status",
        "status-warning",
        "top-20",
    },
    "editor_savebar.html": {
        "bg-base-100/95",
        "btn",
        "btn-ghost",
        "btn-primary",
        "btn-sm",
        "loading",
        "loading-sm",
        "loading-spinner",
        "status",
        "status-warning",
    },
    "editor_type_tile.html": {
        "group",
        "text-start",
    },
    "item_form.html": {
        "-ms-3",
        "-mt-2",
        "alert",
        "alert-info",
        "alert-soft",
        "alert-warning",
        "badge",
        "badge-ghost",
        "badge-xs",
        "border-dashed",
        "empty:hidden",
        "btn",
        "btn-ghost",
        "btn-outline",
        "btn-sm",
        "field-sizing-content",
        "group",
        "group-open:rotate-180",
        "h-6",
        "label",
        "lg:grid-cols-[minmax(0,1fr)_19rem]",
        "lg:max-w-[calc(46rem+20rem+2rem)]",
        "link",
        "link-hover",
        "max-h-[32rem]",
        "min-h-12",
        "min-h-28",
        "pb-28",
        "resize-none",
        "rounded-box",
        "rounded-field",
        "select",
        "select-sm",
        "sm:col-span-5",
        "sm:col-span-6",
        "sm:col-span-7",
        "sm:grid-cols-3",
        "sm:inline",
        "sm:inline-block",
        "sr-only",
        "transition-transform",
        "w-5",
        "w-60",
        "w-px",
        "xl:grid-cols-[minmax(0,46rem)_20rem]",
    },
}

RESPONSIVE_PREFIXES = ("md:", "lg:", "xl:")
STATE_PREFIXES = ("hover:", "focus-visible:")
REJECTED_PREFIXES = ("sm:", "2xl:")

# The few classes the package's own stylesheet (``literature/ui/tailwind/index.css``)
# defines for what no allowlisted utility can say: a translucent blurred background,
# the bar's shadow and safe-area padding, a width at one breakpoint, a fixed
# width, a maximum height. One name per concern; a template may use no other
# ``literature-`` class.
OWN_CLASSES = frozenset(
    {
        "literature-import-bar",
        "literature-import-bar-wrap",
        "literature-preview-bar",
        "literature-preview-inner",
        "literature-preview-editor-column",
        "literature-preview-header",
        "literature-preview-title",
        "literature-preview-muted",
        "literature-preview-style",
        "literature-preview-chevron",
        "literature-preview-folded",
        "literature-preview-row",
        "literature-preview-citation",
        "literature-preview-line",
        "literature-toast-alert",
        "literature-export-card",
        "literature-export-help",
        "literature-export-link",
        "literature-editor-card",
        "literature-editor-card-folded",
        "literature-editor-flash",
        "literature-editor-indent",
        "literature-editor-faint",
        "literature-editor-muted",
        "literature-editor-quiet",
        "literature-editor-savebar-fixed",
        "literature-editor-span-3",
        "literature-editor-span-4",
        "literature-editor-span-5",
        "literature-editor-span-6",
        "literature-editor-span-7",
        "literature-editor-span-8",
        "literature-editor-span-12",
        "literature-editor-tile",
        "literature-editor-tile-icon",
        "literature-preview-card",
        "literature-find-result",
        "literature-find-failed",
        "literature-find-added",
        "literature-find-citation",
        "literature-refill-row",
        "literature-refill-rows",
        "literature-refill-was",
    }
)
STYLESHEET = APP_TEMPLATES_DIR.parent / "tailwind" / "index.css"
OWN_CLASS_RE = re.compile(r"literature-[a-z0-9-]+")
ANY_CLASS_ATTR_RE = re.compile(r'\bclass="([^"]*)"')

CLASS_ATTR_RE = re.compile(r'(?<!:)\bclass="([^"]*)"')
TEMPLATE_EXPR_RE = re.compile(r"\{\{.*?\}\}|\{%.*?%\}", re.DOTALL)


def extract_class_tokens(source: str) -> list[str]:
    """Return every token inside a literal ``class="..."`` attribute in ``source``.

    Cotton's bound ``:class`` and other component parameters do not match. Template expressions
    are stripped before splitting, so ``{{ page.class }}`` cannot leak words as class names.
    """
    tokens: list[str] = []
    for match in CLASS_ATTR_RE.finditer(source):
        value = TEMPLATE_EXPR_RE.sub(" ", match.group(1))
        tokens.extend(value.split())
    return tokens


def is_allowed_utility_class(token: str) -> bool:
    """Return whether django-mvp's utility-classes.md documents ``token``.

    Arbitrary values and opacity modifiers fail by absence. ``sm:`` and ``2xl:`` are rejected
    outright, so a valid name behind a disallowed prefix cannot slip through.
    """
    if "{{" in token or "{%" in token:
        return False
    if token in OWN_CLASSES:
        return True
    if token.startswith(REJECTED_PREFIXES):
        return False
    for prefix in STATE_PREFIXES:
        if token.startswith(prefix):
            return token[len(prefix) :] in STATE_ALLOWED
    for prefix in RESPONSIVE_PREFIXES:
        if token.startswith(prefix):
            return token[len(prefix) :] in RESPONSIVE_ALLOWED
    return (
        token in RESPONSIVE_ALLOWED
        or token in BASE_ONLY_ALLOWED
        or token in COLOUR_ALLOWED
    )


class TestUtilityClassAllowlist:
    @pytest.mark.parametrize("template_path", TEMPLATE_PATHS, ids=lambda p: p.name)
    def test_every_class_token_is_allowlisted(self, template_path):
        tokens = extract_class_tokens(template_path.read_text())
        disallowed = [
            token
            for token in tokens
            if not is_allowed_utility_class(token)
            and token not in APPROVED_LOOK_ALLOWED.get(template_path.name, ())
        ]
        assert not disallowed, (
            f"{template_path.name}: non-allowlisted class token(s) {disallowed}"
        )

    @pytest.mark.parametrize(
        "token",
        [
            "w-[37px]",
            "text-base-content/60",
            "sm:flex",
            "2xl:hidden",
            "sm:hidden",
            "2xl:block",
        ],
    )
    def test_rejects_arbitrary_values_opacity_modifiers_and_disallowed_prefixes(
        self, token
    ):
        assert not is_allowed_utility_class(token)

    @pytest.mark.parametrize(
        "token",
        [
            "flex",
            "py-4",
            "text-lg",
            "font-semibold",
            "md:flex",
            "lg:grid-cols-6",
            "xl:hidden",
            "text-primary",
            "hover:text-primary",
            "focus-visible:opacity-75",
        ],
    )
    def test_accepts_documented_utilities_and_their_allowed_prefixes(self, token):
        assert is_allowed_utility_class(token)


class TestOwnClasses:
    def test_every_own_class_is_defined_in_the_stylesheet(self):
        defined = set(re.findall(r"\.(literature-[a-z0-9-]+)", STYLESHEET.read_text()))
        assert defined >= OWN_CLASSES, sorted(OWN_CLASSES - defined)

    def test_no_template_uses_a_literature_class_the_guard_does_not_list(self):
        used = {
            f"{path.name}: {token}"
            for path in TEMPLATE_PATHS
            for value in ANY_CLASS_ATTR_RE.findall(path.read_text())
            for token in OWN_CLASS_RE.findall(value)
            if token not in OWN_CLASSES
        }
        assert not used, sorted(used)

    def test_a_literature_class_outside_the_list_is_rejected(self):
        assert not is_allowed_utility_class("literature-unlisted")


# i18n guard.
#
# Every literal string a reader sees in a shipped template must be inside
# {% translate %} or {% blocktranslate %}. Two places a reader can see one:
# a text node between HTML tags, and a component attribute that carries
# content rather than configuration. The second needs the same kind of
# named list the class guard above needs, because ``title="Contributors"``
# is prose and ``size="sm"`` is not, and nothing in the markup distinguishes
# them. READER_FACING_ATTRIBUTES is that list. Add to it when a component
# this app uses grows another content attribute.

#: Attributes whose value is shown to a reader as language. Everything else —
#: ``size``, ``cols``, ``md``, ``gap``, ``muted``, ``name`` — configures a
#: component and is not translated.
READER_FACING_ATTRIBUTES = (
    "title",
    "label",
    "text",
    "heading",
    "message",
    "placeholder",
    "alt",
)

BLOCKTRANSLATE_RE = re.compile(
    r"\{%\s*blocktranslate\b.*?%\}.*?\{%\s*endblocktranslate\s*%\}", re.DOTALL
)
TRANSLATE_TAG_RE = re.compile(r"\{%\s*trans(?:late)?\s+[\"'][^\"']*[\"']\s*%\}")
#: ``{# … #}`` is a SINGLE-LINE comment. Django's own lexer compiles
#: ``({%.*?%}|{{.*?}}|{#.*?#})`` without ``re.DOTALL``, so a ``{#`` whose ``#}``
#: sits on a later line is never tokenised as a comment and the whole block is
#: emitted to the page as literal text. This regex deliberately mirrors that —
#: matching with ``re.DOTALL`` here is what let four multi-line ``{# … #}``
#: blocks ship and render to readers while this guard stayed green, because the
#: guard held the same wrong belief the templates did.
DJANGO_COMMENT_RE = re.compile(r"\{#[^\n]*?#\}")
#: ``{% comment %}…{% endcomment %}`` is the multi-line form and is genuinely
#: never rendered. Stripped before the generic tag regex, which would otherwise
#: remove the two tags and leave their prose behind as residue.
DJANGO_BLOCK_COMMENT_RE = re.compile(
    r"\{%\s*comment\s*%\}.*?\{%\s*endcomment\s*%\}",
    re.DOTALL,
)
DJANGO_TAG_RE = re.compile(r"\{%.*?%\}", re.DOTALL)
DJANGO_VAR_RE = re.compile(r"\{\{.*?\}\}", re.DOTALL)
HTML_TAG_RE = re.compile(r"<[^>]*>", re.DOTALL)
HTML_ENTITY_RE = re.compile(r"&[#a-zA-Z0-9]+;")
LETTER_RE = re.compile(r"[A-Za-z]")
READER_ATTRIBUTE_RE = re.compile(
    r"\b(?:" + "|".join(READER_FACING_ATTRIBUTES) + r")\s*=\s*\"([^\"]*)\"",
)


def reader_visible_residue(source: str) -> str:
    """Return what of ``source`` a reader would see as text, untranslated.

    Comments go first, then translated spans, then other template machinery, then HTML tags and
    entities. A multi-line ``{# … #}`` is not a Django comment, so its prose survives here, as it
    does on the page.
    """
    text = DJANGO_BLOCK_COMMENT_RE.sub(" ", source)
    text = DJANGO_COMMENT_RE.sub(" ", text)
    text = BLOCKTRANSLATE_RE.sub(" ", text)
    text = TRANSLATE_TAG_RE.sub(" ", text)
    text = DJANGO_TAG_RE.sub(" ", text)
    text = DJANGO_VAR_RE.sub(" ", text)
    text = HTML_TAG_RE.sub(" ", text)
    text = HTML_ENTITY_RE.sub(" ", text)
    return text


def unwrapped_reader_attributes(source: str) -> list[str]:
    """Return reader-facing attribute values that still read as language.

    Template machinery is stripped first, so a value built from ``{% translate %}`` or a variable
    leaves nothing behind.
    """
    text = BLOCKTRANSLATE_RE.sub(" ", source)
    text = TRANSLATE_TAG_RE.sub(" ", text)
    text = DJANGO_TAG_RE.sub(" ", text)
    text = DJANGO_VAR_RE.sub(" ", text)
    return [
        value for value in READER_ATTRIBUTE_RE.findall(text) if LETTER_RE.search(value)
    ]


def has_unwrapped_reader_text(source: str) -> bool:
    """Return whether any letter survives :func:`reader_visible_residue`.

    Separators and entities carry no letters, so they pass without being listed.
    """
    return bool(LETTER_RE.search(reader_visible_residue(source)))


class TestI18nGuard:
    @pytest.mark.parametrize("template_path", TEMPLATE_PATHS, ids=lambda p: p.name)
    def test_no_unwrapped_reader_text(self, template_path):
        source = template_path.read_text()
        residue = reader_visible_residue(source)
        assert not has_unwrapped_reader_text(source), (
            f"{template_path.name}: literal reader-facing text outside "
            f"{{% translate %}}/{{% blocktranslate %}}: {residue!r}"
        )

    def test_detects_a_bare_literal_reader_string(self):
        assert has_unwrapped_reader_text("<c-text>Showing results</c-text>")

    def test_accepts_the_same_string_wrapped_in_translate(self):
        assert not has_unwrapped_reader_text(
            '<c-text>{% translate "Showing results" %}</c-text>'
        )

    def test_ignores_prose_inside_a_template_comment(self):
        assert not has_unwrapped_reader_text(
            "{# a note to the next reader of this file #}"
        )

    def test_ignores_prose_inside_a_block_comment(self):
        assert not has_unwrapped_reader_text(
            "{% comment %}\n  a note\n  over several lines\n{% endcomment %}"
        )

    def test_detects_prose_in_a_multiline_single_line_comment(self):
        # Django's lexer has no re.DOTALL, so this is not a comment at all: the
        # whole block reaches the page as literal text. Four of these shipped and
        # rendered planning notes and a paragraph about date precision next to
        # the reader's data. The guard missed them because it stripped `{# … #}`
        # with re.DOTALL, believing what the templates believed.
        assert has_unwrapped_reader_text("{# a note\n   spanning two lines #}")

    def test_accepts_the_same_string_wrapped_in_blocktranslate(self):
        assert not has_unwrapped_reader_text(
            "<c-text>{% blocktranslate %}Showing results{% endblocktranslate %}</c-text>"
        )

    def test_accepts_translate_used_inside_an_attribute_value(self):
        assert not has_unwrapped_reader_text(
            '<c-section title="{% translate "Dates" %}">'
        )

    @pytest.mark.parametrize(
        "fragment",
        [
            "{{ group.grouper }}:",
            "{% if not forloop.last %}, {% endif %}",
            "&middot;",
            "&ndash;",
            "   \n   ",
            "",
        ],
    )
    def test_colon_comma_entities_and_whitespace_do_not_trip_it(self, fragment):
        assert not has_unwrapped_reader_text(fragment)

    @pytest.mark.parametrize("template_path", TEMPLATE_PATHS, ids=lambda p: p.name)
    def test_no_unwrapped_reader_facing_attribute(self, template_path):
        found = unwrapped_reader_attributes(template_path.read_text())
        assert not found, (
            f"{template_path.name}: reader-facing attribute value outside "
            f"{{% translate %}}/{{% blocktranslate %}}: {found!r}"
        )

    def test_detects_a_hard_coded_reader_facing_attribute(self):
        assert unwrapped_reader_attributes('<c-section title="Contributors">') == [
            "Contributors"
        ]

    def test_accepts_a_reader_facing_attribute_built_from_translate(self):
        assert (
            unwrapped_reader_attributes(
                '<c-section title="{% translate "Contributors" %}">'
            )
            == []
        )

    def test_accepts_a_reader_facing_attribute_built_from_a_variable(self):
        assert unwrapped_reader_attributes('<c-data-field label="{{ label }}" />') == []

    def test_ignores_configuration_attributes(self):
        assert (
            unwrapped_reader_attributes(
                '<c-text size="sm" muted><c-grid cols="1" md="2" gap="4">'
            )
            == []
        )


# ---------------------------------------------------------------------------
# The import pages themselves.
# ---------------------------------------------------------------------------

#: A RIS record missing its own ``TY`` tag — the format's own documented
#: ``EntryError`` (``literature/importers/ris.py``), reused here from
#: ``tests/test_ui/test_views.py``'s own fixture so the report page under
#: test always carries at least one row.
IMPORT_RIS_FIXTURE = (
    "TY  - JOUR\nAU  - Doe, Jane\nTI  - A Working RIS Reference\nPY  - 2020\nER  -\n"
)


class TestImportFormPage:
    def test_the_form_is_multipart(self, client, db):
        content = client.get(reverse("literature:item-import")).content.decode()
        assert 'enctype="multipart/form-data"' in content

    def test_carries_a_file_control(self, client, db):
        content = client.get(reverse("literature:item-import")).content.decode()
        assert 'type="file"' in content


class TestImportReportPage:
    def _report(self, stage_import):
        return stage_import(
            "import.ris", "ris", content=IMPORT_RIS_FIXTURE, skip_preview="on"
        )

    def test_carries_the_counts(self, stage_import, db):
        response = self._report(stage_import)
        report = response.context["report"]
        summary = re.search(
            r"<p\b[^>]*data-import-summary[^>]*>(.*?)</p>",
            response.content.decode(),
            re.DOTALL,
        ).group(1)
        assert str(report.created) in summary

    def test_carries_a_link_back_to_the_catalogue(self, stage_import, db):
        content = self._report(stage_import).content.decode()
        assert f'href="{reverse("literature:item-list")}"' in content

    def test_carries_no_import_form_of_its_own(self, stage_import, db):
        # The upload form lives on the preview page, not above the results.
        content = self._report(stage_import).content.decode()
        assert 'type="file"' not in content

    def test_carries_a_second_button_leading_to_an_empty_import_form(
        self, stage_import, db
    ):
        content = self._report(stage_import).content.decode()
        assert f'href="{reverse("literature:item-import")}"' in content


class TestImportCounts:
    def preview_of_sample(self, preview_import):
        return preview_import("import.ris", "ris", content=IMPORT_RIS_FIXTURE)

    @pytest.mark.parametrize("outcome", ["created", "flagged", "skipped", "failed"])
    def test_each_count_is_a_button_that_narrows_the_list(
        self, preview_import, db, outcome
    ):
        content = self.preview_of_sample(preview_import).content.decode()
        assert re.search(rf'<button[^>]+data-count="{outcome}"', content)

    def test_the_counts_describe_the_whole_file(self, preview_import, db):
        ItemFactory(title="A Working RIS Reference")
        response = self.preview_of_sample(preview_import)
        report = response.context["report"]
        assert (report.flagged, report.failed) == (1, 0)
        assert 'data-count="flagged"' in response.content.decode()

    def test_an_entry_row_carries_its_outcome_for_the_list_to_filter_on(
        self, preview_import, db
    ):
        content = self.preview_of_sample(preview_import).content.decode()
        assert re.search(r'data-import-row data-outcome="created"', content)


class TestImportPreviewTemplate:
    def _preview(self, preview_import, content=None):
        return preview_import(
            "import.ris", "ris", content=content or IMPORT_RIS_FIXTURE
        )

    def test_carries_no_import_form(self, preview_import, db):
        content = self._preview(preview_import).content.decode()
        assert 'type="file"' not in content

    def test_no_duplicates_alert_when_the_catalogue_holds_none_of_the_entries(
        self, preview_import, db
    ):
        content = self._preview(preview_import).content.decode()
        assert "data-import-duplicates" not in content

    def test_a_duplicates_alert_offers_to_skip_or_add_every_flagged_entry(
        self, preview_import, db
    ):
        ItemFactory(title="A Working RIS Reference")
        response = self._preview(preview_import)
        content = response.content.decode()
        assert response.context["report"].flagged == 1
        for hook in ("data-import-duplicates", "data-skip-all", "data-keep-all"):
            assert hook in content

    def test_a_flagged_entry_carries_a_tick_that_leaves_it_out(
        self, preview_import, db
    ):
        ItemFactory(title="A Working RIS Reference")
        content = self._preview(preview_import).content.decode()
        assert re.search(r'<input[^>]+name="skip"[^>]+value="0"', content)

    def test_a_flagged_entry_links_to_the_reference_the_catalogue_holds(
        self, preview_import, db
    ):
        held = ItemFactory(title="A Working RIS Reference")
        content = self._preview(preview_import).content.decode()
        assert f'href="{held.get_absolute_url()}"' in content

    def test_the_foot_offers_restart_and_confirm(self, preview_import, db):
        content = self._preview(preview_import).content.decode()
        footer = content[content.index("data-import-actions") :]
        assert f'action="{reverse("literature:item-import-restart")}"' in footer
        assert f'action="{reverse("literature:item-import-confirm")}"' in footer

    def test_a_file_the_format_cannot_read_offers_no_confirmation(
        self, preview_import, db
    ):
        # Confirming would create nothing, so the control that would
        # carry it out is not offered. The reader is left with restart and the
        # way back to the catalogue.
        response = preview_import(
            "wrong-format.bib", "bibtex", content=IMPORT_RIS_FIXTURE
        )
        content = response.content.decode()
        assert response.context["report"].created == 0
        assert f'action="{reverse("literature:item-import-confirm")}"' not in content
        assert f'action="{reverse("literature:item-import-restart")}"' in content


class TestImportFormPageFieldErrors:
    def test_a_missing_files_reason_renders_beside_the_file_field(self, client, db):
        content = client.post(
            reverse("literature:item-import"), {"format": "bibtex"}
        ).content.decode()
        assert 'id="id_file_error"' in content

    def test_a_missing_formats_reason_renders_beside_the_format_field(self, client, db):
        upload = SimpleUploadedFile("x.bib", b"@article{x, title={T}}")
        content = client.post(
            reverse("literature:item-import"), {"file": upload}
        ).content.decode()
        assert 'id="id_format_error"' in content


def render_reference(item, **attrs):
    """Render ``<c-literature.item>`` for ``item`` with ``attrs``, as a project would."""
    return render_component(
        RequestFactory().get("/"), "literature.item", item=item, **attrs
    )


@pytest.mark.django_db
class TestReferenceComponent:
    def test_the_title_links_to_the_reference_page(self):
        item = ItemFactory(title="A Linked Reference")

        html = render_reference(item)

        assert f'href="{item.get_absolute_url()}"' in html
        assert "A Linked Reference" in html

    def test_an_item_with_no_title_shows_its_citation_key(self):
        html = render_reference(ItemFactory(title="", citation_key="Untitled2026"))

        assert "Untitled2026" in html

    def test_href_replaces_the_title_link(self):
        item = ItemFactory()

        html = render_reference(item, href="/datasets/7/")

        assert 'href="/datasets/7/"' in html
        assert f'href="{item.get_absolute_url()}"' not in html

    def test_without_links_it_renders_where_the_catalogue_is_not_mounted(
        self, credit, settings
    ):
        settings.ROOT_URLCONF = "tests.urls_core"
        item = ItemFactory(title="Unlinked Reference")
        credit(item, NameRole.AUTHOR, 1)

        html = render_reference(item, link=False)

        assert "Unlinked Reference" in html
        assert "<a " not in html

    def test_the_title_heading_level_follows_the_level_attribute(self):
        html = render_reference(ItemFactory(), level=2)

        assert "<h2" in html

    def test_each_author_links_to_their_contributor_page(self, credit):
        item = ItemFactory()
        (author,) = credit(item, NameRole.AUTHOR, 1)

        html = render_reference(item)

        assert (
            reverse("literature:contributor-detail", kwargs={"pk": author.pk}) in html
        )

    def test_ten_authors_are_named_in_full(self, credit):
        item = ItemFactory()
        authors = credit(item, NameRole.AUTHOR, 10)

        html = render_reference(item)

        assert all(author.family in html for author in authors)
        assert "et al." not in html

    def test_beyond_ten_authors_the_rest_are_et_al(self, credit):
        item = ItemFactory()
        authors = credit(item, NameRole.AUTHOR, 11)

        html = render_reference(item)

        assert authors[9].family in html
        assert authors[10].family not in html
        assert "et al." in html

    def test_with_authors_the_editors_are_left_out(self, credit):
        item = ItemFactory()
        credit(item, NameRole.AUTHOR, 1)
        editor = ItemNameFactory(
            item=item, role=NameRole.EDITOR, name=NameFactory(family="Editorson")
        ).name

        html = render_reference(item)

        assert editor.family not in html

    @pytest.mark.parametrize(("count", "mark"), [(1, "(ed.)"), (2, "(eds.)")])
    def test_without_authors_the_editors_stand_in_marked_as_editors(
        self, credit, count, mark
    ):
        item = ItemFactory()
        editors = credit(item, NameRole.EDITOR, count)

        html = render_reference(item)

        assert all(editor.family in html for editor in editors)
        assert mark in html

    def test_a_journal_article_shows_its_type_year_and_where_it_appeared(self):
        item = ItemFactory(
            type="article-journal",
            container_title="Journal of Tests",
            volume="27",
            issue="3",
            page="379-423",
        )
        ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("1948-07"),
        )

        html = render_reference(item)

        assert str(item.get_type_display()) in html
        assert "1948" in html
        assert "Journal of Tests" in html
        assert "vol. 27" in html
        assert "no. 3" in html
        assert "pp. 379-423" in html

    def test_without_a_container_the_publisher_is_shown(self):
        item = ItemFactory(type="book", container_title="", publisher="Test Press")

        assert "Test Press" in render_reference(item)

    def test_the_doi_links_to_doi_org(self):
        item = ItemFactory()
        ItemIdentifierFactory(
            item=item, type=IdentifierType.DOI, value="10.1000/xyz123"
        )

        html = render_reference(item)

        assert 'href="https://doi.org/10.1000/xyz123"' in html

    def test_a_reference_with_nothing_but_a_title_renders(self):
        html = render_reference(
            ItemFactory(title="Beowulf", container_title="", publisher="")
        )

        assert "Beowulf" in html
        assert "doi.org" not in html

    def test_the_abstract_is_shown_only_when_asked_for(self):
        item = ItemFactory(abstract="A short abstract of the work.")

        assert "A short abstract" not in render_reference(item)
        assert "A short abstract" in render_reference(item, abstract=True)

    def test_the_default_slot_renders_under_the_reference(self):
        html = render_reference(ItemFactory(), slot="Extra line for the host")

        assert "Extra line for the host" in html

    def test_a_prefetched_item_renders_without_querying(
        self, credit, django_assert_num_queries
    ):
        item = ItemFactory()
        credit(item, NameRole.AUTHOR, 3)
        ItemDateFactory(
            item=item,
            date_type=DateType.ISSUED,
            begin=PartialDate.fromisoformat("2020"),
        )
        ItemIdentifierFactory(
            item=item, type=IdentifierType.DOI, value="10.1000/xyz123"
        )
        prefetched = Item.objects.prefetch_related(
            "item_names__name", "item_dates", "item_identifiers"
        ).get(pk=item.pk)

        with django_assert_num_queries(0):
            render_reference(prefetched)


def render_card(item, **attrs):
    """Render ``<c-literature.item-card>`` for ``item`` with ``attrs``."""
    return render_component(
        RequestFactory().get("/"), "literature.item-card", item=item, **attrs
    )


@pytest.mark.django_db
class TestReferenceCardComponent:
    def test_the_whole_card_opens_the_reference(self):
        item = ItemFactory(title="A Card Title")
        html = render_card(item)
        assert f'href="{item.get_absolute_url()}"' in html
        assert "A Card Title" in html

    def test_an_item_with_no_title_shows_its_citation_key(self):
        html = render_card(ItemFactory(title="", citation_key="Untitled2026"))
        assert "Untitled2026" in html

    def test_a_credited_name_links_to_the_contributor_and_reads_given_name_first(self):
        item_name = ItemNameFactory(
            name=NameFactory(family="Vaswani", given="Ashish"), role=NameRole.AUTHOR
        )
        html = render_card(item_name.item)
        url = reverse("literature:contributor-detail", kwargs={"pk": item_name.name.pk})
        assert f'href="{url}"' in html
        assert "Ashish Vaswani" in html

    def test_editors_are_named_when_there_are_no_authors(self):
        item_name = ItemNameFactory(
            name=NameFactory(family="Editorial"), role=NameRole.EDITOR
        )
        assert "Editorial" in render_card(item_name.item)

    def test_only_the_highlighted_name_is_bold(self):
        item = ItemFactory()
        mine = ItemNameFactory(
            item=item, name=NameFactory(family="Mine"), role=NameRole.AUTHOR
        ).name
        ItemNameFactory(
            item=item, name=NameFactory(family="Other"), role=NameRole.AUTHOR
        )
        html = render_card(item, highlight=[mine.pk])
        assert html.count('data-highlighted="yes"') == 1

    def test_a_highlighted_name_past_the_sixth_is_still_named_with_its_place(self):
        item = ItemFactory()
        names = [
            ItemNameFactory(
                item=item,
                name=NameFactory(family=f"Family{n:02}"),
                role=NameRole.AUTHOR,
            ).name
            for n in range(9)
        ]
        html = render_card(item, highlight=[names[7].pk])
        assert "Family07" in html
        assert "Family08" not in html

    def test_the_names_after_the_sixth_are_counted_not_listed(self):
        item = ItemFactory()
        for n in range(9):
            ItemNameFactory(
                item=item,
                name=NameFactory(family=f"Family{n:02}"),
                role=NameRole.AUTHOR,
            )
        html = render_card(item)
        assert "Family05" in html
        assert "Family06" not in html

    def test_roles_are_shown_as_given(self):
        html = render_card(ItemFactory(), roles=["Editor"])
        assert "Editor" in html

    def test_a_doi_links_out(self):
        item = ItemIdentifierFactory(type=IdentifierType.DOI, value="10.1000/x").item
        assert f'href="{item.doi_url}"' in render_card(item)

    def test_a_reference_with_no_year_shows_its_status(self):
        html = render_card(ItemFactory(status="in press"))
        assert "in press" in html

    def test_a_long_abstract_is_cut_to_a_snippet(self):
        item = ItemFactory(abstract=" ".join(f"word{n}" for n in range(80)))
        html = render_card(item)
        assert "word0" in html
        assert "word79" not in html

    def test_the_abstract_can_be_left_out(self):
        item = ItemFactory(abstract="Sediment cores record the drainage history.")
        assert "Sediment" not in render_card(item, abstract=False)


def render_preview_card(item, style="apa", **attrs):
    """Render ``<c-literature.preview-card>`` for a stored ``item`` with ``attrs``.

    It is given what the reference page gives it: the citation, the style, the styles on
    offer and the two addresses.
    """
    return render_component(
        RequestFactory().get("/"),
        "literature.preview-card",
        citation=CitationFormatter().format(to_csl_json(item), style, "en-US"),
        style=style,
        styles=STYLES,
        citation_url=reverse("literature:item-citation", args=[item.pk]),
        style_url=reverse("literature:citation-style"),
        **attrs,
    )


@pytest.mark.django_db
class TestPreviewCardComponent:
    @pytest.fixture
    def stored(self):
        item = ItemFactory(type="book", title="Deep Time")
        ItemNameFactory(
            item=item, name=NameFactory(family="Rowe"), role=NameRole.AUTHOR
        )
        ItemDateFactory(item=item, date_type=DateType.ISSUED, begin="2020")
        return item

    def test_given_rail_it_draws_the_card_and_no_bar(self, stored):
        html = render_preview_card(stored, rail=True)

        assert 'class="literature-preview-card"' in html
        assert "literature-preview-bar " not in html

    def test_without_rail_it_draws_the_bar_and_no_card(self, stored):
        html = render_preview_card(stored)

        assert 'class="literature-preview-bar ' in html
        assert "literature-preview-card" not in html

    def test_the_card_carries_the_entry_in_the_readers_style(self, stored):
        citation = CitationFormatter().format(to_csl_json(stored), "apa", "en-US")

        html = render_preview_card(stored, rail=True)

        assert citation.html in html
        assert 'data-style="apa"' in html

    def test_the_card_carries_the_copy_buttons_and_the_in_text_form(self, stored):
        citation = CitationFormatter().format(to_csl_json(stored), "apa", "en-US")

        html = render_preview_card(stored, rail=True)

        assert "data-literature-copy-entry" in html
        assert "data-literature-copy-in-text" in html
        assert citation.in_text_html in html

    def test_the_card_offers_every_style_with_the_chosen_one_selected(self, stored):
        html = render_preview_card(stored, style="ieee", rail=True)

        for value, _label in STYLES:
            assert f'<option value="{value}"' in html
        assert '<option value="ieee" selected' in html

    def test_the_card_carries_the_addresses_the_script_asks(self, stored):
        html = render_preview_card(stored, rail=True)

        citation_url = reverse("literature:item-citation", args=[stored.pk])
        assert f'data-citation-url="{citation_url}"' in html
        assert f'data-style-url="{reverse("literature:citation-style")}"' in html


class TestImportRowsComponent:
    @staticmethod
    def preview(preview_import, content):
        return preview_import("rows.ris", "ris", content=content).content.decode()

    def test_a_failed_entrys_reason_is_shown_as_text_not_markup(
        self, preview_import, db
    ):
        content = self.preview(
            preview_import,
            "TY  - JOUR\nTI  - <script>alert(1)</script>\nER  -\nAU  - x\n",
        )
        assert "<script>alert(1)</script>" not in content

    def test_a_failed_entry_gives_its_reason(self, preview_import, db):
        response = preview_import("wrong.bib", "bibtex", content=IMPORT_RIS_FIXTURE)
        (row,) = response.context["report"].rows
        assert row.reason
        assert html.escape(row.reason, quote=False) in response.content.decode()

    def test_an_added_entry_links_to_the_reference_made_and_a_failed_one_does_not(
        self, stage_import, db
    ):
        response = stage_import(
            "mixed.ris",
            "ris",
            content=IMPORT_RIS_FIXTURE + "TY  - BOOK\nER  -\n",
            skip_preview="on",
        )
        rows = response.context["report"].rows
        content = response.content.decode()
        created = next(row for row in rows if row.item_url)
        assert f'href="{created.item_url}"' in content
        assert all(not row.item_url for row in rows if row.outcome != Outcome.CREATED)

    def test_each_row_carries_a_badge_for_its_outcome(self, stage_import, db):
        content = stage_import(
            "one.ris", "ris", content=IMPORT_RIS_FIXTURE, skip_preview="on"
        ).content.decode()
        assert content.count("data-row-badge") == 1


def render_published(component, **attrs):
    """Render the published component ``component`` as a project's own page would."""
    return render_component(RequestFactory().get("/"), component, **attrs)


class TestTypeBadgeComponent:
    @pytest.mark.parametrize("item_type", ["dataset", "book"])
    @pytest.mark.parametrize("prominent", [False, True], ids=["compact", "prominent"])
    def test_carries_its_familys_colour_and_icon(self, item_type, prominent):
        markup = render_published(
            "literature.type-badge", type=item_type, label="Label", prominent=prominent
        )
        assert f"badge-{kinds.variant(item_type)}" in re.findall(
            r"badge-[\w-]+", markup
        )
        icon_class = re.search(
            r'class="([^"]+)"', easy_icons.icon(kinds.icon(item_type))
        )
        assert f'class="{icon_class.group(1)}"' in markup

    def test_the_two_families_differ_in_colour_and_in_icon(self):
        dataset = render_published("literature.type-badge", type="dataset", label="A")
        book = render_published("literature.type-badge", type="book", label="A")
        assert kinds.variant("dataset") != kinds.variant("book")
        assert f"badge-{kinds.variant('book')}" not in dataset
        assert f"badge-{kinds.variant('dataset')}" not in book


class TestCopyButtonComponent:
    def test_copies_the_value_it_is_given(self):
        markup = render_published(
            "literature.copy-button", value="10.5555/abc", label="Copy", copied="Done"
        )
        assert 'data-copy-value="10.5555/abc"' in markup
        assert "data-copy-address" not in markup
        assert 'data-copied="Done"' in markup
        assert 'aria-label="Copy"' in markup

    def test_with_no_value_it_copies_the_pages_own_address(self):
        markup = render_published("literature.copy-button", label="Copy", copied="Done")
        assert "data-copy-address" in markup
        assert "data-copy-value" not in markup


class TestDetailActionsComponent:
    def test_with_no_addresses_it_draws_only_the_copy_link_button(self):
        markup = render_published("literature.detail-actions")
        assert "data-literature-copy-link" in markup
        assert "data-copy-address" in markup
        for left_out in (
            "data-literature-read-online",
            "data-literature-edit",
            "data-literature-delete",
        ):
            assert left_out not in markup

    def test_an_address_draws_its_button_pointing_there(self):
        markup = render_published(
            "literature.detail-actions",
            read_url="https://example.org/read",
            edit_url="/edit/",
            delete_url="/delete/",
        )
        assert 'href="https://example.org/read"' in markup
        assert 'href="/edit/"' in markup
        assert 'href="/delete/"' in markup

    def test_the_compact_row_leaves_read_online_to_the_find_it_card(self):
        markup = render_published(
            "literature.detail-actions",
            read_url="https://example.org/read",
            edit_url="/edit/",
            compact=True,
        )
        assert "data-literature-read-online" not in markup
        assert 'href="/edit/"' in markup
        assert "data-literature-copy-link" in markup


class TestCompleteRecordComponent:
    def test_draws_one_button_per_prompt_opening_the_editor_on_its_field(self):
        markup = render_published(
            "literature.complete-record",
            prompts=[
                {"label": "DOI", "anchor": "field-doi"},
                {"label": "Pages", "anchor": "field-page"},
            ],
            edit_url="/edit/",
            type_label="Book",
        )
        assert "data-literature-complete-record" in markup
        assert markup.count("data-literature-complete-item") == 2
        assert 'href="/edit/#field-doi"' in markup
        assert 'href="/edit/#field-page"' in markup

    def test_names_the_type_in_lower_case(self):
        markup = render_published(
            "literature.complete-record",
            prompts=[{"label": "DOI", "anchor": "field-doi"}],
            edit_url="/edit/",
            type_label="Journal Article",
        )
        assert "journal article" in markup


class TestAbstractFoldComponent:
    @pytest.mark.parametrize(("long", "state"), [(True, "true"), (False, "false")])
    def test_starts_folded_only_when_told_the_abstract_is_long(self, long, state):
        markup = render_published("literature.abstract-fold", body="Words.", long=long)
        assert f"long: {state}" in markup
        assert "data-literature-abstract" in markup

    def test_sets_the_body_it_is_given(self):
        markup = render_published("literature.abstract-fold", body="The whole text.")
        assert "The whole text." in markup
        assert "long: false" in markup

    def test_escapes_the_body(self):
        markup = render_published(
            "literature.abstract-fold", body="<script>alert(1)</script>"
        )
        assert "<script>alert(1)</script>" not in markup
