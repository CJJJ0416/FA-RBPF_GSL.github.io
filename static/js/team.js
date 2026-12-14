"use strict";

const archive = document.querySelector("[data-archive]");
const language = document.documentElement.lang === "en" ? "en" : "zh";

try { localStorage.setItem("proposal-language", language); }
catch { /* Navigation also carries the language in its links. */ }

const languageSwitch = document.querySelector("[data-language-switch]");
if (languageSwitch) {
  languageSwitch.addEventListener("click", () => {
    const target = new URL(languageSwitch.href);
    if (archive) target.search = location.search;
    target.hash = location.hash;
    languageSwitch.href = target.href;
  });
}

if (archive) {
  const form = archive.querySelector("form");
  const search = form.elements.namedItem("q");
  const topic = form.elements.namedItem("topic");
  const category = form.elements.namedItem("category");
  const entries = Array.from(archive.querySelectorAll("[data-category]"), element => ({
    element,
    category: element.dataset.category,
    topics: (element.dataset.topics || "").split(" "),
    text: element.textContent.normalize("NFKC").toLowerCase(),
  }));
  const count = archive.querySelector("[data-results]");
  const empty = archive.querySelector("[data-empty]");

  function applyFilters(updateAddress = false) {
    const words = search.value.normalize("NFKC").toLowerCase().trim().split(/\s+/).filter(Boolean);
    let matches = 0;

    for (const entry of entries) {
      const visible = (!category.value || entry.category === category.value)
        && (!topic?.value || entry.topics.includes(topic.value))
        && words.every(word => entry.text.includes(word));
      entry.element.hidden = !visible;
      if (visible) matches++;
    }

    count.textContent = language === "en"
      ? matches + (matches === 1 ? " update" : " updates")
      : matches + " 条记录";
    empty.hidden = matches > 0;

    if (updateAddress && location.protocol !== "file:") {
      const url = new URL(location.href);
      url.searchParams.delete("topic");
      if (topic?.value) url.searchParams.set("topic", topic.value);
      url.searchParams.delete("q");
      url.searchParams.delete("category");
      if (search.value.trim()) url.searchParams.set("q", search.value.trim());
      if (category.value) url.searchParams.set("category", category.value);
      history.replaceState(null, "", url);
    }
  }

  function readAddress() {
    const params = new URLSearchParams(location.search);
    if (topic) topic.value = params.get("topic") || "";
    search.value = params.get("q") || "";
    category.value = params.get("category") || "";
    if (category.selectedIndex < 0) category.value = "";
    applyFilters();
  }

  search.addEventListener("input", () => applyFilters(true));
  topic?.addEventListener("change", () => applyFilters(true));
  category.addEventListener("change", () => applyFilters(true));
  form.addEventListener("submit", event => {
    event.preventDefault();
    applyFilters(true);
  });
  form.addEventListener("reset", event => {
    event.preventDefault();
    search.value = "";
    category.value = "";
    if (topic) topic.value = "";
    applyFilters(true);
    search.focus();
  });
  window.addEventListener("popstate", readAddress);
  readAddress();
  form.hidden = false;
}

const printButton = document.querySelector("[data-print]");
if (printButton) {
  printButton.addEventListener("click", () => window.print());
  printButton.hidden = false;
}

// Keep the still visible while the animation loads. The picture's reduced-motion
// source also handles a preference change after a loop has been cached.
const loops = document.querySelectorAll(".navigation-clips img[data-loop]");
if (loops.length) {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  const loadLoop = image => {
    const animation = new Image();
    animation.onload = () => { image.src = animation.src; };
    animation.src = image.dataset.loop;
  };
  const observer = new IntersectionObserver(entries => {
    for (const { target, isIntersecting } of entries) {
      if (!isIntersecting || reduced.matches) continue;
      observer.unobserve(target);
      loadLoop(target);
    }
  }, { rootMargin: "100px" });
  const observe = () => {
    if (!reduced.matches) loops.forEach(image => {
      if (image.src !== new URL(image.dataset.loop, document.baseURI).href) observer.observe(image);
    });
  };
  reduced.addEventListener("change", observe);
  observe();
}
