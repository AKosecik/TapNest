"use strict";
const $ = (id) => document.getElementById(id);
const EMOJIS = ["🌐", "💻", "🎵", "📁", "💬", "📝", "📋", "📌", "📸", "↩️", "🔒", "🎮", "🎬", "📧", "⚙️", "⭐"];
const MAX = 15;

let data = null;          // sunucudan gelen durum
let pageIndex = 0;
let selected = null;      // seçili tuşun taslağı; yeni tuşsa henüz sayfada yok
let dragged = null;
let codeTimer = null;

function element(tag, props, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const page = () => data.layout.pages[pageIndex];
const copy = (value) => JSON.parse(JSON.stringify(value));

async function api(path, options) {
  let response;
  try {
    response = await fetch(path, options);
  } catch (error) {
    throw new Error("TapNest'e ulaşılamadı. Program açık mı?");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || "İşlem başarısız");
  return body;
}

// Yeni düzeni gönderir; yalnızca sunucu kabul ederse ekrana uygular.
async function save(change) {
  const layout = copy(data.layout);
  change(layout);
  await api("/editor/api/layout", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(layout),
  });
  data.layout = layout;
  $("message").textContent = "Kaydedildi, cihazlar güncellendi.";
  setTimeout(() => { $("message").textContent = ""; }, 2500);
}

function trySave(change) {
  return save(change).catch((error) => { $("message").textContent = error.message; });
}

function renderTabs() {
  const tabs = data.layout.pages.map((item, index) => element("button", {
    type: "button",
    className: index === pageIndex ? "on" : "",
    textContent: `Sayfa ${index + 1}`,
    onclick: () => { pageIndex = index; select(null); },
  }));
  const add = element("button", {
    type: "button", textContent: "＋ Sayfa",
    onclick: async () => {
      await trySave((layout) => layout.pages.push({ id: newId(), buttons: [] }));
      pageIndex = data.layout.pages.length - 1;
      select(null);
    },
  });
  const remove = element("button", {
    type: "button", textContent: "Sayfayı sil", disabled: data.layout.pages.length === 1,
    onclick: async () => {
      if (page().buttons.length && !confirm("Bu sayfadaki tuşlar da silinecek. Silinsin mi?")) return;
      await trySave((layout) => layout.pages.splice(pageIndex, 1));
      pageIndex = Math.min(pageIndex, data.layout.pages.length - 1);
      select(null);
    },
  });
  $("tabs").replaceChildren(...tabs, add, remove);
}

function renderGrid() {
  const buttons = page().buttons;
  const nodes = buttons.map((button, index) => element("button", {
    type: "button",
    draggable: true,
    className: selected && selected.id === button.id ? "selected" : "",
    onclick: () => select(button),
    ondragstart: (event) => { dragged = index; event.dataTransfer.setData("text/plain", button.id); },
    ondragover: (event) => event.preventDefault(),
    ondrop: async (event) => {
      event.preventDefault();
      if (dragged === null || dragged === index) return;
      const from = dragged;
      dragged = null;
      await trySave((layout) => {
        const list = layout.pages[pageIndex].buttons;
        list.splice(index, 0, ...list.splice(from, 1));
      });
      renderGrid();
    },
    ondragend: () => { dragged = null; },
  }, element("span", { className: "emoji", textContent: button.emoji }),
     element("span", { className: "label", textContent: button.label })));
  for (let i = buttons.length; i < MAX; i++) {
    nodes.push(element("button", {
      type: "button", className: "add", textContent: "＋", ariaLabel: "Yeni tuş",
      onclick: () => select({ id: newId(), label: "", emoji: "⭐", type: "app", targets: [], modifiers: [], key: null }),
    }));
  }
  $("grid").replaceChildren(...nodes);
}

function showType() {
  $("appfields").hidden = $("type").value !== "app";
  $("shortcutfields").hidden = $("type").value !== "shortcut";
}

// Seçilen uygulamaların yolları; arama süzgeci değişse de korunur.
let chosen = [];

function renderApps() {
  const query = $("search").value.toLocaleLowerCase("tr");
  const known = new Set(data.apps.map((app) => app.path));
  // Listede olmayan (elle eklenen) yollar da işaretli görünür.
  const apps = [...data.apps, ...chosen.filter((path) => !known.has(path))
    .map((path) => ({ name: path.split(/[\\/]/).pop().replace(/\.app$/i, ""), path }))];
  $("apps").replaceChildren(...apps
    .filter((app) => chosen.includes(app.path) || app.name.toLocaleLowerCase("tr").includes(query))
    .map((app) => element("label", {}, element("input", {
      type: "checkbox", value: app.path, checked: chosen.includes(app.path),
      onchange: (event) => toggleApp(app, event.target.checked),
    }), app.name)));
  $("chosen").textContent = chosen.length
    ? `${chosen.length} uygulama seçili` : "Hiç uygulama seçilmedi.";
}

function toggleApp(app, on) {
  chosen = chosen.filter((path) => path !== app.path);
  if (on) chosen.push(app.path);
  if (on && !$("label").value) $("label").value = app.name.slice(0, 40);
  renderApps();
}

