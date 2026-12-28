"""Test-only pages that draw the reference picker, for the browser tests.

The package draws a picker only where a project's own form puts one, so the picker's
behaviour in a browser is tested on these pages. They are wired in ``tests/urls.py`` and
are not part of the package.
"""

from django import forms
from django.http import HttpResponse, JsonResponse
from django.template import RequestContext, Template
from django.urls import reverse
from django.utils.safestring import mark_safe
from django_tomselect.app_settings import Const, TomSelectConfig

from literature.ui.picker import ReferenceField

PAGE = Template(
    """<!doctype html>
<html><head><meta charset="utf-8">{{ media }}</head>
<body>
<form method="post" action="{{ action }}" data-picker-form>
  {% csrf_token %}
  {{ body }}
  <button type="submit" data-picker-submit>Send</button>
</form>
{{ script }}
</body></html>
"""
)


def page(request, action, body, media, script=""):
    """Return the page that holds *body* as a form posting to *action*."""
    context = RequestContext(
        request,
        {
            "action": action,
            "body": mark_safe(body),  # noqa: S308 - markup built in this module
            "media": media,
            "script": mark_safe(script),  # noqa: S308 - markup built in this module
        },
    )
    return HttpResponse(PAGE.render(context))


class OpenPickerForm(forms.Form):
    """One picker with nothing restricting it."""

    reference = ReferenceField(required=False)


class RestrictedPickersForm(forms.Form):
    """Two pickers on one page, one limited to books and one to articles."""

    book = ReferenceField(
        required=False, config=TomSelectConfig(filter_by=Const("book", "type"))
    )
    article = ReferenceField(
        required=False, config=TomSelectConfig(filter_by=Const("article", "type"))
    )


class RowForm(forms.Form):
    """One row of the formset: a picker."""

    reference = ReferenceField(required=False)


RowFormSet = forms.formset_factory(RowForm, extra=1)

#: Adds a row the way a project's own script does: clone the empty form with the
#: next index and put it in the list, leaving it to django-tomselect to pick the new
#: control up.
ADD_ROW_SCRIPT = """<script>
document.querySelector("[data-add-row]").addEventListener("click", () => {
  const total = document.querySelector("[name=form-TOTAL_FORMS]");
  const index = Number(total.value);
  const row = document.createElement("div");
  row.setAttribute("data-row", "");
  row.innerHTML = document.querySelector("#empty-row").innerHTML
    .replaceAll("__prefix__", String(index));
  document.querySelector("[data-rows]").appendChild(row);
  total.value = index + 1;
});
</script>"""


def open_picker(request):
    """Draw one unrestricted picker, and answer a post with the pk it holds."""
    if request.method == "POST":
        form = OpenPickerForm(request.POST)
        form.is_valid()
        return JsonResponse({"reference": form.cleaned_data["reference"].pk})
    form = OpenPickerForm()
    return page(request, reverse("picker-open"), str(form["reference"]), form.media)


def restricted_pickers(request):
    """Draw two restricted pickers, and answer a post with the pks they hold."""
    if request.method == "POST":
        form = RestrictedPickersForm(request.POST)
        form.is_valid()
        return JsonResponse({name: form.data.get(name) for name in form.fields})
    form = RestrictedPickersForm()
    body = str(form["book"]) + str(form["article"])
    return page(request, reverse("picker-restricted"), body, form.media)


def formset_pickers(request):
    """Draw a formset of pickers with a button that adds a row, and answer a post."""
    if request.method == "POST":
        formset = RowFormSet(request.POST)
        formset.is_valid()
        return JsonResponse(
            {"values": [row.cleaned_data["reference"].pk for row in formset]}
        )
    formset = RowFormSet()
    body = (
        str(formset.management_form)
        + "<div data-rows>"
        + "".join(f"<div data-row>{row['reference']}</div>" for row in formset)
        + "</div>"
        + f'<template id="empty-row">{formset.empty_form["reference"]}</template>'
        + '<button type="button" data-add-row>Add</button>'
    )
    return page(request, reverse("picker-formset"), body, formset.media, ADD_ROW_SCRIPT)
