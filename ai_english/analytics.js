// First-party anonymous usage only. Never send search text, recordings, or personal data.
window.trackEnglish = (event, scene = "") => {
  if (location.protocol === "file:" || !["lifeyoume.icu", "www.lifeyoume.icu"].includes(location.hostname)) return;
  if (navigator.doNotTrack === "1") return;
  try {
    let visitor = localStorage.getItem("ai-english-anonymous-visitor");
    if (!visitor) {
      visitor = crypto.randomUUID();
      localStorage.setItem("ai-english-anonymous-visitor", visitor);
    }
    const payload = JSON.stringify({visitor, event, scene, event_id: crypto.randomUUID()});
    fetch("/events/ai-english", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: payload, credentials: "omit", keepalive: true,
    }).catch(() => {});
  } catch { /* Unavailable storage/analytics must not interrupt learning. */ }
};
window.trackEnglish("page_view");