function select(button) {
  selected = button ? copy(button) : null;
  $("form").hidden = !selected;
  $("nothing").hidden = Boolean(selected);
  $("formerror").textContent = "";
  renderTabs();
  renderGrid();
  if (!selected) return;
  $("label").value = selected.label;
  $("emoji").value = selected.emoji;
  $("type").value = selected.type;
  chosen = [...(selected.targets || [])];
  $("search").value = "";
  $("key").value = selected.key || "c";
  for (const box of $("modifiers").querySelectorAll("input")) {
    box.checked = (selected.modifiers || []).includes(box.value);
  }
  $("delete").hidden = !page().buttons.some((item) => item.id === selected.id);
  showType();
  renderApps();
}

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = {
    id: selected.id,
    label: $("label").value.trim(),
    emoji: $("emoji").value.trim(),
    type: $("type").value,
  };
  if (button.type === "app") {
    button.targets = chosen;
    if (!button.targets.length) { $("formerror").textContent = "En az bir uygulama seç."; return; }
  } else {
    button.modifiers = [...$("modifiers").querySelectorAll("input:checked")].map((box) => box.value);
    button.key = $("key").value;
  }
  try {
    await save((layout) => {
      const list = layout.pages[pageIndex].buttons;
      const index = list.findIndex((item) => item.id === button.id);
      if (index < 0) list.push(button); else list[index] = button;
    });
    select(button);
  } catch (error) {
    $("formerror").textContent = error.message;
  }
});

$("delete").addEventListener("click", async () => {
  const id = selected.id;
  await trySave((layout) => {
    const current = layout.pages[pageIndex];
    current.buttons = current.buttons.filter((item) => item.id !== id);
  });
  select(null);
});

$("type").addEventListener("change", showType);
$("search").addEventListener("input", renderApps);
$("addextra").addEventListener("click", () => {
  const path = $("extra").value.trim();
  if (path && !chosen.includes(path)) chosen.push(path);
  $("extra").value = "";
  renderApps();
});

function renderDevices() {
  const items = data.devices.map((device) => element("li", {}, device.name, element("button", {
    type: "button", textContent: "Kaldır",
    onclick: async () => {
      if (!confirm(`“${device.name}” cihazının eşleşmesi kaldırılsın mı?`)) return;
      try {
        await api(`/editor/api/devices/${encodeURIComponent(device.id)}`, { method: "DELETE" });
      } catch (error) {
        $("message").textContent = error.message;
      }
      refreshDevices();
    },
  })));
  $("devices").replaceChildren(...(items.length ? items : [element("li", { textContent: "Henüz cihaz yok." })]));
}

async function refreshDevices() {
  try {
    data.devices = (await api("/editor/api/state")).devices;
    renderDevices();
  } catch (error) {
    $("message").textContent = error.message;
  }
}

$("newcode").addEventListener("click", async () => {
  let code;
  try {
    code = (await api("/editor/api/code", { method: "POST" })).code;
  } catch (error) {
    $("message").textContent = error.message;
    return;
  }
  const expires = Date.now() + 120000;
  const known = data.devices.length;
  clearInterval(codeTimer);
  const tick = async () => {
    const left = Math.ceil((expires - Date.now()) / 1000);
    await refreshDevices();
    if (data.devices.length > known) {
      clearInterval(codeTimer);
      $("code").textContent = "";
      $("message").textContent = "Cihaz eşleşti.";
    } else if (left <= 0) {
      clearInterval(codeTimer);
      $("code").textContent = "";
    } else {
      $("code").replaceChildren(code, element("small", { textContent: `${left} saniye geçerli` }));
    }
  };
  codeTimer = setInterval(tick, 1000);
  tick();
});

async function start() {
  data = await api("/editor/api/state");
  const mac = data.platform === "mac";
  const names = { ctrl: mac ? "Control" : "Ctrl", alt: mac ? "Option" : "Alt", shift: "Shift", cmd: mac ? "Cmd" : "Win" };
  $("modifiers").replaceChildren(...Object.entries(names).map(([value, name]) =>
    element("label", {}, element("input", { type: "checkbox", value }), ` ${name}`)));
  $("key").replaceChildren(...data.keys.map((key) =>
    element("option", { value: key, textContent: key.length === 1 ? key.toUpperCase() : key.replace("_", " ") })));
  $("emojis").replaceChildren(...EMOJIS.map((emoji) => element("button", {
    type: "button", textContent: emoji, onclick: () => { $("emoji").value = emoji; },
  })));
  $("warnings").replaceChildren(...data.warnings.map((text) => element("p", { textContent: text })));
  $("urls").replaceChildren(...data.urls.map((url, index) => element("li", {}, url, element("button", {
    type: "button", textContent: "QR", onclick: () => { $("qr").src = `/editor/api/qr.svg?i=${index}`; },
  }))));
  renderDevices();
  select(null);
}

start().catch((error) => { $("message").textContent = error.message; });
