/**
 * shared_base.js — TitanKron V0.9 Native Web Component base helper.
 *
 * Prevents CSS font/color/box-sizing inheritance leaks into Shadow DOM
 * while keeping shared Web Components (<sh-*>) lightweight and standard.
 * Zero regex. Safe in both browser and headless Node tests.
 */
(function (root) {
  "use strict";

  const BASE_SHADOW_RESET = [
    ":host {",
    "  display: block;",
    "  box-sizing: border-box;",
    "  font-family: var(--sh-font-body, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif);",
    "  font-size: var(--sh-text-base, 16px);",
    "  line-height: var(--sh-line-height, 1.5);",
    "  color: var(--sh-text, #111827);",
    "  text-align: left;",
    "}",
    ":host([hidden]) { display: none !important; }",
    ":host *, :host *::before, :host *::after { box-sizing: border-box; }",
  ].join("\n");

  const BaseElement = typeof HTMLElement !== "undefined" ? HTMLElement : function () {};

  class TKSharedElement extends BaseElement {
    constructor() {
      super();
      if (typeof this.attachShadow === "function" && !this.shadowRoot) {
        this.attachShadow({ mode: "open" });
      }
    }

    renderShadow(cssText, htmlText) {
      if (!this.shadowRoot) {
        return;
      }
      const stylePart = "<style>" + BASE_SHADOW_RESET + "\n" + String(cssText || "") + "</style>";
      const Core = root.IsolatedFrameworkCore;
      if (Core && typeof Core.setSanitizedHtml === "function") {
        Core.setSanitizedHtml(this.shadowRoot, stylePart + String(htmlText || ""));
      } else {
        this.shadowRoot.innerHTML = stylePart + String(htmlText || "");
      }
    }

    emitShared(eventName, detail) {
      if (typeof CustomEvent === "undefined" || typeof this.dispatchEvent !== "function") {
        return false;
      }
      return this.dispatchEvent(
        new CustomEvent(String(eventName), {
          detail: detail === undefined ? {} : detail,
          bubbles: true,
          composed: true,
        })
      );
    }
  }

  root.TKSharedElement = TKSharedElement;
  root.TK_SHARED_SHADOW_RESET = BASE_SHADOW_RESET;
})(typeof globalThis !== "undefined" ? globalThis : window);
