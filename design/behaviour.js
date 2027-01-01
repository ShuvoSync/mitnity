/* Two small behaviours every page shares. No other library is needed. */
(function () {
  var root = document.documentElement;

  // Theme: the person's choice first, otherwise dark. Put data-theme on <html>.
  function setTheme(name) {
    root.setAttribute("data-theme", name);
    document.querySelectorAll("[data-theme-button]").forEach(function (button) {
      button.setAttribute("aria-label", name === "dark" ? "Use the light theme" : "Use the dark theme");
    });
  }
  var saved = null;
  try { saved = localStorage.getItem("mitnity-theme"); } catch (error) { /* storage is blocked */ }
  setTheme(saved === "light" || saved === "dark" ? saved : root.getAttribute("data-theme") || "dark");
  document.addEventListener("click", function (event) {
    if (!event.target.closest("[data-theme-button]")) return;
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    setTheme(next);
    try { localStorage.setItem("mitnity-theme", next); } catch (error) { /* storage is blocked */ }
  });

  // Home page: the search bar starts in the middle and moves to the top bar.
  var home = document.querySelector(".m-home");
  var search = home && home.querySelector(".m-hero__search");
  if (!search) return;
  function place() {
    home.classList.toggle("m-docked", search.getBoundingClientRect().top < 72);
    home.classList.toggle("m-moved", home.getBoundingClientRect().top < -12);
  }
  document.addEventListener("scroll", place, { passive: true });
  place();
})();
