const track = document.querySelector(".hero-track");
const hero = track.querySelector(".hero");
const motion = matchMedia("(prefers-reduced-motion: no-preference) and (min-width: 761px)");
const hoverMotion = matchMedia("(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)");
const specimen = hero.querySelector(".specimen");
const floatControl = hero.querySelector(".float-control");
const floatMotion = matchMedia("(prefers-reduced-motion: no-preference)");
let frame = 0;
let pointer = null;

function draw() {
  frame = 0;
  if (motion.matches) {
    const distance = Math.max(1, track.offsetHeight - hero.offsetHeight);
    const progress = Math.min(1, Math.max(0, -track.getBoundingClientRect().top / distance));
    hero.style.setProperty("--scroll", progress.toFixed(4));
  }
  if (pointer && hoverMotion.matches) {
    const bounds = specimen.getBoundingClientRect();
    const x = Math.max(-.5, Math.min(.5, (pointer.clientX - bounds.left) / bounds.width - .5));
    const y = Math.max(-.5, Math.min(.5, (pointer.clientY - bounds.top) / bounds.height - .5));
    specimen.style.setProperty("--hover-x", `${x * 28}px`);
    specimen.style.setProperty("--hover-y", `${-14 + y * 18}px`);
    specimen.style.setProperty("--hover-pitch", `${-y * 16}deg`);
    specimen.style.setProperty("--hover-yaw", `${x * 20}deg`);
  }
}

function schedule() {
  if (!frame) frame = requestAnimationFrame(draw);
}

function updateMotion() {
  document.documentElement.classList.toggle("motion", motion.matches);
  if (!motion.matches) hero.style.removeProperty("--scroll");
  schedule();
}

addEventListener("scroll", schedule, { passive: true });
addEventListener("resize", schedule);
motion.addEventListener("change", updateMotion);

function resetHover() {
  pointer = null;
  for (const property of ["--hover-x", "--hover-y", "--hover-pitch", "--hover-yaw"]) {
    specimen.style.removeProperty(property);
  }
}

specimen.addEventListener("pointermove", (event) => {
  if (!hoverMotion.matches || event.pointerType === "touch") return;
  pointer = event;
  schedule();
});
specimen.addEventListener("pointerleave", resetHover);
specimen.addEventListener("pointercancel", resetHover);
hoverMotion.addEventListener("change", resetHover);

function updateFloat() {
  floatControl.hidden = !floatMotion.matches;
  hero.classList.toggle("float-ready", floatMotion.matches);
}

floatControl.addEventListener("click", () => {
  const paused = hero.classList.toggle("float-paused");
  floatControl.textContent = paused ? "Resume rock motion" : "Pause rock motion";
});
floatMotion.addEventListener("change", updateFloat);
updateFloat();
updateMotion();
