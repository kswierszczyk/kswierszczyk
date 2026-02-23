import "phoenix_html";
import { Socket } from "phoenix";
import { LiveSocket } from "phoenix_live_view";
import topbar from "../vendor/topbar";
import { DarkMode, PriceChart, LiveFeed, BacktestChart } from "./hooks";

let Hooks = {
  DarkMode,
  PriceChart,
  LiveFeed,
  BacktestChart,
};

let csrfToken = document
  .querySelector("meta[name='csrf-token']")
  .getAttribute("content");

let liveSocket = new LiveSocket("/live", Socket, {
  longPollFallbackMs: 2500,
  params: { _csrf_token: csrfToken },
  hooks: Hooks,
});

// Show progress bar on live navigation and form submits
topbar.config({ barColors: { 0: "#10b981" }, shadowColor: "rgba(0, 0, 0, .3)" });
window.addEventListener("phx:page-loading-start", (_info) => topbar.show(300));
window.addEventListener("phx:page-loading-stop", (_info) => topbar.hide());

// Apply dark mode on page load
if (
  localStorage.getItem("dark-mode") === "true" ||
  (!localStorage.getItem("dark-mode") &&
    window.matchMedia("(prefers-color-scheme: dark)").matches)
) {
  document.documentElement.classList.add("dark");
}

// Listen for dark mode toggle events
window.addEventListener("phx:toggle_dark_mode", (e) => {
  const dark = e.detail.dark;
  localStorage.setItem("dark-mode", dark);
  if (dark) {
    document.documentElement.classList.add("dark");
  } else {
    document.documentElement.classList.remove("dark");
  }
});

liveSocket.connect();

window.liveSocket = liveSocket;
