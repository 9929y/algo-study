/* 算法学习计划 · 日历
 * 每天的内容就是仓库里的 days/DNN.md：## 复习 / ## 新内容 → ### 知识点 → 勾选项。
 * 在日历格子里直接勾选，点这一天的「提交」：写回文件，再触发 GitHub Actions 重排后面的天。
 */
(() => {
  "use strict";

  const host = location.hostname.match(/^([\w-]+)\.github\.io$/i);
  const seg = location.pathname.split("/").filter(Boolean)[0];
  const CFG = { owner: host ? host[1] : "9929y", repo: host && seg ? seg : "algo-study", branch: "main" };
  const API = `https://api.github.com/repos/${CFG.owner}/${CFG.repo}`;
  const MOCK = new URLSearchParams(location.search).has("mock"); // 本地测试：提交只存在浏览器里
  const TOKEN_KEY = `algo-study:token:${CFG.owner}/${CFG.repo}`;
  const ITEM = /^\s*- \[([ xX])\](.*)$/;
  const TAGS = /<!-- \w:[\w~-]+ -->/g;
  const WEEK = "日一二三四五六";

  let token = localStorage.getItem(TOKEN_KEY) || "";
  let index = null;
  const texts = {}; // n -> md 文本
  const pending = {}; // n -> {tagKey: bool}

  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const pad = (n) => String(n).padStart(2, "0");
  const canWrite = () => MOCK || !!token;
  const pathOf = (n) => `days/D${pad(n)}.md`;

  // ---------- GitHub 读写 ----------
  const b64enc = (str) => {
    const bytes = new TextEncoder().encode(str);
    let bin = "";
    for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    return btoa(bin);
  };
  const b64dec = (b) => new TextDecoder().decode(Uint8Array.from(atob(b.replace(/\s/g, "")), (c) => c.charCodeAt(0)));

  async function gh(path, opts = {}) {
    const r = await fetch(path.startsWith("http") ? path : API + path, {
      cache: "no-store",
      ...opts,
      headers: { Accept: "application/vnd.github+json", Authorization: `Bearer ${token}`, "X-GitHub-Api-Version": "2022-11-28" },
    });
    if (!r.ok) throw Object.assign(new Error(`GitHub ${r.status}`), { status: r.status });
    return r.status === 204 ? null : r.json();
  }

  async function readFile(path) {
    if (MOCK && localStorage.getItem(`mock:${path}`) != null) return { text: localStorage.getItem(`mock:${path}`), sha: "mock" };
    if (token && !MOCK) {
      const j = await gh(`/contents/${path}?ref=${CFG.branch}`);
      return { text: b64dec(j.content), sha: j.sha };
    }
    const r = await fetch(`${path}?t=${Date.now()}`, { cache: "no-store" });
    if (!r.ok) throw Object.assign(new Error(`读不到 ${path}`), { status: r.status });
    return { text: await r.text(), sha: null };
  }

  // 连上 GitHub 时一次取回 days/ 下所有文件（GraphQL 一个请求）；没连时从网页上逐个读
  async function loadAllDays() {
    if (token && !MOCK) {
      const q = `query{repository(owner:"${CFG.owner}",name:"${CFG.repo}"){object(expression:"${CFG.branch}:days"){...on Tree{entries{name object{...on Blob{text}}}}}}}`;
      const j = await gh("https://api.github.com/graphql", { method: "POST", body: JSON.stringify({ query: q }) });
      for (const e of j.data.repository.object.entries) {
        const m = e.name.match(/^D(\d+)\.md$/);
        if (m) texts[+m[1]] = e.object.text;
        if (e.name === "index.json") index = JSON.parse(e.object.text);
      }
      return;
    }
    index = JSON.parse((await readFile("days/index.json")).text);
    await Promise.all(index.days.map(async (d) => (texts[d.n] = (await readFile(pathOf(d.n))).text)));
  }

  async function writeFile(path, text, sha, message) {
    if (MOCK) return void localStorage.setItem(`mock:${path}`, text);
    await gh(`/contents/${path}`, { method: "PUT", body: JSON.stringify({ message, content: b64enc(text), sha, branch: CFG.branch }) });
  }

  function setState(msg, kind = "") {
    const el = $("#save-state");
    el.textContent = msg;
    el.dataset.kind = kind;
  }

  // ---------- 解析一天：## 段 → ### 知识点 → 条目 ----------
  function parseDay(text) {
    const secs = [];
    let sec = null;
    let topic = null;
    for (const ln of text.split("\n")) {
      if (ln.startsWith("## ")) {
        sec = { name: ln.slice(3).trim(), topics: [] };
        secs.push(sec);
        topic = null;
      } else if (ln.startsWith("### ") && sec) {
        topic = { name: ln.slice(4).trim(), items: [] };
        sec.topics.push(topic);
      } else if (topic) {
        const m = ln.match(ITEM);
        if (!m) continue;
        const link = m[2].match(/\[([^\]]+)\]\(([^)]+)\)/);
        topic.items.push({
          key: (m[2].match(TAGS) || []).join(""),
          done: m[1].toLowerCase() === "x",
          label: link ? link[1] : "",
          href: link ? link[2] : "",
        });
      }
    }
    return secs;
  }

  const resolve = (href) => (/^https?:/.test(href) ? href : new URL(href, new URL("days/", location.href)).href);
  const isOn = (n, it) => (pending[n] && it.key in pending[n] ? pending[n][it.key] : it.done);

  // ---------- 日历 ----------
  const parseDate = (s) => {
    const [y, m, d] = s.split("-").map(Number);
    return new Date(y, m - 1, d);
  };
  const iso = (dt) => `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}`;
  const todayISO = iso(new Date());

  function dayHTML(d) {
    const dt = parseDate(d.date);
    const n = d.n;
    const secs = parseDay(texts[n] || "");
    const all = secs.flatMap((s) => s.topics.flatMap((t) => t.items));
    const doneN = all.filter((it) => isOn(n, it)).length;
    const body = secs
      .map(
        (s) => `<section class="sec ${s.name === "复习" ? "review" : "new"}">
          <h3>${esc(s.name)}</h3>
          ${s.topics
            .map((t) => {
              const lines = t.items.filter((it) => it.label !== "题");
              const probs = t.items.filter((it) => it.label === "题");
              return `<div class="topic"><h4>${esc(t.name)}</h4>
                ${lines.map((it) => itemHTML(n, it)).join("")}
                ${probs.length ? `<div class="probs">${probs.map((it, i) => probHTML(n, it, i)).join("")}</div>` : ""}
              </div>`;
            })
            .join("")}
        </section>`
      )
      .join("");
    const dirty = pending[n] && Object.keys(pending[n]).length;
    const cls = [
      "day",
      d.date === todayISO ? "today" : "",
      d.date < todayISO ? "past" : "",
      all.length && doneN === all.length ? "complete" : "",
    ].join(" ");
    return `<article class="${cls}" data-n="${n}" id="d${n}" aria-label="${dt.getMonth() + 1} 月 ${dt.getDate()} 日 周${WEEK[dt.getDay()]}">
      <header class="day-head">
        <span class="date"><b>${dt.getDate()}</b><span class="wk">${dt.getDate() === 1 || n === 1 ? `${dt.getMonth() + 1} 月 · ` : ""}周${WEEK[dt.getDay()]}</span></span>
        <span class="prog">${doneN}/${all.length}</span>
      </header>
      ${body}
      <div class="day-foot">
        ${
          canWrite()
            ? `<button type="button" class="btn submit${dirty ? " ready" : ""}" data-submit="${n}">提交</button>`
            : `<button type="button" class="btn submit" data-open-token>连接后提交</button>`
        }
      </div>
    </article>`;
  }

  function itemHTML(n, it) {
    const on = isOn(n, it);
    const kind = it.label.startsWith("视频") ? "video" : "lesson";
    return `<label class="item ${kind}${on ? " on" : ""}">
      <input type="checkbox" data-n="${n}" data-key="${esc(it.key)}" ${on ? "checked" : ""}>
      <a href="${esc(resolve(it.href))}" target="_blank" rel="noopener">${esc(it.label)}</a>
    </label>`;
  }

  function probHTML(n, it, i) {
    const on = isOn(n, it);
    return `<span class="prob${on ? " on" : ""}">
      <input type="checkbox" data-n="${n}" data-key="${esc(it.key)}" ${on ? "checked" : ""} aria-label="题 ${i + 1} 完成">
      <a href="${esc(resolve(it.href))}" target="_blank" rel="noopener" aria-label="打开题 ${i + 1}">题</a>
    </span>`;
  }

  function renderCalendar() {
    const byDate = Object.fromEntries(index.days.map((d) => [d.date, d]));
    const first = parseDate(index.days[0].date);
    const last = parseDate(index.days[index.days.length - 1].date);
    const start = new Date(first);
    start.setDate(start.getDate() - ((start.getDay() + 6) % 7)); // 回到周一
    const weeks = [];
    for (const wk = new Date(start); wk <= last; wk.setDate(wk.getDate() + 7)) {
      const cells = [];
      for (let i = 0; i < 7; i++) {
        const dt = new Date(wk);
        dt.setDate(dt.getDate() + i);
        const d = byDate[iso(dt)];
        cells.push(d ? dayHTML(d) : '<div class="day blank" aria-hidden="true"></div>');
      }
      weeks.push(`<div class="week">${cells.join("")}</div>`);
    }
    $("#cal-body").innerHTML = weeks.join("");
  }

  function rerenderDay(n) {
    const old = document.getElementById(`d${n}`);
    if (!old) return;
    const tmp = document.createElement("div");
    tmp.innerHTML = dayHTML(index.days.find((d) => d.n === n));
    old.replaceWith(tmp.firstElementChild);
  }

  function scrollToToday(smooth) {
    const el = $(".day.today") || document.getElementById(`d${index.today}`);
    if (!el) return;
    const top = el.closest(".week").getBoundingClientRect().top + window.scrollY - 100;
    window.scrollTo({ top, behavior: smooth ? "smooth" : "auto" });
  }

  // ---------- 交互 ----------
  $("#cal-body").addEventListener("change", (e) => {
    const cb = e.target.closest('input[type="checkbox"]');
    if (!cb) return;
    const n = +cb.dataset.n;
    const key = cb.dataset.key;
    const it = parseDay(texts[n])
      .flatMap((s) => s.topics.flatMap((t) => t.items))
      .find((x) => x.key === key);
    pending[n] = pending[n] || {};
    if (cb.checked === it.done) delete pending[n][key];
    else pending[n][key] = cb.checked;
    rerenderDay(n);
    document.querySelector(`#d${n} input[data-key="${CSS.escape(key)}"]`)?.focus();
  });

  $("#cal-body").addEventListener("click", async (e) => {
    if (e.target.closest("[data-open-token]")) return openToken();
    const btn = e.target.closest("[data-submit]");
    if (!btn) return;
    const n = +btn.dataset.submit;
    btn.disabled = true;
    try {
      const path = pathOf(n);
      const fresh = await readFile(path);
      const changes = pending[n] || {};
      const text = fresh.text
        .split("\n")
        .map((ln) => {
          const m = ln.match(ITEM);
          if (!m) return ln;
          const key = (m[2].match(TAGS) || []).join("");
          return key in changes ? ln.replace(/\[[ xX]\]/, `[${changes[key] ? "x" : " "}]`) : ln;
        })
        .join("\n");
      setState("正在保存…");
      if (text !== fresh.text) await writeFile(path, text, fresh.sha, `${n} 天打卡`);
      delete pending[n];
      setState("正在更新后面的计划，约 1 分钟…");
      if (!MOCK) await replan(Math.max(index.today, n + 1));
      await loadAllDays();
      if (MOCK) texts[n] = text;
      renderCalendar();
      setState("已提交，计划已更新", "ok");
      document.getElementById(`d${n}`)?.scrollIntoView({ block: "nearest" });
    } catch (err) {
      setState(err.status === 401 || err.status === 403 ? "令牌无效或没有权限" : err.message || "提交失败", "error");
      btn.disabled = false;
    }
  });

  async function replan(today) {
    const since = new Date(Date.now() - 10000).toISOString();
    await gh("/actions/workflows/replan.yml/dispatches", {
      method: "POST",
      body: JSON.stringify({ ref: CFG.branch, inputs: { today: String(today) } }),
    });
    for (let i = 0; i < 60; i++) {
      await new Promise((r) => setTimeout(r, 5000));
      const j = await gh(`/actions/workflows/replan.yml/runs?event=workflow_dispatch&per_page=1&created=%3E%3D${since}`);
      const run = j.workflow_runs && j.workflow_runs[0];
      if (run && run.status === "completed") {
        if (run.conclusion !== "success") throw new Error("重排失败，去仓库的 Actions 页看原因");
        return;
      }
    }
    throw new Error("重排超时，过几分钟刷新看看");
  }

  window.addEventListener("beforeunload", (e) => {
    if (Object.values(pending).some((p) => Object.keys(p).length)) {
      e.preventDefault();
      e.returnValue = "";
    }
  });
  $("#jump-today").addEventListener("click", () => scrollToToday(true));

  // ---------- 令牌 ----------
  const dlg = $("#token-dialog");
  function openToken() {
    $("#token-repo").textContent = CFG.repo;
    $("#token-input").value = "";
    $("#token-msg").textContent = "";
    $("#token-clear").hidden = !token;
    dlg.showModal();
  }
  function syncTokenBtn() {
    $("#token-btn").textContent = MOCK ? "测试模式" : token ? "已连接" : "连接 GitHub";
  }
  $("#token-btn").addEventListener("click", openToken);
  $("#token-save").addEventListener("click", async () => {
    const v = $("#token-input").value.trim();
    const msg = $("#token-msg");
    if (!v) return void (msg.textContent = "先粘贴令牌。");
    msg.textContent = "正在检查…";
    const prev = token;
    token = v;
    try {
      const repo = await gh("");
      if (!repo.permissions || !repo.permissions.push) throw Object.assign(new Error(), { status: 403 });
      localStorage.setItem(TOKEN_KEY, v);
      dlg.close();
      syncTokenBtn();
      await loadAllDays();
      renderCalendar();
    } catch (e) {
      token = prev;
      msg.textContent =
        e.status === 401 ? "令牌无效，检查有没有复制完整。" : e.status === 403 || e.status === 404 ? `这个令牌没有 ${CFG.repo} 的写权限。` : "连不上 GitHub，稍后再试。";
    }
  });
  $("#token-clear").addEventListener("click", () => {
    localStorage.removeItem(TOKEN_KEY);
    token = "";
    dlg.close();
    syncTokenBtn();
    renderCalendar();
  });

  // ---------- 启动 ----------
  (async () => {
    syncTokenBtn();
    try {
      await loadAllDays();
    } catch (e) {
      if (token && (e.status === 401 || e.status === 403)) {
        token = "";
        localStorage.removeItem(TOKEN_KEY);
        syncTokenBtn();
        await loadAllDays();
      } else return void ($("#cal-body").innerHTML = `<p class="muted">读不到计划（${esc(e.message)}）。</p>`);
    }
    renderCalendar();
    scrollToToday(false);
  })();
})();
