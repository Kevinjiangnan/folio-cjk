/* folio-cjk reader runtime — modular, config-driven, no hardcoded content.
   Config: window.FOLIO_CONFIG or fetch("config.json").
   Markup contract:
     [data-zh]/[data-en] or [data-i18n] pairs for bilingual text
     .chapnav button[data-chapter] -> section.page#id
     .filterbar button[data-filter] -> .tile[data-tags]
     .tile img / [data-lightbox] opens .lb
*/
const DEFAULTS = { lang: "zh", chapters: [], fontCss: null, configUrl: "config.json" };

async function loadConfig() {
  if (window.FOLIO_CONFIG) return { ...DEFAULTS, ...window.FOLIO_CONFIG };
  try {
    const r = await fetch(DEFAULTS.configUrl);
    if (r.ok) return { ...DEFAULTS, ...(await r.json()) };
  } catch (_) { /* static file:// use defaults */ }
  return DEFAULTS;
}

/* localStorage may throw (private mode, file://, blocked cookies) */
const store = {
  get(k) { try { return localStorage.getItem(k); } catch (_) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (_) { /* ignore */ } },
};

/* --- bilingual toggle --- */
export function setLang(lang) {
  document.documentElement.lang = lang === "en" ? "en" : "zh-Hant";
  document.querySelectorAll("[data-zh],[data-en]").forEach((el) => {
    const v = el.dataset[lang];
    if (v != null) el.textContent = v;
  });
  document.querySelectorAll("[data-alt-zh],[data-alt-en]").forEach((el) => {
    const v = lang === "en" ? el.dataset.altEn : el.dataset.altZh;
    if (v != null) {
      el.alt = v;
      /* lightbox trigger images expose alt as aria-label; keep it in sync */
      if (el.getAttribute("role") === "button" || el.hasAttribute("aria-label"))
        el.setAttribute("aria-label", v);
    }
  });
  document.querySelectorAll(".lang-toggle button").forEach((b) =>
    b.setAttribute("aria-pressed", String(b.dataset.lang === lang)));
  store.set("folio-lang", lang);
}
function initLang(cfg) {
  const saved = store.get("folio-lang");
  setLang(saved || cfg.lang);
  document.querySelectorAll(".lang-toggle button").forEach((b) =>
    b.addEventListener("click", () => setLang(b.dataset.lang)));
}

/* --- chapter switching --- */
function initChapters() {
  const btns = [...document.querySelectorAll(".chapnav button[data-chapter]")];
  const show = (id) => {
    document.querySelectorAll(".page").forEach((p) => p.classList.toggle("on", p.id === id));
    btns.forEach((b) => b.setAttribute("aria-current", String(b.dataset.chapter === id)));
    history.replaceState(null, "", `#${id}`);
  };
  btns.forEach((b) => b.addEventListener("click", () => {
    show(b.dataset.chapter);
    closeDrawer(); /* picking a chapter from the drawer dismisses it */
  }));
  const fromHash = location.hash.slice(1);
  if (fromHash && document.getElementById(fromHash)) show(fromHash);
  else if (btns[0]) show(btns[0].dataset.chapter);
}

/* --- filtering --- */
function initFilter() {
  const btns = [...document.querySelectorAll(".filterbar button[data-filter]")];
  btns.forEach((b) => b.addEventListener("click", () => {
    const f = b.dataset.filter;
    btns.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    document.querySelectorAll(".tile").forEach((t) => {
      const tags = (t.dataset.tags || "").split(/\s+/);
      t.hidden = f !== "all" && !tags.includes(f);
    });
  }));
}

/* --- drawer --- */
let drawerTrigger = null;
function closeDrawer() {
  const drawer = document.querySelector(".drawer");
  const wasOpen = drawer?.classList.contains("open");
  drawer?.classList.remove("open");
  document.querySelector(".scrim")?.classList.remove("open");
  document.querySelector("[data-drawer-open]")
    ?.setAttribute("aria-expanded", "false");
  if (wasOpen && drawerTrigger) drawerTrigger.focus();
}
function initDrawer() {
  const drawer = document.querySelector(".drawer");
  const scrim = document.querySelector(".scrim");
  if (!drawer) return;
  const opener = document.querySelector("[data-drawer-open]");
  const toggle = (open) => {
    drawer.classList.toggle("open", open);
    scrim?.classList.toggle("open", open);
    opener?.setAttribute("aria-expanded", String(open));
  };
  opener?.addEventListener("click", () => { drawerTrigger = opener; toggle(true); });
  scrim?.addEventListener("click", closeDrawer);
  addEventListener("keydown", (e) => e.key === "Escape" && closeDrawer());
}

/* --- lightbox with zoom + drag --- */
function initLightbox() {
  const lb = document.querySelector(".lb");
  if (!lb) return;
  const img = lb.querySelector("img");
  const cap = lb.querySelector("figcaption");
  let scale = 1, x = 0, y = 0, drag = null, trigger = null;
  const apply = () => (img.style.transform = `translate(${x}px,${y}px) scale(${scale})`);
  const open = (src, alt) => {
    img.src = src; img.alt = alt || "";
    if (cap) cap.textContent = alt || "";
    scale = 1; x = y = 0; apply();
    lb.classList.add("open");
  };
  const close = () => {
    if (!lb.classList.contains("open")) return;
    lb.classList.remove("open");
    trigger?.focus();
  };
  /* Bind both explicit [data-lightbox] triggers and plain tile images;
     a Set dedupes an <img data-lightbox> inside a .tile. */
  const triggers = new Set(document.querySelectorAll("[data-lightbox], .tile img"));
  triggers.forEach((el) => {
    const activate = () => {
      const i = el.tagName === "IMG" ? el : el.querySelector("img") || el;
      if (i.src) { trigger = el; open(i.dataset.full || i.src, i.alt); }
    };
    el.addEventListener("click", activate);
    if (el.tagName === "IMG") {
      el.tabIndex = 0;
      el.setAttribute("role", "button");
      if (el.alt) el.setAttribute("aria-label", el.alt);
      el.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); activate(); }
      });
    }
  });
  lb.querySelector(".lb-close")?.addEventListener("click", close);
  lb.addEventListener("click", (e) => e.target === lb && close());
  addEventListener("keydown", (e) => e.key === "Escape" && close());
  img.addEventListener("wheel", (e) => {
    e.preventDefault();
    scale = Math.min(5, Math.max(1, scale * (e.deltaY < 0 ? 1.12 : 0.89)));
    apply();
  }, { passive: false });
  img.addEventListener("pointerdown", (e) => {
    drag = { sx: e.clientX - x, sy: e.clientY - y };
    img.setPointerCapture(e.pointerId);
  });
  img.addEventListener("pointermove", (e) => {
    if (!drag) return;
    x = e.clientX - drag.sx; y = e.clientY - drag.sy; apply();
  });
  img.addEventListener("pointerup", () => (drag = null));
  img.addEventListener("dblclick", () => { scale = scale > 1 ? 1 : 2; x = y = 0; apply(); });
}

/* --- lazy font loading --- */
function initFonts(cfg) {
  if (!cfg.fontCss) return;
  const load = () => {
    const l = document.createElement("link");
    l.rel = "stylesheet"; l.href = cfg.fontCss;
    document.head.appendChild(l);
  };
  "requestIdleCallback" in window ? requestIdleCallback(load) : setTimeout(load, 200);
}

loadConfig().then((cfg) => {
  initLang(cfg); initChapters(); initFilter(); initDrawer(); initLightbox(); initFonts(cfg);
});
