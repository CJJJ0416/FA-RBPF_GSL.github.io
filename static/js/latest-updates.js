"use strict";

const latestUpdates = document.querySelector("[data-latest-updates]");

if (latestUpdates && ["http:", "https:"].includes(location.protocol)) {
  const archiveURL = latestUpdates.querySelector("[data-news-archive]").href;
  const latestList = latestUpdates.querySelector("[data-latest-list]");
  const entryLimit = 3;
  const refreshInterval = 60_000;
  let shown = "";
  let refreshing = false;

  function readEntry(row) {
    const time = row.querySelector("time[datetime]");
    const link = row.querySelector("h2 a[href]");
    if (!time || !link || !Number.isFinite(Date.parse(time.dateTime))) return null;

    const href = new URL(link.getAttribute("href"), archiveURL);
    if (!["http:", "https:"].includes(href.protocol)) return null;

    return {
      date: time.dateTime,
      dateLabel: time.textContent.trim(),
      category: row.querySelector(".record-meta span")?.textContent.trim() || "",
      title: link.textContent.trim(),
      href: href.href,
      summary: row.querySelector("p")?.textContent.trim() || "",
    };
  }

  function renderEntry(entry) {
    const row = document.createElement("article");
    row.className = "news-row";
    const meta = document.createElement("div");
    meta.className = "record-meta";
    const time = document.createElement("time");
    time.dateTime = entry.date;
    time.textContent = entry.dateLabel;
    meta.append(time);
    if (entry.category) {
      const category = document.createElement("span");
      category.textContent = entry.category;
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
      const response = await fetch(archiveURL, { cache: "no-cache" });
      if (!response.ok) return;
      const archive = new DOMParser().parseFromString(await response.text(), "text/html");
      const rows = archive.querySelector("[data-archive] .archive-list");
      if (!rows) return;
      const entries = Array.from(rows.querySelectorAll(".news-row"), readEntry)
        .filter(Boolean)
        .sort((first, second) => Date.parse(second.date) - Date.parse(first.date))
        .slice(0, entryLimit);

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
  refreshLatestUpdates();
}
