// Formats a reference in a citation style, the way reference managers do: citeproc-js through
// citation-js, with the CSL styles themselves. Loaded once, on first use, because the engine is
// large. Exposes window.refCite.format(csl, style) and the Alpine component refCiteCard.
(function () {
  "use strict";
  if (window.refCite) return;

  const root = document.currentScript.src.replace(/cite\.js.*$/, "");
  const BUILT_IN = { vancouver: "vancouver" };
  let engine = null;
  const loaded = {};

  function loadEngine() {
    if (engine) return engine;
    engine = new Promise(function (resolve, reject) {
      const s = document.createElement("script");
      s.src = root + "vendor/citation.min.js";
      s.onload = function () {
        resolve(window.require ? window.require("citation-js") : window.Cite);
      };
      s.onerror = reject;
      document.head.appendChild(s);
    });
    return engine;
  }

  async function template(Cite, style) {
    if (BUILT_IN[style]) return BUILT_IN[style];
    const name = "rp-" + style;
    if (!loaded[name]) {
      loaded[name] = fetch(root + "vendor/styles/" + style + ".csl")
        .then(function (r) { return r.text(); })
        .then(function (xml) {
          const cfg = Cite.plugins && Cite.plugins.config && Cite.plugins.config.get("@csl");
          if (cfg && cfg.templates) cfg.templates.add(name, xml);
          else Cite.CSL.register.addTemplate(name, xml);
        });
    }
    await loaded[name];
    return name;
  }

  function clean(csl) {
    const out = JSON.parse(JSON.stringify(csl || {}));
    out.id = out.id || "ref";
    if (!out["citation-key"]) out["citation-key"] = out.id;
    for (const k of Object.keys(out)) {
      if (out[k] === "" || out[k] == null || (Array.isArray(out[k]) && !out[k].length)) delete out[k];
    }
    return out;
  }

  async function format(csl, style) {
    const Cite = await loadEngine();
    const t = await template(Cite, style);
    const cite = new Cite(clean(csl));
    const html = cite.format("bibliography", { format: "html", template: t, lang: "en-US" });
    // Numbered styles number the list; one copied reference carries no number.
    const text = cite.format("bibliography", { format: "text", template: t, lang: "en-US" }).trim().replace(/^(\[\d+\]|\d+\.)\s*/, "");
    let inText = "";
    try {
      inText = cite.format("citation", { format: "text", template: t, lang: "en-US" }).trim();
    } catch (e) { /* some styles have no in-text form */ }
    // Only the entry itself, without citeproc's wrapping divs.
    const holder = document.createElement("div");
    holder.innerHTML = html;
    const entry = holder.querySelector(".csl-entry") || holder;
    entry.querySelectorAll(".csl-left-margin").forEach(function (n) { n.remove(); });
    return { html: entry.innerHTML.trim(), text: text, inText: inText };
  }

  async function exportAs(csl, kind) {
    const Cite = await loadEngine();
    const cite = new Cite(clean(csl));
    if (kind === "bibtex") return cite.format("bibtex");
    if (kind === "ris") return cite.format("ris");
    return JSON.stringify([clean(csl)], null, 2);
  }

  async function copyRich(html, text) {
    try {
      if (window.ClipboardItem && navigator.clipboard.write) {
        await navigator.clipboard.write([
          new ClipboardItem({
            "text/html": new Blob([html], { type: "text/html" }),
            "text/plain": new Blob([text], { type: "text/plain" }),
          }),
        ]);
        return true;
      }
    } catch (e) { /* fall back to plain text */ }
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch (e) {
      const area = document.createElement("textarea");
      area.value = text;
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
      return true;
    }
  }

  function download(name, body, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([body], { type: type }));
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  }

  function toast(message) {
    window.dispatchEvent(new CustomEvent("refpages-toast", { detail: message }));
  }

  // Whether the preview bar is open is remembered in the browser, across pages and reloads.
  // It is how the page is laid out, not something a person has stored, so it stays local.
  const PREVIEW_KEY = "refpages.preview.open";
  window.refPreviewOpen = function () {
    const saved = localStorage.getItem(PREVIEW_KEY);
    if (saved === null) return window.innerWidth >= 1024;
    return saved === "1";
  };
  window.refPreviewRemember = function (open) {
    localStorage.setItem(PREVIEW_KEY, open ? "1" : "0");
  };

  window.refCite = { format: format, exportAs: exportAs, copyRich: copyRich, download: download, toast: toast, loadEngine: loadEngine };

  document.addEventListener("alpine:init", function () {
    // The cite card on the reference page.
    Alpine.data("refCiteCard", function (csl, style, styleNames, saveUrl, csrf, key) {
      return {
        csl: csl,
        style: style,
        styleNames: styleNames,
        html: "",
        text: "",
        inText: "",
        busy: true,
        failed: false,
        copied: "",
        open: true,
        async init() {
          await this.render();
          this.$watch("style", async (value) => {
            if (saveUrl) {
              fetch(saveUrl, {
                method: "POST",
                headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
                body: JSON.stringify({ style: value }),
                keepalive: true,
              });
            }
            await this.render();
          });
          window.addEventListener("refpages-copy-citation", () => this.copy());
        },
        async render() {
          this.busy = true;
          try {
            const out = await format(this.csl, this.style);
            this.html = out.html;
            this.text = out.text;
            this.inText = out.inText;
            this.failed = false;
          } catch (e) {
            console.warn(e);
            this.failed = true;
          }
          this.busy = false;
        },
        async copy() {
          if (this.busy) await this.render();
          await copyRich(this.html, this.text);
          this.flash("entry");
          toast(this.styleNames[this.style] + " citation copied");
        },
        async copyInText() {
          await navigator.clipboard.writeText(this.inText);
          this.flash("intext");
          toast("In-text citation copied");
        },
        async exportFile(kind) {
          const body = await exportAs(this.csl, kind);
          const ext = { bibtex: "bib", ris: "ris", csl: "json" }[kind];
          const type = { bibtex: "application/x-bibtex", ris: "application/x-research-info-systems", csl: "application/json" }[kind];
          download((key || "reference") + "." + ext, body, type);
          toast({ bibtex: "BibTeX", ris: "RIS", csl: "CSL JSON" }[kind] + " downloaded");
        },
        async copyExport(kind) {
          const body = await exportAs(this.csl, kind);
          await navigator.clipboard.writeText(body);
          toast({ bibtex: "BibTeX", ris: "RIS", csl: "CSL JSON" }[kind] + " copied");
        },
        flash(what) {
          this.copied = what;
          setTimeout(() => { if (this.copied === what) this.copied = ""; }, 1800);
        },
      };
    });

    // A one-line copy button for an identifier, a key or a link.
    Alpine.data("refCopy", function (value, label) {
      return {
        done: false,
        async copy() {
          try { await navigator.clipboard.writeText(value); } catch (e) { /* ignored */ }
          this.done = true;
          toast((label || "Value") + " copied");
          setTimeout(() => { this.done = false; }, 1500);
        },
      };
    });

    // The toast every copy and download reports through.
    Alpine.data("refToasts", function () {
      return {
        items: [],
        init() {
          window.addEventListener("refpages-toast", (e) => {
            const id = Math.random();
            this.items.push({ id: id, text: e.detail });
            setTimeout(() => { this.items = this.items.filter((i) => i.id !== id); }, 2200);
          });
        },
      };
    });
  });
})();
