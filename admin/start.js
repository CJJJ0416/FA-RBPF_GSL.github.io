"use strict";

if (document.body.dataset.cmsMode !== "pending") {
  const intro = document.getElementById("cms-intro");
  const status = document.getElementById("cms-status");
  status.textContent = "正在载入内容编辑器…";
  const script = document.createElement("script");
  script.src = "vendor/decap-cms-3.16.3.js";
  script.addEventListener("load", () => {
    if (window.CMS) {
      intro.hidden = true;
    } else {
      status.textContent = "内容编辑器暂时无法载入。";
    }
  });
  script.addEventListener("error", () => {
    status.textContent = "内容编辑器暂时无法载入。";
  });
  document.head.append(script);
}
