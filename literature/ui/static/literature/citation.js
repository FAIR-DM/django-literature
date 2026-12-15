// The citation bar's behaviour: it folds, redraws the citation when the style changes and
// copies the citation and its in-text form. The page arrives with both already drawn by the
// server, so nothing here is needed to read them. Text shown to the reader arrives from the
// template as data- attributes, already translated.
//
// On the editor's page the bar is a draft bar: it starts hidden, shows once the editor is on
// its form (literature-editor-status), and draws what the editor sends with each change
// (literature-editor-draft, a CSL record or null) by posting it, with the style, to the draft
// address. Changes are drawn a moment after the last one.
// Registered on alpine:init: a plain script at the foot of the page runs before deferred ones.
(function () {
  "use strict";
  if (window.literatureCitationLoaded) return;
  window.literatureCitationLoaded = true;

  // Whether the bar is open is how the page is laid out, not something a person has stored,
  // so it stays in the browser.
  const OPEN_KEY = "literature.preview.open";
  const WIDE_SCREEN = 1024;
  const DRAFT_DELAY = 300;

  function savedOpen() {
    const saved = localStorage.getItem(OPEN_KEY);
    if (saved === null) return window.innerWidth >= WIDE_SCREEN;
    return saved === "1";
  }

  function rememberOpen(open) {
    localStorage.setItem(OPEN_KEY, open ? "1" : "0");
  }

  function toast(message) {
    window.dispatchEvent(new CustomEvent("literature-toast", { detail: message }));
  }

  // An Export link is an ordinary link: the download works without this script. The
  // script only says so, through the same toast list the copies use.
  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[data-literature-export]");
    if (link && link.dataset.downloaded) toast(link.dataset.downloaded);
  });

  // Puts formatted text and plain text on the clipboard together, and plain text alone where
  // the browser cannot write formatted text or when no formatted text is given.
  async function copyRich(html, text) {
    try {
      if (html && window.ClipboardItem && navigator.clipboard.write) {
        await navigator.clipboard.write([
          new ClipboardItem({
            "text/html": new Blob([html], { type: "text/html" }),
            "text/plain": new Blob([text], { type: "text/plain" }),
          }),
        ]);
        return;
      }
    } catch {
      // Falls back to plain text below.
    }
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const area = document.createElement("textarea");
      area.value = text;
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
    }
  }

  document.addEventListener("alpine:init", function () {
    Alpine.data("literatureCitation", function () {
      return {
        style: "",
        html: "",
        text: "",
        inText: "",
        inTextHtml: "",
        busy: false,
        failed: false,
        empty: false,
        visible: true,
        draftUrl: "",
        csl: null,
        draftTimer: null,
        copied: "",
        open: true,
        turn: 0,
        init() {
          const data = this.$root.dataset;
          this.style = data.style;
          this.html = data.html;
          this.text = data.text;
          this.inText = data.inText;
          this.inTextHtml = data.inTextHtml;
          this.draftUrl = data.draftUrl || "";
          this.failed = !this.draftUrl && data.html === "";
          this.empty = !!this.draftUrl;
          this.visible = !this.draftUrl;
          this.open = savedOpen();
          this.$watch("open", rememberOpen);
          this.$watch("style", (value) => this.change(value));
          if (this.draftUrl) this.followEditor();
        },
        // The editor says when it is on its form and what the draft reads so far.
        followEditor() {
          window.addEventListener("literature-editor-status", (event) => {
            this.visible = event.detail.mode === "edit";
          });
          window.addEventListener("literature-editor-draft", (event) => {
            this.csl = event.detail.csl;
            clearTimeout(this.draftTimer);
            this.draftTimer = setTimeout(() => this.render(this.style), DRAFT_DELAY);
          });
          window.dispatchEvent(new CustomEvent("literature-editor-hello"));
        },
        async change(value) {
          this.save(value);
          await this.render(value);
        },
        // Each save waits for the one before, so the last choice is stored last.
        // A failed save leaves the redrawn page as it is.
        save(value) {
          const data = this.$root.dataset;
          if (!data.styleUrl) return;
          const send = () =>
            fetch(data.styleUrl, {
              method: "POST",
              headers: { "X-CSRFToken": data.csrfToken },
              body: new URLSearchParams({ style: value }),
              credentials: "same-origin",
              keepalive: true,
            });
          this.saving = (this.saving || Promise.resolve())
            .then(send)
            .catch(function () {});
        },
        async render(value) {
          this.turn += 1;
          const turn = this.turn;
          if (this.draftUrl && !this.csl) {
            this.empty = true;
            this.failed = false;
            this.busy = false;
            this.html = this.text = this.inText = this.inTextHtml = "";
            return;
          }
          this.busy = true;
          let drawn = null;
          try {
            const response = await (this.draftUrl ? this.fetchDraft(value) : this.fetchStored(value));
            if (response.ok) drawn = await response.json();
          } catch {
            drawn = null;
          }
          if (turn !== this.turn) return;
          // The draft's answer that it cannot draw this yet is the hint to fill it in;
          // only a draw that failed to be asked or answered is a failure.
          this.empty = !!this.draftUrl && !!drawn && !drawn.drawn;
          this.failed = !this.empty && (!drawn || !drawn.drawn);
          this.html = this.failed ? "" : drawn.html;
          this.text = this.failed ? "" : drawn.text;
          this.inText = this.failed ? "" : drawn.in_text || "";
          this.inTextHtml = this.failed ? "" : drawn.in_text_html || "";
          this.busy = false;
        },
        fetchStored(value) {
          const url = new URL(this.$root.dataset.citationUrl, window.location.href);
          url.searchParams.set("style", value);
          return fetch(url, { headers: { Accept: "application/json" }, credentials: "same-origin" });
        },
        fetchDraft(value) {
          return fetch(this.draftUrl, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              Accept: "application/json",
              "X-CSRFToken": this.$root.dataset.csrfToken,
            },
            credentials: "same-origin",
            body: JSON.stringify({ style: value, csl: this.csl }),
          });
        },
        async copy() {
          if (this.busy || this.failed) return;
          await copyRich(this.html, this.text);
          this.flash("entry");
          const label = this.$refs.style.selectedOptions[0].text;
          toast(this.$root.dataset.copied.replace("{style}", label));
        },
        async copyInText() {
          await copyRich("", this.inText);
          this.flash("in-text");
          toast(this.$root.dataset.inTextCopied);
        },
        flash(what) {
          this.copied = what;
          setTimeout(() => {
            if (this.copied === what) this.copied = "";
          }, 1800);
        },
      };
    });

    Alpine.data("literatureToasts", function () {
      return {
        items: [],
        count: 0,
        init() {
          window.addEventListener("literature-toast", (event) => {
            this.count += 1;
            const id = this.count;
            this.items.push({ id: id, text: event.detail });
            setTimeout(() => {
              this.items = this.items.filter((item) => item.id !== id);
            }, 2200);
          });
        },
      };
    });
  });
})();
