const reveal = document.querySelector("#reveal");
const options = [...document.querySelectorAll(".answer")];
const resultMark = document.querySelector("#result-mark");
const resultCopy = document.querySelector("#result-copy");
const ownBox = document.querySelector("#own-box");
const ownAnswer = document.querySelector("#own-answer");

const feedback = {
  honest: ["接住了", "你没有扫兴。再添一点动态，画面会更活。"],
  clever: ["漂亮！", "你本能地用了谢道韫的招：先认下，再升级。"],
  showoff: ["诗对，话凉", "问题不在诗句，而在“你应该”。接话不是纠错，先给对方留住面子。"],
  own: ["有自己的话", "这才是练习的意义：先说出自己的版本，再看高手如何处理。"]
};

function showResult(kind) {
  options.forEach(button => {
    const selected = button.dataset.answer === kind;
    button.classList.toggle("selected", selected);
    button.setAttribute("aria-pressed", String(selected));
  });
  [resultMark.textContent, resultCopy.textContent] = feedback[kind];
  reveal.hidden = false;
  reveal.classList.remove("is-visible");
  requestAnimationFrame(() => reveal.classList.add("is-visible"));
  reveal.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
}

options.forEach(button => button.addEventListener("click", () => showResult(button.dataset.answer)));

document.querySelector("#write-own").addEventListener("click", () => {
  ownBox.hidden = false;
  ownAnswer.focus();
});

document.querySelector("#submit-own").addEventListener("click", () => {
  if (!ownAnswer.value.trim()) {
    ownAnswer.setAttribute("aria-invalid", "true");
    ownAnswer.focus();
    return;
  }
  ownAnswer.removeAttribute("aria-invalid");
  showResult("own");
});

document.querySelector("#collect-card").addEventListener("click", event => {
  event.currentTarget.disabled = true;
  event.currentTarget.textContent = "已收进牌库";
  document.querySelector("#collect-status").textContent = "“先认下，再升级”已收集。";
  document.querySelector(".collection span").textContent = "13";
});
