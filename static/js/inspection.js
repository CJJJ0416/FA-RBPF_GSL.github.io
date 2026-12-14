"use strict";

const diagram = document.querySelector(".team-diagram");
if (diagram) {
  const controls = diagram.querySelector(".walkthrough");
  const play = controls.querySelector(".play-flow");
  const steps = [...controls.querySelectorAll("[data-edges]")];
  const edges = [...diagram.querySelectorAll(".exchange")];
  const labels = diagram.querySelectorAll("[data-label-for]");
  const nodes = diagram.querySelectorAll("[data-role]");
  const note = diagram.querySelector(".step-note");
  const intro = note.textContent;
  let current = -1;
  let timer = null;

  function highlight(role) {
    const active = new Set();
    const selected = steps[current]?.dataset.edges.split(" ").map(Number) || [];
    diagram.classList.toggle("is-focused", Boolean(role) || current >= 0);
    diagram.classList.toggle("is-paused", !role && current >= 0 && !timer);
    edges.forEach((edge, index) => {
      const { from, to } = edge.dataset;
      const on = role ? role === from || role === to : selected.includes(index);
      edge.classList.toggle("is-lit", on);
      labels[index].classList.toggle("is-lit", on);
      if (on) {
        active.add(from);
        active.add(to);
      }
    });
    nodes.forEach(node => node.classList.toggle("is-lit", active.has(node.dataset.role)));
  }

  function select(index) {
    current = index;
    steps.forEach((step, i) => step.setAttribute("aria-pressed", String(index === i)));
    note.textContent = steps[index]?.dataset.note || intro;
    highlight();
  }

  function pause() {
    clearInterval(timer);
    timer = null;
    play.textContent = play.dataset.play;
    diagram.classList.remove("is-playing");
    highlight();
  }

  function start() {
    if (timer) return;
    if (current < 0) select(0);
    play.textContent = play.dataset.pause;
    diagram.classList.add("is-playing");
    timer = setInterval(() => {
      if (current === steps.length - 1) {
        pause();
        select(-1);
      } else {
        select(current + 1);
      }
    }, 5000);
    highlight();
  }

  play.addEventListener("click", () => timer ? pause() : start());
  steps.forEach((step, index) => step.addEventListener("click", () => {
    const reset = current === index && !timer;
    pause();
    select(reset ? -1 : index);
  }));
  nodes.forEach(node => {
    node.addEventListener("pointerenter", () => { if (!timer) highlight(node.dataset.role); });
    node.addEventListener("pointerleave", () => { if (!timer) highlight(); });
    node.addEventListener("focus", () => {
      pause();
      highlight(node.dataset.role);
    });
    node.addEventListener("blur", () => highlight());
  });
  document.querySelector("[data-start-tour]").addEventListener("click", () => {
    pause();
    select(0);
    start();
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
  new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) pause();
  }).observe(diagram);
  controls.hidden = note.hidden = false;
}
