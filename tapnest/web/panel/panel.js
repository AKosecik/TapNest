(function () {
  "use strict";
  var KEY = "tapnest.token";
  var $ = function (id) { return document.getElementById(id); };
  var socket = null, retryTimer = null, delay = 1000, requestId = 0;
  var state = { volume: null, muted: null, mic_muted: null };
  var pending = {}, dragging = false, sendTimer = null, memoryToken = null;

  function token() {
    try { return localStorage.getItem(KEY) || memoryToken; } catch (e) { return memoryToken; }
  }
  function setToken(value) {
    memoryToken = value;
    try {
      if (value) { localStorage.setItem(KEY, value); } else { localStorage.removeItem(KEY); }
    } catch (e) { /* gizli gezinti: anahtar yalnız bellekte kalır */ }
  }

  function element(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text !== undefined) { node.textContent = text; }
    return node;
  }

  var toastTimer = null;
  function toast(message) {
    $("toast").textContent = message;
    $("toast").hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { $("toast").hidden = true; }, 3500);
  }
  function status(message) {
    $("status").textContent = message || "";
    $("status").hidden = !message;
  }

  function showPairing() {
    disconnect();
    status("");
    $("deck").hidden = true;
    $("pair").hidden = false;
    $("homehint").hidden = window.navigator.standalone !== false;
  }

  function send(message) {
    if (!socket || socket.readyState !== 1) { toast("Bağlantı yok"); return false; }
    socket.send(JSON.stringify(message));
    return true;
  }

  function press(id, node) {
    var req = ++requestId;
    node.classList.remove("failed");
    node.classList.add("pressed");
    setTimeout(function () { node.classList.remove("pressed"); }, 150);
    if (send({ type: "press", id: id, req: req })) { pending[req] = node; }
  }

  function currentPage() {
    var pages = $("pages");
    return pages.clientWidth ? Math.round(pages.scrollLeft / pages.clientWidth) : 0;
  }
  function updateDots() {
    var dots = $("dots").children, current = currentPage();
    for (var i = 0; i < dots.length; i++) { dots[i].className = i === current ? "on" : ""; }
  }

  function render(layout) {
    var pages = $("pages"), dots = $("dots"), current = currentPage();
    pages.textContent = "";
    dots.textContent = "";
    layout.pages.forEach(function (page) {
      var grid = element("section", "page");
      page.buttons.forEach(function (button) {
        var node = element("button", "key");
        node.type = "button";
        node.appendChild(element("span", "emoji", button.emoji));
        node.appendChild(element("span", "label", button.label));
        node.addEventListener("click", function () { press(button.id, node); });
        grid.appendChild(node);
      });
      if (!page.buttons.length) {
        grid.appendChild(element("p", "hint", "Bu sayfa boş. Tuşları bilgisayardaki ayar sayfasından ekle."));
      } else {
        for (var i = page.buttons.length; i < 15; i++) { grid.appendChild(element("div", "empty")); }
      }
      pages.appendChild(grid);
      if (layout.pages.length > 1) { dots.appendChild(element("i")); }
    });
    pages.scrollLeft = Math.min(current, layout.pages.length - 1) * pages.clientWidth;
    updateDots();
  }

  function applyState(next) {
    state = next;
    var volume = $("volume"), mute = $("mute"), mic = $("mic");
    volume.disabled = state.volume === null;
    if (state.volume !== null && !dragging) { volume.value = state.volume; }
    mute.disabled = state.muted === null;
    mute.textContent = state.muted ? "🔇" : "🔊";
    mute.classList.toggle("off", state.muted === true);
    mute.setAttribute("aria-label", state.muted ? "Sesi aç" : "Sesi kapat");
    mic.disabled = state.mic_muted === null;
    mic.textContent = state.mic_muted === null ? "🎙️ Desteklenmiyor"
      : state.mic_muted ? "🎙️ Mik kapalı" : "🎙️ Mik açık";
    mic.classList.toggle("off", state.mic_muted === true);
    volume.title = state.volume === null ? "Bu ses aygıtı desteklenmiyor" : "";
  }

  function onMessage(event) {
    var message = JSON.parse(event.data);
    if (message.type === "hello") {
      delay = 1000;
      status("");
      $("pair").hidden = true;
      $("deck").hidden = false;
      render(message.layout);
      applyState(message.state);
    } else if (message.type === "layout") {
      render(message.layout);
    } else if (message.type === "state") {
      applyState(message.state);
    } else if (message.type === "result") {
      var node = pending[message.req];
      delete pending[message.req];
      if (!message.ok) {
        toast(message.error);
        if (node) {
          node.classList.add("failed");
          setTimeout(function () { node.classList.remove("failed"); }, 2000);
        }
      }
    } else if (message.type === "unauthorized") {
      setToken(null);
      showPairing();
    }
  }

  function disconnect() {
    clearTimeout(retryTimer);
    if (socket) {
      socket.onclose = socket.onmessage = socket.onopen = null;
      socket.close();
      socket = null;
    }
    pending = {};
  }

  function connect() {
    disconnect();
    if (!token()) { showPairing(); return; }
    $("pair").hidden = true;
    $("deck").hidden = false;
    socket = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws");
    socket.onopen = function () { socket.send(JSON.stringify({ type: "auth", token: token() })); };
    socket.onmessage = onMessage;
    socket.onclose = function () {
      socket = null;
      status("Bağlantı yok. Yeniden deneniyor…");
      retryTimer = setTimeout(connect, delay);
      delay = Math.min(delay + 1000, 5000);
    };
  }

  $("pair").addEventListener("submit", function (event) {
    event.preventDefault();
    $("pairerror").textContent = "";
    fetch("/api/pair", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: $("code").value, name: $("name").value })
    }).then(function (response) {
      return response.json().then(function (data) {
        if (!response.ok) { $("pairerror").textContent = data.error; return; }
        setToken(data.token);
        $("code").value = "";
        connect();
      });
    }).catch(function () { $("pairerror").textContent = "Bilgisayara ulaşılamadı"; });
  });

  // Sürüklerken en çok 100 ms'de bir gönderir; son değer her zaman gider.
  function sendVolume() {
    if (sendTimer) { return; }
    sendTimer = setTimeout(function () {
      sendTimer = null;
      send({ type: "volume", value: Number($("volume").value) });
    }, 100);
  }
  $("volume").addEventListener("input", sendVolume);
  $("volume").addEventListener("change", sendVolume);
  ["touchstart", "mousedown"].forEach(function (name) {
    $("volume").addEventListener(name, function () { dragging = true; });
  });
  ["touchend", "touchcancel", "mouseup"].forEach(function (name) {
    $("volume").addEventListener(name, function () { dragging = false; });
  });
  $("mute").addEventListener("click", function () { send({ type: "mute", value: !state.muted }); });
  $("mic").addEventListener("click", function () { send({ type: "mic", value: !state.mic_muted }); });

  $("pages").addEventListener("scroll", updateDots);
  window.addEventListener("resize", function () {
    $("pages").scrollLeft = 0;
    updateDots();
  });
  // Uyku sonrası soket açık görünüp ölü olabilir; görünür olunca yeniden bağlan.
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden && token()) { delay = 1000; connect(); }
  });

  applyState(state);
  connect();
}());
