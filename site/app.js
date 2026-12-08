/* 算法学习计划 · 日历打卡
 * 每天的清单就是仓库里的 days/DNN.md。勾选后点「提交」：写回这个文件，再触发 GitHub Actions 重排后面的天。
 */
(() => {
  "use strict";

  const host = location.hostname.match(/^([\w-]+)\.github\.io$/i);
  const seg = location.pathname.split("/").filter(Boolean)[0];
  const CFG = { owner: host ? host[1] : "9929y", repo: host && seg ? seg : "algo-study", branch: "main" };
  const API = `https://api.github.com/repos/${CFG.owner}/${CFG.repo}`;
  const MOCK = new URLSearchParams(location.search).has("mock"); // 本地测试：提交只存在浏览器里
  const TOKEN_KEY = `algo-study:token:${CFG.owner}/${CFG.repo}`;
  const MARK = /^(\s*)- \[([ xX])\](.*?)<!-- (\w):([\w-]+) -->(.*)$/;
  const WEEK = "日一二三四五六";

  let token = localStorage.getItem(TOKEN_KEY) || "";
  let index = null;
  let current = null;
  let file = null; // {n, path, text, sha}
  let checks = {}; // "K:key" -> bool（还没提交的勾选）

  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const pad = (n) => String(n).padStart(2, "0");
  const canWrite = () => MOCK || !!token;

  // ---------- GitHub 读写 ----------
  const b64enc = (str) => {
    const bytes = new TextEncoder().encode(str);
    let bin = "";
    for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    return btoa(bin);
  };
  const b64dec = (b) => new TextDecoder().decode(Uint8Array.from(atob(b.replace(/\s/g, "")), (c) => c.charCodeAt(0)));

  async function gh(path, opts = {}) {
    const r = await fetch(API + path, {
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

  async function writeFile(path, text, sha, message) {
    if (MOCK) return void localStorage.setItem(`mock:${path}`, text);
    await gh(`/contents/${path}`, { method: "PUT", body: JSON.stringify({ message, content: b64enc(text), sha, branch: CFG.branch }) });
  }

  function setState(msg, kind = "") {
    const el = $("#save-state");
    el.textContent = msg;
    el.dataset.kind = kind;
  }

  // ---------- 日历 ----------
  const parseDate = (s) => {
    const [y, m, d] = s.split("-").map(Number);
    return new Date(y, m - 1, d);
  };
  const iso = (dt) => `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}`;
  const todayISO = iso(new Date());

  function renderCalendar() {
    const byDate = Object.fromEntries(index.days.map((d) => [d.date, d]));
    const first = parseDate(index.days[0].date);
    const last = parseDate(index.days[index.days.length - 1].date);
    const start = new Date(first);
    start.setDate(start.getDate() - ((start.getDay() + 6) % 7)); // 回到周一
    const out = [];
    let month = -1;
    for (const wk = new Date(start); wk <= last; wk.setDate(wk.getDate() + 7)) {
      const cells = [];
      for (let i = 0; i < 7; i++) {
        const dt = new Date(wk);
        dt.setDate(dt.getDate() + i);
        if (dt.getMonth() !== month && dt >= first && dt <= last) {
          if (cells.length) {
            out.push(`<div class="week">${cells.join("")}${'<div class="cell empty"></div>'.repeat(7 - cells.length)}</div>`);
            cells.length = 0;
            for (let j = 0; j < i; j++) cells.push('<div class="cell empty"></div>');
          }
          month = dt.getMonth();
          out.push(`<h2 class="month">${dt.getFullYear()} 年 ${month + 1} 月</h2>`);
        }
        const d = byDate[iso(dt)];
        if (!d) {
          cells.push('<div class="cell empty"></div>');
          continue;
        }
        const st = d.status === "✅" ? "done" : d.status ? "part" : "";
        const label = `${dt.getMonth() + 1} 月 ${dt.getDate()} 日 周${WEEK[dt.getDay()]}，${d.title}${
          st === "done" ? "，已完成" : st === "part" ? "，部分完成" : ""
        }`;
        cells.push(`<button type="button" class="cell ${st}${d.date === todayISO ? " today" : ""}" data-n="${d.n}" aria-label="${esc(label)}">
          <span class="date">${dt.getDate()}</span>
          <span class="title">${esc(d.title)}</span>
          ${st ? `<span class="mark ${st}" aria-hidden="true"></span>` : ""}
        </button>`);
      }
      out.push(`<div class="week">${cells.join("")}</div>`);
    }
    $("#cal-body").innerHTML = out.join("");
  }

  // ---------- 当天清单 ----------
  function parseItems(text) {
    const items = [];
    for (const ln of text.split("\n")) {
      const m = ln.match(MARK);
      if (!m) continue;
      const links = [...m[3].matchAll(/\[([^\]]+)\]\(([^)]+)\)/g)];
      const link = links[0];
      items.push({
        extra: links.slice(1).map((l) => ({ name: l[1], href: l[2] })),
        id: `${m[4]}:${m[5]}`,
        kind: m[4],
        done: m[2].toLowerCase() === "x",
        name: link ? link[1] : m[3].trim(),
        href: link ? link[2] : "",
      });
    }
    return items;
  }

  const resolve = (href) => (/^https?:/.test(href) ? href : new URL(href, new URL("days/", location.href)).href);
  const isOn = (it) => (it.id in checks ? checks[it.id] : it.done);

  function renderPanel() {
    const info = index.days.find((d) => d.n === current);
    const dt = parseDate(info.date);
    const items = parseItems(file.text);
    const rows = items
      .map(
        (it, i) => `<li class="${isOn(it) ? "on" : ""}">
          <label class="check"><input type="checkbox" id="c${i}" data-id="${esc(it.id)}" ${isOn(it) ? "checked" : ""}><span class="box" aria-hidden="true"></span><span class="visually-hidden">完成：${esc(it.name)}</span></label>
          <a class="${"LES".includes(it.kind) ? "lesson" : "problem"}" href="${esc(resolve(it.href))}" target="_blank" rel="noopener">${esc(it.name)}</a>${it.extra
          .map((x) => `<a class="extra" href="${esc(resolve(x.href))}" target="_blank" rel="noopener">${esc(x.name)}</a>`)
          .join("")}
        </li>`
      )
      .join("");
    $("#panel").innerHTML = `
      <header class="panel-head">
        <h2>${dt.getMonth() + 1} 月 ${dt.getDate()} 日 周${WEEK[dt.getDay()]}</h2>
        <p class="sub">${esc(info.title)}<span class="count" id="count"></span></p>
      </header>
      <ol class="list">${rows}</ol>
      <div class="submit">
        ${
          canWrite()
            ? `<button class="btn primary" type="button" id="submit">提交</button>`
            : `<button class="btn primary" type="button" data-open-token>连接 GitHub 后提交</button>`
        }
        <span class="hint" id="hint"></span>
      </div>`;
    updateCount();
  }

  function updateCount() {
    const items = parseItems(file.text);
    $("#count").textContent = ` · ${items.filter(isOn).length}/${items.length}`;
    $("#hint").textContent = Object.keys(checks).length ? "有勾选还没提交" : "";
  }

  async function open(n) {
    if (Object.keys(checks).length && n !== current && !confirm("这一天的勾选还没提交，确定离开？")) return;
    current = n;
    checks = {};
    document.querySelectorAll(".cell[aria-current]").forEach((c) => c.removeAttribute("aria-current"));
    document.querySelector(`.cell[data-n="${n}"]`)?.setAttribute("aria-current", "date");
    $("#panel").innerHTML = '<p class="muted">正在读取…</p>';
    try {
      const path = `days/D${pad(n)}.md`;
      file = { n, path, ...(await readFile(path)) };
      renderPanel();
    } catch (e) {
      $("#panel").innerHTML = `<p class="muted">读不到这一天（${esc(e.message)}）。</p>`;
    }
    if (location.hash !== `#d${n}`) history.replaceState(null, "", `#d${n}`);
  }

  $("#cal-body").addEventListener("click", async (e) => {
    const c = e.target.closest(".cell[data-n]");
    if (!c) return;
    await open(+c.dataset.n);
    if (matchMedia("(max-width: 900px)").matches) $("#panel").scrollIntoView({ block: "start" });
  });

  $("#panel").addEventListener("change", (e) => {
    const cb = e.target.closest('input[type="checkbox"]');
    if (!cb) return;
    const it = parseItems(file.text).find((x) => x.id === cb.dataset.id);
    if (cb.checked === it.done) delete checks[it.id];
    else checks[it.id] = cb.checked;
    cb.closest("li").classList.toggle("on", cb.checked);
    updateCount();
  });

  $("#panel").addEventListener("click", async (e) => {
    if (e.target.closest("[data-open-token]")) return openToken();
    if (e.target.id !== "submit") return;
    const btn = e.target;
    btn.disabled = true;
    try {
      // 1. 勾选写回当天文件（先取最新内容再改）
      const fresh = await readFile(file.path);
      const text = fresh.text
        .split("\n")
        .map((ln) => {
          const m = ln.match(MARK);
          if (!m) return ln;
          const id = `${m[4]}:${m[5]}`;
          return id in checks ? `${m[1]}- [${checks[id] ? "x" : " "}]${m[3]}<!-- ${id} -->${m[6]}` : ln;
        })
        .join("\n");
      setState("正在保存…");
      if (text !== fresh.text) await writeFile(file.path, text, fresh.sha, `${current} 天打卡`);
      checks = {};
      // 2. 重排：这一天及以前按勾选算，后面的天重新排
      setState("正在更新后面的计划，约 1 分钟…");
      if (!MOCK) await replan(Math.max(index.today, current + 1));
      await loadIndex();
      renderCalendar();
      setState("已提交，计划已更新", "ok");
      await open(current);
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
    if (Object.keys(checks).length) {
      e.preventDefault();
      e.returnValue = "";
    }
  });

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
      if (current) open(current);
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
    if (current) open(current);
  });

  // ---------- 启动 ----------
  async function loadIndex() {
    index = JSON.parse((await readFile("days/index.json")).text);
  }

  (async () => {
    syncTokenBtn();
    try {
      await loadIndex();
    } catch (e) {
      if (token && (e.status === 401 || e.status === 403)) {
        token = "";
        localStorage.removeItem(TOKEN_KEY);
        syncTokenBtn();
        await loadIndex();
      } else return void ($("#cal-body").innerHTML = `<p class="muted">读不到计划（${esc(e.message)}）。</p>`);
    }
    renderCalendar();
    const m = location.hash.match(/^#d(\d+)$/);
    const byToday = index.days.find((d) => d.date === todayISO);
    open(m ? +m[1] : byToday ? byToday.n : index.today);
  })();
})();
