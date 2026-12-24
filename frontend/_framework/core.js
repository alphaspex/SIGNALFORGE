/**
 * core.js — TitanKron V0.9 JS browser runtime foundation.
 *
 * Serves shared_base.js, bus.js, and engine.js.
 * - Load-once guard.
 * - ZERO REGEX anywhere (plain string operations only).
 * - LOG_CHUNK_SIZE = 1000 (entry count only).
 * - Clean HTML DOM sanitizer & isolated script runner (no // >>> markers).
 */
(function (root) {
  "use strict";

  if (root.__ISOLATED_CORE_LOADED__) {
    throw new Error("framework/core.js was loaded twice; core.js must load exactly once.");
  }
  root.__ISOLATED_CORE_LOADED__ = true;

  const LOG_CHUNK_SIZE = 1000;

  function now() {
    return new Date().toISOString();
  }

  function normalizeUrlPath(url) {
    if (typeof url !== "string") {
      return null;
    }
    let text = url.trim();
    if (!text.startsWith("/")) {
      return null;
    }
    const q = text.indexOf("?");
    if (q !== -1) {
      text = text.slice(0, q);
    }
    const h = text.indexOf("#");
    if (h !== -1) {
      text = text.slice(0, h);
    }
    const rawParts = text.split("/");
    const parts = [];
    for (let i = 0; i < rawParts.length; i += 1) {
      if (rawParts[i] !== "") {
        parts.push(rawParts[i]);
      }
    }
    return "/" + parts.join("/");
  }

  function chunkName(number) {
    let s = String(number);
    while (s.length < 4) {
      s = "0" + s;
    }
    return s + ".json";
  }

  function formatLogEntry(entry) {
    const copy = {};
    const keys = Object.keys(entry || {});
    for (let i = 0; i < keys.length; i += 1) {
      copy[keys[i]] = entry[keys[i]];
    }
    if (!copy.timestamp) {
      copy.timestamp = now();
    }
    return copy;
  }

  function createLogBuffer(sink) {
    const index = { active: null, chunks: {} };
    const entriesByChunk = {};

    function append(entry) {
      const stamped = formatLogEntry(entry);
      let active = index.active;
      if (active === null || index.chunks[active].count >= LOG_CHUNK_SIZE) {
        const nextNum = Object.keys(index.chunks).length + 1;
        active = "logs/bridge/" + chunkName(nextNum);
        index.chunks[active] = { count: 0, first: null, last: null };
        entriesByChunk[active] = [];
        index.active = active;
      }
      entriesByChunk[active].push(stamped);
      const meta = index.chunks[active];
      meta.count = entriesByChunk[active].length;
      if (meta.first === null) {
        meta.first = stamped.timestamp;
      }
      meta.last = stamped.timestamp;

      if (typeof sink === "function") {
        try {
          sink(stamped, { active: active, index: index });
        } catch (_err) {
          // Never break app execution because of a log transport error.
        }
      }
      return { chunk: active, entry: stamped };
    }

    return {
      append: append,
      getIndex: function () { return index; },
      getEntries: function (chunkPath) { return entriesByChunk[chunkPath] || []; },
    };
  }

  function sanitizeDomTree(rootNode) {
    if (!rootNode || !rootNode.childNodes) {
      return;
    }
    const children = [];
    for (let i = 0; i < rootNode.childNodes.length; i += 1) {
      children.push(rootNode.childNodes[i]);
    }
    for (let i = 0; i < children.length; i += 1) {
      const child = children[i];
      if (!child || child.nodeType !== 1) {
        continue;
      }
      const tagUpper = String(child.tagName || "").toUpperCase();
      if (tagUpper === "SCRIPT") {
        if (child.parentNode) {
          child.parentNode.removeChild(child);
        }
        continue;
      }
      if (child.attributes && child.attributes.length > 0) {
        const toRemove = [];
        for (let a = 0; a < child.attributes.length; a += 1) {
          const attr = child.attributes[a];
          const attrName = String(attr.name || "").toLowerCase();
          const attrVal = String(attr.value || "").trim().toLowerCase();
          if (attrName.startsWith("on")) {
            toRemove.push(attr.name);
          } else if (
            (attrName === "href" || attrName === "src" || attrName === "action" || attrName === "formaction") &&
            (attrVal.startsWith("javascript:") || attrVal.startsWith("vbscript:"))
          ) {
            toRemove.push(attr.name);
          }
        }
        for (let r = 0; r < toRemove.length; r += 1) {
          child.removeAttribute(toRemove[r]);
        }
      }
      sanitizeDomTree(child);
    }
  }

  function setSanitizedHtml(targetNode, htmlString) {
    if (!targetNode || typeof document === "undefined" || typeof document.createElement !== "function") {
      return;
    }
    targetNode.textContent = "";
    const tpl = document.createElement("template");
    if (tpl && tpl.content && typeof tpl.innerHTML === "string") {
      tpl.innerHTML = String(htmlString || "");
      sanitizeDomTree(tpl.content);
      targetNode.appendChild(tpl.content);
      return;
    }
    const wrapper = document.createElement("div");
    wrapper.innerHTML = String(htmlString || "");
    sanitizeDomTree(wrapper);
    while (wrapper.firstChild) {
      targetNode.appendChild(wrapper.firstChild);
    }
  }

  /**
   * Execute a validated generated JS file inside an isolated strict function scope
   * so top-level const/let/class declarations never leak onto window.
   */
  function runIsolatedScript(sourceText, argNames, argValues) {
    const names = Array.isArray(argNames) ? argNames : [];
    const values = Array.isArray(argValues) ? argValues : [];
    const body = '"use strict";\n' + String(sourceText || "");
    const fn = Function.apply(null, names.concat([body]));
    return fn.apply(null, values);
  }

  root.IsolatedFrameworkCore = {
    CORE_LOADED: true,
    LOG_CHUNK_SIZE: LOG_CHUNK_SIZE,
    now: now,
    normalizeUrlPath: normalizeUrlPath,
    chunkName: chunkName,
    formatLogEntry: formatLogEntry,
    createLogBuffer: createLogBuffer,
    sanitizeDomTree: sanitizeDomTree,
    setSanitizedHtml: setSanitizedHtml,
    runIsolatedScript: runIsolatedScript,
  };
})(typeof globalThis !== "undefined" ? globalThis : window);
