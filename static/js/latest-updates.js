"use strict";

const latestUpdates = document.querySelector("[data-latest-updates]");

if (latestUpdates && ["http:", "https:"].includes(location.protocol)) {
  const updatesURL = new URL("updates.json", document.baseURI);
  const latestList = latestUpdates.querySelector("[data-latest-list]");
  const language = document.documentElement.lang.toLowerCase().split("-")[0];
  const entryLimit = 3;
  const refreshInterval = 60_000;
  let shown = "";
  let refreshing = false;

  function renderEntry(entry) {
    const row = document.createElement("article");
    row.className = "news-row";
    const meta = document.createElement("div");
    meta.className = "record-meta";
    const time = document.createElement("time");
    time.dateTime = entry.date;
    time.textContent = entry.date;
    meta.append(time);
    if (entry.category_label) {
      const category = document.createElement("span");
      category.textContent = entry.category_label;
      meta.append(category);
    }

    const content = document.createElement("div");
    const title = document.createElement("h3");
    const link = document.createElement("a");
    link.href = entry.href;
    link.textContent = entry.title;
    title.append(link);
    content.append(title);
    if (entry.summary) {
      const summary = document.createElement("p");
      summary.textContent = entry.summary;
      content.append(summary);
    }
    row.append(meta, content);
    return row;
  }

  async function refreshLatestUpdates() {
    if (refreshing || document.hidden) return;
    refreshing = true;
    try {
      const response = await fetch(updatesURL, { cache: "no-cache" });
      if (!response.ok) return;
      const feed = await response.json();
      const localized = feed.locales?.[language];
      if (feed.schema_version !== 1 || !Array.isArray(localized)) return;
      const entries = [];
      for (const entry of localized) {
        if (!entry || !entry.title || !entry.href || !Number.isFinite(Date.parse(entry.date))) continue;
        const href = new URL(entry.href, updatesURL);
        if (!["http:", "https:"].includes(href.protocol)) continue;
        entries.push({ ...entry, href: href.href });
        if (entries.length === entryLimit) break;
      }

      const signature = JSON.stringify(entries);
      if (signature !== shown) {
        latestList.replaceChildren(...entries.map(renderEntry));
        latestList.hidden = entries.length === 0;
        shown = signature;
      }
    } catch {
      // Keep the loaded entries and archive link available during a failed refresh.
    } finally {
      refreshing = false;
    }
  }

  document.addEventListener("visibilitychange", refreshLatestUpdates);
  window.addEventListener("pageshow", refreshLatestUpdates);
  window.setInterval(refreshLatestUpdates, refreshInterval);
  if (latestList.hidden) refreshLatestUpdates();
}
