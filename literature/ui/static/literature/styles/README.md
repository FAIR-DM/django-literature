# Citation styles

The seven Citation Style Language files in this directory format a reference
for the reference page's preview bar. They come unchanged from the CSL
project's style repository (<https://github.com/citation-style-language/styles>).

| File | Style | Source style |
| --- | --- | --- |
| `apa.csl` | APA (7th edition) | `apa` |
| `chicago-author-date.csl` | Chicago, author-date | `chicago-author-date` |
| `harvard-cite-them-right.csl` | Harvard, Cite Them Right | `harvard-cite-them-right` |
| `modern-language-association.csl` | MLA | `modern-language-association` |
| `ieee.csl` | IEEE | `ieee` |
| `vancouver.csl` | Vancouver | `nlm-citation-sequence`, stored under this name |
| `nature.csl` | Nature | `nature` |

Each file's `<updated>` element records the version it was taken at.

## Stop words

`stop-words.json` is the list of words that title case leaves lowercase inside
a title ("under", "according to", the elided "d'"). It is the CSL schema's own
`stop-words.json`, copied unchanged from
<https://resource.citationstyles.org/schema/latest/styles/stop-words.json>.
The formatter reads it when a style asks for `text-case="title"` on an English
item. Its MIT licence is in `stop-words-LICENSE.txt`.

## Licence

Every style file is licensed under Creative Commons Attribution-ShareAlike 3.0
(<https://creativecommons.org/licenses/by-sa/3.0/>). The authors of each style
are listed in the file's `<info>` element. The licence covers the style files only;
the rest of the package is MIT licensed.
