// Click to enlarge every essay and front-page image (comics, charts), whatever
// size it is shown at. Self-hosted so it fits the site's script-src 'self' policy.
// scripts/check_site.py fails the build if a page with such images lacks this script.
(function () {
  var lastFocus = null;

  function open(src, alt, naturalWidth) {
    var overlay = document.createElement("div");
    overlay.className = "zoom-overlay";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", "Enlarged image");

    var close = document.createElement("button");
    close.type = "button";
    close.className = "zoom-close";
    close.textContent = "Close";

    var img = document.createElement("img");
    img.src = src;
    img.alt = alt || "";
    // Small comics stay hard to read at 1:1, so scale up to the window, at most 2x.
    if (naturalWidth) img.style.width = Math.round(Math.min(window.innerWidth * 0.95, naturalWidth * 2)) + "px";

    overlay.appendChild(close);
    overlay.appendChild(img);

    function dismiss() {
      overlay.remove();
      document.removeEventListener("keydown", onKey);
      document.body.classList.remove("zoom-open");
      if (lastFocus) lastFocus.focus();
    }
    function onKey(e) {
      if (e.key === "Escape") dismiss();
    }
    overlay.addEventListener("click", dismiss);
    document.addEventListener("keydown", onKey);
    document.body.classList.add("zoom-open");
    document.body.appendChild(overlay);
    close.focus();
  }

  document.querySelectorAll(".essay-page article img, .home-comic img").forEach(function (img) {
    img.classList.add("zoomable");
    img.tabIndex = 0;
    img.setAttribute("role", "button");
    img.title = "Click to enlarge";
  });

  function trigger(img, e) {
    e.preventDefault();
    lastFocus = img;
    open(img.currentSrc || img.src, img.alt, img.naturalWidth);
  }
  document.addEventListener("click", function (e) {
    var img = e.target.closest && e.target.closest("img.zoomable");
    if (img && !img.closest(".zoom-overlay")) trigger(img, e);
  });
  document.addEventListener("keydown", function (e) {
    var t = e.target;
    if ((e.key === "Enter" || e.key === " ") && t.matches && t.matches("img.zoomable")) trigger(t, e);
  });
})();
