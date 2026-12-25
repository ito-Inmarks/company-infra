const result = document.getElementById("result");
const sitesBody = document.getElementById("sites");
const envLabel = document.getElementById("env");
const publishForm = document.getElementById("publish-form");

function show(text) {
  result.textContent = text;
}

async function request(path, body) {
  const response = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  const payload = await response.json();
  return { response, payload };
}

async function api(path, body) {
  show("実行中です");
  const { response, payload } = await request(path, body);
  show(payload.output || payload.error || JSON.stringify(payload, null, 2));
  if (!response.ok || payload.ok === false) {
    throw new Error(payload.output || "失敗しました");
  }
  return payload;
}

function fillHost(host) {
  document.querySelectorAll('input[name="host"]').forEach((input) => {
    input.value = host;
  });
}

function toBase64(buffer) {
  const bytes = new Uint8Array(buffer);
  let binary = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

async function loadStatus() {
  const { payload } = await request("/api/status");
  envLabel.textContent = payload.env_name === "stg" ? "stg" : "本番";
  publishForm.hidden = payload.env_name === "stg";
  sitesBody.innerHTML = "";
  (payload.sites || []).forEach((site) => {
    const row = document.createElement("tr");
    row.innerHTML = `<td>${site.host}</td><td>${site.with_wp ? "あり" : "なし"}</td><td>${site.with_php ? "あり" : "なし"}</td><td>${site.basic_auth ? "あり" : "なし"}</td>`;
    row.addEventListener("click", () => fillHost(site.host));
    sitesBody.appendChild(row);
  });
}

async function runForm(work) {
  try {
    await work();
    await loadStatus();
  } catch (error) {
    show(String(error.message || error));
  }
}

document.getElementById("prepare-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const data = new FormData(event.target);
  runForm(() => api("/api/prepare", { host: data.get("host"), repo: data.get("repo") }));
});

document.getElementById("create-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const data = new FormData(event.target);
  runForm(() =>
    api("/api/create", {
      host: data.get("host"),
      repo: data.get("repo"),
      with_wp: data.get("with_wp") === "on",
      with_php: data.get("with_php") === "on",
    }),
  );
});

document.querySelectorAll("form[data-host-action]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const data = new FormData(form);
    runForm(() => api(form.dataset.hostAction, { host: data.get("host") }));
  });
});

document.getElementById("plugin-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const data = new FormData(event.target);
  const file = data.get("file");
  runForm(async () => {
    const buffer = await file.arrayBuffer();
    await api("/api/plugin", {
      host: data.get("host"),
      file: file.name,
      content_b64: toBase64(buffer),
    });
  });
});

document.querySelectorAll("button[data-action]").forEach((button) => {
  button.addEventListener("click", () => {
    runForm(() => api(button.dataset.action, {}));
  });
});

loadStatus().catch((error) => show(String(error)));
