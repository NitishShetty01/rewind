const LABELS = { phone: "Phone", bottle: "Bottle", cup: "Cup" };

const statusText = document.getElementById("status");
const itemsBox = document.getElementById("items");
const historyBody = document.getElementById("history");

// asks the server for everything and redraws the page (runs every 2 s)
async function load() {
  try {
    const status = await (await fetch("/api/status")).json();
    const items = await (await fetch("/api/items")).json();
    const events = await (await fetch("/api/events")).json();
    showStatus(status);
    showItems(items);
    showHistory(events);
  } catch (error) {
    statusText.textContent = "Server not reachable - is app.py running?";
    statusText.className = "offline";
  }
}

function showStatus(status) {
  if (status.motion) {
    statusText.textContent = "Watching: motion detected, the camera is looking";
    statusText.className = "watching";
  } else {
    statusText.textContent = "Idle: no motion";
    statusText.className = "idle";
  }
}

function showItems(items) {
  itemsBox.replaceChildren();
  for (const name of Object.keys(LABELS)) {
    const info = items[name];
    // textContent instead of innerHTML, so nothing from the server runs as HTML
    const card = document.createElement("div");
    card.className = info.found ? "card found" : "card missing";

    const title = document.createElement("h3");
    title.textContent = LABELS[name] || name;
    card.append(title);

    const line = document.createElement("p");
    if (info.found) {
      line.textContent = "Last seen " + info.seen + " (" + ago(info.ago_s) + ")";
      const angle = document.createElement("p");
      angle.className = "small";
      angle.textContent = "Servo points to " + info.angle + "°";
      card.append(line, angle);
      if (info.photo) {
        const img = document.createElement("img");
        img.src = info.photo;
        img.alt = "Last photo of the " + name;
        card.append(img);
      }
    } else {
      line.textContent = "Never seen";
      card.append(line);
    }
    itemsBox.append(card);
  }
}

function showHistory(events) {
  historyBody.replaceChildren();
  // newest first
  for (const e of events.slice().reverse()) {
    const row = document.createElement("tr");
    // "FIND phone" -> class "find", used for the colours in style.css
    row.className = e.event.split(" ")[0].toLowerCase();
    for (const value of [e.time, e.device, e.event, e.action, e.outcome]) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    historyBody.append(row);
  }
}

function ago(seconds) {
  if (seconds < 60) return seconds + " s ago";
  if (seconds < 3600) return Math.round(seconds / 60) + " min ago";
  return Math.round(seconds / 3600) + " h ago";
}

async function send(url, body) {
  body.device = "dashboard";
  await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  load();
}

// every test button has its URL and JSON body in data- attributes in index.html
for (const button of document.querySelectorAll("button[data-url]")) {
  button.addEventListener("click", () =>
    send(button.dataset.url, JSON.parse(button.dataset.body))
  );
}

load();
setInterval(load, 2000);
