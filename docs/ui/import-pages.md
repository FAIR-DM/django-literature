# Importing a file

The catalogue imports BibTeX and RIS files exported from another tool, with a preview of what
will happen to every entry before anything is stored. An entry the catalogue already holds is
flagged and left out unless you say otherwise.

## Import a file

People holding the `literature.add_item` permission can import from
the catalogue:

1. On the table catalogue, choose **Import** in the toolbar.
2. Drop a file on the page, or choose one. The format its name suggests is selected, shown as one of
   the format buttons. Choose another button if the suggestion is wrong.
3. Choose **Preview the import**, or **Import without a preview** to import in one step.
4. Read the preview. It lists every entry as the reference it describes, with what would happen to
   it: new, skipped or error, with a reason for each error. Press a count above the list to see
   only those entries.
5. Choose **Add N references**, or **Choose another file** to start again.

The card catalogue has no Import action, so a project serving the catalogue as cards links to the
`literature:item-import` route from its own navigation.

## The start page

- **Drop zone.** A file dropped on it, or chosen with it, is not read until you submit.
- **Format.** One button for each format the project has configured: BibTeX and RIS out of the box,
  and any other a project has added under the `LITERATURE` setting's `BIB_FORMATS` key (see
  [Settings](../reference/settings.md)). The format is suggested from the end of the file's name
  (`.bib` and `.bibtex` for BibTeX, `.ris` and `.enw` for RIS) and is always shown, so you can change
  it before anything is read. Nothing looks inside the file to choose one. A format given a file it
  cannot read reports every entry it cannot make sense of, with a reason such as "No BibTeX entries
  found. Is this a BibTeX file?"
- **Getting the file.** How to export from Zotero, Mendeley, EndNote and Google Scholar.

Submitting stages the file and opens the preview, or, with **Import without a preview**, imports it
in the same request and shows the finished list.

## The preview

A page at its own address, headed "Review import", saying beneath the heading that nothing has been
saved yet. It reads the staged file afresh each time it is opened, so reloading it reports the same
outcomes and writes nothing.

- **Counts.** How many entries are new, flagged, skipped and errors. Pressing one narrows the list to
  those entries and pressing it again brings them back. They describe the whole file.
- **Entries.** One row for each entry, in the order the file held them, numbered from one, each shown
  as its reference (title, names, year, where it appeared) with its citation key beside the badge.
  An error gives its reason. A skipped row gives what was recognised and set aside: a BibTeX comment
  or preamble block, RIS header material, or a record carrying nothing but a reference type.
- **Flagged entries.** An entry whose DOI, or whose exact title, a stored reference already holds is
  flagged, with a tick beside its badge, on by default. Ticked, it reads Skipped and links to the
  stored reference. Unticked, it reads New and will be added as a new reference. Nothing is ever
  merged with the stored reference. A title is compared whole, ignoring case and the space around it,
  and a title of fewer than nine characters is never compared.
- **The alert.** When anything is flagged, an alert says how many of them will be skipped and offers
  **Review them**, **Skip them all** and **Add them all**.
- **The foot bar.** **Add N references** says how many will really be added, counting the entries you
  unticked and not the ones left ticked, and **Choose another file** discards the staged file and opens
  an empty start page. Add is not shown when nothing in the file can be added.

## After confirming

The catalogue, with a message stating how many references were added, how many were left out as
already in the catalogue, and how many could not be read. There is no result page.

Confirming a preview that a newer one has replaced, or whose file is gone, returns to the catalogue
with a message saying there was nothing to confirm, and imports nothing.

## The finished list

Shown when the preview is skipped. The references are already created, and nothing is flagged, since
the catalogue now holds each entry. It has the same list as the preview, each added entry linking to
the reference made, and ends with a button back to the catalogue and a button that opens an empty
start page.

## Staged files

- A file staged for preview is tied to the browser session that staged it, so no other session can
  confirm it.
- It is removed when it is confirmed, and cleared automatically after 24 hours if it is not.
- A session stages one file at a time. Staging a second replaces the first, so a tab left open on
  the earlier preview has nothing to confirm, and its Add says so.
- Opening the preview with nothing staged says there is nothing to preview.
- Staged files are saved through the project's default storage, under `literature-imports/`. Set
  `MEDIA_ROOT` (or configure `STORAGES`) so they are not written to the process's working
  directory; a project on remote storage stages there.

## Limits

- **Both the preview and the confirmed import run during the request.** There is no background job.
  The largest file the page accepts is bounded by the project's upload size and request timeout.
- **Only an exact DOI or an exact title is compared.** An entry the catalogue holds under another DOI
  or a retyped title is added without a flag. Looser matching is tracked as
  [#214](https://github.com/FAIR-DM/django-literature/issues/214).
- **Importing from code compares nothing.** The pages flag entries; `import_file` still stores every
  entry it reads, so importing the same file twice from code creates its references twice.
  [`find_duplicates`](../reference/api/duplicates.md) is the same check, for a project's own pages.
- **A failure partway through does not undo what succeeded.** Each entry is imported on its own.
- **Permission.** The start page, the preview and Add all require `literature.add_item`. A visitor who is
  not signed in is sent to sign in.
