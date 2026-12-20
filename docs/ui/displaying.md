# Displaying references

The `literature.item` component shows a reference on one of your project's own pages, such as the publications
related to a dataset. It is the same component the catalogue's own card list uses. You pass it one
`Item` and it shows:

- the title,
- the authors, or the editors marked "(ed.)" or "(eds.)" when the reference has no authors,
- the item type, the year it was issued, and the journal or book it appeared in with its volume,
  issue and pages, or its publisher when it appeared in neither,
- its DOI, as a link to `https://doi.org/`.

Up to ten names are listed, and any after the tenth are shortened to "et al.". A part the reference
does not hold is left out, so a reference with only a title shows only its title.

## Set up the component

The component belongs to the web interface, so the project needs `literature.ui` in `INSTALLED_APPS`
and django-cotton set up, as described in [Installing the web interface](installation.md). Mounting
the catalogue's URLs is optional. Without them, turn the links off, as described below.

## Show one reference

```html
<c-literature.item :item="reference" />
```

The title links to the reference's page in the catalogue, and each name links to that
contributor's page. The component draws no card or border of its own, so it fits into whatever
holds it: a card, a list row or a table cell.

## Show a list of references

Prefetch what the component reads, so the page costs the same number of queries however many
references it lists. Load each credit with its name joined in, rather than prefetching
`item_names__name`: that prefetch lists every name's id in one condition, which SQLite refuses
once the list holds around a thousand authors.

```python
from django.db.models import Prefetch

from literature.models import ItemName

references = dataset.related_literature.prefetch_related(
    Prefetch("item_names", queryset=ItemName.objects.select_related("name")),
    "item_dates",
    "item_identifiers",
)
```

```html
<c-list>
  {% for reference in references %}
    <c-list.row>
      <c-literature.item :item="reference" class="list-col-grow" />
    </c-list.row>
  {% endfor %}
</c-list>
```

Without the prefetch the component still renders, with a few queries per reference.

## Change what the component shows

| Attribute | Default | What it does |
|---|---|---|
| `item` | | The `literature.models.Item` to show. Required. |
| `level` | `3` | The heading level of the title. Set it to fit your page's outline, for example `level="4"` under an `h3` section. |
| `href` | the reference's catalogue page | Where the title links to, for example your own page about the reference. |
| `link` | `True` | Whether the title and names are links. Pass `:link="False"` when the catalogue's URLs are not mounted, because the reference's catalogue page cannot be found there. |
| `abstract` | `False` | Show the first thirty words of the abstract under the reference. |
| `class` | | Extra classes on the component's outer element. |

Anything you put between the opening and closing tags is shown under the reference:

```html
<c-literature.item :item="reference">
  <c-mvp.text size="sm" muted tight>{% translate "Cited in chapter 3" %}</c-mvp.text>
</c-literature.item>
```

## Show a reference as a card

`<c-literature.item-card>` is the card every list of references in the catalogue draws: the year and
a type badge at the side, the citation key, the title in a reading face, the names, where it appeared,
the first two lines of the abstract and a link to the DOI. The whole card opens the reference.

```html
<c-literature.item-card :item="reference" />
```

| Prop | Default | What it does |
|---|---|---|
| `item` | | The `Item` to show. Prefetch `item_names` with each name selected, `item_dates` and `item_identifiers` on a list, as above. |
| `highlight` | none | Primary keys of the names to set in bold, as a contributor's page sets that contributor, even when the name is past the sixth. |
| `roles` | none | Labels of the roles the highlighted contributor held, shown as badges. |
| `abstract` | `True` | Show the first two lines of the abstract. |

## Change the catalogue's own card

The catalogue's card list draws each reference with `<c-literature.item-card>`, through the template
`literature/ui/item_list_item.html`. To change it, for example to list every contributor role on the
card, put a template with the same path in your project's template directory. Django finds yours
first.

The catalogue's card list wraps the component in a card, with the abstract and the citation key.
That card is `literature/ui/item_list_item.html`. To change it, for example to list every
contributor role on the card, put a template with the same path in your project's template
directory. Django finds yours first.

## Put the find box on your own page

`<c-literature.find-box>` draws the box that finds a reference from a pasted identifier, link or
entry, and the list of what was found. `<c-literature.find-result>` draws one answer in that list.
Neither takes an attribute: both read the state of the Alpine component `literatureEditor`, which
`literature/item-form.js` provides, so they work only inside it. The add page draws them for anyone
holding the add permission:

```html
{% if perms.literature.add_item %}<c-literature.find-box />{% endif %}
```

