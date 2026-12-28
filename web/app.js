(() => {
  const themeToggle = document.getElementById("themeToggle");
  const areaFilter = document.getElementById("areaFilter");
  const priorityFilter = document.getElementById("priorityFilter");
  const incidentsList = document.getElementById("incidentsList");
  const contactsBody = document.getElementById("contactsBody");
  const locateBtn = document.getElementById("locateBtn");
  const weatherStrip = document.getElementById("weatherStrip");
  const weatherSourceLabel = document.getElementById("weatherSourceLabel");
  const nearestResults = document.getElementById("nearestResults");
  const nearestList = document.getElementById("nearestList");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const chatLog = document.getElementById("chatLog");

  let map = null;
  let userMarker = null;

  themeToggle.addEventListener("click", () => {
    const html = document.documentElement;
    const isDark = html.getAttribute("data-theme") === "dark";
    html.setAttribute("data-theme", isDark ? "light" : "dark");
    themeToggle.textContent = isDark ? "Dark Mode" : "Light Mode";
  });

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  async function loadOverview() {
    const res = await fetch("/api/overview");
    const data = await res.json();
    document.getElementById("kpiIncidents").textContent = data.total_incidents;
    document.getElementById("kpiCritical").textContent = data.critical_incidents;
    document.getElementById("kpiShelters").textContent = data.total_relief_points;
    document.getElementById("kpiDistricts").textContent = data.supported_areas.length;
    document.getElementById("datasetStatusPill").textContent =
      `${data.data_status} • ${data.effective_date}`;

    if (areaFilter.options.length === 1) {
      data.supported_areas.forEach((area) => {
        const opt = document.createElement("option");
        opt.value = area;
        opt.textContent = area;
        areaFilter.appendChild(opt);
      });
    }
  }

  async function loadWeather() {
    if (!weatherStrip) return;
    try {
      const res = await fetch("/api/live-weather");
      const data = await res.json();
      weatherSourceLabel.textContent =
        data.status === "live"
          ? "Live Open-Meteo precipitation & temperature feed (5-min cache)"
          : "Offline fallback — live weather feed unreachable";
      weatherStrip.innerHTML = data.districts
        .map((d) => {
          const tempText = d.temperature_c !== null ? `${d.temperature_c}°C` : "--";
          const rainText = d.precipitation_mm !== null ? `${d.precipitation_mm} mm` : "--";
          return `
            <div class="weather-chip ${escapeHtml(d.risk_level)}">
              <strong>${escapeHtml(d.area)}</strong>
              <span>Rain: ${escapeHtml(rainText)} • ${escapeHtml(tempText)}</span>
            </div>`;
        })
        .join("");
    } catch {
      weatherSourceLabel.textContent = "Weather telemetry unavailable";
    }
  }

  async function loadIncidents() {
    const params = new URLSearchParams();
    if (areaFilter.value) params.set("area", areaFilter.value);
    if (priorityFilter.value) params.set("priority", priorityFilter.value);

    const res = await fetch(`/api/incidents?${params.toString()}`);
    const data = await res.json();
    if (!data.records.length) {
      incidentsList.innerHTML = `<div class="record-card">No matching incidents found.</div>`;
      return;
    }

    incidentsList.innerHTML = data.records
      .map(
        (rec) => `
      <div class="record-card">
        <div class="record-top">
          <strong>${escapeHtml(rec.incident_id)} • ${escapeHtml(rec.area)} (${escapeHtml(rec.incident_type)})</strong>
          <span class="badge ${escapeHtml(rec.priority)}">${escapeHtml(rec.priority)}</span>
        </div>
        <p>${escapeHtml(rec.summary)}</p>
        <p class="panel-sub">Status: ${escapeHtml(rec.status)} • Source: ${escapeHtml(rec.source_id)}</p>
      </div>`
      )
      .join("");
  }

  async function loadContacts() {
    const res = await fetch("/api/emergency-contacts");
    const data = await res.json();
    contactsBody.innerHTML = data.records
      .map(
        (c) => `
      <tr>
        <td>${escapeHtml(c.area)}</td>
        <td>${escapeHtml(c.agency_name)}</td>
        <td><strong>${escapeHtml(c.phone_number)}</strong></td>
        <td>${escapeHtml(c.availability)}</td>
      </tr>`
      )
      .join("");
  }

  async function findNearest(lat, lon) {
    const res = await fetch(`/api/relief-points/nearest?lat=${lat}&lon=${lon}&limit=3`);
    if (!res.ok) return;
    const data = await res.json();
    nearestResults.hidden = false;
    nearestList.innerHTML = data.records
      .map(
        (r) => `
      <div class="record-card">
        <div class="record-top">
          <strong>${escapeHtml(r.name)} (${escapeHtml(r.area)})</strong>
          <span class="badge normal">${escapeHtml(r.distance_km)} km</span>
        </div>
        <p>${escapeHtml(r.location_description)} • Services: ${escapeHtml(r.services)}</p>
      </div>`
      )
      .join("");

    if (map && typeof L !== "undefined") {
      if (userMarker) map.removeLayer(userMarker);
      userMarker = L.marker([lat, lon]).addTo(map).bindPopup("Selected Reference Location").openPopup();
    }
  }

  async function initMap() {
    const mapEl = document.getElementById("map");
    if (typeof L === "undefined") {
      mapEl.innerHTML =
        "<div style='padding:1rem;color:var(--muted)'>Interactive map requires Leaflet CDN access. Nearest shelter API remains available.</div>";
      return;
    }

    map = L.map("map").setView([7.0, 80.35], 8);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    const res = await fetch("/api/relief-points");
    const data = await res.json();
    data.records.forEach((rp) => {
      const lat = parseFloat(rp.latitude);
      const lon = parseFloat(rp.longitude);
      if (!Number.isNaN(lat) && !Number.isNaN(lon)) {
        L.circleMarker([lat, lon], {
          radius: 7,
          color: "#10b981",
          fillColor: "#10b981",
          fillOpacity: 0.85,
        })
          .addTo(map)
          .bindPopup(
            `<strong>${escapeHtml(rp.name)}</strong><br/>${escapeHtml(rp.area)} • ${escapeHtml(rp.assistance_type)}<br/>${escapeHtml(rp.services)}`
          );
      }
    });

    map.on("click", (ev) => {
      findNearest(ev.latlng.lat, ev.latlng.lng);
    });
  }

  locateBtn.addEventListener("click", () => {
    if (!navigator.geolocation) {
      findNearest(6.9271, 79.8612);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => findNearest(pos.coords.latitude, pos.coords.longitude),
      () => findNearest(6.9271, 79.8612)
    );
  });

  function appendChat(role, meta, text) {
    const div = document.createElement("div");
    div.className = `chat-msg ${role}`;
    div.innerHTML = `<div class="msg-meta">${escapeHtml(meta)}</div><p>${escapeHtml(text)}</p>`;
    chatLog.appendChild(div);
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  async function sendChat(message) {
    appendChat("user", "You", message);
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    const data = await res.json();
    const prov = data.provenance?.length ? ` • Sources: ${data.provenance.join(", ")}` : "";
    appendChat("bot", `Route: ${data.route}${prov}`, data.reply);
  }

  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = chatInput.value.trim();
    if (!msg) return;
    chatInput.value = "";
    await sendChat(msg);
  });

  document.querySelectorAll(".chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => sendChat(btn.dataset.query));
  });

  areaFilter.addEventListener("change", loadIncidents);
  priorityFilter.addEventListener("change", loadIncidents);

  loadOverview();
  loadIncidents();
  loadContacts();
  loadWeather();
  initMap();

  setInterval(() => {
    loadOverview();
    loadIncidents();
    loadWeather();
  }, 30000);
})();
