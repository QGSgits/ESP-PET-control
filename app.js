/*
 * ESP-Pet Mobile PWA Remote Controller (GitHub Pages Static Web + Firebase Realtime DB)
 * - ZERO external CDN dependencies! Uses native fetch() + ReadableStream SSE.
 * - Credentials (Database URL, Secret Key, optional Auth Token) stored ONLY in
 *   browser localStorage — never committed to GitHub!
 * - Firebase schema:
 *     PUT  /pets/<deviceKey>/cmd.json     -> { seq, cmd, val }
 *     SSE  /pets/<deviceKey>/status.json  -> { online, source, form, state, emotion, gesture, vit, flash, psram, sram, weather, temp, ts }
 * - Also supports zero-setup local PC testing via BroadcastChannel ("local" mode).
 */

(() => {
  const STORAGE_KEY = "esp_pet_firebase_remote_v2";
  // Pre-configured default Firebase Realtime Database URL for project "esp-pet-remote"
  const DEFAULT_FIREBASE_URL = "https://esp-pet-remote-default-rtdb.asia-southeast1.firebasedatabase.app";
  const FALLBACK_US_URL      = "https://esp-pet-remote-default-rtdb.firebaseio.com";

  // DOM refs
  const connPill = document.getElementById("connPill");
  const connText = document.getElementById("connText");
  const topicSubtitle = document.getElementById("topicSubtitle");
  const settingsPanel = document.getElementById("settingsPanel");
  const btnToggleSettings = document.getElementById("btnToggleSettings");
  const btnInstallPwa = document.getElementById("btnInstallPwa");
  const selMode = document.getElementById("selMode");
  const grpDbUrl = document.getElementById("grpDbUrl");
  const grpAuthToken = document.getElementById("grpAuthToken");
  const inpDbUrl = document.getElementById("inpDbUrl");
  const inpDeviceKey = document.getElementById("inpDeviceKey");
  const inpAuthToken = document.getElementById("inpAuthToken");
  const inpGithubRepo = document.getElementById("inpGithubRepo");
  const travelCountSub = document.getElementById("travelCountSub");
  const btnGenKey = document.getElementById("btnGenKey");
  const logStrip = document.getElementById("logStrip");

  const petFormState = document.getElementById("petFormState");
  const petEmotionLine = document.getElementById("petEmotionLine");
  const petWeatherChip = document.getElementById("petWeatherChip");
  const petVitText = document.getElementById("petVitText");
  const petVitFill = document.getElementById("petVitFill");
  const memFlash = document.getElementById("memFlash");
  const memPsram = document.getElementById("memPsram");
  const memSram = document.getElementById("memSram");
  const memChipTemp = document.getElementById("memChipTemp");
  const lastSeenText = document.getElementById("lastSeenText");

  let cfg = loadConfig();
  let streamAbort = null;
  let reconnectTimer = null;
  let pollTimer = null;
  let localChan = null;
  let isConnected = false;

  function log(msg) {
    const ts = new Date().toTimeString().slice(0, 8);
    const line = document.createElement("div");
    line.textContent = `[${ts}] ${msg}`;
    logStrip.appendChild(line);
    while (logStrip.children.length > 40) logStrip.removeChild(logStrip.firstChild);
    logStrip.scrollTop = logStrip.scrollHeight;
  }

  function sanitizeKey(raw) {
    return String(raw || "").trim().replace(/[^a-zA-Z0-9_-]/g, "");
  }

  function normalizeDbUrl(raw) {
    let u = String(raw || "").trim().replace(/\/+$/, "");
    // Auto-convert if user accidentally pastes Firebase Console URL!
    const m = u.match(/console\.firebase\.google\.com\/.*\/database\/([a-zA-Z0-9-]+)\/data/i);
    if (m && m[1]) {
      u = `https://${m[1]}.asia-southeast1.firebasedatabase.app`;
    }
    if (u && !/^https?:\/\//i.test(u)) u = "https://" + u;
    return u;
  }

  function loadConfig() {
    const params = new URLSearchParams(window.location.search);
    let saved = {};
    try {
      saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    } catch (_) {
      saved = {};
    }
    const urlMode = params.get("mode");
    const urlDb = params.get("db");
    return {
      mode: urlMode || (urlDb ? "firebase" : saved.mode || "firebase"),
      dbUrl: normalizeDbUrl(urlDb || saved.dbUrl || DEFAULT_FIREBASE_URL),
      deviceKey: sanitizeKey(params.get("key") || params.get("id") || saved.deviceKey || "pet01") || "pet01",
      authToken: saved.authToken || "",
      githubRepo: saved.githubRepo || "",
    };
  }

  function saveConfig() {
    cfg = {
      mode: selMode.value === "local" ? "local" : "firebase",
      dbUrl: normalizeDbUrl(inpDbUrl.value),
      deviceKey: sanitizeKey(inpDeviceKey.value) || "pet01",
      authToken: inpAuthToken.value.trim(),
      githubRepo: (inpGithubRepo ? inpGithubRepo.value.trim() : ""),
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(cfg));
  }

  function syncModeVisibility() {
    const isFb = selMode.value === "firebase";
    grpDbUrl.style.display = isFb ? "" : "none";
    grpAuthToken.style.display = isFb ? "" : "none";
  }

  function fillForm() {
    selMode.value = cfg.mode;
    inpDbUrl.value = cfg.dbUrl;
    inpDeviceKey.value = cfg.deviceKey;
    inpAuthToken.value = cfg.authToken;
    if (inpGithubRepo) inpGithubRepo.value = cfg.githubRepo;
    syncModeVisibility();
  }

  function setConnState(connected, label) {
    isConnected = connected;
    connPill.classList.toggle("connected", connected);
    connText.textContent = label;
    if (cfg.mode === "local") {
      topicSubtitle.textContent = connected
        ? `PC Local · Key: ${cfg.deviceKey}`
        : `Ngắt kết nối (${cfg.deviceKey})`;
    } else {
      topicSubtitle.textContent = connected
        ? `Firebase · /pets/${cfg.deviceKey}`
        : `Chưa kết nối Firebase (${cfg.deviceKey})`;
    }
  }

  function buildFirebaseUrl(leaf) {
    const base = `${cfg.dbUrl}/pets/${encodeURIComponent(cfg.deviceKey)}/${leaf}.json`;
    return cfg.authToken ? `${base}?auth=${encodeURIComponent(cfg.authToken)}` : base;
  }

  function disconnectAll() {
    if (reconnectTimer) { clearTimeout(reconnectTimer); reconnectTimer = null; }
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
    if (streamAbort) {
      try { streamAbort.abort(); } catch (_) {}
      streamAbort = null;
    }
    if (localChan) {
      try { localChan.close(); } catch (_) {}
      localChan = null;
    }
    setConnState(false, "Offline");
  }

  function renderTelemetry(d) {
    if (!d || typeof d !== "object") return;
    const form = d.form || "PET";
    const state = d.state || "IDLE";
    const srcTag = d.source === "esp32-s3" ? "ESP32" : d.source === "pc_simulator" ? "PC" : "";
    petFormState.textContent = `${form} · ${state}${srcTag ? " (" + srcTag + ")" : ""}`;
    petEmotionLine.textContent = `Cảm xúc: ${d.emotion || "IDLE"}${d.gesture ? " · " + d.gesture : ""}`;
    petWeatherChip.textContent = `${d.temp ?? "--"}° · ${d.weather || "---"}`;

    const vit = Math.max(0, Math.min(100, Math.round(Number(d.vit ?? 0))));
    petVitText.textContent = `${vit}%`;
    petVitFill.style.width = `${vit}%`;

    memFlash.textContent = d.flash !== undefined ? `${d.flash}%` : "--%";
    memPsram.textContent = d.psram !== undefined ? `${d.psram}%` : "--%";
    memSram.textContent = d.sram !== undefined ? `${d.sram}%` : "--%";
    if (memChipTemp) {
      if (d.chipTemp !== undefined && Number.isFinite(Number(d.chipTemp))) {
        const tc = Number(d.chipTemp);
        memChipTemp.textContent = `${tc.toFixed(1)}°C`;
        memChipTemp.style.color = tc >= 75 ? "#ff6b6b" : tc >= 62 ? "#ffd166" : "";
      } else {
        memChipTemp.textContent = "--°C";
        memChipTemp.style.color = "";
      }
    }

    if (d.ts) {
      const dt = new Date(Number(d.ts));
      lastSeenText.textContent = `Cập nhật ${dt.toTimeString().slice(0, 8)}`;
    } else {
      lastSeenText.textContent = `Cập nhật ${new Date().toTimeString().slice(0, 8)}`;
    }
  }

  // -------------------------------------------------------------------
  // Firebase REST Streaming via fetch() + ReadableStream (CORS & 307 safe!)
  // -------------------------------------------------------------------
  async function startFirebaseStream() {
    if (!cfg.dbUrl) {
      settingsPanel.classList.add("open");
      log("Hay nhap Firebase Database URL roi bam 'Luu & Ket noi'.");
      return;
    }

    disconnectAll();
    setConnState(false, "Đang nối...");
    const url = buildFirebaseUrl("status");
    log(`Ket noi Firebase SSE: /pets/${cfg.deviceKey}/status ...`);

    streamAbort = new AbortController();
    const signal = streamAbort.signal;

    try {
      const res = await fetch(url, {
        method: "GET",
        headers: { Accept: "text/event-stream" },
        signal,
      });

      if (!res.ok) {
        // Auto-fallback to US firebaseio.com if asia-southeast1 returned 404 (wrong region selected on creation)
        if (res.status === 404 && cfg.dbUrl === DEFAULT_FIREBASE_URL) {
          log("[FIREBASE] Khong thay vung Singapore (404), tu dong thu vung US (firebaseio.com)...");
          cfg.dbUrl = FALLBACK_US_URL;
          inpDbUrl.value = cfg.dbUrl;
          localStorage.setItem(STORAGE_KEY, JSON.stringify(cfg));
          reconnectTimer = setTimeout(startFirebaseStream, 400);
          return;
        }
        throw new Error(`HTTP ${res.status} (${res.status === 401 ? "Kiem tra Firebase Rules / Auth Token" : res.statusText})`);
      }

      setConnState(true, "Online");
      settingsPanel.classList.remove("open");
      log("Da ket noi Firebase Realtime! (Tu dong dong bo khi Pet cap nhat)");
      syncTravelCatalog();

      // Fallback if browser doesn't expose ReadableStream
      if (!res.body || !res.body.getReader) {
        startFirebasePolling();
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buf = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const blocks = buf.split(/\r?\n\r?\n/);
        buf = blocks.pop();
        for (const block of blocks) {
          handleSseBlock(block);
        }
      }

      if (!signal.aborted) {
        setConnState(false, "Nối lại...");
        reconnectTimer = setTimeout(startFirebaseStream, 2500);
      }
    } catch (err) {
      if (signal.aborted) return;
      log(`[FIREBASE] ${err && err.message ? err.message : err}`);
      setConnState(false, "Lỗi nối");
      reconnectTimer = setTimeout(startFirebaseStream, 4000);
    }
  }

  function handleSseBlock(block) {
    let evName = "message";
    let dataStr = "";
    for (const line of block.split(/\r?\n/)) {
      if (line.startsWith("event:")) evName = line.slice(6).trim();
      else if (line.startsWith("data:")) dataStr += line.slice(5).trim();
    }
    if (!dataStr || evName === "keep-alive") return;
    if (evName === "cancel" || evName === "auth_revoked") {
      log(`[FIREBASE] Bi tu choi quyen (${evName}). Kiem tra Rules/Token!`);
      return;
    }
    try {
      const parsed = JSON.parse(dataStr);
      // Firebase SSE payload is { path: "/", data: {...} }
      if (parsed && parsed.path === "/" && parsed.data && typeof parsed.data === "object") {
        renderTelemetry(parsed.data);
      } else if (parsed && parsed.data !== undefined && parsed.path && parsed.path !== "/") {
        // Partial field patch -> fetch full status once
        fetchStatusOnce();
      }
    } catch (_) {}
  }

  async function fetchStatusOnce() {
    if (!cfg.dbUrl) return;
    try {
      const res = await fetch(buildFirebaseUrl("status"));
      if (res.ok) {
        const data = await res.json();
        if (data) renderTelemetry(data);
      }
    } catch (_) {}
  }

  // -------------------------------------------------------------------
  // Dynamic GitHub Background Counter -> Syncs max count to Firebase!
  // (Never hardcoded on board: counts 1.png, 2.png, ... automatically)
  // -------------------------------------------------------------------
  async function detectBackgroundCount() {
    const bgBaseUrl = new URL("./backgrounds/", window.location.href).href.replace(/\/+$/, "");

    // 1. Try GitHub Contents API if running on GitHub Pages or repo configured
    let ownerRepo = (cfg.githubRepo || "").replace(/^https?:\/\/github\.com\//i, "").replace(/\/+$/, "");
    let subPath = "backgrounds";
    if (!ownerRepo && /\.github\.io$/i.test(window.location.hostname)) {
      const owner = window.location.hostname.replace(/\.github\.io$/i, "");
      const segs = window.location.pathname.split("/").filter(Boolean);
      if (segs.length >= 1) {
        const repo = segs[0];
        ownerRepo = `${owner}/${repo}`;
        // Compute path inside repo (e.g. remote_web/backgrounds or backgrounds)
        const dirSegs = segs.slice(1).filter((s) => !s.endsWith(".html"));
        subPath = [...dirSegs, "backgrounds"].join("/");
      }
    }

    if (ownerRepo && ownerRepo.includes("/")) {
      try {
        const apiUrl = `https://api.github.com/repos/${ownerRepo}/contents/${subPath}`;
        const res = await fetch(apiUrl, { headers: { Accept: "application/vnd.github+json" } });
        if (res.ok) {
          const items = await res.json();
          if (Array.isArray(items)) {
            const nums = items
              .map((it) => {
                const m = String(it.name || "").match(/^(\d+)\.png$/i);
                return m ? Number(m[1]) : 0;
              })
              .filter((n) => n > 0);
            if (nums.length > 0) {
              return { bgCount: Math.max(...nums), bgBaseUrl, source: "github_api" };
            }
          }
        }
      } catch (_) {}
    }

    // 2. Universal HTTP probe fallback (1.png, 2.png, ... until first 404)
    let count = 0;
    for (let k = 1; k <= 99; k++) {
      try {
        const res = await fetch(`${bgBaseUrl}/${k}.png`, { method: "HEAD", cache: "no-store" });
        if (!res.ok) break;
        count = k;
      } catch (_) {
        break;
      }
    }
    return { bgCount: count, bgBaseUrl, source: "http_probe" };
  }

  async function syncTravelCatalog() {
    const info = await detectBackgroundCount();
    if (!info || info.bgCount <= 0) return;

    if (travelCountSub) {
      travelCountSub.textContent = `Đã đếm ${info.bgCount} nền văn hóa (${info.source === "github_api" ? "GitHub API" : "Auto-scan"})`;
    }

    const payload = {
      bgCount: info.bgCount,
      bgBaseUrl: info.bgBaseUrl,
      updatedAt: Date.now(),
    };

    if (cfg.mode === "local") {
      if (localChan) localChan.postMessage({ type: "TRAVEL_META", data: payload });
      log(`Da dong bo kho du lich (Local): ${info.bgCount} file nen.`);
      return;
    }

    try {
      const res = await fetch(buildFirebaseUrl("travel"), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (res.ok) {
        log(`Da dem & cap nhat len Firebase: ${info.bgCount} nen du lich (${info.source}).`);
      }
    } catch (_) {}
  }

  function startFirebasePolling() {
    fetchStatusOnce();
    pollTimer = setInterval(fetchStatusOnce, 2000);
  }

  // -------------------------------------------------------------------
  // Local PC BroadcastChannel Mode (Zero cloud setup for instant PC test)
  // -------------------------------------------------------------------
  function startLocalChannel() {
    disconnectAll();
    if (typeof BroadcastChannel === "undefined") {
      log("[LOI] Trinh duyet khong ho tro BroadcastChannel.");
      return;
    }
    localChan = new BroadcastChannel(`esp_pet_local_${cfg.deviceKey}`);
    localChan.onmessage = (ev) => {
      const m = ev.data;
      if (m && m.type === "STATUS" && m.data) {
        renderTelemetry(m.data);
      }
    };
    setConnState(true, "Local PC");
    settingsPanel.classList.remove("open");
    log(`Da mo kenh noi bo PC (Key: ${cfg.deviceKey}). Hay bat che do 'Local PC' o PC Simulator!`);
    localChan.postMessage({ type: "CMD", data: { seq: Date.now(), cmd: "PING", val: "" } });
    syncTravelCatalog();
  }

  function connectActive() {
    if (cfg.mode === "local") startLocalChannel();
    else startFirebaseStream();
  }

  async function sendCommand(payloadObj, silent = false) {
    if (!isConnected) {
      log("Chua ket noi! Mo 'Cai dat' de nhap Firebase URL hoac chon Test noi bo PC.");
      settingsPanel.classList.add("open");
      return;
    }

    const body = {
      seq: Date.now(),
      cmd: String(payloadObj.cmd || "").toUpperCase(),
      val: String(payloadObj.val || "").toUpperCase(),
    };

    if (navigator.vibrate) navigator.vibrate(18);

    if (cfg.mode === "local") {
      if (localChan) localChan.postMessage({ type: "CMD", data: body });
      if (!silent) log(`Gui (Local) -> ${body.cmd}${body.val ? " (" + body.val + ")" : ""}`);
      return;
    }

    try {
      const res = await fetch(buildFirebaseUrl("cmd"), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      if (!silent) log(`Gui -> ${body.cmd}${body.val ? " (" + body.val + ")" : ""}`);
    } catch (err) {
      log(`[LOI GUI] ${err && err.message ? err.message : err}`);
    }
  }

  // UI Events
  btnToggleSettings.addEventListener("click", () => {
    settingsPanel.classList.toggle("open");
  });

  selMode.addEventListener("change", syncModeVisibility);

  btnGenKey.addEventListener("click", () => {
    const chars = "abcdefghjkmnpqrstuvwxyz23456789";
    let rand = "";
    for (let i = 0; i < 8; i++) rand += chars[Math.floor(Math.random() * chars.length)];
    inpDeviceKey.value = `pet-${rand}`;
  });

  document.getElementById("btnConnect").addEventListener("click", () => {
    saveConfig();
    connectActive();
  });

  document.getElementById("btnDisconnect").addEventListener("click", () => {
    disconnectAll();
    log("Da ngat ket noi.");
  });

  document.querySelectorAll("[data-cmd]").forEach((btn) => {
    btn.addEventListener("click", () => sendCommand({ cmd: btn.dataset.cmd }));
  });
  document.querySelectorAll("[data-gesture]").forEach((btn) => {
    btn.addEventListener("click", () => sendCommand({ cmd: "GESTURE", val: btn.dataset.gesture }));
  });
  document.querySelectorAll("[data-emotion]").forEach((btn) => {
    btn.addEventListener("click", () => sendCommand({ cmd: "EMOTION", val: btn.dataset.emotion }));
  });
  document.querySelectorAll("[data-weather]").forEach((btn) => {
    btn.addEventListener("click", () => sendCommand({ cmd: "WEATHER", val: btn.dataset.weather }));
  });

  // -------------------------------------------------------------------
  // PWA Service Worker & Native Install Prompt (Android/Desktop Chrome)
  // -------------------------------------------------------------------
  let deferredInstallPrompt = null;
  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("./sw.js").catch(() => {});
    });
  }
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredInstallPrompt = e;
    if (btnInstallPwa) btnInstallPwa.style.display = "";
  });
  if (btnInstallPwa) {
    btnInstallPwa.addEventListener("click", async () => {
      if (!deferredInstallPrompt) return;
      deferredInstallPrompt.prompt();
      const choice = await deferredInstallPrompt.userChoice;
      if (choice && choice.outcome === "accepted") {
        btnInstallPwa.style.display = "none";
        log("Da cai dat ESP-Pet Remote thanh App PWA!");
      }
      deferredInstallPrompt = null;
    });
  }

  // Boot
  fillForm();
  if (cfg.mode === "local" || cfg.dbUrl) {
    connectActive();
  } else {
    settingsPanel.classList.add("open");
    log("Chon 'Firebase Realtime Database' (dan Database URL) hoac 'Test nhanh noi bo PC' de bat dau.");
  }
})();
