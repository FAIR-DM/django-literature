// The reference editor: one page, one state object, a live citation and a start screen that
// asks which type of reference to add.
//
// The page (literature/ui/item_form.html) hands over three JSON documents (the reference as
// state, the problems the server found, and the layout tables) and every word the script
// shows, already translated, in the element c-literature.editor-text draws. Nothing here
// writes wording of its own.
//
// Seams for the feature that finds a reference by its identifier:
//   * the Alpine component is registered as ``literatureEditor``; its data holds ``state``,
//     ``errors`` and ``dirty``;
//   * ``load(state, source, filled)`` replaces the whole state with one the server produced (the
//     shape the page's own state has), marks it unsaved and shows ``source`` above the form:
//     as a note when ``filled`` is false, and as the name of the registry the form was
//     filled in from when it is true.
//
// The find box on the start screen (c-literature.find-box) is driven from here: ``find``
// splits a paste into items and asks the server about each one (``lookup``); ``quickAdd``
// and ``addAll`` store what was found through the page's own address; ``review`` opens a
// result in the editor, with the problems a refused add named; ``remove`` drops an entry.
(function () {
  "use strict";
  if (window.literatureEditorLoaded) return;
  window.literatureEditorLoaded = true;

  const ROW_KEYS = ["family", "given", "literal", "non_dropping_particle", "dropping_particle", "suffix"];
  const DETAIL_KEYS = ["non_dropping_particle", "dropping_particle", "suffix"];

  // Fills the slots {name} in a translated sentence.
  function fill(text, values) {
    return text.replace(/\{(\w+)\}/g, (match, name) => (name in values ? values[name] : match));
  }

  function newKey() {
    return Math.random().toString(36).slice(2);
  }

  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function pad(n) {
    return String(n).padStart(2, "0");
  }

  // Reads and says back the dates people type: "2017", "2017-12", "4 Dec 2017", "12/04/2017".
  class DateReader {
    static monthWords() {
      if (DateReader.words) return DateReader.words;
      const lang = document.documentElement.lang || undefined;
      const words = [];
      for (const style of ["long", "short"]) {
        const names = new Intl.DateTimeFormat(lang, { month: style });
        const english = new Intl.DateTimeFormat("en", { month: style });
        for (let month = 1; month <= 12; month++) {
          const date = new Date(2000, month - 1, 15);
          for (const formatter of [names, english]) {
            words.push([formatter.format(date).toLowerCase().replace(/\.$/, ""), month]);
          }
        }
      }
      DateReader.words = words;
      return words;
    }

    static month(word) {
      const bare = word.replace(/\./g, "");
      if (bare.length < 3) return 0;
      const found = DateReader.monthWords().find(([name]) => name === bare || (bare.length >= 3 && name.startsWith(bare)));
      return found ? found[1] : 0;
    }

    static validDay(year, month, day) {
      return day >= 1 && day <= new Date(year, month, 0).getDate();
    }

    // Returns {iso, ok}: iso is a partial ISO date ("2017", "2017-12", "2017-12-04").
    static read(text) {
      const t = (text || "").trim().replace(/\s+/g, " ");
      if (!t) return { iso: "", ok: true };
      let m = t.match(/^(\d{4})$/);
      if (m) return { iso: m[1], ok: true };
      m = t.match(/^(\d{4})[-/.](\d{1,2})$/);
      if (m && +m[2] >= 1 && +m[2] <= 12) return { iso: m[1] + "-" + pad(m[2]), ok: true };
      m = t.match(/^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$/);
      if (m && +m[2] >= 1 && +m[2] <= 12 && DateReader.validDay(+m[1], +m[2], +m[3])) {
        return { iso: m[1] + "-" + pad(m[2]) + "-" + pad(m[3]), ok: true };
      }
      m = t.match(/^(\d{1,2})[./](\d{1,2})[./](\d{4})$/);
      if (m && +m[2] >= 1 && +m[2] <= 12 && DateReader.validDay(+m[3], +m[2], +m[1])) {
        return { iso: m[3] + "-" + pad(m[2]) + "-" + pad(m[1]), ok: true };
      }
      const lower = t.toLowerCase().replace(/,/g, "");
      m = lower.match(/^([^\d\s]+) (\d{4})$/);
      if (m && DateReader.month(m[1])) return { iso: m[2] + "-" + pad(DateReader.month(m[1])), ok: true };
      m = lower.match(/^(\d{1,2}) ([^\d\s]+) (\d{4})$/);
      if (m && DateReader.month(m[2]) && DateReader.validDay(+m[3], DateReader.month(m[2]), +m[1])) {
        return { iso: m[3] + "-" + pad(DateReader.month(m[2])) + "-" + pad(m[1]), ok: true };
      }
      m = lower.match(/^([^\d\s]+) (\d{1,2}) (\d{4})$/);
      if (m && DateReader.month(m[1]) && DateReader.validDay(+m[3], DateReader.month(m[1]), +m[2])) {
        return { iso: m[3] + "-" + pad(DateReader.month(m[1])) + "-" + pad(m[2]), ok: true };
      }
      return { iso: "", ok: false };
    }

    // "2017-12-04" as the page's language says a date: the month's name from the
    // language, the order of day, month and year from the page's own translated
    // patterns ("{day} {month} {year}"), so it never follows the browser's locale.
    static say(iso, pattern) {
      if (!iso) return "";
      const [year, month, day] = iso.split("-").map(Number);
      if (!month) return String(year);
      const lang = document.documentElement.lang || undefined;
      const name = new Date(year, month - 1, 1).toLocaleDateString(lang, { month: "long" });
      return day ? pattern.full(day, name, year) : pattern.month(name, year);
    }
  }

  // Reads a name as people write it: "Vaswani, Ashish", "Ashish Vaswani", "Ludwig van
  // Beethoven", "Martin Luther King Jr.", or an organisation; and lists of them.
  class NameParser {
    static blank(role) {
      return { key: newKey(), id: null, role: role || "author", family: "", given: "", literal: "", org: false, non_dropping_particle: "", dropping_particle: "", suffix: "" };
    }

    static row(text) {
      const row = NameParser.blank();
      const t = text.trim().replace(/\s+/g, " ");
      if (!t) return null;
      if (NameParser.ORGANISATION.test(t) && !t.includes(",")) {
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
        if (parts[2] && NameParser.SUFFIXES.test(parts[2])) suffix = parts[2];
        else if (NameParser.SUFFIXES.test(given) && parts[2]) {
          suffix = given;
          given = parts[2];
        }
      } else {
        const words = t.split(" ");
        if (words.length > 1 && NameParser.SUFFIXES.test(words[words.length - 1])) suffix = words.pop();
        if (words.length === 1) {
          family = words[0];
        } else {
          let cut = words.length - 1;
          const lower = words.map((w) => w.toLowerCase());
          for (const particle of NameParser.PARTICLES) {
            const count = particle.split(" ").length;
            if (cut - count >= 1 && lower.slice(cut - count, cut).join(" ") === particle) {
              cut -= count;
              break;
            }
          }
          family = words.slice(cut).join(" ");
          given = words.slice(0, cut).join(" ");
        }
      }
      for (const particle of NameParser.PARTICLES) {
        if (family.toLowerCase().startsWith(particle + " ") && family.length > particle.length + 1) {
          row.non_dropping_particle = family.slice(0, particle.length);
          family = family.slice(particle.length + 1);
          break;
        }
      }
      row.family = family;
      row.given = given;
      row.suffix = suffix;
      return row;
    }

    // "Doe, J., Roe, R." is two names written family-first; "Jane Doe, Rick Roe" is two too.
    static commaList(text) {
      const bits = text.split(/,\s*/).filter(Boolean);
      if (bits.length < 2) return [text];
      const initials = (s) => /^([A-Z]\.?\s?-?){1,4}$/.test(s.trim());
      if (bits.length % 2 === 0 && bits.filter((bit, i) => i % 2 === 1).every(initials)) {
        const out = [];
        for (let i = 0; i < bits.length; i += 2) out.push(bits[i] + ", " + bits[i + 1]);
        return out;
      }
      if (bits.every((b) => b.trim().split(" ").length >= 2)) return bits;
      if (bits.length === 2) return [text];
      return bits;
    }

    // A pasted list: one per line, or separated by semicolons, "and" or "&".
    static list(text) {
      const t = text.trim();
      let parts;
      if (/\n/.test(t)) parts = t.split(/\n+/);
      else if (/;/.test(t)) parts = t.split(/;/);
      else if (/\band\b/i.test(t) || /\s&\s/.test(t)) {
        parts = t.split(/\s+(?:and|&)\s+|,\s*(?:and|&)\s+/i).flatMap((p) => (/,/.test(p) && !/,\s*\S+\s*$/.test(p) ? p.split(/,/) : NameParser.commaList(p)));
      } else parts = NameParser.commaList(t);
      return parts.map((p) => NameParser.row(p)).filter(Boolean);
    }
  }

  NameParser.PARTICLES = ["van der", "van den", "van de", "von der", "de la", "de los", "van", "von", "de", "del", "della", "di", "da", "du", "le", "la", "ter", "ten", "dos", "das", "bin", "ibn", "al", "el"];
  NameParser.SUFFIXES = /^(jr\.?|sr\.?|ii|iii|iv|v)$/i;
  NameParser.ORGANISATION = /\b(university|institute|institut|society|committee|consortium|collaboration|agency|association|council|group|team|organi[sz]ation|ministry|department|survey|office|foundation|centre|center|panel|project|network|laboratory|board|commission|working)\b/i;

  // The check digits and shapes of the identifiers people mistype.
  class IdentifierChecker {
    static isbn(value) {
      const d = value.replace(/[-\s]/g, "");
      if (/^\d{9}[\dXx]$/.test(d)) {
        let sum = 0;
        for (let i = 0; i < 10; i++) sum += (10 - i) * (d[i].toUpperCase() === "X" ? 10 : +d[i]);
        return sum % 11 === 0;
      }
      if (/^\d{13}$/.test(d)) {
        let sum = 0;
        for (let i = 0; i < 13; i++) sum += +d[i] * (i % 2 ? 3 : 1);
        return sum % 10 === 0;
      }
      return null;
    }

    static issn(value) {
      const d = value.replace(/[-\s]/g, "");
      if (!/^\d{7}[\dXx]$/.test(d)) return null;
      let sum = 0;
      for (let i = 0; i < 7; i++) sum += (8 - i) * +d[i];
      const check = (11 - (sum % 11)) % 11;
      return (check === 10 ? "X" : String(check)) === d[7].toUpperCase();
    }

    static trimDoi(value) {
      return value.trim().replace(/^(https?:\/\/(dx\.)?doi\.org\/|doi:\s*)/i, "");
    }

    // The key of the sentence that says what is wrong with a value, or "" when it is fine.
    // Never stricter than the server: the patterns are the server's own, and the address
    // check lets through what only the server can judge.
    static problem(type, value, patterns) {
      const v = (value || "").trim();
      if (!v) return "";
      const matches = (kind, text) => !(patterns || {})[kind] || new RegExp(patterns[kind]).test(text);
      if (type === "DOI") return matches("DOI", IdentifierChecker.trimDoi(v)) ? "" : "identifier.doi";
      if (type === "ISBN") {
        const ok = IdentifierChecker.isbn(v);
        if (ok === null) return "identifier.isbn.shape";
        return ok ? "" : "identifier.check";
      }
      if (type === "ISSN") {
        const ok = IdentifierChecker.issn(v);
        if (ok === null) return "identifier.issn.shape";
        return ok ? "" : "identifier.check";
      }
      if (type === "URL") return /^(https?|ftp):\/\/\S+$/i.test(v) ? "" : "identifier.url";
      if (type === "PMID") return matches("PMID", v) ? "" : "identifier.pmid";
      if (type === "PMCID") return matches("PMCID", v) ? "" : "identifier.pmcid";
      return "";
    }
  }

  // Contributors stay in credited order, grouped by role.
  class RoleGroups {
    // Where a row of this role goes: after the last row of its role; a role with no rows
    // yet goes last, or first when it is the type's leading role.
    static insert(list, row, leadingRole) {
      let last = -1;
      list.forEach((other, i) => {
        if (other !== row && other.role === row.role) last = i;
      });
      if (last >= 0) list.splice(last + 1, 0, row);
      else if (row.role === leadingRole) list.unshift(row);
      else list.push(row);
    }

    static canMove(list, i, step) {
      const j = i + step;
      return j >= 0 && j < list.length && list[j].role === list[i].role;
    }

    static starts(list, i) {
      return i > 0 && list[i - 1].role !== list[i].role;
    }
  }

  // The key made from the first author and the year, until someone types their own.
  class CitationKey {
    static make(state) {
      const first = state.contributors.find((c) => c.role === "author") || state.contributors[0];
      let word = first ? (first.org ? first.literal : first.family) : "";
      if (!word) word = (state.fields.title || "").split(/\s+/).find((w) => w.length > 3) || "";
      word = word.normalize("NFKD").replace(/[̀-ͯ]/g, "");
      if (word === word.toUpperCase()) word = word.charAt(0) + word.slice(1).toLowerCase();
      word = word.replace(/[^A-Za-z0-9]/g, "");
      const year = ((state.dates.issued || {}).begin || "").slice(0, 4);
      return word || year ? word + year : "";
    }
  }

  const NARROW = new Set(["volume", "issue", "page", "edition", "number", "version", "chapter_number", "number_of_pages", "collection_number", "section", "part", "supplement", "printing", "number_of_volumes", "page_first", "language", "status"]);
  const LONG = new Set(["abstract", "note", "annote", "references"]);
  const MAIN_FIELDS = ["container_title", "volume", "issue", "page", "publisher", "publisher_place", "event_title", "event_place", "edition", "number", "authority", "jurisdiction", "archive", "archive_location", "reviewed_title", "dimensions", "scale", "original_publisher", "original_publisher_place", "version", "genre"];
  const GROUP_KEYS = ["general", "titles", "container", "publication", "original", "numbering", "event", "review", "legal", "archive", "physical"];
  const PLACEHOLDERS = { DOI: "10.1038/nature14539", URL: "https://", ISBN: "978-0-465-02656-2", ISSN: "0028-0836", PMID: "271968", PMCID: "PMC1234567" };

  // Width, as a count of twelfths, for a field; the stylesheet names each width.
  function spanOf(width) {
    return [3, 4, 5, 6, 7, 8, 12].includes(width) ? width : 12;
  }

  function jsonOf(id) {
    const element = document.getElementById(id);
    return element ? JSON.parse(element.textContent) : {};
  }

  window.LiteratureEditor = { DateReader, NameParser, IdentifierChecker, RoleGroups, CitationKey };

  document.addEventListener("alpine:init", function () {
    // What the phone's Save bar follows: the editor says what mode it is in, whether
    // anything is unsaved and whether a save is under way.
    Alpine.data("literatureEditorStatus", function () {
      return {
        mode: "start",
        dirty: false,
        saving: false,
        init() {
          window.addEventListener("literature-editor-status", (event) => Object.assign(this, event.detail));
          window.dispatchEvent(new CustomEvent("literature-editor-hello"));
        },
      };
    });

    Alpine.data("literatureEditor", function () {
      return {
        config: {},
        mode: "start",
        state: { type: "", citation_key: "", citation_key_auto: true, fields: {}, contributors: [], identifiers: [], dates: {} },
        saved: null,
        errors: {},
        dirty: false,
        saving: false,
        submitted: false,
        source: "",
        filled: false,
        showAll: false,
        moreOpen: false,
        peopleOpen: false,
        showHelp: true,
        names: [],
        suggestions: [],
        suggestTurn: 0,
        suggestTimer: null,
        dateInputs: {},
        endShown: {},
        keywordDraft: "",
        pasteText: "",
        pasteRole: "author",
        detailsRow: null,
        dragFrom: null,
        initialKeys: new Set(),
        sent: { contributors: [], identifiers: [] },
        text: {},
        query: "",
        entries: [],
        finding: false,
        addingAll: false,
        refill: { busy: false, done: false, rows: [], message: "" },
        refillOpener: null,

        init() {
          const data = this.$root.dataset;
          this.config = jsonOf("literature-editor-config");
          this.errors = jsonOf("literature-editor-errors");
          this.mode = data.mode;
          this.showHelp = data.showHelp === "true";
          this.readText();
          this.state = this.normalise(clone(jsonOf("literature-editor-state")));
          this.setSaved();
          this.initialKeys = new Set(this.state.contributors.map((c) => c.key));
          this.syncDates();
          if (Object.keys(this.errors).length) this.revealErrors();
          this.$watch("state", () => {
            this.dirty = JSON.stringify(this.state) !== this.saved;
            this.autoKey();
            this.publish();
          }, { deep: true });
          this.$watch("mode", () => this.publish());
          this.$watch("dirty", () => this.publish());
          this.$watch("saving", () => this.publish());
          this.autoKey();
          window.addEventListener("beforeunload", (event) => {
            if (this.dirty && !this.submitted && this.mode === "edit") {
              event.preventDefault();
              event.returnValue = "";
            }
          });
          window.addEventListener("keydown", (event) => {
            if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s" && this.mode === "edit") {
              event.preventDefault();
              this.submit();
            }
          });
          window.addEventListener("literature-editor-hello", () => this.publish());
          window.addEventListener("hashchange", () => this.followHash());
          this.$nextTick(() => {
            this.publish();
            this.followHash();
          });
        },

        // ----- translated wording, handed over by the page -----
        readText() {
          const holder = document.querySelector("[data-editor-text]");
          if (!holder) return;
          for (const item of holder.querySelectorAll("[data-string]")) this.text[item.dataset.string] = item.textContent.trim();
        },
        t(key, values) {
          const found = this.text[key] || "";
          return values ? fill(found, values) : found;
        },
        // Two translated forms the page provides: "key.one" and "key.other".
        plural(key, count) {
          return this.t(count === 1 ? key + ".one" : key + ".other", { n: count });
        },

        normalise(state) {
          const next = state || {};
          next.fields = next.fields || {};
          next.dates = next.dates || {};
          if (next.citation_key_auto === undefined) next.citation_key_auto = !next.citation_key;
          next.contributors = (next.contributors || []).map((c) => Object.assign(NameParser.blank(c.role), c, { key: c.key || newKey() }));
          next.identifiers = (next.identifiers || []).map((i) => ({ key: newKey(), type: i.type, value: i.value, custom: !this.config.identifierTypes.includes(i.type) && !!i.type }));
          return next;
        },
        setSaved() {
          this.saved = JSON.stringify(this.state);
          this.dirty = false;
        },
        syncDates() {
          this.dateInputs = {};
          this.endShown = {};
          for (const [slot, d] of Object.entries(this.state.dates)) {
            this.dateInputs[slot] = { begin: d.begin || "", end: d.end || "" };
            if (d.end) this.endShown[slot] = true;
          }
        },

        // Replaces the whole state with one the server made. Marks it unsaved.
        load(state, source, filled = false) {
          this.state = this.normalise(clone(state));
          this.source = source || "";
          this.filled = filled;
          this.saved = null;
          this.dirty = true;
          this.errors = {};
          this.initialKeys = new Set(this.state.contributors.map((c) => c.key));
          this.syncDates();
          this.mode = "edit";
          this.autoKey();
        },

        // ----- the find box on the start screen -----
        get foundCount() {
          return this.entries.filter((entry) => entry.status === "found").length;
        },
        get severalFound() {
          return this.foundCount > 1;
        },
        // How many "Add all" stores: the found ones the catalogue does not hold already.
        get addableCount() {
          return this.entries.filter((entry) => entry.status === "found" && !entry.duplicates.length).length;
        },
        queryKey(event) {
          const text = this.query.trim();
          if (event.key === "Enter" && !event.shiftKey && !text.includes("\n") && !text.startsWith("@") && !text.startsWith("TY")) {
            event.preventDefault();
            this.find();
          }
        },
        async postJson(url, body) {
          const token = this.$refs.form.querySelector("input[name=csrfmiddlewaretoken]");
          const response = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json", Accept: "application/json", "X-CSRFToken": token ? token.value : "" },
            credentials: "same-origin",
            body: JSON.stringify(body),
          });
          return response.json();
        },
        useExample(value) {
          this.query = value;
          this.find();
        },
        newEntry(text, typed) {
          return { key: newKey(), text: text, typed: typed, status: "looking", source: "", typeLabel: "", citationHtml: "", drawn: false, state: null, duplicates: [], url: "", message: "" };
        },
        // Shows one answer of the lookup on its entry.
        fillEntry(entry, result) {
          if (!result.ok) {
            entry.status = "failed";
            entry.message = result.message;
            return;
          }
          entry.source = result.source;
          entry.typeLabel = result.type_label;
          entry.citationHtml = result.citation_html;
          entry.drawn = result.drawn;
          entry.state = result.state;
          entry.duplicates = result.duplicates;
          entry.status = "found";
        },
        // Splits what was pasted into items and looks each one up, none holding up another.
        async find() {
          const text = this.query.trim();
          if (!text || this.finding) return;
          this.finding = true;
          try {
            const answer = await this.postJson(this.config.lookup_split_url, { text: text });
            for (const item of answer.items) {
              if (this.entries.some((entry) => entry.text === item.text && entry.status !== "failed")) continue;
              this.entries = this.entries.filter((entry) => entry.text !== item.text);
              const entry = this.newEntry(item.text, item.typed);
              this.entries.unshift(entry);
              this.lookup(entry);
            }
            this.query = "";
          } catch {
            const entry = this.newEntry(text.slice(0, 80), text.slice(0, 80));
            entry.status = "failed";
            entry.message = this.t("find.unreachable");
            this.entries.unshift(entry);
          }
          this.finding = false;
        },
        // Asks the server about one item; a block holding several entries becomes several.
        async lookup(entry) {
          let results;
          try {
            results = (await this.postJson(this.config.lookup_url, { text: entry.text })).results;
          } catch {
            results = null;
          }
          const target = this.entries.find((other) => other.key === entry.key);
          if (!target) return;
          if (!results || !results.length) {
            this.fillEntry(target, { ok: false, message: this.t("find.unreachable") });
            return;
          }
          this.fillEntry(target, results[0]);
          const more = results.slice(1).map((result) => {
            const extra = this.newEntry(entry.text, entry.typed);
            this.fillEntry(extra, result);
            return extra;
          });
          this.entries.splice(this.entries.indexOf(target) + 1, 0, ...more);
        },
        // Stores a found reference as it is. Returns whether it was stored.
        async quickAdd(entry) {
          if (entry.status !== "found") return false;
          entry.status = "adding";
          entry.message = "";
          try {
            const answer = await this.postJson(this.$refs.form.getAttribute("action"), { state: entry.state, quick: true });
            if (answer.ok) {
              entry.url = answer.url;
              entry.status = "added";
              return true;
            }
            entry.status = "found";
            if (answer.errors) {
              entry.message = this.t("find.needs_look");
              this.review(entry, answer.errors);
              return false;
            }
          } catch {
            entry.status = "found";
          }
          entry.message = this.t("find.add_failed");
          return false;
        },
        // Stores every found reference with no warning, one after another, until one is refused.
        async addAll() {
          if (this.addingAll) return;
          this.addingAll = true;
          for (const entry of this.entries.filter((other) => other.status === "found" && !other.duplicates.length)) {
            if (!(await this.quickAdd(entry))) break;
          }
          this.addingAll = false;
        },
        // Opens a found reference in the editor, with the problems a refused add named.
        review(entry, errors) {
          this.load(entry.state, entry.source, true);
          if (errors) {
            this.errors = errors;
            this.revealErrors();
          }
          window.scrollTo({ top: 0 });
        },
        remove(entry) {
          this.entries = this.entries.filter((other) => other.key !== entry.key);
        },

        // ----- checking a stored reference against its DOI -----
        // The DOI row the check can ask about: one the form's own check accepts.
        get refillDoi() {
          return this.state.identifiers.some((row) => row.type === "DOI" && row.value.trim() && !this.identifierProblem(row));
        },
        get refillChosen() {
          return this.refill.rows.filter((row) => row.ticked).length;
        },
        refillShort(text) {
          return text.length > 220 ? text.slice(0, 220) + "…" : text;
        },
        async refillFromDoi() {
          if (!this.refillDoi) return;
          this.refill = { busy: true, done: false, rows: [], message: "" };
          this.refillOpener = document.activeElement;
          const dialog = this.$refs.refillDialog;
          dialog.showModal();
          dialog.querySelector("button").focus({ preventScroll: true });
          try {
            const answer = await this.postJson(this.config.refill_url, { state: this.payload() });
            this.refill = answer.ok
              ? { busy: false, done: true, rows: answer.rows, message: "" }
              : { busy: false, done: true, rows: [], message: answer.message };
          } catch {
            this.refill = { busy: false, done: true, rows: [], message: this.t("refill.unreachable") };
          }
        },
        // Hands focus back to the button that opened the dialog, leaving the page where it is.
        refillClosed() {
          if (this.refillOpener) this.refillOpener.focus({ preventScroll: true });
          this.refillOpener = null;
        },
        // Puts one ticked difference into the form's state.
        applyRefillRow(row) {
          if (row.kind === "type") this.state.type = row.value;
          if (row.kind === "field") this.state.fields[row.name] = row.value;
          if (row.kind === "date") {
            this.state.dates[row.name] = { begin: row.value.begin || "", end: row.value.end || "", text: row.value.text || "" };
            this.dateInputs[row.name] = { begin: row.value.begin || "", end: row.value.end || "" };
            if (row.value.end) this.endShown[row.name] = true;
          }
          if (row.kind === "identifier") {
            const held = this.state.identifiers.find((other) => other.type === row.name);
            if (held) held.value = row.value;
            else this.state.identifiers.push({ key: newKey(), type: row.name, value: row.value, custom: !this.config.identifierTypes.includes(row.name) });
          }
          if (row.kind === "contributors") {
            const incoming = row.value.map((c) => Object.assign(NameParser.blank(row.name), c, { id: null, key: newKey() }));
            const at = this.state.contributors.findIndex((c) => c.role === row.name);
            const others = this.state.contributors.filter((c) => c.role !== row.name);
            const place = at < 0 ? (row.name === "author" ? 0 : others.length) : at;
            others.splice(place, 0, ...incoming);
            this.state.contributors = others;
          }
        },
        // Fills the form with the ticked differences. Nothing is stored: saving does that.
        applyRefill() {
          const chosen = this.refill.rows.filter((row) => row.ticked);
          if (!chosen.length) return;
          for (const row of chosen) this.applyRefillRow(row);
          this.dirty = true;
          this.$refs.refillDialog.close();
          this.toast(this.plural("refill.applied", chosen.length));
        },

        // ----- what the bar and rail follow -----
        publish() {
          window.dispatchEvent(new CustomEvent("literature-editor-status", { detail: { mode: this.mode, dirty: this.dirty, saving: this.saving } }));
          window.dispatchEvent(new CustomEvent("literature-editor-draft", { detail: { csl: this.mode === "edit" ? this.toCsl() : null } }));
        },

        // ----- layout by type -----
        get typeInfo() {
          return this.config.types.find((t) => t.value === this.state.type) || null;
        },
        label(name) {
          return (this.config.typeLabels[this.state.type] || {})[name] || this.config.fields[name].label;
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
        isLong(name) {
          return LONG.has(name);
        },
        // The stylesheet names each width: literature-editor-span-4 and the like.
        spanClass(width) {
          return "literature-editor-span-" + width;
        },
        spanFor(name) {
          return NARROW.has(name) ? 4 : LONG.has(name) ? 12 : 6;
        },
        groupFields(type) {
          return (this.config.typeGroups[type] || []).flatMap((g) => this.config.groups[g] || []);
        },
        get primaryRows() {
          let rows = this.config.primary[this.state.type];
          if (!rows) {
            const names = this.groupFields(this.state.type).filter((n) => MAIN_FIELDS.includes(n));
            rows = [];
            let row = [];
            for (const n of names) {
              const span = NARROW.has(n) ? 4 : n === "container_title" ? 12 : 6;
              const used = row.reduce((total, f) => total + f[1], 0);
              if (used + span > 12) {
                rows.push(row);
                row = [];
              }
              row.push([n, span]);
            }
            if (row.length) rows.push(row);
          }
          return rows.map((r) => r.map(([name, span]) => ({ name: name, span: spanOf(span) })));
        },
        get primaryNames() {
          return new Set(this.primaryRows.flat().map((f) => f.name));
        },
        // Everything else the type uses, and anything already filled in, in the package's groups.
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
          return GROUP_KEYS.includes(group) ? this.t("group." + group) : group;
        },
        get moreFilled() {
          return this.moreGroups.reduce((n, g) => n + g.fields.filter((f) => this.has(f)).length, 0) + this.otherDates.filter((s) => this.dateHas(s)).length;
        },
        get mainDates() {
          const slots = ["issued", ...(this.config.typeDates[this.state.type] || [])].filter((s) => s !== "accessed");
          for (const s of Object.keys(this.state.dates)) {
            if (this.dateHas(s) && !["accessed", "submitted", "original-date"].includes(s) && !slots.includes(s)) slots.push(s);
          }
          return [...new Set(slots)];
        },
        get showAccessed() {
          return ["webpage", "post", "post-weblog"].includes(this.state.type) || this.dateHas("accessed") || this.state.identifiers.some((i) => i.type === "URL" && i.value);
        },
        get otherDates() {
          const shown = new Set([...this.mainDates, ...(this.showAccessed ? ["accessed"] : [])]);
          return this.config.dates.map((d) => d.value).filter((s) => !shown.has(s));
        },
        dateLabel(slot) {
          return (this.config.dates.find((d) => d.value === slot) || {}).label || slot;
        },
        get typicalRoles() {
          return this.config.typeRoles[this.state.type] || ["author"];
        },
        get roleButtons() {
          // The type's own roles first, in its order, then any other role a row already holds.
          const roles = [...this.typicalRoles];
          for (const row of this.state.contributors) {
            if (!roles.includes(row.role)) roles.push(row.role);
          }
          return roles.map((r) => this.config.roles.find((x) => x.value === r)).filter(Boolean);
        },
        get roleChoices() {
          const typical = new Set(this.typicalRoles);
          return {
            first: this.config.roles.filter((r) => typical.has(r.value)),
            rest: this.config.roles.filter((r) => !typical.has(r.value)),
          };
        },

        // ----- type -----
        chooseType(value) {
          this.state.type = value;
          if (!this.state.contributors.length) this.state.contributors.push(NameParser.blank(this.typicalRoles[0]));
          // The type and the blank row it adds are where editing starts, not a change.
          this.autoKey();
          this.setSaved();
          this.mode = "edit";
          const url = new URL(window.location.href);
          url.searchParams.set("type", value);
          history.replaceState(null, "", url);
          this.$nextTick(() => this.focusId("field-title"));
        },
        startOver() {
          if (this.dirty && !window.confirm(this.t("start.over.confirm"))) return;
          this.submitted = true;
          window.location.assign(this.$root.dataset.startUrl);
        },
        focusId(id) {
          const element = document.getElementById(id);
          if (element) element.focus();
        },

        // ----- citation key -----
        autoKey() {
          if (!this.state.citation_key_auto) return;
          const key = CitationKey.make(this.state);
          if (this.state.citation_key !== key) this.state.citation_key = key;
        },
        // Typing over the key makes it the person's own, in one step so the automatic
        // key cannot overwrite what was just typed.
        typeKey(value) {
          this.state.citation_key_auto = false;
          this.state.citation_key = value;
        },
        resetKey() {
          this.state.citation_key_auto = true;
          this.autoKey();
        },

        // ----- contributors -----
        addContributor(role, focus = true, focusRole = false) {
          const row = NameParser.blank(role || this.typicalRoles[0]);
          RoleGroups.insert(this.state.contributors, row, this.typicalRoles[0]);
          if (focus) this.$nextTick(() => this.focusId("contributor-" + row.key + (focusRole ? "-role" : "-family")));
          return row;
        },
        addOtherContributor() {
          this.addContributor("contributor", true, true);
        },
        // After a row goes, focus moves on: to the next row's remove button, else the previous
        // row's, else the control that adds one. The removal is announced politely.
        removed(list, i, prefix, adder, name) {
          this.$nextTick(() => {
            const row = list[i] || list[i - 1];
            if (row) this.focusId(prefix + row.key + "-remove");
            else {
              const add = document.querySelector(adder);
              if (add) add.focus();
            }
          });
          this.toast(this.t("removed", { name: name }));
        },
        removeContributor(i) {
          const name = this.rowLabel(this.state.contributors[i]);
          this.state.contributors.splice(i, 1);
          this.removed(this.state.contributors, i, "contributor-", "[data-editor-add-role]", name);
        },
        canMove(i, step) {
          return RoleGroups.canMove(this.state.contributors, i, step);
        },
        groupStart(i) {
          return RoleGroups.starts(this.state.contributors, i);
        },
        // A row given another role moves to the end of that role's group.
        regroup(row) {
          const list = this.state.contributors;
          list.splice(list.indexOf(row), 1);
          RoleGroups.insert(list, row, this.typicalRoles[0]);
          this.$nextTick(() => this.focusId("contributor-" + row.key + "-role"));
        },
        moveContributor(i, step) {
          if (!this.canMove(i, step)) return;
          const list = this.state.contributors;
          const j = i + step;
          [list[i], list[j]] = [list[j], list[i]];
          const key = list[j].key;
          this.$nextTick(() => {
            const row = document.querySelector('[data-row="' + key + '"]');
            const button = row && row.querySelector('[data-move="' + (step < 0 ? "up" : "down") + '"]');
            const target = button && !button.disabled ? button : row && row.querySelector("[data-handle]");
            if (target) target.focus();
          });
        },
        dragStart(i, event) {
          this.dragFrom = i;
          event.dataTransfer.effectAllowed = "move";
          event.dataTransfer.setData("text/plain", String(i));
        },
        dragOver(i, event) {
          if (this.dragFrom === null) return;
          const list = this.state.contributors;
          if (list[i].role !== list[this.dragFrom].role) {
            event.dataTransfer.dropEffect = "none";
            return;
          }
          event.preventDefault();
          if (i === this.dragFrom) return;
          const [row] = list.splice(this.dragFrom, 1);
          list.splice(i, 0, row);
          this.dragFrom = i;
        },
        dragEnd() {
          this.dragFrom = null;
        },
        handleKey(i, event) {
          if (!event.altKey) return;
          if (event.key === "ArrowUp") {
            event.preventDefault();
            this.moveContributor(i, -1);
          } else if (event.key === "ArrowDown") {
            event.preventDefault();
            this.moveContributor(i, 1);
          }
        },
        // Enter in a name box goes to the next row; in the last row it starts one.
        enterNext(i, event) {
          event.preventDefault();
          const list = this.state.contributors;
          const row = list[i];
          if (i === list.length - 1) {
            if (!row.family && !row.literal) return;
            this.addContributor(row.role);
          } else {
            const next = list[i + 1];
            this.focusId("contributor-" + next.key + (next.org ? "-literal" : "-family"));
          }
        },
        // A suggestion picked from the list arrives as "Family, Given".
        familyChanged(row) {
          if (row.family.includes(", ") && this.suggestions.includes(row.family)) {
            const [family, given] = row.family.split(", ");
            row.family = family;
            row.given = given;
          }
        },
        familyPasted(row, event) {
          const text = (event.clipboardData || window.clipboardData).getData("text");
          if (!text) return;
          const many = NameParser.list(text);
          if (many.length > 1) {
            event.preventDefault();
            many.forEach((n) => {
              n.role = row.role;
            });
            this.state.contributors.splice(this.state.contributors.indexOf(row), 1, ...many);
            this.toast(this.plural("names.added", many.length));
          } else if (many.length === 1 && !row.given && (text.includes(",") || text.trim().split(/\s+/).length > 1)) {
            event.preventDefault();
            const [one] = many;
            Object.assign(row, { family: one.family, given: one.given, non_dropping_particle: one.non_dropping_particle, suffix: one.suffix, org: one.org, literal: one.literal });
          }
        },
        // Names complete from the server as the person types: never an id, never a stored record.
        suggest(event) {
          clearTimeout(this.suggestTimer);
          const query = event.target.value.trim();
          const url = this.$root.dataset.nameSuggestionsUrl;
          if (query.length < 2 || !url) {
            this.suggestions = [];
            return;
          }
          this.suggestTimer = setTimeout(async () => {
            this.suggestTurn += 1;
            const turn = this.suggestTurn;
            try {
              const response = await fetch(url + "?" + new URLSearchParams({ q: query }), { headers: { Accept: "application/json" }, credentials: "same-origin" });
              if (!response.ok) return;
              const answer = await response.json();
              if (turn !== this.suggestTurn) return;
              const list = Array.isArray(answer) ? answer : answer.names || answer.results || [];
              this.suggestions = list.map((n) => (typeof n === "string" ? n : n.label || n.name || "")).filter(Boolean);
            } catch {
              this.suggestions = [];
            }
          }, 250);
        },
        get pastePreview() {
          return this.pasteText.trim() ? NameParser.list(this.pasteText) : [];
        },
        openPaste(role) {
          this.pasteRole = role || "author";
          this.pasteText = "";
          this.$refs.pasteDialog.showModal();
          this.$nextTick(() => this.$refs.pasteArea.focus());
        },
        applyPaste() {
          const rows = this.pastePreview.map((r) => Object.assign(r, { role: this.pasteRole }));
          // An empty row does not stay above the names pasted in.
          this.state.contributors = this.state.contributors.filter((c) => c.family || c.literal || c.given);
          for (const row of rows) RoleGroups.insert(this.state.contributors, row, this.typicalRoles[0]);
          this.$refs.pasteDialog.close();
          this.toast(this.plural("names.added", rows.length));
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
        // More than twelve rows fold after ten; a row added here or with a problem always shows.
        get peopleFolded() {
          return !this.peopleOpen && this.state.contributors.length > 12;
        },
        peopleShown(i, row) {
          if (!this.peopleFolded || i < 10) return true;
          if (!this.initialKeys.has(row.key)) return true;
          return ROW_KEYS.some((part) => this.errors["contributors." + i + "." + part]);
        },
        get contributorSummary() {
          const n = this.state.contributors.filter((c) => c.family || c.literal).length;
          return n ? this.plural("people", n) : "";
        },
        rowLabel(row) {
          return this.displayName(row) || this.t("this.name");
        },

        // ----- identifiers -----
        addIdentifier(type) {
          const existing = this.state.identifiers.find((i) => i.type === type && type !== "");
          if (existing) {
            this.$nextTick(() => this.focusId("identifier-" + existing.key));
            return;
          }
          const row = { key: newKey(), type: type, value: "", custom: type === "" };
          this.state.identifiers.push(row);
          this.$nextTick(() => this.focusId(type === "" ? "identifier-" + row.key + "-type" : "identifier-" + row.key));
        },
        removeIdentifier(i) {
          const name = this.state.identifiers[i].type || this.t("error.identifier");
          this.state.identifiers.splice(i, 1);
          this.removed(this.state.identifiers, i, "identifier-", "[data-editor-add-identifier]", name);
        },
        identifierProblem(row) {
          const key = IdentifierChecker.problem(row.type, row.value, this.config.identifierPatterns);
          return key ? this.t(key) : "";
        },
        identifierState(row, i) {
          if (this.err("identifiers." + i + ".value") || (row.value && this.identifierProblem(row))) return "input-error";
          return row.value && ["DOI", "ISBN", "ISSN"].includes(row.type) ? "input-success" : "";
        },
        identifierPlaceholder(type) {
          return PLACEHOLDERS[type] || "";
        },
        tidyIdentifier(row) {
          row.value = row.type === "DOI" ? IdentifierChecker.trimDoi(row.value) : row.value.trim();
        },
        linkFor(row) {
          if (!row.value || this.identifierProblem(row)) return "";
          if (row.type === "URL") return row.value;
          if (row.type === "DOI") return "https://doi.org/" + row.value;
          return "";
        },
        get missingIdentifierTypes() {
          return this.config.identifierTypes.filter((t) => !this.state.identifiers.some((i) => i.type === t));
        },

        // ----- dates -----
        dateHas(slot) {
          const d = this.state.dates[slot];
          return !!(d && (d.begin || d.text));
        },
        dateInput(slot, which) {
          return (this.dateInputs[slot] || {})[which] || "";
        },
        setDate(slot, which, text) {
          this.dateInputs[slot] = this.dateInputs[slot] || { begin: "", end: "" };
          this.dateInputs[slot][which] = text;
          const read = DateReader.read(text);
          const d = this.state.dates[slot] || (this.state.dates[slot] = { begin: "", end: "", text: "" });
          d[which] = read.ok ? read.iso : "";
          if (read.ok) delete this.errors["dates." + slot + "." + which];
        },
        // What to say under a date box: how it was read, or how to write it.
        dateNote(slot, which) {
          const text = this.dateInput(slot, which);
          if (!text) return null;
          const read = DateReader.read(text);
          if (!read.ok) return { bad: true, text: this.t("date.bad") };
          if (/^\d{4}$/.test(text.trim())) return null;
          return {
            bad: false,
            text: DateReader.say(read.iso, {
              full: (day, month, year) => this.t("date.say.full", { day, month, year }),
              month: (month, year) => this.t("date.say.month", { month, year }),
            }),
          };
        },
        tidyDate(slot, which) {
          const read = DateReader.read(this.dateInput(slot, which));
          if (read.ok && read.iso) this.dateInputs[slot][which] = read.iso;
        },
        showEnd(slot) {
          this.endShown[slot] = true;
          this.$nextTick(() => this.focusId("date-" + slot + "-end"));
        },
        removeEnd(slot) {
          this.endShown[slot] = false;
          if (this.dateInputs[slot]) this.dateInputs[slot].end = "";
          if (this.state.dates[slot]) this.state.dates[slot].end = "";
          delete this.errors["dates." + slot + ".end"];
          this.$nextTick(() => this.focusId("date-" + slot));
        },
        importedText(slot) {
          const d = this.state.dates[slot];
          return d && d.text && !d.begin ? d.text : "";
        },
        today(slot) {
          const now = new Date();
          this.setDate(slot, "begin", now.getFullYear() + "-" + pad(now.getMonth() + 1) + "-" + pad(now.getDate()));
        },
        dateProblem(slot, which) {
          const note = this.dateNote(slot, which);
          return this.err("dates." + slot + "." + which) || (note && note.bad ? note.text : "");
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
        keywordKey(event) {
          if (event.key === "Enter" || event.key === ",") {
            event.preventDefault();
            this.addKeyword();
          } else if (event.key === "Backspace" && !this.keywordDraft && this.keywords.length) {
            this.removeKeyword(this.keywords.length - 1);
          }
        },

        // ----- the draft, as the citation formatter reads it -----
        toCsl() {
          const s = this.state;
          const csl = { id: s.citation_key || "preview", type: s.type || "document" };
          for (const [name, value] of Object.entries(s.fields)) {
            if (value && String(value).trim()) csl[this.config.cslKeys[name] || name] = String(value).trim();
          }
          for (const c of s.contributors) {
            if (!c.family && !c.literal) continue;
            const name = c.org ? { literal: c.literal } : { family: c.family, given: c.given };
            if (!c.org) {
              if (c.non_dropping_particle) name["non-dropping-particle"] = c.non_dropping_particle;
              if (c.dropping_particle) name["dropping-particle"] = c.dropping_particle;
              if (c.suffix) name.suffix = c.suffix;
            }
            (csl[c.role] = csl[c.role] || []).push(name);
          }
          for (const i of s.identifiers) {
            if (i.value && this.config.identifierTypes.includes(i.type)) csl[i.type] = i.value.trim();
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
        go(name) {
          if (name === "more") this.moreOpen = true;
          const element = document.getElementById("sec-" + name);
          if (element) element.scrollIntoView({ behavior: "smooth", block: "start" });
        },

        // ----- problems -----
        err(path) {
          return this.errors[path] || "";
        },
        rowErr(i, part) {
          return this.errors["contributors." + i + "." + part] || "";
        },
        // The problem of a part that is set in the name dialog, drawn on the row.
        detailsErr(i) {
          const part = DETAIL_KEYS.find((key) => this.rowErr(i, key));
          return part ? this.rowErr(i, part) : "";
        },
        // What names a problem in the list: its row or field. A problem that belongs to no
        // row (too many rows, a malformed part) has none, and the list shows its message alone.
        problemLabel(path) {
          const p = path.split(".");
          if (p[0] === "fields") return this.config.fields[p[1]] ? this.label(p[1]) : p[1];
          if (p[0] === "contributors" && p[1] !== undefined) return this.t("error.contributor", { n: +p[1] + 1 });
          if (p[0] === "identifiers" && p[1] !== undefined) return (this.state.identifiers[+p[1]] || {}).type || this.t("error.identifier");
          if (p[0] === "dates" && p[1] !== undefined) return this.dateLabel(p[1]) + (p[2] === "end" ? " (" + this.t("date.end.short") + ")" : "");
          if (p[0] === "type") return this.t("error.type");
          if (p[0] === "citation_key") return this.t("error.citation_key");
          return "";
        },
        get errorList() {
          return Object.entries(this.errors).map(([path, message]) => ({ path: path, label: this.problemLabel(path), message: message }));
        },
        get errorHeading() {
          return this.plural("problems", this.errorList.length);
        },
        targetFor(path) {
          const p = path.split(".");
          if (p[0] === "fields") return "field-" + p[1];
          if (p[0] === "contributors") {
            const row = this.state.contributors[+p[1]];
            const part = DETAIL_KEYS.includes(p[2]) ? "details" : p[2] || "family";
            return row ? "contributor-" + row.key + "-" + part : "contributors";
          }
          if (p[0] === "identifiers") {
            const row = this.state.identifiers[+p[1]];
            return row ? "identifier-" + row.key : "find";
          }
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
          this.$nextTick(() => {
            const box = document.getElementById("editor-problems");
            if (box) {
              box.scrollIntoView({ block: "center" });
              box.focus();
            }
          });
        },
        // Opens whatever hides a field, then scrolls to it, focuses it and marks it for a moment.
        reveal(id) {
          if (!id) return;
          const field = id.startsWith("field-") ? id.slice(6) : "";
          const fixed = ["type", "citation_key", "title", "abstract"];
          if (field && !fixed.includes(field) && !this.primaryNames.has(field) && !this.config.ownPlace.includes(field)) {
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
              const element = document.getElementById(id);
              if (!element) return;
              element.scrollIntoView({ behavior: "smooth", block: "center" });
              element.focus({ preventScroll: true });
              element.classList.add("literature-editor-flash");
              setTimeout(() => element.classList.remove("literature-editor-flash"), 2200);
            }, 50);
          });
        },
        // A link from the reference page: "#field-page", "#identifier-DOI", "#date-accessed", "#contributors-editor".
        followHash() {
          let hash;
          try {
            hash = decodeURIComponent(window.location.hash.slice(1));
          } catch {
            return;
          }
          if (!hash || this.mode !== "edit") return;
          if (hash.startsWith("identifier-")) {
            const type = hash.slice(11);
            if (!this.config.identifierTypes.includes(type)) return;
            let row = this.state.identifiers.find((i) => i.type === type);
            if (!row) {
              this.addIdentifier(type);
              row = this.state.identifiers[this.state.identifiers.length - 1];
            }
            this.$nextTick(() => this.reveal("identifier-" + row.key));
          } else if (hash.startsWith("contributors")) {
            const role = hash.split("-").slice(1).join("-") || "author";
            if (!this.config.roles.some((known) => known.value === role)) return;
            const row = this.addContributor(role, false);
            this.$nextTick(() => this.reveal("contributor-" + row.key + "-family"));
          } else if (hash.startsWith("date-") || hash.startsWith("field-")) {
            this.reveal(hash);
          }
        },

        // ----- saving -----
        // What is posted: rows left empty are dropped. The server's problems name rows by
        // their place in what was posted, so the places are kept to name them again.
        payload() {
          const s = clone(this.state);
          this.sent = { contributors: [], identifiers: [] };
          s.contributors = s.contributors.filter((c, i) => {
            const kept = c.family || c.given || c.literal;
            if (kept) this.sent.contributors.push(i);
            return kept;
          }).map((c) => {
            delete c.key;
            return c;
          });
          s.identifiers = s.identifiers.filter((row, i) => {
            const kept = row.value && row.value.trim();
            if (kept) this.sent.identifiers.push(i);
            return kept;
          }).map((i) => ({ type: (i.type || "").trim(), value: i.value.trim() }));
          return s;
        },
        // The server's problems, named by the rows as they are on the page.
        placeProblems(problems) {
          const placed = {};
          for (const [path, message] of Object.entries(problems)) {
            const p = path.split(".");
            const rows = this.sent[p[0]];
            if (rows && rows[+p[1]] !== undefined) p[1] = String(rows[+p[1]]);
            placed[p.join(".")] = message;
          }
          return placed;
        },
        clientCheck() {
          const errors = {};
          if (!this.state.type) errors.type = this.t("type.required");
          this.state.identifiers.forEach((row, i) => {
            const problem = this.identifierProblem(row);
            if (problem) errors["identifiers." + i + ".value"] = problem;
          });
          for (const [slot, text] of Object.entries(this.dateInputs)) {
            for (const which of ["begin", "end"]) {
              if (text[which] && !DateReader.read(text[which]).ok) errors["dates." + slot + "." + which] = this.t("date.error");
            }
          }
          return errors;
        },
        async submit() {
          if (this.saving) return;
          const errors = this.clientCheck();
          if (Object.keys(errors).length) {
            this.errors = errors;
            this.revealErrors();
            return;
          }
          this.saving = true;
          const form = this.$refs.form;
          const token = form.querySelector("input[name=csrfmiddlewaretoken]");
          try {
            const response = await fetch(form.getAttribute("action"), {
              method: "POST",
              headers: { "Content-Type": "application/json", Accept: "application/json", "X-CSRFToken": token ? token.value : "" },
              credentials: "same-origin",
              body: JSON.stringify({ state: this.payload() }),
            });
            const answer = await response.json();
            if (answer.ok) {
              this.submitted = true;
              window.location.assign(answer.url);
              return;
            }
            this.errors = answer.errors ? this.placeProblems(answer.errors) : { "": this.t("save.failed") };
          } catch {
            this.errors = { "": this.t("save.failed") };
          }
          this.saving = false;
          this.revealErrors();
        },

        toast(message) {
          window.dispatchEvent(new CustomEvent("literature-toast", { detail: message }));
        },
      };
    });
  });
})();
