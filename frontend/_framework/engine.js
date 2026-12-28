/**
 * engine.js — TitanKron V0.9 page-first JS browser runtime engine.
 *
 * Boot sequence for pageName:
 *   1. Load pages/shared/theme.css (if present) -> inject <style data-tk-theme="true">
 *   2. Load pages/shared/shared.js (if present) -> run in isolated IIFE with TKSharedElement
 *   3. Load declarative wiring from page_wiring.json into bus (shared + active page)
 *   4. Mount pages/<page>/<page>.html (XSS-sanitized; preserves <sh-*> Web Components & <style>)
 *   5. Run pages/shared/bridge.js -> pages/<page>/bridge.js (register validators/wiring)
 *   6. Run pages/shared/actions.js -> pages/<page>/actions.js (DOM & event behavior)
 *
 * Zero regex anywhere. Headless-safe for Node unit tests.
 */
(function (root) {
  "use strict";

  const Core = root.IsolatedFrameworkCore;
  if (!Core || !Core.CORE_LOADED) {
    throw new Error("Cannot load framework/engine.js: framework/core.js must be loaded first.");
  }
  const BusLib = root.IsolatedFrameworkBus;

  function hasDom() {
    return typeof document !== "undefined" && document !== null && typeof document.createElement === "function";
  }

  function resolveAssetUrl(assetId) {
    let apiBase = "";
    if (typeof root.__TITANKRON_API_BASE__ === "string") {
      apiBase = root.__TITANKRON_API_BASE__.trim();
      while (apiBase.endsWith("/")) {
        apiBase = apiBase.slice(0, -1);
      }
    }
    return apiBase + "/assets/" + encodeURIComponent(String(assetId));
  }

  function createEngine(options) {
    const opts = options || {};
    let activeBus = opts.bus || null;

    function ensureBus(registry) {
      if (!activeBus) {
        if (!BusLib) {
          throw new Error("framework/bus.js must be loaded before Engine.boot() if no bus is supplied.");
        }
        activeBus = BusLib.createBus({
          registry: registry || {},
          fetchImpl: opts.fetchImpl,
          logSink: opts.logSink,
        });
      }
      return activeBus;
    }

    function reportBootError(pageName, target, phase, err) {
      const msg = String(err && err.message ? err.message : err);
      if (typeof console !== "undefined" && typeof console.error === "function") {
        console.error("[TitanKron Engine] boot error in " + target + " (" + phase + "):", err);
      }
      if (typeof opts.logSink === "function") {
        try {
          opts.logSink({
            event: "boot_error",
            page: pageName,
            component: target,
            phase: phase,
            error: msg,
            timestamp: Core.now(),
          });
        } catch (_e) {}
      }
    }

    function navigateToPage(targetPage) {
      const slug = String(targetPage || "").trim();
      if (!slug || typeof window === "undefined" || !window.location) {
        return;
      }
      const bootPrefix = typeof window.__TITANKRON_BOOT_PREFIX__ === "string"
        ? window.__TITANKRON_BOOT_PREFIX__.trim()
        : "";
      if (bootPrefix === "/") {
        window.location.href = "/?page=" + encodeURIComponent(slug);
        return;
      }
      window.location.href = "/page/" + encodeURIComponent(slug);
    }

    function makeBridgeTkApi(owner, pageName, bus, pagesManifest) {
      return {
        page: pageName,
        owner: owner,
        pages: pagesManifest && pagesManifest.pages ? Object.keys(pagesManifest.pages) : [],
        emit: function (signal, payload) {
          return bus.emit(owner, signal, payload);
        },
        on: function (eventName, handler) {
          return bus.on(eventName, handler);
        },
        registerEndpoint: function (name, url, schema, routeId, cfg) {
          return bus.registerEndpoint(owner, name, url, schema, routeId, cfg);
        },
        registerRoute: function (fromSignal, toTarget) {
          return bus.registerRoute(owner, fromSignal, toTarget);
        },
        registerValidator: function (rule) {
          return bus.registerValidator(owner, rule);
        },
        asset: resolveAssetUrl,
        getState: function (key) {
          return bus.getState(key);
        },
        setState: function (key, value) {
          return bus.setState(key, value);
        },
        onState: function (key, handler) {
          return bus.onState(key, handler);
        },
        navigate: navigateToPage,
      };
    }

    function makeActionsTkApi(owner, pageName, bus, pagesManifest) {
      return {
        page: pageName,
        owner: owner,
        pages: pagesManifest && pagesManifest.pages ? Object.keys(pagesManifest.pages) : [],
        emit: function (signal, payload) {
          return bus.emit(owner, signal, payload);
        },
        on: function (eventName, handler) {
          return bus.on(eventName, handler);
        },
        asset: resolveAssetUrl,
        getState: function (key) {
          return bus.getState(key);
        },
        setState: function (key, value) {
          return bus.setState(key, value);
        },
        onState: function (key, handler) {
          return bus.onState(key, handler);
        },
        navigate: navigateToPage,
      };
    }

    async function boot(pageName, bootOptions) {
      const cfg = bootOptions || {};
      const pagesManifest = cfg.pagesManifest || {};
      const registry = cfg.registry || {};
      const loadFile = cfg.loadFile;
      if (typeof loadFile !== "function") {
        throw new Error("Engine.boot requires a loadFile(relativePath) function.");
      }

      const bus = ensureBus(registry);
      const bootErrors = [];
      const loaded = [];
      const loadedBridges = {};

      // 1. Load shared theme tokens (pages/shared/theme.css).
      const themeCss = await loadFile("pages/shared/theme.css");
      if (typeof themeCss === "string" && themeCss.trim() !== "") {
        if (hasDom()) {
          const old = document.querySelector("style[data-tk-theme='true']");
          if (old && old.parentNode) old.parentNode.removeChild(old);
          const styleEl = document.createElement("style");
          styleEl.setAttribute("data-tk-theme", "true");
          styleEl.textContent = themeCss;
          (document.head || document.documentElement || document.body).appendChild(styleEl);
        }
        loaded.push("shared:theme");
      }

      // 2. Load shared Shadow DOM Web Components (pages/shared/shared.js) in isolated scope.
      const sharedJs = await loadFile("pages/shared/shared.js");
      if (typeof sharedJs === "string" && sharedJs.trim() !== "") {
        try {
          Core.runIsolatedScript(sharedJs, ["TKSharedElement"], [root.TKSharedElement]);
          loaded.push("shared:components");
        } catch (err) {
          bootErrors.push({ component: "shared", phase: "components", error: String(err && err.message ? err.message : err) });
          reportBootError(pageName, "shared", "components", err);
        }
      }

      // 3. Mount active page HTML (pages/<page>/<page>.html).
      // Note: page_wiring.json is strictly read-only metadata; all live routing is registered by bridge.js.
      const pageHtmlPath = "pages/" + pageName + "/" + pageName + ".html";
      const pageHtml = await loadFile(pageHtmlPath);
      if (typeof pageHtml !== "string" || pageHtml.trim() === "") {
        const missingErr = new Error("Missing page HTML file: " + pageHtmlPath);
        bootErrors.push({ component: pageName, phase: "html", error: missingErr.message });
        reportBootError(pageName, pageName, "html", missingErr);
      } else {
        if (hasDom()) {
          const mountEl = document.getElementById("app-root") || document.body;
          if (mountEl) {
            Core.setSanitizedHtml(mountEl, pageHtml);
          }
        }
        loaded.push(pageName + ":html");
      }

      // 4. Execute bridge scripts (shared first, then active page). ONLY bridge.js registers routes/endpoints/validators.
      const bridgeQueue = [
        { owner: "shared", path: "pages/shared/bridge.js" },
        { owner: pageName, path: "pages/" + pageName + "/bridge.js" },
      ];
      for (let i = 0; i < bridgeQueue.length; i += 1) {
        const item = bridgeQueue[i];
        const src = await loadFile(item.path);
        if (typeof src === "string" && src.trim() !== "") {
          try {
            const tk = makeBridgeTkApi(item.owner, pageName, bus, pagesManifest);
            Core.runIsolatedScript(src, ["tk"], [tk]);
            loaded.push(item.owner + ":bridge");
            loadedBridges[item.owner] = true;
          } catch (err) {
            bootErrors.push({ component: item.owner, phase: "bridge", error: String(err && err.message ? err.message : err) });
            reportBootError(pageName, item.owner, "bridge", err);
          }
        }
      }

      function runActionsScript(src, tk, owner) {
        const hasDoc = typeof document !== "undefined" && document && typeof document.addEventListener === "function";
        const hasWin = typeof window !== "undefined" && window && typeof window.addEventListener === "function";
        const readyState = hasDoc ? String(document.readyState || "complete") : "complete";
        const origDocAdd = hasDoc ? document.addEventListener : null;
        const origWinAdd = hasWin ? window.addEventListener : null;

        function invokeListener(target, type, listener) {
          Promise.resolve().then(function () {
            try {
              if (typeof listener === "function") {
                listener.call(target, { type: type, target: target });
              } else if (listener && typeof listener.handleEvent === "function") {
                listener.handleEvent({ type: type, target: target });
              }
            } catch (err) {
              bootErrors.push({ component: owner, phase: "actions", error: String(err && err.message ? err.message : err) });
              reportBootError(pageName, owner, "actions", err);
            }
          });
        }

        if (origDocAdd && readyState !== "loading") {
          document.addEventListener = function (type, listener, options) {
            if (String(type || "") === "DOMContentLoaded" && listener) {
              invokeListener(document, "DOMContentLoaded", listener);
              return;
            }
            return origDocAdd.call(this, type, listener, options);
          };
        }
        if (origWinAdd && readyState === "complete") {
          window.addEventListener = function (type, listener, options) {
            if (String(type || "") === "load" && listener) {
              invokeListener(window, "load", listener);
              return;
            }
            return origWinAdd.call(this, type, listener, options);
          };
        }
        try {
          return Core.runIsolatedScript(src, ["tk"], [tk]);
        } finally {
          if (origDocAdd) document.addEventListener = origDocAdd;
          if (origWinAdd) window.addEventListener = origWinAdd;
        }
      }

      // 5. Execute isolated action scripts (shared first, then active page). Every actions.js requires its bridge.js.
      const actionQueue = [
        { owner: "shared", path: "pages/shared/actions.js" },
        { owner: pageName, path: "pages/" + pageName + "/actions.js" },
      ];
      for (let i = 0; i < actionQueue.length; i += 1) {
        const item = actionQueue[i];
        const src = await loadFile(item.path);
        if (typeof src === "string" && src.trim() !== "") {
          if (!loadedBridges[item.owner]) {
            const missingBridgeErr = new Error(
              "Missing required bridge.js for '" + item.owner + "': every actions.js must have a matching bridge.js."
            );
            bootErrors.push({ component: item.owner, phase: "bridge", error: missingBridgeErr.message });
            reportBootError(pageName, item.owner, "bridge", missingBridgeErr);
            continue;
          }
          try {
            const tk = makeActionsTkApi(item.owner, pageName, bus, pagesManifest);
            runActionsScript(src, tk, item.owner);
            loaded.push(item.owner + ":actions");
          } catch (err) {
            bootErrors.push({ component: item.owner, phase: "actions", error: String(err && err.message ? err.message : err) });
            reportBootError(pageName, item.owner, "actions", err);
          }
        }
      }

      return { page: pageName, loaded: loaded, bus: bus, bootErrors: bootErrors };
    }

    function auditLayout(options) {
      const cfg = options || {};
      const minOverlapPx = typeof cfg.minOverlapPx === "number" ? cfg.minOverlapPx : 4;
      if (!hasDom() || typeof document.getElementById !== "function") {
        return { ok: true, headless: true, viewport: { width: 0, height: 0 }, overlaps: [], overflows: [], viewport_overflows: [] };
      }
      const viewportW = (typeof window !== "undefined" && window.innerWidth) || (document.documentElement && document.documentElement.clientWidth) || 0;
      const viewportH = (typeof window !== "undefined" && window.innerHeight) || (document.documentElement && document.documentElement.clientHeight) || 0;
      const mountEl = document.getElementById("app-root") || document.body;
      const children = mountEl ? mountEl.children : [];
      const boxes = [];

      for (let i = 0; i < children.length; i += 1) {
        const el = children[i];
        if (!el || typeof el.getBoundingClientRect !== "function") continue;
        const tag = String(el.tagName || "").toLowerCase();
        if (tag === "style" || tag === "script" || tag === "template") continue;
        if (el.getAttribute("data-tk-overlay") === "true" || el.getAttribute("role") === "dialog") continue;
        let style = null;
        if (typeof window !== "undefined" && typeof window.getComputedStyle === "function") {
          try { style = window.getComputedStyle(el); } catch (_e) { style = null; }
        }
        if (style && (style.display === "none" || style.visibility === "hidden" || style.opacity === "0")) continue;
        const rect = el.getBoundingClientRect();
        if (!rect || rect.width <= 0 || rect.height <= 0) continue;
        const label = el.id ? (tag + "#" + el.id) : (tag + "[" + i + "]");
        boxes.push({
          label: label,
          el: el,
          rect: {
            left: Math.round(rect.left),
            top: Math.round(rect.top),
            right: Math.round(rect.right),
            bottom: Math.round(rect.bottom),
            width: Math.round(rect.width),
            height: Math.round(rect.height),
          },
        });
      }

      const overlaps = [];
      const overflows = [];
      for (let i = 0; i < boxes.length; i += 1) {
        const a = boxes[i];
        if (viewportW > 0 && a.rect.right > viewportW + minOverlapPx) {
          overflows.push({
            element: a.label,
            right: a.rect.right,
            viewportWidth: viewportW,
            overflowPx: a.rect.right - viewportW,
          });
        }
        for (let j = i + 1; j < boxes.length; j += 1) {
          const b = boxes[j];
          const ox = Math.min(a.rect.right, b.rect.right) - Math.max(a.rect.left, b.rect.left);
          const oy = Math.min(a.rect.bottom, b.rect.bottom) - Math.max(a.rect.top, b.rect.top);
          if (ox > minOverlapPx && oy > minOverlapPx) {
            overlaps.push({
              elementA: a.label,
              elementB: b.label,
              overlapPx: { w: ox, h: oy },
              rectA: a.rect,
              rectB: b.rect,
            });
          }
        }
      }

      return {
        ok: overlaps.length === 0 && overflows.length === 0,
        viewport: { width: viewportW, height: viewportH },
        overlaps: overlaps.slice(0, 30),
        overflows: overflows.slice(0, 30),
        viewport_overflows: overflows.slice(0, 30),
      };
    }

    return {
      boot: boot,
      getBus: function () { return activeBus; },
      auditLayout: auditLayout,
    };
  }

  root.IsolatedFrameworkEngine = {
    createEngine: createEngine,
  };
})(typeof globalThis !== "undefined" ? globalThis : window);
