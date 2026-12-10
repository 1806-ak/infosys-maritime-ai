/* Swaps the photographic background when the desk changes page. No app data is touched. */
(function () {
  var scenes = {
    command: ["dusk-ship", "Rémi Viau · Westerschelde at dusk"],
    route: ["container-ship", "Muhammad Mahdi Karim · Zanzibar roads"],
    carriers: ["container-ship", "Muhammad Mahdi Karim · Zanzibar roads"],
    margin: ["golden-harbor", "A tanker in the last light"],
    quotes: ["golden-harbor", "A tanker in the last light"],
    reports: ["golden-harbor", "A tanker in the last light"],
    weather: ["storm-sea", "Ivan Aivazovsky · Stormy Sea, 1881"],
    customs: ["cranes", "Hamburg cranes at blue hour"],
    copilot: ["deck-sunset", "From the deck, sun on the rail"],
    twin: ["night-port", "Night terminal · Vancouver"],
    feeds: ["night-port", "Night terminal · Vancouver"],
    approvals: ["night-port", "Night terminal · Vancouver"],
    admin: ["night-port", "Night terminal · Vancouver"],
    notifications: ["dusk-ship", "Rémi Viau · Westerschelde at dusk"],
    profile: ["deck-sunset", "From the deck, sun on the rail"]
  };
  function apply() {
    var on = document.querySelector("#nav .nav.on");
    var id = on ? on.getAttribute("data-id") : "command";
    var pair = scenes[id] || scenes.command;
    document.querySelectorAll(".scene").forEach(function (img) {
      img.classList.toggle("on", img.getAttribute("data-scene") === pair[0]);
    });
    var credit = document.getElementById("photocredit");
    if (credit) credit.textContent = pair[1];
  }
  var watch = null;
  function arm() {
    var nav = document.getElementById("nav");
    if (nav && nav !== watch) {
      watch = nav;
      new MutationObserver(apply).observe(nav, {
        subtree: true,
        childList: true,
        attributes: true,
        attributeFilter: ["class"]
      });
    }
    apply();
  }
  arm();
  setInterval(arm, 700);
})();
