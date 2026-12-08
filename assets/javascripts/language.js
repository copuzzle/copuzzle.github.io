/* Use the same page's generated language alternates, including fallback pages. */
(() => {
  const storageKey = "site-language";
  const alternatives = new Map(
    Array.from(document.querySelectorAll("link[data-site-language]"), link =>
      [link.dataset.siteLanguage, link.href])
  );
  if (!alternatives.size) return;

  const remember = language => {
    try {
      localStorage.setItem(storageKey, language);
      return true;
    } catch (_) {
      return false;
    }
  };
  let saved;
  try { saved = localStorage.getItem(storageKey); } catch (_) { /* Optional storage. */ }
  const explicit = new URL(location.href).searchParams.get("lang");
  if (alternatives.has(explicit)) {
    saved = explicit;
    remember(explicit);
  }
  const browserLanguage = (navigator.languages || [navigator.language])
    .map(language => language.toLowerCase().split("-")[0])
    .find(language => alternatives.has(language));
  const preferred = alternatives.has(saved) ? saved : browserLanguage || "zh";
  const current = document.documentElement.lang.split("-")[0];

  // Register before the body loads so every manual language selection is saved.
  document.addEventListener("click", event => {
    const link = event.target.closest("a.md-select__link[hreflang]");
    if (!link || !alternatives.has(link.hreflang)) return;
    const target = new URL(link.href);
    target.search = location.search;
    target.hash = location.hash;
    const stored = remember(link.hreflang);
    // URL preference also keeps manual switching usable when storage is blocked.
    if (!stored || target.searchParams.has("lang")) {
      target.searchParams.set("lang", link.hreflang);
    }
    link.href = target.href;
  }, true);

  if (preferred !== current && alternatives.has(preferred)) {
    const target = new URL(alternatives.get(preferred));
    target.search = location.search;
    target.hash = location.hash;
    if (target.pathname !== location.pathname) location.replace(target.href);
  }
})();
