# RIS

What this package makes of a `.ris` file: which reference type becomes which CSL item
type, and which tag becomes which CSL variable, contributor role, date or identifier. One
format reads EndNote, Web of Science and Scopus alike — there is no producer detection, so
every row below is resolved from the tag itself, never from which tool wrote the file.

This page is generated from the mapping tables themselves, so it cannot describe something
the importer does not do. A tag with no row here is not discarded: it is kept with the
record under `custom["ris"]`, where it can be read back afterwards.

## Reference types

| RIS `TY` | CSL item type |
| --- | --- |
| `ABST` | `article-journal` |
| `ADVS` | `motion_picture` |
| `AGGR` | `dataset` |
| `ANCIENT` | `classic` |
| `ART` | `graphic` |
| `BILL` | `bill` |
| `BLOG` | `post-weblog` |
| `BOOK` | `book` |
| `CASE` | `legal_case` |
| `CHAP` | `chapter` |
| `CHART` | `graphic` |
| `CLSWK` | `classic` |
| `COMP` | `software` |
| `CONF` | `paper-conference` |
| `CPAPER` | `paper-conference` |
| `CTLG` | `document` |
| `DATA` | `dataset` |
| `DBASE` | `dataset` |
| `DICT` | `entry-dictionary` |
| `EBOOK` | `book` |
| `ECHAP` | `chapter` |
| `EDBOOK` | `book` |
| `EJOUR` | `article-journal` |
| `ELEC` | `webpage` |
| `ENCYC` | `entry-encyclopedia` |
| `FIGURE` | `figure` |
| `GEN` | `document` |
| `GOVDOC` | `legislation` |
| `GRANT` | `document` |
| `GRNT` | `document` |
| `HEAR` | `hearing` |
| `ICOMM` | `personal_communication` |
| `INPR` | `article-journal` |
| `JFULL` | `periodical` |
| `JOUR` | `article-journal` |
| `LEGAL` | `legislation` |
| `MANSCPT` | `manuscript` |
| `MAP` | `map` |
| `MGZN` | `article-magazine` |
| `MPCT` | `motion_picture` |
| `MULTI` | `webpage` |
| `MUSIC` | `musical_score` |
| `NEWS` | `article-newspaper` |
| `PAMP` | `pamphlet` |
| `PAT` | `patent` |
| `PCOMM` | `personal_communication` |
| `RPRT` | `report` |
| `SER` | `periodical` |
| `SLIDE` | `graphic` |
| `SOUND` | `song` |
| `STAND` | `standard` |
| `STAT` | `legislation` |
| `THES` | `thesis` |
| `UNBILL` | `bill` |
| `UNPB` | `manuscript` |
| `UNPD` | `manuscript` |
| `VIDEO` | `motion_picture` |

A reference type with no row above becomes `document` rather than failing the entry.

## Tags

| RIS tag | CSL variable |
| --- | --- |
| `AB` | `abstract` |
| `CY` | `publisher-place` |
| `DB` | `source` |
| `ET` | `edition` |
| `IS` | `issue` |
| `J2` | `container-title-short` |
| `LA` | `language` |
| `M3` | `genre` |
| `PB` | `publisher` |
| `ST` | `title-short` |
| `TI` | `title` |
| `VL` | `volume` |

`KW`, `T2`, `C3`, `SP` and `EP` map to a CSL variable by something other
than the tag alone, so they carry no single row above:

- `KW` is `keyword`. An entry repeats it once per keyword, and the values
  are joined with a comma and a space, in the file's order.

- `T2` is `collection-title` on `BOOK`, `CLSWK`, `COMP`, `EDBOOK`, `ELEC`, `MAP`, `MULTI`, `RPRT`, `UNPB` — types that are already their own container — and `container-title` everywhere else.
- `C3` is `container-title` on `CONF`, `CPAPER` when the entry has no `T2`: a conference paper names its proceedings there. Anywhere else it is kept under `custom["ris"]`.
- `SP` is `number-of-pages` on `BOOK`, `EBOOK`, `EDBOOK`, `THES` — a whole work rather than something with a locator inside a container — and `page` everywhere else.
- `EP` is joined to `SP` as `SP-EP` in `page`, except on `BOOK`, `EBOOK`, `EDBOOK`, `THES`, and when `SP` already holds a range or equals `EP`. In those cases,
  and when the entry has no `SP`, `EP` is kept under `custom["ris"]`.

## Original specification tags

The original RIS specification names some tags differently from the 2011
revision. They are read when the entry has no tag of the 2011 revision for
the same thing:

| Original tag | Used when the entry has no | CSL variable |
| --- | --- | --- |
| `A1` | `AU` | the role `AU` gives on the reference type |
| `T1` | `TI` | `title` |
| `JF` | `T2` | the variable `T2` gives on the reference type |
| `N2` | `AB` | `abstract` |

