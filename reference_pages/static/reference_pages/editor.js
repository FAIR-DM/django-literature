// The reference editor: one page, one state object, a live preview of the citation, and a
// start screen that finds a reference from a DOI, ISBN, PubMed or arXiv id, a link, or a
// pasted BibTeX or RIS entry.
(function () {
  "use strict";
  if (window.refEditorLoaded) return;
  window.refEditorLoaded = true;

  // ---------- helpers ----------

  const MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"];
  const MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

  function pad(n) { return String(n).padStart(2, "0"); }

  function validDay(y, m, d) {
    return d >= 1 && d <= new Date(y, m, 0).getDate();
  }

  // Reads what a person typed as a date into a partial ISO date: "2017", "2017-12", "2017-12-04".
  function parseDate(text) {
    const t = (text || "").trim().replace(/\s+/g, " ");
    if (!t) return { iso: "", ok: true };
    let m;
    if ((m = t.match(/^(\d{4})$/))) return { iso: m[1], ok: true };
    if ((m = t.match(/^(\d{4})[-/.](\d{1,2})$/)) && +m[2] >= 1 && +m[2] <= 12) return { iso: m[1] + "-" + pad(m[2]), ok: true };
    if ((m = t.match(/^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$/)) && +m[2] >= 1 && +m[2] <= 12 && validDay(+m[1], +m[2], +m[3])) return { iso: m[1] + "-" + pad(m[2]) + "-" + pad(m[3]), ok: true };
    if ((m = t.match(/^(\d{1,2})[./](\d{1,2})[./](\d{4})$/)) && +m[2] >= 1 && +m[2] <= 12 && validDay(+m[3], +m[2], +m[1])) return { iso: m[3] + "-" + pad(m[2]) + "-" + pad(m[1]), ok: true };
    const lower = t.toLowerCase().replace(/,/g, "");
    const month = function (word) {
      const i = MONTHS.findIndex(function (name) { return word.length >= 3 && name.startsWith(word.replace(".", "")); });
      return i + 1;
    };
    if ((m = lower.match(/^([a-z.]+) (\d{4})$/)) && month(m[1])) return { iso: m[2] + "-" + pad(month(m[1])), ok: true };
    if ((m = lower.match(/^(\d{1,2}) ([a-z.]+) (\d{4})$/)) && month(m[2]) && validDay(+m[3], month(m[2]), +m[1])) return { iso: m[3] + "-" + pad(month(m[2])) + "-" + pad(m[1]), ok: true };
    if ((m = lower.match(/^([a-z.]+) (\d{1,2}) (\d{4})$/)) && month(m[1]) && validDay(+m[3], month(m[1]), +m[2])) return { iso: m[3] + "-" + pad(month(m[1])) + "-" + pad(m[2]), ok: true };
    return { iso: "", ok: false };
  }

  function describeDate(iso) {
    if (!iso) return "";
    const [y, m, d] = iso.split("-");
    if (d) return +d + " " + MONTH_NAMES[+m - 1] + " " + y;
    if (m) return MONTH_NAMES[+m - 1] + " " + y;
    return y;
  }

  const PARTICLES = ["van der", "van den", "van de", "von der", "de la", "de los", "van", "von", "de", "del", "della", "di", "da", "du", "le", "la", "ter", "ten", "dos", "das", "bin", "ibn", "al", "el"];
  const SUFFIXES = /^(jr\.?|sr\.?|ii|iii|iv|v)$/i;
  const ORG_WORDS = /\b(university|institute|institut|society|committee|consortium|collaboration|agency|association|council|group|team|organi[sz]ation|ministry|department|survey|office|foundation|centre|center|panel|project|network|laboratory|board|commission|working)\b/i;

  function blankRow(role) {
    return { key: Math.random().toString(36).slice(2), id: null, role: role || "author", family: "", given: "", literal: "", org: false, non_dropping_particle: "", dropping_particle: "", suffix: "" };
  }

  // One name as people write it: "Vaswani, Ashish", "Ashish Vaswani", "Ludwig van Beethoven",
  // "Martin Luther King Jr.", or an organisation.
  function parseName(text) {
    const row = blankRow();
    const t = text.trim().replace(/\s+/g, " ");
    if (!t) return null;
    if (ORG_WORDS.test(t) && !/,/.test(t)) {
      row.org = true;
      row.literal = t;
      return row;
    }
    let suffix = "";
    let given = "";
    let family = "";
    if (t.includes(",")) {
      const parts = t.split(",").map((p) => p.trim()).filter(Boolean);
      family = parts[0];
      given = parts[1] || "";
      if (parts[2] && SUFFIXES.test(parts[2])) suffix = parts[2];
      else if (SUFFIXES.test(given) && parts[2]) { suffix = given; given = parts[2]; }
    } else {
      const words = t.split(" ");
      if (words.length > 1 && SUFFIXES.test(words[words.length - 1])) suffix = words.pop();
      if (words.length === 1) {
        family = words[0];
      } else {
        // Family name is the last word, with any particle that comes before it.
        let cut = words.length - 1;
        const lowerWords = words.map((w) => w.toLowerCase());
        for (const p of PARTICLES) {
          const n = p.split(" ").length;
          if (cut - n >= 1 && lowerWords.slice(cut - n, cut).join(" ") === p) {
            cut -= n;
            break;
          }
        }
        family = words.slice(cut).join(" ");
        given = words.slice(0, cut).join(" ");
      }
    }
    for (const p of PARTICLES) {
      if (family.toLowerCase().startsWith(p + " ") && family.length > p.length + 1) {
        row.non_dropping_particle = family.slice(0, p.length);
        family = family.slice(p.length + 1);
        break;
      }
    }
    row.family = family;
    row.given = given;
    row.suffix = suffix;
    return row;
  }

  // A pasted list of names, one per line, or separated by semicolons or " and ".
  function parseNames(text) {
    let parts;
    const t = text.trim();
    if (/\n/.test(t)) parts = t.split(/\n+/);
    else if (/;/.test(t)) parts = t.split(/;/);
    else if (/\band\b/i.test(t) || /\s&\s/.test(t)) parts = t.split(/\s+(?:and|&)\s+|,\s*(?:and|&)\s+/i).flatMap((p) => (/,/.test(p) && !/,\s*\S+\s*$/.test(p) ? p.split(/,/) : splitCommaList(p)));
    else parts = splitCommaList(t);
    return parts.map((p) => parseName(p)).filter(Boolean);
  }

  // "Doe, J., Roe, R." is two names written family-first; "Jane Doe, Rick Roe" is two names too.
  function splitCommaList(t) {
    const bits = t.split(/,\s*/).filter(Boolean);
    if (bits.length < 2) return [t];
    const initials = (s) => /^([A-Z]\.?\s?-?){1,4}$/.test(s.trim());
    if (bits.length % 2 === 0 && bits.filter((_, i) => i % 2 === 1).every(initials)) {
      const out = [];
      for (let i = 0; i < bits.length; i += 2) out.push(bits[i] + ", " + bits[i + 1]);
      return out;
    }
    if (bits.every((b) => b.trim().split(" ").length >= 2)) return bits;
    if (bits.length === 2) return [t];
    return bits;
  }

  function isbnOk(value) {
    const d = value.replace(/[-\s]/g, "");
    if (/^\d{9}[\dXx]$/.test(d)) {
      let s = 0;
      for (let i = 0; i < 10; i++) s += (10 - i) * (d[i].toUpperCase() === "X" ? 10 : +d[i]);
      return s % 11 === 0;
    }
    if (/^\d{13}$/.test(d)) {
      let s = 0;
      for (let i = 0; i < 13; i++) s += +d[i] * (i % 2 ? 3 : 1);
      return s % 10 === 0;
    }
    return null;
  }

  function issnOk(value) {
    const d = value.replace(/[-\s]/g, "");
    if (!/^\d{7}[\dXx]$/.test(d)) return null;
    let s = 0;
    for (let i = 0; i < 7; i++) s += (8 - i) * +d[i];
    const c = (11 - (s % 11)) % 11;
    return (c === 10 ? "X" : String(c)) === d[7].toUpperCase();
  }

  // What an identifier's value looks like to its type: "" when fine, or a sentence.
  function checkIdentifier(type, value) {
    const v = (value || "").trim();
    if (!v) return "";
    if (type === "DOI") {
      const bare = v.replace(/^(https?:\/\/(dx\.)?doi\.org\/|doi:\s*)/i, "");
      return /^10\.\d{4,9}\/\S+$/.test(bare) ? "" : "A DOI starts with 10. and a slash, such as 10.1038/nature14539.";
    }
    if (type === "ISBN") {
      const ok = isbnOk(v);
      if (ok === null) return "An ISBN has 10 or 13 digits.";
      return ok ? "" : "The check digit doesn't add up. Check for a typo.";
    }
    if (type === "ISSN") {
      const ok = issnOk(v);
      if (ok === null) return "An ISSN has 8 characters, such as 0028-0836.";
      return ok ? "" : "The check digit doesn't add up. Check for a typo.";
    }
    if (type === "URL") return /^https?:\/\/[^\s.]+\.[^\s]+$/i.test(v) ? "" : "A web address starts with https://.";
    if (type === "PMID") return /^\d{1,9}$/.test(v) ? "" : "A PubMed id is a number.";
    if (type === "PMCID") return /^PMC\d+$/i.test(v) ? "" : "A PMCID looks like PMC1234567.";
    return "";
  }

  function splitInput(text) {
    const t = text.trim();
    if (!t) return [];
    if (t.startsWith("@")) return t.split(/\n(?=@)/).map((s) => s.trim()).filter(Boolean);
    if (/^TY\s{2}-/.test(t)) return t.split(/(?<=ER {2}-)\s*\n/).map((s) => s.trim()).filter(Boolean);
    return t.split(/\n+/).map((s) => s.trim()).filter(Boolean);
  }

  function csrf() {
    const m = document.cookie.match(/csrftoken=([^;]+)/);
    if (m) return m[1];
    const input = document.querySelector("input[name=csrfmiddlewaretoken]");
    return input ? input.value : "";
  }

  function clone(o) { return JSON.parse(JSON.stringify(o)); }

  // Width classes written out in full, so the stylesheet build finds them.
  const SPAN = {
    3: "col-span-6 sm:col-span-3",
    4: "col-span-12 sm:col-span-4",
    5: "col-span-12 sm:col-span-5",
    6: "col-span-12 sm:col-span-6",
    7: "col-span-12 sm:col-span-7",
    8: "col-span-12 sm:col-span-8",
    12: "col-span-12",
  };

  const MAIN_FIELDS = ["container_title", "volume", "issue", "page", "publisher", "publisher_place", "event_title", "event_place", "edition", "number", "authority", "jurisdiction", "archive", "archive_location", "reviewed_title", "dimensions", "scale", "original_publisher", "original_publisher_place", "version", "genre"];
  const NARROW = new Set(["volume", "issue", "page", "edition", "number", "version", "chapter_number", "number_of_pages", "collection_number", "section", "part", "supplement", "printing", "number_of_volumes", "page_first", "language", "status"]);
  const LONG = new Set(["abstract", "note", "annote", "references"]);

  // ---------- the component ----------

  document.addEventListener("alpine:init", function () {
    Alpine.data("refEditor", function (initial, serverErrors, config, opts) {
      return {
        config: config,
        opts: opts,
        mode: opts.mode,
        state: null,
        saved: null,
        errors: serverErrors || {},
        submitted: false,
        showAll: false,
        moreOpen: false,
        dirty: false,
        dateInputs: {},
        endShown: {},
        keywordDraft: "",
        preview: { html: "", text: "", busy: true },
        previewStyle: opts.style || "apa",
        filledFrom: "",
        // Start screen
        query: "",
        entries: [],
        // Paste names
        pasteText: "",
        pasteRole: "author",
        // Fill from DOI
        refill: { busy: false, rows: [], message: "", source: "" },
        detailsRow: null,
        saving: false,
        peopleOpen: false,
        initialKeys: null,

        init() {
          this.state = this.normalise(clone(initial));
          this.initialKeys = new Set(this.state.contributors.map((c) => c.key));
          this.saved = JSON.stringify(this.state);
          for (const [slot, d] of Object.entries(this.state.dates)) {
            this.dateInputs[slot] = { begin: d.begin || "", end: d.end || "" };
            if (d.end) this.endShown[slot] = true;
          }
          if (Object.keys(this.errors).length) this.revealErrors();
          this.$watch("state", () => {
            this.dirty = JSON.stringify(this.state) !== this.saved;
            this.autoKey();
            this.queuePreview();
          }, { deep: true });
          this.$watch("previewStyle", () => this.renderPreview());
          this.autoKey();
          if (this.mode === "edit") this.renderPreview();
          window.addEventListener("beforeunload", (e) => {
            if (this.dirty && !this.submitted && this.mode === "edit") {
              e.preventDefault();
              e.returnValue = "";
            }
          });
          window.addEventListener("keydown", (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s" && this.mode === "edit") {
              e.preventDefault();
              this.submit();
            }
          });
          this.$nextTick(() => this.followHash());
          window.addEventListener("hashchange", () => this.followHash());
        },

        normalise(s) {
          s.fields = s.fields || {};
          s.contributors = (s.contributors || []).map((c) => Object.assign(blankRow(c.role), c, { key: c.key || Math.random().toString(36).slice(2) }));
          s.identifiers = (s.identifiers || []).map((i) => ({ key: Math.random().toString(36).slice(2), type: i.type, value: i.value, custom: !config.identifierTypes.includes(i.type) && !!i.type }));
          s.dates = s.dates || {};
          return s;
        },

        // ----- layout by type -----
        get typeInfo() {
          return this.config.types.find((t) => t.value === this.state.type) || null;
        },
        label(name) {
          const byType = (this.config.typeLabels[this.state.type] || {})[name];
          return byType || this.config.fields[name].label;
        },
        help(name) {
          return this.config.fields[name].help;
        },
        placeholder(name) {
          return (this.config.typePlaceholders[this.state.type] || {})[name] || "";
        },
        has(name) {
          return !!(this.state.fields[name] || "").trim();
        },
        groupFields(type) {
          const groups = this.config.typeGroups[type] || [];
          return groups.flatMap((g) => this.config.groups[g] || []);
        },
        get primaryRows() {
          const t = this.state.type;
          let rows = this.config.primary[t];
          if (!rows) {
            const names = this.groupFields(t).filter((n) => MAIN_FIELDS.includes(n));
            rows = [];
            let row = [];
            for (const n of names) {
              const span = NARROW.has(n) ? 4 : n === "container_title" ? 12 : 6;
              const used = row.reduce((a, f) => a + f[1], 0);
              if (used + span > 12) { rows.push(row); row = []; }
              row.push([n, span]);
            }
            if (row.length) rows.push(row);
          }
          return rows.map((r) => r.map(([name, span]) => ({ name: name, cls: SPAN[span] || SPAN[12] })));
        },
        get primaryNames() {
          return new Set(this.primaryRows.flat().map((f) => f.name));
        },
        // Everything else this type uses, plus anything already filled in, grouped as the package groups it.
        get moreGroups() {
          const primary = this.primaryNames;
          const own = new Set(this.config.ownPlace);
          const typeGroups = new Set([...(this.config.typeGroups[this.state.type] || []), "general", "titles"]);
          const out = [];
          for (const [group, names] of Object.entries(this.config.groups)) {
            if (group === "core") continue;
            const fields = names.filter((n) => !primary.has(n) && !own.has(n) && (typeGroups.has(group) || this.has(n) || this.showAll));
            if (fields.length) out.push({ group: group, label: this.groupLabel(group), fields: fields });
          }
          return out;
        },
        groupLabel(group) {
          return { general: "Notes and cataloguing", titles: "Other titles", container: "Published in", publication: "Publication", original: "Original publication", numbering: "Numbering", event: "Event", review: "Reviewed work", legal: "Legal", archive: "Archive", physical: "Physical description" }[group] || group;
        },
        get moreFilled() {
          return this.moreGroups.reduce((n, g) => n + g.fields.filter((f) => this.has(f)).length, 0) + this.otherDates.filter((s) => this.dateHas(s)).length;
        },
        get mainDates() {
          const slots = ["issued", ...(this.config.typeDates[this.state.type] || [])].filter((s) => s !== "accessed");
          for (const s of Object.keys(this.state.dates)) if (this.dateHas(s) && s !== "accessed" && !slots.includes(s) && s !== "submitted" && s !== "original-date") slots.push(s);
          return [...new Set(slots)];
        },
        get showAccessed() {
          const t = this.state.type;
          return ["webpage", "post", "post-weblog"].includes(t) || this.dateHas("accessed") || this.state.identifiers.some((i) => i.type === "URL" && i.value);
        },
        get otherDates() {
          const shown = new Set([...this.mainDates, ...(this.showAccessed ? ["accessed"] : [])]);
          return this.config.dates.map((d) => d.value).filter((s) => !shown.has(s));
        },
        dateLabel(slot) {
          return (this.config.dates.find((d) => d.value === slot) || {}).label || slot;
        },
        // The roles a reference of this type usually credits, in the order they're offered.
        get typicalRoles() {
          return this.config.typeRoles[this.state.type] || ["author"];
        },
        get roleButtons() {
          return this.typicalRoles.map((r) => this.config.roles.find((x) => x.value === r)).filter(Boolean);
        },
        get roleChoices() {
          const typical = new Set(this.typicalRoles);
          const first = this.config.roles.filter((r) => typical.has(r.value));
          const rest = this.config.roles.filter((r) => !typical.has(r.value));
          return { first: first, rest: rest };
        },
        get suggestedRoles() {
          return (this.config.typeRoles[this.state.type] || []).filter((r) => !this.state.contributors.some((c) => c.role === r)).slice(0, 3).map((r) => this.config.roles.find((x) => x.value === r));
        },
        roleLabel(value) {
          return (this.config.roles.find((r) => r.value === value) || {}).label || value;
        },
        spanFor(name) {
          return NARROW.has(name) ? SPAN[4] : LONG.has(name) ? SPAN[12] : SPAN[6];
        },
        isLong(name) { return LONG.has(name); },

        // ----- type -----
        chooseType(value) {
          this.state.type = value;
          if (!this.state.contributors.length) this.state.contributors.push(blankRow("author"));
          this.mode = "edit";
          const url = new URL(window.location.href);
          url.searchParams.set("type", value);
          history.replaceState(null, "", url);
          this.renderPreview();
          this.$nextTick(() => { const el = document.getElementById("field-title"); if (el) el.focus(); });
        },

        // ----- citation key -----
        autoKey() {
          if (!this.state.citation_key_auto) return;
          const first = this.state.contributors.find((c) => c.role === "author") || this.state.contributors[0];
          let word = first ? (first.org ? first.literal : first.family) : "";
          if (!word) word = ((this.state.fields.title || "").split(/\s+/).find((w) => w.length > 3) || "");
          word = word.normalize("NFKD").replace(/[̀-ͯ]/g, "");
          if (word === word.toUpperCase()) word = word.charAt(0) + word.slice(1).toLowerCase();
          word = word.replace(/[^A-Za-z0-9]/g, "");
          const year = ((this.state.dates.issued || {}).begin || "").slice(0, 4);
          const key = word || year ? word + year : "";
          if (this.state.citation_key !== key) this.state.citation_key = key;
        },
        editKey() {
          this.state.citation_key_auto = false;
        },
        resetKey() {
          this.state.citation_key_auto = true;
          this.autoKey();
        },

        // ----- contributors -----
        // A new row joins the end of its role's group: a third author goes under the second,
        // not under the editors. A role with no rows yet goes last, or first for authors.
        addContributor(role, focus = true, focusRole = false) {
          role = role || this.typicalRoles[0];
          const row = blankRow(role);
          const list = this.state.contributors;
          let at = -1;
          for (let i = 0; i < list.length; i++) if (list[i].role === role) at = i;
          if (at >= 0) list.splice(at + 1, 0, row);
          else if (role === this.typicalRoles[0]) list.unshift(row);
          else list.push(row);
          if (focus) this.$nextTick(() => {
            const el = document.getElementById("contributor-" + row.key + (focusRole ? "-role" : "-family"));
            if (el) el.focus();
          });
          return row;
        },
        addOtherContributor() {
          this.addContributor("contributor", true, true);
        },
        removeContributor(i) {
          this.state.contributors.splice(i, 1);
        },
        // Rows stay grouped by role: a row moves only among rows of its own role.
        canMove(i, step) {
          const list = this.state.contributors;
          const j = i + step;
          return j >= 0 && j < list.length && list[j].role === list[i].role;
        },
        groupStart(i) {
          return i > 0 && this.state.contributors[i - 1].role !== this.state.contributors[i].role;
        },
        // A row given another role moves to the end of that role's group.
        regroup(row) {
          const list = this.state.contributors;
          const from = list.indexOf(row);
          list.splice(from, 1);
          let at = -1;
          for (let i = 0; i < list.length; i++) if (list[i].role === row.role) at = i;
          if (at >= 0) list.splice(at + 1, 0, row);
          else if (row.role === this.typicalRoles[0]) list.unshift(row);
          else list.push(row);
          this.$nextTick(() => { const el = document.getElementById("contributor-" + row.key + "-role"); if (el) el.focus(); });
        },
        moveContributor(i, step) {
          const j = i + step;
          if (!this.canMove(i, step)) return;
          const list = this.state.contributors;
          [list[i], list[j]] = [list[j], list[i]];
          const key = list[j].key;
          this.$nextTick(() => {
            const el = document.querySelector('[data-row="' + key + '"] [data-move="' + (step < 0 ? "up" : "down") + '"]');
            if (el && !el.disabled) el.focus();
            else { const h = document.querySelector('[data-row="' + key + '"] [data-handle]'); if (h) h.focus(); }
          });
        },
        dragFrom: null,
        dragStart(i, e) {
          this.dragFrom = i;
          e.dataTransfer.effectAllowed = "move";
          e.dataTransfer.setData("text/plain", String(i));
        },
        dragOver(i, e) {
          if (this.dragFrom === null) return;
          if (this.state.contributors[i].role !== this.state.contributors[this.dragFrom].role) {
            e.dataTransfer.dropEffect = "none";
            return;
          }
          e.preventDefault();
          if (i === this.dragFrom) return;
          const list = this.state.contributors;
          const [row] = list.splice(this.dragFrom, 1);
          list.splice(i, 0, row);
          this.dragFrom = i;
        },
        dragEnd() { this.dragFrom = null; },
        handleKey(i, e) {
          if (e.key === "ArrowUp" && e.altKey) { e.preventDefault(); this.moveContributor(i, -1); }
          if (e.key === "ArrowDown" && e.altKey) { e.preventDefault(); this.moveContributor(i, 1); }
        },
        // Enter in the last name of the last row starts the next one.
        enterNext(i, e) {
          if (e.key !== "Enter") return;
          e.preventDefault();
          const row = this.state.contributors[i];
          if (i === this.state.contributors.length - 1) {
            if (!row.family && !row.literal) return;
            this.addContributor(row.role);
          } else {
            const next = this.state.contributors[i + 1];
            const el = document.getElementById("contributor-" + next.key + (next.org ? "-literal" : "-family"));
            if (el) el.focus();
          }
        },
        // A suggestion picked from the list arrives as "Family, Given".
        familyChanged(row) {
          const v = row.family;
          if (v.includes(", ") && this.opts.names.includes(v)) {
            const [f, g] = v.split(", ");
            row.family = f;
            row.given = g;
          } else if (!row.given && /\s/.test(v.trim()) && !v.includes(",") && v.trim().split(" ").length >= 2 && this.opts.pasteNameIntoFamily) {
            // left as typed
          }
        },
        familyPasted(row, e) {
          const text = (e.clipboardData || window.clipboardData).getData("text");
          if (!text) return;
          const many = parseNames(text);
          if (many.length > 1) {
            e.preventDefault();
            const i = this.state.contributors.indexOf(row);
            many.forEach((n) => { n.role = row.role; });
            this.state.contributors.splice(i, 1, ...many);
            window.refCite.toast(many.length + " names added");
          } else if (many.length === 1 && !row.given && (text.includes(",") || text.trim().split(/\s+/).length > 1)) {
            e.preventDefault();
            Object.assign(row, { family: many[0].family, given: many[0].given, non_dropping_particle: many[0].non_dropping_particle, suffix: many[0].suffix, org: many[0].org, literal: many[0].literal });
          }
        },
        get pastePreview() {
          return this.pasteText.trim() ? parseNames(this.pasteText) : [];
        },
        openPaste(role) {
          this.pasteRole = role || "author";
          this.pasteText = "";
          this.$refs.pasteDialog.showModal();
          this.$nextTick(() => this.$refs.pasteArea.focus());
        },
        applyPaste() {
          const rows = this.pastePreview.map((r) => Object.assign(r, { role: this.pasteRole }));
          // Replace a lone empty row rather than leaving it above the pasted names.
          this.state.contributors = this.state.contributors.filter((c) => c.family || c.literal || c.given);
          const list = this.state.contributors;
          let at = -1;
          for (let i = 0; i < list.length; i++) if (list[i].role === this.pasteRole) at = i;
          if (at >= 0) list.splice(at + 1, 0, ...rows);
          else if (this.pasteRole === this.typicalRoles[0]) list.unshift(...rows);
          else list.push(...rows);
          this.$refs.pasteDialog.close();
          window.refCite.toast(rows.length + (rows.length === 1 ? " name added" : " names added"));
        },
        openDetails(row) {
          this.detailsRow = row;
          this.$refs.nameDialog.showModal();
        },
        hasDetails(row) {
          return !!(row.non_dropping_particle || row.dropping_particle || row.suffix);
        },
        displayName(row) {
          if (row.org) return row.literal;
          return [row.given, row.dropping_particle, row.non_dropping_particle, row.family, row.suffix].filter(Boolean).join(" ");
        },
        // A long author list folds after ten rows; rows added or with a problem always show.
        get peopleFolded() {
          return !this.peopleOpen && this.state.contributors.length > 12;
        },
        peopleShown(i, row) {
          if (!this.peopleFolded || i < 10) return true;
          if (this.initialKeys && !this.initialKeys.has(row.key)) return true;
          return !!(this.errors["contributors." + i + ".family"] || this.errors["contributors." + i + ".literal"]);
        },
        get contributorSummary() {
          const n = this.state.contributors.filter((c) => c.family || c.literal).length;
          return n ? n + (n === 1 ? " person" : " people") : "";
        },

        // ----- identifiers -----
        addIdentifier(type) {
          const existing = this.state.identifiers.find((i) => i.type === type && type !== "");
          if (existing) {
            this.$nextTick(() => { const el = document.getElementById("identifier-" + existing.key); if (el) el.focus(); });
            return;
          }
          const row = { key: Math.random().toString(36).slice(2), type: type, value: "", custom: type === "" };
          this.state.identifiers.push(row);
          this.$nextTick(() => {
            const el = document.getElementById(type === "" ? "identifier-" + row.key + "-type" : "identifier-" + row.key);
            if (el) el.focus();
          });
        },
        removeIdentifier(i) {
          this.state.identifiers.splice(i, 1);
        },
        identifierProblem(row) {
          return checkIdentifier(row.type, row.value);
        },
        get missingIdentifierTypes() {
          return this.config.identifierTypes.filter((t) => !this.state.identifiers.some((i) => i.type === t));
        },
        identifierPlaceholder(type) {
          return { DOI: "10.1038/nature14539", URL: "https://", ISBN: "978-0-465-02656-2", ISSN: "0028-0836", PMID: "271968", PMCID: "PMC1234567" }[type] || "";
        },
        tidyIdentifier(row) {
          if (row.type === "DOI") row.value = row.value.trim().replace(/^(https?:\/\/(dx\.)?doi\.org\/|doi:\s*)/i, "");
          else row.value = row.value.trim();
        },
        get doiRow() {
          return this.state.identifiers.find((i) => i.type === "DOI" && i.value && !checkIdentifier("DOI", i.value));
        },

        // ----- dates -----
        dateHas(slot) {
          const d = this.state.dates[slot];
          return !!(d && (d.begin || d.text));
        },
        dateInput(slot, which) {
          this.dateInputs[slot] = this.dateInputs[slot] || { begin: "", end: "" };
          return this.dateInputs[slot][which];
        },
        setDate(slot, which, text) {
          this.dateInputs[slot] = this.dateInputs[slot] || { begin: "", end: "" };
          this.dateInputs[slot][which] = text;
          const parsed = parseDate(text);
          const d = this.state.dates[slot] || (this.state.dates[slot] = { begin: "", end: "", text: "" });
          if (parsed.ok) {
            d[which] = parsed.iso;
            delete this.errors["dates." + slot + "." + which];
          } else {
            d[which] = "";
          }
        },
        dateNote(slot, which) {
          const text = this.dateInput(slot, which);
          if (!text) return "";
          const parsed = parseDate(text);
          if (!parsed.ok) return { bad: true, text: "Try 2017, 2017-12, 2017-12-04 or 4 Dec 2017." };
          // A bare year needs no reading back.
          if (/^\d{4}$/.test(text.trim())) return "";
          return { bad: false, text: describeDate(parsed.iso) };
        },
        tidyDate(slot, which) {
          const parsed = parseDate(this.dateInput(slot, which));
          if (parsed.ok && parsed.iso) this.dateInputs[slot][which] = parsed.iso;
        },
        removeEnd(slot) {
          this.endShown[slot] = false;
          if (this.dateInputs[slot]) this.dateInputs[slot].end = "";
          if (this.state.dates[slot]) this.state.dates[slot].end = "";
          delete this.errors["dates." + slot + ".end"];
          this.$nextTick(() => { const el = document.getElementById("date-" + slot); if (el) el.focus(); });
        },
        importedText(slot) {
          const d = this.state.dates[slot];
          return d && d.text && !d.begin ? d.text : "";
        },
        today(slot) {
          const now = new Date();
          this.setDate(slot, "begin", now.getFullYear() + "-" + pad(now.getMonth() + 1) + "-" + pad(now.getDate()));
        },

        // ----- keywords -----
        get keywords() {
          return (this.state.fields.keyword || "").split(/[,;]/).map((k) => k.trim()).filter(Boolean);
        },
        addKeyword() {
          const words = this.keywordDraft.split(/[,;]/).map((k) => k.trim()).filter(Boolean);
          if (!words.length) return;
          const all = [...this.keywords];
          for (const w of words) if (!all.some((k) => k.toLowerCase() === w.toLowerCase())) all.push(w);
          this.state.fields.keyword = all.join(", ");
          this.keywordDraft = "";
        },
        removeKeyword(i) {
          const all = [...this.keywords];
          all.splice(i, 1);
          this.state.fields.keyword = all.join(", ");
        },
        keywordKey(e) {
          if (e.key === "Enter" || e.key === ",") {
            e.preventDefault();
            this.addKeyword();
          } else if (e.key === "Backspace" && !this.keywordDraft && this.keywords.length) {
            this.removeKeyword(this.keywords.length - 1);
          }
        },

        // ----- preview -----
        toCsl(state) {
          const s = state || this.state;
          const csl = { id: s.citation_key || "preview", type: s.type || "document" };
          for (const [name, value] of Object.entries(s.fields)) {
            if (value && String(value).trim()) csl[this.config.cslKeys[name] || name] = String(value).trim();
          }
          for (const c of s.contributors) {
            if (!c.family && !c.literal) continue;
            const n = c.org ? { literal: c.literal } : { family: c.family, given: c.given };
            if (!c.org) {
              if (c.non_dropping_particle) n["non-dropping-particle"] = c.non_dropping_particle;
              if (c.dropping_particle) n["dropping-particle"] = c.dropping_particle;
              if (c.suffix) n.suffix = c.suffix;
            }
            (csl[c.role] = csl[c.role] || []).push(n);
          }
          for (const i of s.identifiers) {
            if (!i.value) continue;
            if (this.config.identifierTypes.includes(i.type)) csl[i.type] = i.value.trim();
          }
          for (const [slot, d] of Object.entries(s.dates)) {
            const parts = [];
            if (d.begin) parts.push(d.begin.split("-").map(Number));
            if (d.begin && d.end) parts.push(d.end.split("-").map(Number));
            if (parts.length) csl[slot] = { "date-parts": parts };
            else if (d.text) csl[slot] = { literal: d.text };
          }
          return csl;
        },
        previewTimer: null,
        queuePreview() {
          clearTimeout(this.previewTimer);
          this.previewTimer = setTimeout(() => this.renderPreview(), 250);
        },
        async renderPreview() {
          if (this.mode !== "edit" || !this.state.type) return;
          try {
            const out = await window.refCite.format(this.toCsl(), this.previewStyle);
            this.preview = { html: out.html, text: out.text, busy: false };
          } catch (e) {
            this.preview = { html: "", text: "", busy: false };
          }
        },

        // ----- sections -----
        sectionDone(name) {
          if (name === "what") return !!(this.state.type && (this.state.fields.title || "").trim());
          if (name === "who") return this.state.contributors.some((c) => c.family || c.literal);
          if (name === "where") return this.dateHas("issued") || this.primaryRows.flat().some((f) => this.has(f.name));
          if (name === "find") return this.state.identifiers.some((i) => i.value);
          if (name === "abstract") return this.has("abstract") || this.has("keyword");
          if (name === "more") return this.moreFilled > 0;
          return false;
        },
        go(id) {
          const el = document.getElementById(id);
          if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
        },

        // ----- errors -----
        err(path) {
          return this.errors[path] || "";
        },
        rowErr(i, part) {
          return this.errors["contributors." + i + "." + part] || "";
        },
        get errorList() {
          const labels = (path) => {
            const p = path.split(".");
            if (p[0] === "fields") return this.label(p[1]);
            if (p[0] === "contributors") return "Contributor " + (+p[1] + 1);
            if (p[0] === "identifiers") return (this.state.identifiers[+p[1]] || {}).type || "Identifier";
            if (p[0] === "dates") return this.dateLabel(p[1]) + (p[2] === "end" ? " (end)" : "");
            if (p[0] === "type") return "Type";
            if (p[0] === "citation_key") return "Citation key";
            return path;
          };
          return Object.entries(this.errors).map(([path, message]) => ({ path: path, label: labels(path), message: message }));
        },
        targetFor(path) {
          const p = path.split(".");
          if (p[0] === "fields") return "field-" + p[1];
          if (p[0] === "contributors") { const row = this.state.contributors[+p[1]]; return row ? "contributor-" + row.key + "-" + (p[2] || "family") : "contributors"; }
          if (p[0] === "identifiers") { const row = this.state.identifiers[+p[1]]; return row ? "identifier-" + row.key : "find"; }
          if (p[0] === "dates") return "date-" + p[1] + (p[2] === "end" ? "-end" : "");
          if (p[0] === "type") return "field-type";
          if (p[0] === "citation_key") return "field-citation_key";
          return "";
        },
        focusPath(path) {
          this.reveal(this.targetFor(path));
        },
        revealErrors() {
          for (const path of Object.keys(this.errors)) {
            const p = path.split(".");
            if (p[0] === "fields" && !this.primaryNames.has(p[1]) && !this.config.ownPlace.includes(p[1])) this.moreOpen = true;
            if (p[0] === "dates" && !this.mainDates.includes(p[1]) && p[1] !== "accessed") this.moreOpen = true;
          }
          this.$nextTick(() => { const box = document.getElementById("editor-problems"); if (box) { box.scrollIntoView({ block: "center" }); box.focus(); } });
        },
        // Opens whatever hides a field, then scrolls to it, focuses it and marks it for a moment.
        reveal(id) {
          if (!id) return;
          const field = id.startsWith("field-") ? id.slice(6) : "";
          if (field && !this.primaryNames.has(field) && !this.config.ownPlace.includes(field) && field !== "type" && field !== "citation_key" && field !== "title") {
            this.moreOpen = true;
            if (!this.moreGroups.some((g) => g.fields.includes(field))) this.showAll = true;
          }
          if (id.startsWith("contributor-")) this.peopleOpen = true;
          if (id.startsWith("date-")) {
            const slot = id.slice(5).replace(/-end$/, "");
            if (!this.mainDates.includes(slot) && !(slot === "accessed" && this.showAccessed)) this.moreOpen = true;
          }
          this.$nextTick(() => {
            setTimeout(() => {
              const el = document.getElementById(id);
              if (!el) return;
              el.scrollIntoView({ behavior: "smooth", block: "center" });
              el.focus({ preventScroll: true });
              el.classList.add("ref-flash");
              setTimeout(() => el.classList.remove("ref-flash"), 2200);
            }, 50);
          });
        },
        // "#field-page", "#identifier-DOI", "#date-accessed", "#contributors-editor" from the reference page.
        followHash() {
          const hash = decodeURIComponent(window.location.hash.slice(1));
          if (!hash || this.mode !== "edit") return;
          if (hash.startsWith("identifier-")) {
            const type = hash.slice(11);
            let row = this.state.identifiers.find((i) => i.type === type);
            if (!row) { this.addIdentifier(type); row = this.state.identifiers[this.state.identifiers.length - 1]; }
            this.$nextTick(() => this.reveal("identifier-" + row.key));
          } else if (hash.startsWith("contributors")) {
            const role = hash.split("-").slice(1).join("-") || "author";
            const row = this.addContributor(role, false);
            this.$nextTick(() => this.reveal("contributor-" + row.key + "-family"));
          } else if (hash.startsWith("date-")) {
            this.reveal(hash);
          } else if (hash.startsWith("field-")) {
            this.reveal(hash);
          }
        },

        // ----- saving -----
        payload() {
          const s = clone(this.state);
          s.contributors = s.contributors
            .filter((c) => c.family || c.given || c.literal)
            .map((c) => { delete c.key; return c; });
          s.identifiers = s.identifiers.filter((i) => i.value && i.value.trim()).map((i) => ({ type: (i.type || "").trim(), value: i.value.trim() }));
          for (const [slot, text] of Object.entries(this.dateInputs)) {
            for (const which of ["begin", "end"]) {
              if (text[which] && !parseDate(text[which]).ok) {
                this.errors["dates." + slot + "." + which] = "Write the date as a year, a year and month, or a full date.";
              }
            }
          }
          return s;
        },
        clientCheck() {
          const errors = {};
          if (!this.state.type) errors.type = "Choose a reference type.";
          this.state.identifiers.forEach((row, i) => {
            const problem = this.identifierProblem(row);
            if (problem) errors["identifiers." + i + ".value"] = problem;
          });
          for (const [slot, text] of Object.entries(this.dateInputs)) {
            for (const which of ["begin", "end"]) {
              if (text[which] && !parseDate(text[which]).ok) errors["dates." + slot + "." + which] = "Write the date as a year, a year and month, or a full date.";
            }
          }
          return errors;
        },
        submit() {
          const errors = this.clientCheck();
          if (Object.keys(errors).length) {
            this.errors = errors;
            this.revealErrors();
            return;
          }
          this.submitted = true;
          this.saving = true;
          this.$refs.stateInput.value = JSON.stringify(this.payload());
          this.$refs.form.submit();
        },

        // ----- start screen: find a reference -----
        get examples() {
          return [
            { label: "DOI", value: "10.1093/gji/ggz376" },
            { label: "ISBN", value: "978-0-262-03384-8" },
            { label: "arXiv", value: "arXiv:2005.14165" },
            { label: "PubMed", value: "PMID: 25079775" },
          ];
        },
        useExample(value) {
          this.query = value;
          this.find();
        },
        queryKey(e) {
          if (e.key === "Enter" && !e.shiftKey && !this.query.includes("\n") && !this.query.trim().startsWith("@") && !this.query.trim().startsWith("TY")) {
            e.preventDefault();
            this.find();
          }
        },
        find() {
          const parts = splitInput(this.query);
          if (!parts.length) return;
          for (const text of parts) {
            if (this.entries.some((e) => e.input === text && e.status !== "error")) continue;
            const entry = { key: Math.random().toString(36).slice(2), input: text, status: "searching", source: "", state: null, html: "", message: "", duplicates: [], url: "" };
            this.entries.unshift(entry);
            this.lookup(entry);
          }
          this.query = "";
        },
        async lookup(entry) {
          const target = this.entries.find((e) => e.key === entry.key);
          try {
            const res = await fetch(this.opts.lookupUrl, {
              method: "POST",
              headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
              body: JSON.stringify({ text: entry.input }),
            });
            const data = await res.json();
            if (!data.ok) {
              target.status = "error";
              target.message = data.message;
              return;
            }
            target.state = this.normalise(data.state);
            target.source = data.source;
            target.duplicates = data.duplicates;
            target.typeLabel = (this.config.types.find((t) => t.value === data.state.type) || {}).label || data.state.type;
            try {
              const out = await window.refCite.format(this.toCsl(target.state), "apa");
              target.html = out.html;
            } catch (e) {
              target.html = "";
            }
            target.status = "found";
          } catch (e) {
            target.status = "error";
            target.message = "The lookup didn't answer. Check your connection and try again.";
          }
        },
        get foundEntries() {
          return this.entries.filter((e) => e.status === "found");
        },
        async quickAdd(entry) {
          entry.status = "adding";
          const s = clone(entry.state);
          s.contributors = s.contributors.map((c) => { delete c.key; return c; });
          s.identifiers = s.identifiers.map((i) => ({ type: i.type, value: i.value }));
          s.citation_key_auto = true;
          try {
            const res = await fetch(this.opts.createUrl, {
              method: "POST",
              headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
              body: JSON.stringify({ state: s }),
            });
            const data = await res.json();
            if (data.ok) {
              entry.status = "added";
              entry.url = data.url;
            } else {
              entry.status = "found";
              entry.message = "It needs a look before it can be saved.";
              this.review(entry, data.errors);
            }
          } catch (e) {
            entry.status = "found";
            entry.message = "Saving didn't work. Try again.";
          }
        },
        async addAll() {
          for (const entry of this.foundEntries) {
            if (!entry.duplicates.length) await this.quickAdd(entry);
          }
        },
        review(entry, errors) {
          this.state = this.normalise(clone(entry.state));
          this.state.citation_key_auto = true;
          this.dateInputs = {};
          for (const [slot, d] of Object.entries(this.state.dates)) {
            this.dateInputs[slot] = { begin: d.begin || "", end: d.end || "" };
            if (d.end) this.endShown[slot] = true;
          }
          if (!this.state.contributors.length) this.state.contributors.push(blankRow("author"));
          this.filledFrom = entry.source;
          this.errors = errors || {};
          this.mode = "edit";
          this.saved = "";
          this.renderPreview();
          window.scrollTo({ top: 0 });
          if (errors) this.revealErrors();
        },
        dismiss(entry) {
          this.entries = this.entries.filter((e) => e.key !== entry.key);
        },
        enterByHand(entry) {
          const state = this.state;
          const m = entry ? entry.input.match(/10\.\d{4,9}\/\S+/) : null;
          if (m && !state.identifiers.some((i) => i.type === "DOI")) state.identifiers.push({ key: "doi", type: "DOI", value: m[0], custom: false });
          if (entry && /^https?:\/\//.test(entry.input) && !state.identifiers.some((i) => i.type === "URL")) state.identifiers.push({ key: "url", type: "URL", value: entry.input, custom: false });
          this.$nextTick(() => this.go("by-hand"));
        },
        startOver() {
          if (this.dirty && !confirm("Leave this reference without saving it?")) return;
          this.mode = "start";
          this.state = this.normalise({ type: "", citation_key: "", citation_key_auto: true, fields: Object.fromEntries(Object.keys(this.config.fields).map((k) => [k, ""])), contributors: [], identifiers: [], dates: {} });
          this.dateInputs = {};
          this.filledFrom = "";
          this.errors = {};
          this.saved = JSON.stringify(this.state);
          const url = new URL(window.location.href);
          url.searchParams.delete("type");
          history.replaceState(null, "", url);
        },

        // ----- fill from DOI (editing) -----
        async refillFromDoi() {
          const row = this.doiRow;
          if (!row) return;
          this.refill = { busy: true, rows: [], message: "", source: "" };
          this.$refs.refillDialog.showModal();
          try {
            const res = await fetch(this.opts.lookupUrl, {
              method: "POST",
              headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
              body: JSON.stringify({ text: row.value, exclude: this.opts.pk }),
            });
            const data = await res.json();
            if (!data.ok) {
              this.refill = { busy: false, rows: [], message: data.message, source: "" };
              return;
            }
            this.refill = { busy: false, rows: this.diff(data.state), message: "", source: data.source };
          } catch (e) {
            this.refill = { busy: false, rows: [], message: "The DOI service didn't answer. Try again in a moment.", source: "" };
          }
        },
        diff(found) {
          const rows = [];
          const norm = (v) => (v || "").toString().trim().replace(/\s+/g, " ");
          if (found.type && found.type !== this.state.type) {
            const lbl = (v) => (this.config.types.find((t) => t.value === v) || {}).label || v;
            rows.push({ kind: "type", label: "Type", current: lbl(this.state.type), found: lbl(found.type), value: found.type, take: false });
          }
          for (const [name, value] of Object.entries(found.fields)) {
            if (!norm(value) || norm(value) === norm(this.state.fields[name])) continue;
            const current = norm(this.state.fields[name]);
            rows.push({ kind: "field", name: name, label: this.label(name), current: current, found: norm(value), value: value, take: !current });
          }
          for (const [slot, d] of Object.entries(found.dates)) {
            const mine = this.state.dates[slot] || {};
            if (!d.begin || d.begin === mine.begin) continue;
            rows.push({ kind: "date", name: slot, label: this.dateLabel(slot), current: describeDate(mine.begin || ""), found: describeDate(d.begin), value: d, take: !mine.begin });
          }
          for (const ident of found.identifiers) {
            const mine = this.state.identifiers.find((i) => i.type === ident.type);
            if (mine && norm(mine.value).toLowerCase() === norm(ident.value).toLowerCase()) continue;
            rows.push({ kind: "identifier", name: ident.type, label: ident.type, current: mine ? mine.value : "", found: ident.value, value: ident, take: !mine });
          }
          const roles = [...new Set(found.contributors.map((c) => c.role))];
          for (const role of roles) {
            const theirs = found.contributors.filter((c) => c.role === role);
            const mine = this.state.contributors.filter((c) => c.role === role && (c.family || c.literal));
            const names = (list) => list.map((c) => this.displayName(c)).join(", ");
            if (names(theirs) === names(mine)) continue;
            rows.push({ kind: "contributors", name: role, label: this.roleLabel(role) + "s", current: names(mine), found: names(theirs), value: theirs, take: !mine.length });
          }
          return rows;
        },
        get refillChosen() {
          return this.refill.rows.filter((r) => r.take).length;
        },
        applyRefill() {
          for (const row of this.refill.rows.filter((r) => r.take)) {
            if (row.kind === "type") this.state.type = row.value;
            if (row.kind === "field") this.state.fields[row.name] = row.value;
            if (row.kind === "date") {
              this.state.dates[row.name] = { begin: row.value.begin, end: row.value.end || "", text: "" };
              this.dateInputs[row.name] = { begin: row.value.begin, end: row.value.end || "" };
            }
            if (row.kind === "identifier") {
              const mine = this.state.identifiers.find((i) => i.type === row.name);
              if (mine) mine.value = row.value.value;
              else this.state.identifiers.push({ key: Math.random().toString(36).slice(2), type: row.value.type, value: row.value.value, custom: false });
            }
            if (row.kind === "contributors") {
              const others = this.state.contributors.filter((c) => c.role !== row.name);
              const at = this.state.contributors.findIndex((c) => c.role === row.name);
              const incoming = row.value.map((c) => Object.assign(blankRow(row.name), c, { id: null, key: Math.random().toString(36).slice(2) }));
              others.splice(at < 0 ? (row.name === "author" ? 0 : others.length) : at, 0, ...incoming);
              this.state.contributors = others;
            }
          }
          const n = this.refillChosen;
          this.$refs.refillDialog.close();
          window.refCite.toast(n + (n === 1 ? " change applied" : " changes applied") + ". Save to keep them.");
        },
      };
    });
  });

  window.refParse = { parseDate: parseDate, parseName: parseName, parseNames: parseNames, checkIdentifier: checkIdentifier };
})();
