/* GeoMultiphysics — small progressive enhancements.
   All content is static HTML and every page works without this file. It adds:
   - the dark-mode toggle (remembered per visitor, aria-pressed kept in sync;
     the sun/moon icon swap itself is pure CSS),
   - the mobile menu (below 900px, only when JS runs),
   - e-mail links assembled from data-mail="user|domain" (none used yet),
   - "Copy" buttons for BibTeX blocks, announced through an aria-live region.
   Written in ES5 so that older in-app browsers (e.g. WeChat) can run it. */
(function () {
  "use strict";

  var root = document.documentElement;
  var THEME_COLOURS = { light: "#ffffff", dark: "#141010" };

  // The inline script in <head> normally does this already.
  if (/(^|\s)no-js(\s|$)/.test(root.className)) {
    root.className = root.className.replace(/(^|\s)no-js(\s|$)/, "$1js$2");
  }

  // ---------- helpers ----------
  function each(selector, fn, scope) {
    Array.prototype.forEach.call((scope || document).querySelectorAll(selector), fn);
  }

  function matches(el, selector) {
    var fn = el.matches || el.msMatchesSelector || el.webkitMatchesSelector;
    return fn ? fn.call(el, selector) : false;
  }

  function closest(el, selector) {
    while (el && el.nodeType === 1) {
      if (matches(el, selector)) return el;
      el = el.parentNode;
    }
    return null;
  }

  function media(query) {
    return window.matchMedia ? window.matchMedia(query) : null;
  }

  function onMediaChange(mql, fn) {
    if (!mql) return;
    if (mql.addEventListener) mql.addEventListener("change", fn);
    else if (mql.addListener) mql.addListener(fn);
  }

  // ---------- theme ----------
  var systemDark = media("(prefers-color-scheme: dark)");

  function storedTheme() {
    try {
      var t = window.localStorage.getItem("theme");
      return t === "light" || t === "dark" ? t : null;
    } catch (e) {
      return null; // storage blocked (private mode, strict settings)
    }
  }

  function saveTheme(t) {
    try { window.localStorage.setItem("theme", t); } catch (e) { /* ignore */ }
  }

  function effectiveTheme() {
    var t = root.getAttribute("data-theme");
    if (t === "light" || t === "dark") return t;
    return systemDark && systemDark.matches ? "dark" : "light";
  }

  function syncTheme() {
    var theme = effectiveTheme();
    each("[data-theme-toggle]", function (btn) {
      btn.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
    });
    // An explicit choice also recolours the browser UI (the <meta> tags only follow the system).
    if (root.hasAttribute("data-theme")) {
      each('meta[name="theme-color"]', function (meta) {
        meta.setAttribute("content", THEME_COLOURS[theme]);
      });
    }
  }

  function initTheme() {
    var saved = storedTheme();
    if (saved) root.setAttribute("data-theme", saved);

    each("[data-theme-toggle]", function (btn) {
      btn.addEventListener("click", function () {
        var next = effectiveTheme() === "dark" ? "light" : "dark";
        root.setAttribute("data-theme", next);
        saveTheme(next);
        syncTheme();
      });
    });

    // Follow the operating system while the visitor has not chosen a theme.
    onMediaChange(systemDark, function () {
      if (!root.hasAttribute("data-theme")) syncTheme();
    });

    syncTheme();
  }

  // ---------- mobile menu ----------
  function initMenu() {
    var btn = document.querySelector("[data-menu]");
    if (!btn) return;
    var nav = document.getElementById(btn.getAttribute("aria-controls") || "site-nav");
    if (!nav) return;
    var wide = media("(min-width: 900px)");

    function isOpen() {
      return btn.getAttribute("aria-expanded") === "true";
    }

    function setOpen(open, returnFocus) {
      if (open) nav.classList.add("open");
      else nav.classList.remove("open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      if (!open && returnFocus) btn.focus();
    }

    btn.addEventListener("click", function () {
      setOpen(!isOpen());
    });

    // Close after following a link (including same-page anchors such as index.html#team).
    nav.addEventListener("click", function (e) {
      if (closest(e.target, "a")) setOpen(false);
    });

    document.addEventListener("keydown", function (e) {
      if ((e.key === "Escape" || e.key === "Esc") && isOpen()) setOpen(false, true);
    });

    document.addEventListener("click", function (e) {
      if (isOpen() && !nav.contains(e.target) && !btn.contains(e.target)) setOpen(false);
    });

    // Reset when the layout switches to the full-width nav.
    onMediaChange(wide, function () {
      if (wide.matches && isOpen()) setOpen(false);
    });
  }

  // ---------- e-mail ----------
  // data-mail="user|domain"; the plain-text fallback ("user [at] domain") is replaced
  // by the address, other link texts (e.g. "Email") are kept.
  function initMail() {
    each("[data-mail]", function (el) {
      var parts = (el.getAttribute("data-mail") || "").split("|");
      if (parts.length !== 2 || !parts[0] || !parts[1]) return;
      var address = parts[0] + "@" + parts[1];
      if (el.tagName === "A") el.setAttribute("href", "mailto:" + address);
      if (/\[at\]/i.test(el.textContent)) el.textContent = address;
    });
  }

  // ---------- live region for status messages ----------
  var liveRegion = null;

  function getLiveRegion() {
    if (liveRegion) return liveRegion;
    liveRegion = document.getElementById("live");
    if (!liveRegion) {
      liveRegion = document.createElement("div");
      liveRegion.id = "live";
      liveRegion.className = "visually-hidden";
      document.body.appendChild(liveRegion);
    }
    liveRegion.setAttribute("aria-live", "polite");
    liveRegion.setAttribute("role", "status");
    return liveRegion;
  }

  function announce(message) {
    var region = getLiveRegion();
    region.textContent = "";
    // A short delay makes screen readers announce a repeated message again.
    window.setTimeout(function () { region.textContent = message; }, 80);
  }

  // ---------- copy BibTeX ----------
  function copyTarget(btn) {
    var id = (btn.getAttribute("data-copy") || "").replace(/^#/, "");
    var el = id ? document.getElementById(id) : null;
    if (!el) {
      var box = closest(btn, "details") || closest(btn, ".pub-links") || btn.parentNode;
      el = box ? box.querySelector("pre") : null;
    }
    return el;
  }

  function selectContents(el) {
    if (!window.getSelection || !document.createRange) return;
    var range = document.createRange();
    range.selectNodeContents(el);
    var sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
  }

  function legacyCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "-1000px";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }

  function initCopy() {
    var buttons = document.querySelectorAll("button[data-copy]");
    if (!buttons.length) return;
    getLiveRegion(); // create the live region before the first message
    var isMac = /Mac|iPhone|iPad|iPod/.test(navigator.platform || navigator.userAgent || "");
    var shortcut = isMac ? "Cmd+C" : "Ctrl+C";

    Array.prototype.forEach.call(buttons, function (btn) {
      var original = btn.innerHTML;
      var timer = null;

      function flash(label, message) {
        btn.textContent = label;
        announce(message);
        window.clearTimeout(timer);
        timer = window.setTimeout(function () { btn.innerHTML = original; }, 2000);
      }

      function failed(target) {
        selectContents(target);
        flash("Press " + shortcut, "Copy failed. The text is selected; press " + shortcut + " to copy.");
      }

      btn.addEventListener("click", function () {
        var target = copyTarget(btn);
        if (!target) return;
        var text = (target.textContent || "").replace(/^\s+|\s+$/g, "");
        var done = function () { flash("Copied", "Copied"); };

        if (navigator.clipboard && navigator.clipboard.writeText && window.isSecureContext !== false) {
          navigator.clipboard.writeText(text).then(done, function () {
            if (legacyCopy(text)) done(); else failed(target);
          });
        } else if (legacyCopy(text)) {
          done();
        } else {
          failed(target);
        }
      });
    });
  }

  // ---------- animations: play while in view ----------
  // <video data-autoplay> starts when most of it is on screen and pauses when it leaves.
  // Without this script, or for visitors who prefer reduced motion, the video shows its
  // poster and plays from its own controls. A video the visitor pauses stays paused.
  function initVideos() {
    var videos = document.querySelectorAll("video[data-autoplay]");
    if (!videos.length || !("IntersectionObserver" in window)) return;
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    var observer = new IntersectionObserver(function (entries) {
      for (var i = 0; i < entries.length; i++) {
        var video = entries[i].target;
        if (entries[i].isIntersecting) {
          if (!video.__userPaused && video.paused) {
            var started = video.play();
            if (started && started.catch) started.catch(function () {});
          }
        } else if (!video.paused) {
          video.__byScroll = true;
          video.pause();
        }
      }
    }, { threshold: 0.6 });

    Array.prototype.forEach.call(videos, function (video) {
      video.muted = true;
      video.addEventListener("pause", function () {
        if (!video.__byScroll) video.__userPaused = true;
        video.__byScroll = false;
      });
      video.addEventListener("play", function () { video.__userPaused = false; });
      observer.observe(video);
    });
  }

  // ---------- start ----------
  function init() {
    initTheme();
    initMenu();
    initMail();
    initCopy();
    initVideos();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