Where an entry carries both, the 2011 tag is used and the original is kept
under `custom["ris"]`. A minted citation key uses the first `A1` and the `T1`
title when there is no `AU` or `TI`. `JO` is not read: several producers
write the full journal name there,
against the specification.

## Contributors

Contributor role is resolved from the tag and the entry's reference type together, since
no RIS specification fixes one tag to one role across every kind of entry:

| RIS tag | CSL role | Reference types |
| --- | --- | --- |
| `AU` | `editor` | `EDBOOK` |
| `AU` | `author` | everywhere else |
| `ED` | `editor` | all — Web of Science's own editor tag, used in place of `A2` |
| `A2` | `editor` | `ANCIENT`, `BLOG`, `CHAP`, `CONF`, `CPAPER`, `DICT`, `EBOOK`, `ECHAP`, `ENCYC`, `JOUR`, `MUSIC`, `SER` |
| `A2` | `collection-editor` | `BOOK`, `CLSWK`, `COMP`, `EDBOOK`, `ELEC`, `MAP`, `MULTI`, `RPRT`, `UNPB` |
| `A3` | `editor` | `BOOK` |
| `A3` | `collection-editor` | `ADVS`, `CHAP`, `CONF`, `EBOOK`, `MUSIC`, `SER`, `SLIDE`, `SOUND`, `VIDEO` |
| `A4` | `translator` | `ANCIENT`, `BOOK`, `CHAP`, `CLSWK`, `CTLG`, `DICT`, `EDBOOK`, `ENCYC`, `PAMP` |

A tag with no row for a given reference type is left unmapped there rather than guessed
at, and its value is kept under `custom.ris` like any other unmapped tag rather than
dropped — an `A2` on a thesis names somebody, whatever CSL has no role for.

## Dates

| RIS tag | CSL variable |
| --- | --- |
| `PY` | `issued` (anchor) |
| `DA` | refines `issued`'s precision, when its year agrees with `PY`'s |
| `Y1` | `issued`, only when `PY` is absent |
| `Y2` | `accessed` |

`PY` anchors the year; where `DA` also parses and agrees with it, `DA`'s extra precision
(month, or month and day) is kept. A `DA` whose year disagrees is left alone, and a `DA`
stating no year at all — Web of Science's own shape, `SEP 22` or `DEC` — is spliced onto
`PY`'s year instead, unless it is a month range, which is discarded rather than guessed at.
Without `PY`, `Y1` supplies the issued date at whatever precision it states. Where neither
resolves to a structured date but one carries text, that text is kept as a literal fallback
rather than discarded, `PY`'s own text taking precedence over `Y1`'s.

Every date tag is read year first, `YYYY/MM/DD`, as the format specifies. A value whose
last number has four digits and whose first has one or two, such as `1/26/2023`, is read
as month/day/year, the form several exports write. A zero month or day counts as unstated.
Numbers that make no calendar date in the form they are read in, such as `26/1/2023` or
`2023/13/01`, are not a structured date: a `DA` is ignored, and any other tag's text is kept
as the literal fallback.

## Identifiers

| RIS tag | CSL key |
| --- | --- |
| `DO` | `DOI` |
| `UR` | `URL` |
| `SN` | `ISSN` or `ISBN`, resolved by the value's own shape |

`SN` is not disambiguated by the format itself. Its value is checked against the ISSN and
then the ISBN shape and stored under whichever matches, except on `PAT`, `RPRT`, where it is a report or patent number and not an identifier at all. `SN`'s three
producer encodings — Web of Science repeating the tag, Scopus annotating a value inline
and packing several behind `; `, EndNote continuing on an untagged line — are flattened
into one ordered list of individual values before this resolution runs. `DO` and `UR` take
the first value the entry carries, by source position; every other value of any of the
three tags is preserved on the item rather than discarded.

## Citation keys

RIS supplies no cite key of its own. `ID` is taken verbatim where the entry carries one;
otherwise a key is minted from the entry's own content — the first author's family name,
the issued year, and the title's first significant word (skipping `a`/`an`/`the`), lowercased
and run together with no separator. An entry missing any one of the three falls back to its
own position in the file instead, deterministically either way. The key is stored as it stands,
whether or not the catalogue already holds it, and the import result names the key as stored.

## A note on producer fixtures

Each producer's genuine test fixture carries a byte-for-byte fingerprint — a fragment only
that producer's export is known to contain — used solely to prove the vendored corpus is
what it claims to be. No mapping above depends on which producer wrote a file: there is no
producer-detection branch anywhere in this module, and every row applies uniformly regardless
of the file's origin.
