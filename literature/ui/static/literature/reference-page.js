// The reference page's small behaviours: copying a value (an identifier, the citation key,
// the page's address) with a confirmation in the toast list the preview bar also uses.
// The text shown to the reader arrives from the template as data- attributes, already
// translated.
// Registered on alpine:init: a plain script at the foot of the page runs before deferred ones.
(function () {
  "use strict";
  if (window.literatureReferencePageLoaded) return;
  window.literatureReferencePageLoaded = true;

  async function writeText(text) {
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
    // Copies data-copy-value, or this page's address when the element asks for it with
    // data-copy-address, and says so with data-copied.
    Alpine.data("literatureCopy", function () {
      return {
        done: false,
        async copy() {
          const data = this.$root.dataset;
          const value = "copyAddress" in data ? window.location.href : data.copyValue;
          await writeText(value);
          this.done = true;
          window.dispatchEvent(new CustomEvent("literature-toast", { detail: data.copied }));
          setTimeout(() => {
            this.done = false;
          }, 1500);
        },
      };
    });
  });
})();
