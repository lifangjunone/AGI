// Offline fallback is loaded from catalog-data.js; HTTP uses the latest catalog.
window.AI_ENGLISH_PRODUCTION = true;
async function startEnglishApp() {
  if (location.protocol !== "file:") {
    try {
      const response = await fetch("catalog.json", { cache: "no-store" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const catalog = await response.json();
      if (!Array.isArray(catalog.scenes)) throw new Error("Invalid catalog");
      window.AI_ENGLISH_CATALOG = catalog;
    } catch (error) {
      console.warn("使用上次保存的课程索引：", error.message);
    }
  }
  const script = document.createElement("script");
  script.src = "lesson.js";
  script.onerror = () => {
    document.querySelector("#workspace").textContent = "学习页面未能加载，请刷新页面重试。";
  };
  document.body.append(script);
}
startEnglishApp();
