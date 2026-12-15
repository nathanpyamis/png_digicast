/*
 * PNG Digicast Media — site behaviour (no libraries, ES5 for older Android browsers).
 * 1. Scrollable category bar with left/right chevrons that appear only on overflow.
 * 2. Tap-to-play YouTube thumbnails: the heavy player loads only when tapped.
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

  function init() {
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
