// Offline outbox: every report is saved to IndexedDB first, then pushed to the server.
const db = new Dexie("StevenSonsOfflineDB");
db.version(1).stores({
  outbox: "id, report_no, status, updated_at"
});

// Resize and compress camera photos on Android before saving/uploading
async function compressImageFile(file, maxWidth = 1280, quality = 0.72) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      const img = new Image();
      img.onload = () => {
        const scale = Math.min(1, maxWidth / img.width);
        const canvas = document.createElement("canvas");
        canvas.width = Math.round(img.width * scale);
        canvas.height = Math.round(img.height * scale);
        canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
        resolve(canvas.toDataURL("image/jpeg", quality));
      };
      img.onerror = reject;
      img.src = e.target.result;
    };
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

function getCsrfToken() {
  const match = document.cookie.match(/csrftoken=([^;]+)/);
  return match ? match[1] : "";
}

async function saveAndSyncReport(payload) {
  await db.outbox.put({
    id: payload.id,
    report_no: payload.report_no,
    payload: payload,
    status: "pending",
    last_error: null,
    updated_at: new Date().toISOString()
  });
  return await flushOutbox();
}

let flushing = null;

// Returns { synced, pending, errors: [{report_no, message}] }
async function flushOutbox() {
  if (flushing) return flushing; // don't send the same report twice at once
  flushing = (async () => {
    const errors = [];
    let synced = 0;
    if (navigator.onLine) {
      const items = await db.outbox.toArray();
      for (const item of items) {
        try {
          const res = await fetch("/api/reports/sync/", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json", "X-CSRFToken": getCsrfToken() },
            body: JSON.stringify(item.payload)
          });
          if (res.ok) {
            await db.outbox.delete(item.id);
            synced++;
          } else {
            // Server rejected it (validation error, logged out...). Keep it queued, record why.
            let message = `HTTP ${res.status}`;
            try { message = JSON.stringify(await res.json()); } catch (_) {}
            if (res.status === 401 || res.status === 403) message = "Signed out - sign in again, then tap Queued to retry. " + message;
            await db.outbox.update(item.id, { status: "error", last_error: message });
            errors.push({ report_no: item.report_no, message });
          }
        } catch (err) {
          console.warn("Sync paused (offline or network drop):", err);
          break; // network is gone, stop trying the rest
        }
      }
    }
    return { synced, pending: await db.outbox.count(), errors };
  })();
  try { return await flushing; } finally { flushing = null; }
}

window.addEventListener("online", () => flushOutbox());
