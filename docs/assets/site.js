// The website of LFS Race Engineer works without this file: the download buttons then lead
// to the page of the latest release. With it, they lead straight to the installer and say
// its version and size, which GitHub is asked for. Nothing is kept in the browser.
(() => {
  "use strict";
  const API = "https://api.github.com/repos/fermga/LFS-Race-Engineer/releases/latest";
  const FILES = "https://github.com/fermga/LFS-Race-Engineer/releases/download/";
  const language = document.documentElement.lang || "en";
  const installers = document.querySelectorAll('a[data-release="installer"]');

  // ---- The latest version ----
  const megabytes = (bytes) => {
    const size = bytes / (1024 * 1024);
    try {
      return new Intl.NumberFormat(language, { style: "unit", unit: "megabyte", maximumFractionDigits: 0 }).format(size);
    } catch {
      return `${Math.round(size)} MB`;
    }
  };
  const show = (release) => {
    const assets = Array.isArray(release.assets) ? release.assets : [];
    const find = (name) => assets.find((a) => name.test(a.name) && String(a.browser_download_url).startsWith(FILES));
    const installer = find(/^lfs-race-engineer-setup-[\w.-]+\.exe$/);
    const checksum = find(/\.exe\.sha256$/);
    if (!installer) return;
    const version = String(release.tag_name || "").replace(/^v/, "");
    for (const link of installers) {
      link.href = installer.browser_download_url;
      const facts = link.querySelector('[data-release="facts"]');
      if (facts && /^\d+(\.\d+){1,3}$/.test(version)) {
        const bits = facts.textContent.split(" · ").pop(); // as the page says it in its language
        facts.textContent = `${facts.dataset.version.replace("{version}", version)} · ${megabytes(installer.size)} · ${bits}`;
      }
    }
    if (checksum) {
      for (const link of document.querySelectorAll('a[data-release="checksum"]')) link.href = checksum.browser_download_url;
    }
  };
  fetch(API, { headers: { Accept: "application/vnd.github+json" } })
    .then((answer) => (answer.ok ? answer.json() : null))
    .then((release) => release && show(release))
    .catch(() => {});

  // ---- Visits and downloads ----
  // GoatCounter counts them when the page has its script (tools/build_site.py), which runs after
  // this one and reads this: only on the published site, and not for whoever asks not to be
  // tracked. A download never waits for it.
  window.goatcounter = {
    no_onload: location.hostname !== "fermga.github.io" || navigator.doNotTrack === "1",
  };
  for (const link of installers) {
    link.dataset.goatcounterClick = `download-${language}`;
    link.dataset.goatcounterTitle = `Download (${language})`;
  }

  // ---- The language of the browser ----
  // The page in English says when it is there in another one. It never changes on its own.
  const primary = (tag) => tag.toLowerCase().split("-")[0];
  const suggest = document.querySelector(".suggest");
  if (suggest && language === "en") {
    const offered = [...document.querySelectorAll(".lang a[data-suggest]")];
    for (const wanted of navigator.languages || []) {
      if (primary(wanted) === "en") break;
      const link = offered.find((a) => primary(a.hreflang) === primary(wanted));
      if (!link) continue;
      const offer = document.createElement("a");
      offer.href = link.href;
      offer.lang = link.lang;
      offer.textContent = link.dataset.suggest;
      suggest.append(offer);
      suggest.hidden = false;
      break;
    }
  }

  // ---- Small things of the page ----
  for (const button of document.querySelectorAll("button[data-copy]")) {
    button.addEventListener("click", async () => {
      const text = button.dataset.copy;
      try {
        await navigator.clipboard.writeText(text);
      } catch {
        const field = document.createElement("textarea");
        field.value = text;
        field.setAttribute("readonly", "");
        field.style.position = "fixed";
        field.style.opacity = "0";
        document.body.append(field);
        field.select();
        document.execCommand("copy");
        field.remove();
      }
      const before = button.dataset.label || button.textContent;
      button.dataset.label = before;
      button.textContent = button.dataset.done;
      setTimeout(() => { button.textContent = before; }, 1600);
    });
  }
  // The list of languages closes with a click elsewhere or with Escape.
  const menu = document.querySelector("details.lang");
  if (menu) {
    document.addEventListener("click", (event) => { if (!menu.contains(event.target)) menu.open = false; });
    document.addEventListener("keydown", (event) => { if (event.key === "Escape") menu.open = false; });
  }
})();
