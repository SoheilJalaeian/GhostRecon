import {compare, csv, selectRows} from "./model.js";

const $ = id => document.getElementById(id);
const paths = {
  grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  activity: "M2 12h5l3-9 4 18 3-9h5",
  shield: "M12 2 3.5 5v6c0 5 3.5 8 8.5 11 5-3 8.5-6 8.5-11V5zM8 12l3 3 5-6",
  sun: "M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5m13 13L20 20M4 20l1.5-1.5m13-13L20 4M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0",
  moon: "M21 14A10 10 0 0 1 10 3a9.5 9.5 0 1 0 11 11Z",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 4.7 2.5Q12 12.5 12 14m0 3h.01",
  info: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 16v-5m0-3h.01",
  monitor: "M2 4h20v13H2zM12 17v4m-5 0h10",
  download: "M12 3v12m-5-5 5 5 5-5M3 15v5h18v-5",
  down: "m6 9 6 6 6-6", right: "m9 6 6 6-6 6", left: "m15 6-6 6 6 6",
  refresh: "M21 4v6h-6M3 20v-6h6M4 9a8.5 8.5 0 0 1 14-3l3 4M3 14l3 4a8.5 8.5 0 0 0 14-3",
  radio: "M5 5a10 10 0 0 0 0 14M8 8a6 6 0 0 0 0 8M19 5a10 10 0 0 1 0 14M16 8a6 6 0 0 1 0 8M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  search: "M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0M16 16l6 6",
  filter: "M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7zM13 15h4v4h-4z",
  asc: "M12 20V4m-6 6 6-6 6 6", desc:"M12 4v16m-6-6 6 6 6-6",
  terminal:"M3 4h18v16H3zM7 9l3 3-3 3m6 0h4", close:"M5 5l14 14M5 19 19 5",
};
function icon(name) {
  const i = document.createElement("i");
  i.dataset.icon = name;
  i.setAttribute("aria-hidden", "true");
  i.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`;
  return i;
}
document.querySelectorAll("[data-icon]").forEach(el => el.replaceWith(icon(el.dataset.icon)));

function element(tag, text, css) {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  if (css) el.className = css;
  return el;
}

// Decorative radar, independent of inventory data.
function drawRadar() {
  let art = `<defs>
    <radialGradient id="glow"><stop stop-color="#ae8aff" stop-opacity=".9"/><stop offset="1" stop-color="#8045ff" stop-opacity="0"/></radialGradient>
    <linearGradient id="sweep" x1="1" y1="1" x2=".39" y2=".2"><stop stop-color="#9e77ff" stop-opacity=".8"/><stop offset="1" stop-color="#7840fd" stop-opacity=".04"/></linearGradient>
  </defs><g transform="translate(134 114)"><circle r="114" fill="url(#glow)" opacity=".26"/>`;
  for (const r of [21,43,65,87,109,131]) {
    art += `<circle r="${r}" fill="none" stroke="currentColor" opacity=".34"/>`;
  }
  for (let a = 0; a < 360; a += 3) {
    art += `<path d="M0 -87v${a%15 ? 3 : 6}" transform="rotate(${a})" stroke="currentColor" opacity=".55"/>`;
    if (!(a%45)) art += `<path d="M0 0V-140" transform="rotate(${a})" stroke="currentColor" opacity=".24"/>`;
  }
  art += '<path d="M0 0 -16-108A109 109 0 0 1 91-60Z" fill="url(#sweep)"/><path d="M0 0 91-60" stroke="#cbb6ff" stroke-width="1.7"/>';
  for (const [x,y,r] of [[0,0,4],[-60,-29,3],[-34,39,3.4],[33,-42,3.6],[55,23,2.7],[-9,-66,2],[8,79,2],[-93,17,2]]) {
    art += `<g transform="translate(${x} ${y})"><circle r="${r*4}" fill="url(#glow)"/><circle r="${r}" fill="#ddceff"/></g>`;
  }
  $("radar").innerHTML = art + "</g>";
}
drawRadar();

const scopes = {
  "All interfaces": ["violet", "The application bound to a wildcard address. It may accept connections on multiple interfaces."],
  "Loopback": ["green", "This address is local to the device. A separate proxy or forwarding rule could still relay traffic."],
  "Specific IP": ["gold", "The application bound to a particular non-loopback IP address."]
};
const labels = {port:"Port", service:"Service", process:"Process", pid:"PID", address:"Local address", family:"IP version", scope:"Bind scope"};
const titles = {overview:"Port overview", changes:"Changes", baseline:"Baseline"};
let data, baseline, filtered = [], view, page = 1, sort = "port", ascending = true;
let toastTimer;
const dateTime = value => new Date(value).toLocaleString();
const baselineKey = () => "ghostrecon.v1." + data.host;
const columns = () => view === "changes" ? {...labels, change:"Change"} : labels;

function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("toast").hidden = true, 2800);
}

function summary(rows) {
  const total = rows.length;
  const unique = new Set(rows.map(row => row.port)).size;
  $("count").textContent = total;
  $("unique").textContent = unique + " unique port" + (unique === 1 ? "" : "s");
  $("legend").replaceChildren();
  $("ring").innerHTML = '<circle cx="50" cy="50" r="42" stroke="var(--stroke)" stroke-width="13" fill="none"/>';
  let offset = 0;
  for (const [scope, [css]] of Object.entries(scopes)) {
    const count = rows.filter(row => row.scope === scope).length;
    const line = element("div", null, "legend-row");
    line.append(element("span", null, "dot " + css), scope, element("b", count));
    $("legend").append(line);
    if (!count) continue;
    const pct = count * 100 / total;
    const gap = pct === 100 ? 0 : Math.min(1.2, pct / 4);
    $("ring").insertAdjacentHTML("beforeend", `<circle class="${css}" cx="50" cy="50" r="42" fill="none" pathLength="100"
      stroke="currentColor" stroke-width="13" stroke-dasharray="${pct-gap} 100" stroke-dashoffset="${-offset}" transform="rotate(-90 50 50)"/>`);
    offset += pct;
  }
  $("versions").replaceChildren();
  for (const family of ["IPv4","IPv6"]) {
    const count = rows.filter(row => row.family === family).length;
    const pct = total ? Math.round(100 * count / total) + "%" : "0%";
    const box = element("div");
    const label = element("div", family, "ip-label");
    label.append(element("b", count), element("span", pct));
    const track = element("div", null, "track");
    const bar = element("div");
    bar.style.width = pct;
    track.append(bar);
    box.append(label, track);
    $("versions").append(box);
  }
}

function showDialog(title, ...nodes) {
  $("dialogTitle").textContent = title;
  $("content").replaceChildren(...nodes);
  $("dialog").showModal();
}
function showHelp() {
  const nodes = [];
  for (const [scope, [,description]] of Object.entries(scopes)) {
    nodes.push(element("h3", scope), element("p", description));
  }
  showDialog("Reading the dashboard",
    element("p","Refresh reads TCP listeners reported by this device, excluding the dashboard server. Select any row to inspect it. Press / to search."),
    ...nodes,
    element("h3","Comparing snapshots"),
    element("p","Save a baseline in this browser. Changes compares addresses, ports, IP versions and process names. PID changes alone are ignored. Missing permissions can hide sockets or change the reported owner."));
}
$("close").onclick = () => $("dialog").close();
$("help").onclick = $("scopeInfo").onclick = showHelp;
function details(row) {
  const fields = element("dl");
  for (const [key,label] of Object.entries(columns())) {
    fields.append(element("dt",label),element("dd",row[key] ?? "Unavailable","mono"));
  }
  if ("previous" in row) fields.append(element("dt","Previous owner"),element("dd",row.previous ?? "Unavailable"));
  const address = row.family === "IPv6" ? "[" + row.address + "]" : row.address;
  const copy = element("button","Copy endpoint");
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(address + ":" + row.port);
      copy.textContent = "Copied";
    } catch {
      copy.textContent = address + ":" + row.port;
    }
  };
  showDialog("TCP port " + row.port, fields, element("p", scopes[row.scope][1]),
    element("p","Service names are conventional port assignments. Check the owning process to confirm the application."),copy);
}

function renderRow(row) {
  const tr = element("tr");
  for (const key of Object.keys(columns())) {
    const cell = element("td");
    cell.dataset.key = key;
    const value = row[key];
    if (key === "port") {
      const button = element("button",value);
      button.setAttribute("aria-label", "Inspect port " + value + " on " + row.address);
      cell.append(button);
    } else if (key === "scope" || key === "change") {
      const css = key === "scope" ? scopes[value][0] : ({"Added":"green","Removed":"red","Owner changed":"gold"})[value];
      const badge = element("span",value,"badge " + css);
      badge.prepend(element("span",null,"dot"));
      cell.append(badge);
    } else if (key === "process") {
      const process = element("div",null,"process");
      process.append(icon("terminal"),element("span",value ?? "Unavailable"));
      cell.append(process);
    } else {
      cell.textContent = value ?? "—";
      if (key === "service" && value === "Unknown") {
        cell.textContent = "—";
        cell.className = "muted";
      } else if (key !== "service") cell.className = key === "address" ? "mono" : "mono muted";
    }
    tr.append(cell);
  }
  const end = element("td");
  end.append(icon("right"));
  tr.append(end);
  tr.onclick = () => details(row);
  return tr;
}

function renderTable() {
  if (!data || (view !== "overview" && !baseline)) return;
  const rows = view === "overview" ? data.listeners : view === "baseline" ? baseline.listeners : compare(baseline.listeners, data.listeners);
  const scope = $("scope").value, family = $("family").value, search = $("search").value;
  const count = [scope,family].filter(Boolean).length;
  $("activeFilters").hidden = !count;
  $("activeFilters").textContent = count;
  filtered = selectRows(rows,{scope,family,search,sort,ascending});
  const total = filtered.length, size = Number($("size").value);
  const pages = Math.max(1, Math.ceil(total / size));
  page = Math.max(1, Math.min(pages, page));
  const start = (page-1)*size;
  $("resultCount").textContent = total;
  $("range").textContent = total ? `Showing ${start+1}–${Math.min(total, start+size)} of ${total}` : "0 results";
  $("page").textContent = page + " / " + pages;
  $("prev").disabled = page === 1;
  $("next").disabled = page === pages;
  $("export").disabled = !total;
  $("columns").replaceChildren();
  for (const [key, label] of Object.entries(columns())) {
    const th = element("th");
    th.dataset.key = key;
    const button = element("button",label);
    if (key === sort) {
      th.setAttribute("aria-sort",ascending ? "ascending" : "descending");
      button.append(icon(ascending ? "asc" : "desc"));
    }
    button.onclick = () => {
      ascending = key !== sort || !ascending;
      sort = key;
      resetPage();
      $("columns").querySelector("[aria-sort] button").focus();
    };
    th.append(button);
    $("columns").append(th);
  }
  $("columns").append(element("th"));
  $("rows").replaceChildren(...filtered.slice(start,start+size).map(renderRow));
  $("empty").hidden = total > 0;
  const comparing = view === "changes";
  $("empty").querySelector("h3").textContent = rows.length ? "No matching listeners" : comparing ? "No changes detected" : "No listeners reported";
  $("empty").querySelector("p").textContent = rows.length ? "Try a different search or filter." : comparing ? "The latest snapshot matches your baseline." : "Check OS permissions if you expected more results.";
  $("clearSearch").hidden = !rows.length;
}

function resetPage() {
  page = 1;
  renderTable();
}
function resetFilters() {
  $("family").value = $("scope").value = $("search").value = "";
  resetPage();
}
for (const id of ["family","scope","size","search"]) $(id).oninput = resetPage;
$("prev").onclick = () => { page--; renderTable(); };
$("next").onclick = () => { page++; renderTable(); };
$("reset").onclick = $("clearSearch").onclick = resetFilters;

function render() {
  const overview = view === "overview";
  const changes = view === "changes";
  $("title").textContent = titles[view];
  document.title = "GhostRecon · " + titles[view];
  for (const a of document.querySelectorAll("nav a")) {
    if (a.hash === "#" + view) a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  }
  $("baselineBox").hidden = overview || !data;
  $("panel").hidden = !overview && !baseline;
  $("note").hidden = $("panel").hidden;
  $("export").disabled = true;
  document.querySelector(".cards").hidden = !overview;
  if (!data) return;
  $("host").textContent = data.host;
  $("time").textContent = view === "baseline" && baseline ? "Saved " + dateTime(baseline.captured)
    : "Updated " + new Date(data.captured).toLocaleTimeString();
  $("time").title = dateTime(view === "baseline" && baseline ? baseline.captured : data.captured);
  summary(data.listeners);
  const n = baseline ? compare(baseline.listeners, data.listeners).length : 0;
  $("delta").hidden = !n;
  $("delta").textContent = n;
  $("baselineTitle").textContent = !baseline ? "No baseline saved" : changes ?
    "Compared with " + dateTime(baseline.captured) : "Saved " + dateTime(baseline.captured);
  $("baselineText").textContent = !baseline ?
    "Save the current listener list in this browser to track new, removed and changed listeners." :
    changes ? "Changes include new and removed endpoints and differences in process names." :
    "This snapshot stays in this browser. Replace it to use the latest listener list.";
  $("clear").hidden = changes || !baseline;
  $("save").hidden = changes && !!baseline;
  $("save").disabled = !$("error").hidden;
  $("save").querySelector("span").textContent = baseline ? "Replace baseline" : "Save baseline";
  $("tableTitle").textContent = overview ? "Listeners" : changes ? "Listener changes" : "Saved listeners";
  renderTable();
}

function readBaseline() {
  baseline = null;
  try {
    const saved = JSON.parse(localStorage.getItem(baselineKey()));
    if (saved && saved.host === data.host && Array.isArray(saved.listeners) &&
        saved.listeners.every(row => Object.hasOwn(scopes,row.scope) && Number.isInteger(row.port))) baseline = saved;
  } catch {
    toast("Baseline storage is unavailable in this browser.");
  }
}

function confirmBaseline(clear) {
  const buttons = element("div",null,"actions");
  const cancel = element("button","Cancel");
  const action = clear ? "Clear" : baseline ? "Replace" : "Save";
  const confirm = element("button",action + " baseline","primary");
  buttons.append(cancel,confirm);
  cancel.onclick = () => $("dialog").close();
  confirm.onclick = () => {
    $("dialog").close();
    try {
      if (clear) localStorage.removeItem(baselineKey());
      else localStorage.setItem(baselineKey(), JSON.stringify(data));
    } catch {
      toast("Unable to update browser storage.");
      return;
    }
    readBaseline();
    resetFilters();
    render();
    toast(clear ? "Baseline cleared" : "Baseline saved");
  };
  showDialog(action + " baseline?", element("p",clear ?
    "This removes the saved snapshot from this browser. This action cannot be undone." :
    `Store ${data.listeners.length} listeners from ${dateTime(data.captured)} in this browser, including addresses and process names? ` +
    (baseline ? "This overwrites the previous snapshot." : "You can clear it in the Baseline tab.")), buttons);
}
$("save").onclick = () => confirmBaseline(false);
$("clear").onclick = () => confirmBaseline(true);
window.addEventListener("storage", () => {
  if (data) { readBaseline(); render(); }
});

async function refresh() {
  $("refresh").disabled = true;
  try {
    const response = await fetch("/api/snapshot",{headers:{"X-GhostRecon":"dashboard"}});
    if (!response.ok) {
      const message = response.status === 503 ? (await response.json()).error : "Cannot access the local dashboard.";
      throw new Error(message);
    }
    data = await response.json();
    readBaseline();
    $("error").hidden = true;
    render();
  } catch (error) {
    $("error").hidden = false;
    $("error").textContent = (error instanceof TypeError ? "Cannot reach GhostRecon. Check that the local server is running." : error.message) +
      (data ? " Showing the last successful snapshot." : " Try Refresh.");
    if (!data) $("time").textContent = "No snapshot";
    $("save").disabled = true;
  } finally {
    $("refresh").disabled = false;
  }
}
$("refresh").onclick = async () => {
  await refresh();
  if ($("error").hidden) toast("Listener snapshot refreshed");
};

function download(format) {
  const source = view === "baseline" ? baseline : data;
  const columnsForCsv = Object.keys(columns());
  if (view === "changes") columnsForCsv.push("previous");
  const output = format === "csv" ? csv(filtered,columnsForCsv) : JSON.stringify({
    host:source.host, captured:source.captured, view,
    comparedWith:view === "changes" ? baseline.captured : undefined,
    [view === "changes" ? "changes" : "listeners"]:filtered,
  }, null, 2);
  const link = element("a");
  link.href = URL.createObjectURL(new Blob([output],{type:format === "csv" ? "text/csv;charset=utf-8" : "application/json"}));
  link.download = "ghostrecon-" + view + "-" + source.captured.replaceAll(":","-") + "." + format;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  closeMenus();
}
$("csv").onclick = () => download("csv");
$("json").onclick = () => download("json");

function closeMenus() {
  for (const button of document.querySelectorAll("[aria-controls]")) {
    $(button.getAttribute("aria-controls")).hidden = true;
    button.setAttribute("aria-expanded","false");
  }
}
for (const button of document.querySelectorAll("[aria-controls]")) {
  button.onclick = () => {
    const menu = $(button.getAttribute("aria-controls"));
    const opening = menu.hidden;
    closeMenus();
    if (opening) {
      menu.hidden = false;
      button.setAttribute("aria-expanded","true");
    }
  };
}
document.addEventListener("click",event => {
  if (!event.target.closest(".popup")) closeMenus();
});
document.addEventListener("keydown",event => {
  if ($("dialog").open) return;
  if (event.key === "Escape") closeMenus();
  if (event.key === "/" && event.target !== $("search") && !$("panel").hidden) {
    event.preventDefault();
    $("search").focus();
  }
});
function theme(light) {
  document.documentElement.classList.toggle("light", light);
  $("theme").replaceChildren(icon(light ? "moon" : "sun"));
}
try { theme(localStorage.getItem("ghostrecon.theme") === "light"); } catch { theme(false); }
$("theme").onclick = () => {
  const light = !document.documentElement.classList.contains("light");
  theme(light);
  try { localStorage.setItem("ghostrecon.theme", light ? "light" : "dark"); } catch { /* Session only */ }
};
function navigate() {
  const hash = location.hash.slice(1);
  view = Object.hasOwn(titles, hash) ? hash : "overview";
  sort = "port";
  ascending = true;
  closeMenus();
  resetFilters();
  render();
}
window.addEventListener("hashchange", navigate);
navigate();
refresh();