`c-literature.find-box` holds the textarea, the Find button, the examples to try and, below the box,
the polite live region the results are announced in, each result in a card of its own. It reads `query`, `finding`, `entries` and the counts `foundCount`, `addableCount`
and `severalFound`, and calls `find()`, `queryKey()` and `addAll()`. It draws
`<c-literature.find-result />` once for each `entry`. `c-literature.find-result` reads the entry's
`status` (`looking`, `found`, `adding`, `added` or `failed`), `typeLabel`, `source`, `citationHtml`,
`duplicates`, `message`, `typed` and `url`, and calls `quickAdd()`, `review()` and `remove()`. The citation
is the server's escaped markup; every other value is set as text.

The page needs the `lookup_split_url` and `lookup_url` keys in its `editor_config`, which the
catalogue's views supply, and the routes `literature:item-lookup-split` and `literature:item-lookup`
behind them. To change the look, provide a template of the same name earlier on the template search
path.

## Put the DOI check on your own page

`<c-literature.refill-button>` draws the "Check against the DOI" button, and
`<c-literature.refill-dialog>` draws the dialog that lists what the DOI registry holds that the form
does not. Neither takes an attribute: both read the state of the Alpine component `literatureEditor`,
so they work only inside it. The edit page draws the button as the aside of the "Links and identifiers"
section and the dialog after the editor's other dialogs, only when it edits a stored reference:

```html
<c-literature.editor-section id="sec-find" title="Links and identifiers" centered>
  {% if item %}<c-slot name="aside"><c-literature.refill-button /></c-slot>{% endif %}
  ...
</c-literature.editor-section>
...
{% if item %}<c-literature.refill-dialog />{% endif %}
```

The button shows while `refillDoi` is true: the form holds a DOI row that the editor's own identifier
check accepts, so it appears and disappears as a person types. Pressing it calls `refillFromDoi()`,
which posts the form's state to the `refill_url` key of the page's `editor_config` (the route
`literature:item-lookup-refill`) and opens the dialog. The dialog's polite live region shows a busy
note, the failure sentence the server gave, "Everything matches", or the rows as one list. Each row is ticked as the server gave it: a field the form leaves empty is ticked and a
value that conflicts is not. Apply calls `applyRefill()`, which puts only the ticked rows into the
form, replaces a role's contributor rows with the registry's for that role, leaves the other roles
alone and marks the form unsaved. It stores nothing: the person saves as usual.

## Show the citation bar on your own page

Three components draw the bar the catalogue's reference pages and its editor end with. Use them on a page of your own
that shows one reference.

```html
{% load static %}
{% block app.footer %}
  <c-literature.preview-bar :citation="citation"
                            :style="style"
                            :styles="styles"
                            :citation-url="citation_url"
                            :style-url="style_url" />
  <c-literature.toasts />
{% endblock app.footer %}
{% block extra_js %}
  {{ block.super }}
  <script src="{% static 'literature/citation.js' %}"></script>
{% endblock extra_js %}
```

`c-literature.preview-bar` takes:

| Attribute | What to pass |
| --- | --- |
| `citation` | The reference drawn in the reader's style, or nothing when the style cannot draw it. |
| `style` | The identifier of the style it is drawn in. |
| `styles` | The styles to offer, as `(identifier, label)` pairs. |
| `citation_url` | The address that answers the reference in a style, as JSON, when asked with `?style=`. |
| `style_url` | The address a chosen style is posted to, to be remembered for a signed-in reader. |
| `draft` | Set it for a form that draws a reference not yet saved: the bar then waits until the form shows, and draws what the form sends. |
| `draft_url` | With `draft`, the address the unsaved reference is posted to as `{"style", "csl"}`; it answers as `citation_url` does. The catalogue's is `literature:item-citation-draft`. |
| `cancel_url`, `save_label` | With `draft`, draw Cancel and Save under the preview on a phone. |

Put it in the page's `app.footer` block so it rests on the bottom edge. Whether it is folded is remembered in the browser. `c-literature.toasts` takes no
attributes and draws the confirmations that copying sends; keep it beside the bar. `c-literature.preview-card` draws the same preview as a card instead of a bar, for a page that wants it in a side column; the editor does so when its view sets `preview_position = "rail"`, and it takes the same attributes plus `rail`. Both need
`literature/citation.js` on the page.

To fill the attributes, use the catalogue's own two addresses, `literature:item-citation` and
`literature:citation-style`, and the helpers in `literature.ui.citations`: `STYLES` lists the seven
styles and `CitationFormatter().format(csl_json, style, language)` draws one. `CitationPreferences.style_for(user)`
in `literature.ui.preferences` returns the style a reader has chosen. How the bar behaves is described
in [The catalogue](catalogue.md#cite-a-reference).

