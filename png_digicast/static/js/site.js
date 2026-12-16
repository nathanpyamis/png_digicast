/*
 * PNG Digicast Media — site behaviour (no libraries, ES5 for older Android browsers).
 * 1. Scrollable category bar with left/right chevrons that appear only on overflow.
 * 2. Tap-to-play YouTube thumbnails: the heavy player loads only when tapped.
 * 3. Navbar dropdowns: hover/focus on desktop, tap-to-open on touch screens.
 * 4. Search panel: opens from the search icon, "/" shortcut, Esc to close.
 */
(function () {
  "use strict";

  /* ---------- 1. Category bar ---------- */
  function initNavScroller(root) {
    var track = root.querySelector(".nav-bar");
    var left = root.querySelector(".nav-chevron-left");
    var right = root.querySelector(".nav-chevron-right");
    if (!track || !left || !right) { return; }

    var EDGE = 4; // px tolerance so chevrons hide exactly at the ends

    function update() {
      var max = track.scrollWidth - track.clientWidth;
      var x = track.scrollLeft;
      var overflowing = max > EDGE;
      left.classList.toggle("is-visible", overflowing && x > EDGE);
      right.classList.toggle("is-visible", overflowing && x < max - EDGE);
    }

    function step(direction) {
      var distance = Math.max(160, Math.round(track.clientWidth * 0.7));
      if (typeof track.scrollBy === "function") {
        track.scrollBy({ left: direction * distance, behavior: "smooth" });
      } else {
        track.scrollLeft += direction * distance;
      }
    }

    left.addEventListener("click", function () { step(-1); });
    right.addEventListener("click", function () { step(1); });
    track.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    window.addEventListener("load", update);
    if ("ResizeObserver" in window) {
      new window.ResizeObserver(update).observe(track);
    }

    // Bring the active category into view (centred) on page load.
    var active = track.querySelector("a.is-active");
    if (active && track.scrollWidth > track.clientWidth) {
      var target = active.offsetLeft - (track.clientWidth - active.offsetWidth) / 2;
      var previous = track.style.scrollBehavior;
      track.style.scrollBehavior = "auto";
      track.scrollLeft = Math.max(0, target);
      track.style.scrollBehavior = previous;
    }

    update();
  }

  /* ---------- 2. Tap-to-play YouTube ---------- */
  function initYouTubeLite(link) {
    link.addEventListener("click", function (event) {
      var src = link.getAttribute("data-embed");
      if (!src || link.querySelector("iframe")) { return; }
      event.preventDefault();
      var frame = document.createElement("iframe");
      frame.src = src;
      frame.title = link.getAttribute("data-title") || "YouTube video";
      frame.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
      frame.setAttribute("allowfullscreen", "");
      link.innerHTML = "";
      link.appendChild(frame);
      link.removeAttribute("href");
      link.style.cursor = "default";
    });
  }

  /* ---------- 3. Navbar dropdowns (hover on desktop, tap on touch screens) ---------- */
  function closeDropdowns(except) {
    var open = document.querySelectorAll(".navbar .nav-item.is-open");
    for (var i = 0; i < open.length; i++) {
      if (open[i] !== except) { open[i].classList.remove("is-open"); }
    }
  }

  function initDropdowns() {
    var noHover = window.matchMedia && window.matchMedia("(hover: none)").matches;
    var items = document.querySelectorAll(".navbar .has-dropdown");
    for (var i = 0; i < items.length; i++) {
      (function (item) {
        var trigger = item.querySelector("a[aria-haspopup]");
        if (!trigger) { return; }
        trigger.setAttribute("aria-expanded", "false");
        trigger.addEventListener("click", function (event) {
          // Touch screens: first tap opens the menu, second tap follows the link.
          if (noHover && !item.classList.contains("is-open")) {
            event.preventDefault();
            closeDropdowns(item);
            item.classList.add("is-open");
            trigger.setAttribute("aria-expanded", "true");
          }
        });
        item.addEventListener("mouseenter", function () { trigger.setAttribute("aria-expanded", "true"); });
        item.addEventListener("mouseleave", function () {
          if (!item.classList.contains("is-open")) { trigger.setAttribute("aria-expanded", "false"); }
        });
      })(items[i]);
    }
    document.addEventListener("click", function (event) {
      if (!event.target.closest || !event.target.closest(".navbar .has-dropdown")) { closeDropdowns(null); }
    });
  }

  /* ---------- 4. Search panel ---------- */
  function initSearchPanel() {
    var toggle = document.getElementById("search-toggle");
    var panel = document.getElementById("search-panel");
    var input = document.getElementById("nav-search-input");
    var closeBtn = document.getElementById("search-close");
    if (!toggle || !panel || !input) { return; }

    function open() {
      panel.hidden = false;
      toggle.setAttribute("aria-expanded", "true");
      closeDropdowns(null);
      setTimeout(function () { input.focus(); input.select(); }, 30);
    }

    function close(returnFocus) {
      panel.hidden = true;
      toggle.setAttribute("aria-expanded", "false");
      if (returnFocus) { toggle.focus(); }
    }

    toggle.addEventListener("click", function (event) {
      event.preventDefault(); // without JavaScript the icon simply opens /search/
      if (panel.hidden) { open(); } else { close(false); }
    });
    if (closeBtn) { closeBtn.addEventListener("click", function () { close(true); }); }

    panel.querySelector("form").addEventListener("submit", function (event) {
      if (!input.value.replace(/\s+/g, "")) { event.preventDefault(); input.focus(); }
    });

    document.addEventListener("keydown", function (event) {
      var key = event.key || "";
      if (key === "Escape") {
        if (!panel.hidden) { close(true); }
        closeDropdowns(null);
        return;
      }
      // Press "/" anywhere (outside a text field) to jump to search.
      var tag = (document.activeElement && document.activeElement.tagName) || "";
      if (key === "/" && !/INPUT|TEXTAREA|SELECT/.test(tag) && !event.ctrlKey && !event.metaKey) {
        event.preventDefault();
        open();
      }
    });
  }

  function init() {
    initDropdowns();
    initSearchPanel();
    var scrollers = document.querySelectorAll("[data-nav-scroller]");
    for (var i = 0; i < scrollers.length; i++) { initNavScroller(scrollers[i]); }
    var videos = document.querySelectorAll(".yt-lite[data-embed]");
    for (var j = 0; j < videos.length; j++) { initYouTubeLite(videos[j]); }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
