const root = document.querySelector("#concept");
const concept = new URLSearchParams(location.search).get("concept") || "desk";
document.documentElement.dataset.concept = concept;
document.querySelectorAll("[data-concept-link]").forEach(a => {
  if (a.dataset.conceptLink === concept) a.setAttribute("aria-current", "page");
});

const icon = (name) => {
  const paths = {
    book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H11v16H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M20 5.5A2.5 2.5 0 0 0 17.5 3H13v16h4.5a2.5 2.5 0 0 1 2.5 2.5z"/>',
    quote: '<path d="M9 11H5a4 4 0 0 1 4-4v4Zm10 0h-4a4 4 0 0 1 4-4v4Z"/><path d="M5 11v5h4v-5m6 0v5h4v-5"/>',
    pen: '<path d="m4 20 4.5-1 10-10a2.1 2.1 0 0 0-3-3l-10 10L4 20Z"/><path d="m13.5 8.5 3 3"/>',
    spark: '<path d="m12 3 1.4 4.6L18 9l-4.6 1.4L12 15l-1.4-4.6L6 9l4.6-1.4L12 3Z"/><path d="m19 15 .7 2.3L22 18l-2.3.7L19 21l-.7-2.3L16 18l2.3-.7L19 15Z"/>'
  };
  return `<svg aria-hidden="true" viewBox="0 0 24 24">${paths[name]}</svg>`;
};

function desk() {
  root.innerHTML = `
    <section class="desk-shell">
      <aside class="desk-rail" aria-label="学习目录">
        <div class="seal">章</div>
        <p class="vertical">聊天里的诗词典故</p>
        <div class="rail-progress"><b>3</b><span>今日<br>已学</span></div>
      </aside>
      <div class="desk-page">
        <header class="desk-top">
          <a href="#">出口成章</a>
          <nav><a class="active" href="#">案头</a><a href="#">故事</a><a href="#">句库</a><a href="#">练习</a></nav>
          <button>继续上次练习</button>
        </header>
        <section class="desk-hero">
          <div>
            <p class="kicker">今日案头 · 咏雪</p>
            <h1>不是背诗，<br>是把话说到人心里。</h1>
            <p class="intro">听一则真事，拆一招接话方法，再到真实情景里开口。今天学谢道韫：不否定别人，也能把比喻往上提一级。</p>
            <a class="primary" href="#lesson">${icon("pen")} 开始今日一练</a>
          </div>
          <blockquote>
            <span>白雪纷纷何所似？</span>
            <strong>未若柳絮因风起。</strong>
            <small>《世说新语·言语》</small>
            <i>批：比颜色，更比动态与神韵</i>
          </blockquote>
        </section>
        <section class="desk-lesson" id="lesson">
          <article>
            <div class="lesson-no">一</div>
            <div><small>听一则</small><h2>谢道韫：雪像什么</h2><p>胡儿说像撒盐，谢道韫只用“未若”二字，便从厨房走到了春天。</p></div>
          </article>
          <article class="focus">
            <div class="lesson-no">二</div>
            <div><small>拆一招</small><h2>先认下，再递一个更美的</h2><p>“不如说是……”既不让对方丢面子，也让你的表达更有画面。</p></div>
          </article>
          <article>
            <div class="lesson-no">三</div>
            <div><small>说一句</small><h2>这雪像撒了一地面粉</h2><p>你会怎么接？写下一句，再看三种示范。</p></div>
          </article>
        </section>
      </div>
    </section>`;
}

function dialogue() {
  root.innerHTML = `
    <section class="dialogue-shell">
      <header class="dialogue-top">
        <a class="dialogue-logo" href="#"><span>章</span><b>出口成章</b><small>口语表达训练</small></a>
        <nav><a href="#">发现</a><a href="#">句库</a><a class="active" href="#">练习室</a><a href="#">我的</a></nav>
        <div class="streak">${icon("spark")} 连续练习 4 天</div>
      </header>
      <div class="dialogue-grid">
        <section class="prompt-panel">
          <p class="kicker">今日情景 · 看风景</p>
          <h1>一句话，<br>怎么接得更漂亮？</h1>
          <p>先接住对方，再递一句诗，最后落回眼前。你不是在考试，只是在练一次真实聊天。</p>
          <div class="method">
            <span class="done">1<small>接住</small></span><i></i>
            <span class="current">2<small>递诗</small></span><i></i>
            <span>3<small>落地</small></span>
          </div>
          <aside><b>今日可用</b><q>未若柳絮因风起。</q><small>重点不是显摆出处，而是借它说清“飘”的动态。</small></aside>
        </section>
        <section class="chat-stage" aria-label="模拟对话">
          <div class="chat-head"><span>办公室 · 窗边</span><b>正在排演</b></div>
          <div class="messages">
            <div class="avatar">同</div>
            <div class="bubble incoming">哇，这雪下得，跟撒了一地面粉似的。</div>
            <div class="bubble guide"><span>轮到你了</span><p>先认下他的说法，再用“不如说……”递一个更美的比喻。</p></div>
            <label for="reply">你的接话</label>
            <textarea id="reply" placeholder="比如：面粉也挺像，不过不如说……"></textarea>
            <div class="compose-actions"><button class="hint">${icon("book")} 看一句提示</button><button class="send">说好了，看示范</button></div>
          </div>
          <footer><span>不用追求标准答案</span><span>草稿只保存在此设备</span></footer>
        </section>
      </div>
    </section>`;
}

function journey() {
  root.innerHTML = `
    <section class="journey-shell">
      <header class="journey-top">
        <a href="#"><span>章</span>出口成章</a>
        <nav><a class="active" href="#">今日</a><a href="#">寻句</a><a href="#">练习</a><a href="#">收藏</a></nav>
        <button>我的进度 <b>12</b></button>
      </header>
      <section class="journey-hero">
        <div class="hero-copy">
          <p class="kicker">第 4 日 · 借景接话</p>
          <h1>今天，学会把<br>一场雪说活。</h1>
          <p>一则故事，两句好话，一次真实开口。用 8 分钟，把“我知道这句诗”变成“我会在聊天里用”。</p>
          <div class="hero-actions"><a href="#path">继续今日修习</a><span><b>62%</b> 本周进度</span></div>
        </div>
        <div class="snow-card">
          <div class="moon"></div><div class="mountain one"></div><div class="mountain two"></div>
          <p>未若柳絮<br>因风起</p><small>谢道韫 ·《世说新语》</small>
        </div>
      </section>
      <section class="journey-path" id="path">
        <div class="path-line"></div>
        <article class="complete">
          <span>${icon("book")}</span><div><small>第一站 · 已读</small><h2>谢家雪日</h2><p>听谢道韫如何只用两个字，把“撒盐”接成“柳絮”。</p></div><b>完成</b>
        </article>
        <article class="current">
          <span>${icon("quote")}</span><div><small>第二站 · 正在学</small><h2>把一句话装进口袋</h2><p>理解“未若柳絮因风起”适合什么时候说，又什么时候不该说。</p></div><button>现在学</button>
        </article>
        <article>
          <span>${icon("pen")}</span><div><small>第三站 · 待解锁</small><h2>窗边接话练习</h2><p>同事说雪像面粉，你来接一句更有画面、也不扫兴的话。</p></div><b>约 3 分钟</b>
        </article>
      </section>
    </section>`;
}

({ desk, dialogue, journey }[concept] || desk)();
