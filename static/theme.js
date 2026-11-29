// Applied before first paint to avoid a flash of the wrong theme.
(function () {
  var pref = localStorage.getItem("civic-theme") || "system";
  var dark = pref === "dark" || (pref === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
  document.documentElement.setAttribute("data-theme-pref", pref);
})();
