/* 算法学习计划 · 周视图
 * 每天的内容就是仓库里的 days/DNN.md（## 复习 / ## 新内容，每行一件事）。
 * 勾一下就自动保存回 GitHub；每天凌晨 GitHub Actions 按勾选重排后面的天。
 */
(() => {
  "use strict";

  const host = location.hostname.match(/^([\w-]+)\.github\.io$/i);
  const seg = location.pathname.split("/").filter(Boolean)[0];
  const CFG = { owner: host ? host[1] : "9929y", repo: host && seg ? seg : "algo-study", branch: "main" };
  const API = `https://api.github.com/repos/${CFG.owner}/${CFG.repo}`;
  const MOCK = new URLSearchParams(location.search).has("mock"); // 本地测试：只存在浏览器里
  const TOKEN_KEY = `algo-study:token:${CFG.owner}/${CFG.repo}`;
  const ITEM = /^\s*- \[([ xX])\](.*)$/;
  const TAGS = /<!-- \w:[\w~-]+ -->/g;
  const WEEK = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];

  let token = localStorage.getItem(TOKEN_KEY) || "";
  let index = null;
  const texts = {}; // 天号 -> md 文本（含本地还没存上去的勾）
  const queue = {}; // 天号 -> {tag: bool} 等着存
  const timers = {};
  let weekStart = null; // 当前显示的周一
  let selDay = null; // 窄屏时选中的那天（0–6）

  const $ = (s) => document.querySelector(s);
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
    if (!r.ok) {
      const body = await r.json().catch(() => ({}));
      throw Object.assign(new Error(`GitHub ${r.status}`), {
        status: r.status,
        detail: body.message || "",
        need: r.headers.get("x-accepted-github-permissions") || "",
      });
    }
    return r.status === 204 ? null : r.json();
  }

  async function readFile(path, pub = false) {
    if (MOCK && localStorage.getItem(`mock:${path}`) != null) return { text: localStorage.getItem(`mock:${path}`), sha: "mock" };
    if (token && !MOCK && !pub) {
      const j = await gh(`/contents/${path}?ref=${CFG.branch}`);
      return { text: b64dec(j.content), sha: j.sha };
    }
    const r = await fetch(`${path}?t=${Date.now()}`, { cache: "no-store" });
    if (!r.ok) throw Object.assign(new Error(`读不到 ${path}`), { status: r.status });
    return { text: await r.text(), sha: null };
  }

  async function loadAll() {
    if (token && !MOCK) {
      try {
        await loadFromApi();
        return;
      } catch (e) {
        // API 读不到时改读网页副本；令牌照样留着，保存时再用
      }
    }
    index = JSON.parse((await readFile("days/index.json", true)).text);
    await Promise.all(index.days.map(async (d) => (texts[d.n] = (await readFile(pathOf(d.n), true)).text)));
  }

  async function loadFromApi() {
    {
      // 一个 GraphQL 请求取回 days/ 下全部文件，拿到的是最新内容（网页副本会晚一两分钟）
      const q = `query{repository(owner:"${CFG.owner}",name:"${CFG.repo}"){object(expression:"${CFG.branch}:days"){...on Tree{entries{name object{...on Blob{text}}}}}}}`;
      const j = await gh("https://api.github.com/graphql", { method: "POST", body: JSON.stringify({ query: q }) });
      for (const e of j.data.repository.object.entries) {
        const m = e.name.match(/^D(\d+)\.md$/);
        if (m) texts[+m[1]] = e.object.text;
        if (e.name === "index.json") index = JSON.parse(e.object.text);
      }
    }
  }

  // 把 GitHub 的拒绝原因翻成要改哪一项
  function authMsg(e) {
    if (e.status === 401) return "没存上：令牌无效或已过期，点右上角重新粘贴";
    if (e.status === 404) return "没存上：这个令牌没有选中 algo-study 仓库（Repository access）";
    if (e.status === 403) {
      if (/contents=write|contents/.test(e.need) || /not accessible/i.test(e.detail))
        return "没存上：令牌的 Contents 权限不是 Read and write，去 GitHub 改成 Read and write";
      return `没存上：GitHub 拒绝写入（${e.detail || 403}）`;
    }
    return "";
  }

  function setState(msg, kind = "") {
    const el = $("#save-state");
    el.textContent = msg;
    el.dataset.kind = kind;
  }

  // ---------- 勾选：先改本地，稍后合并写回 ----------
  const setLine = (text, tag, on) =>
    text
      .split("\n")
      .map((ln) => {
        const m = ln.match(ITEM);
        if (!m || (m[2].match(TAGS) || []).join("") !== tag) return ln;
        return ln.replace(/\[[ xX]\]/, `[${on ? "x" : " "}]`);
      })
      .join("\n");

  function toggle(n, tag, on) {
    texts[n] = setLine(texts[n], tag, on);
    (queue[n] = queue[n] || {})[tag] = on;
    setState("保存中…");
    clearTimeout(timers[n]);
    timers[n] = setTimeout(() => save(n), 800);
  }

  async function save(n, retry = 0) {
    const changes = queue[n];
    if (!changes || !Object.keys(changes).length) return;
    delete queue[n];
    try {
      const fresh = await readFile(pathOf(n));
      let text = fresh.text;
      for (const [tag, on] of Object.entries(changes)) text = setLine(text, tag, on);
      if (MOCK) localStorage.setItem(`mock:${pathOf(n)}`, text);
      else if (text !== fresh.text) {
        await gh(`/contents/${pathOf(n)}`, {
          method: "PUT",
          body: JSON.stringify({ message: `${n} 天打卡`, content: b64enc(text), sha: fresh.sha, branch: CFG.branch }),
        });
      }
      if (!Object.keys(queue).some((k) => Object.keys(queue[k]).length)) setState("已保存", "ok");
    } catch (e) {
      queue[n] = { ...changes, ...(queue[n] || {}) };
      if ((e.status === 409 || e.status === 422) && retry < 2) return save(n, retry + 1);
      setState(authMsg(e) || "没存上，过几秒自动重试", "error");
      if (e.status === 401 || e.status === 403 || e.status === 404) $("#token-btn").textContent = "重新连接";
      if (e.status !== 401 && e.status !== 403) timers[n] = setTimeout(() => save(n), 5000);
    }
  }

  window.addEventListener("beforeunload", (e) => {
    if (Object.values(queue).some((q) => Object.keys(q).length)) {
      e.preventDefault();
      e.returnValue = "";
    }
  });

  // ---------- 解析一天 ----------
  function parseDay(text) {
    const out = [];
    let sec = "";
    for (const ln of (text || "").split("\n")) {
      if (ln.startsWith("## ")) sec = ln.slice(3).trim();
      // 「  - 🔗 同类已做（选看）：[题](链接) · 上次 12/17」：挂在上一项下面，不打勾、不算时间
      const ref = ln.match(/^\s+- 🔗[^[]*\[([^\]]+)\]\(([^)]+)\)(?: · (.*))?$/);
      if (ref && out.length) {
        out[out.length - 1].refs.push({ label: ref[1], href: ref[2], when: (ref[3] || "").trim() });
        continue;
      }
      const m = ln.match(ITEM);
      if (!m) continue;
      const links = [...m[2].matchAll(/\[([^\]]+)\]\(([^)]+)\)/g)];
      const link = links[0];
      // 主链接后面的小链接：「知识点：…」去教案里讲这个方法的小节，「视频：…」去 B 站
      const vid = links.slice(1).map((l) => ({ label: l[1].replace(/^(视频|推演)：/, ""), href: l[2], kind: /^(推演|知识点|思考顺序)：/.test(l[1]) ? "doc" : /^灵神题解/.test(l[1]) ? "sol" : /^灵神题单/.test(l[1]) ? "list" : "vid" }));
      const tags = m[2].match(TAGS) || [];
      const label = link ? link[1] : "";
      const need = [...m[2].matchAll(/ · ((?:需要|可选解法)：[^\[<·]+)/g)].map((x) => x[1].trim()); // 混合题要先会什么
      const kind = sec === "复习" ? "review" : /· 视频：/.test(label) ? "video" : /<!-- [LSC]:/.test(tags[0] || "") ? "lesson" : "problem";
      const c = m[2].match(/ · 类别「([^」]+)」(?: 第 (\d+)\/(\d+) 道)?/); // 同一个思路的一类题：视频、知识点或题组
      out.push({ tag: tags.join(""), done: m[1].toLowerCase() === "x", label, href: link ? link[2] : "", kind, vid, need, refs: [],
        cat: c ? c[1] : "", pos: c && c[2] ? `第 ${c[2]}/${c[3]} 道` : "", eg: /灵神第 \d+ 集例题/.test(m[2]) });
    }
    return out;
  }

  const resolve = (href) => (/^https?:/.test(href) ? href : new URL(href, new URL("days/", location.href)).href);

  // ---------- 周视图 ----------
  const parseDate = (s) => {
    const [y, m, d] = s.split("-").map(Number);
    return new Date(y, m - 1, d);
  };
  const iso = (dt) => `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}`;
  const addDays = (dt, k) => {
    const x = new Date(dt);
    x.setDate(x.getDate() + k);
    return x;
  };
  const mondayOf = (dt) => addDays(dt, -((dt.getDay() + 6) % 7));
  const todayISO = iso(new Date());

  function eventHTML(n, it) {
    // 「复习 · Hash Table · 简单题」→ 主标题 Hash Table，副标题 简单题
    const parts = it.label.replace(/^复习 · /, "").split(" · ");
    const main = parts[0];
    const sub = (it.kind === "review" ? "复习 · " : "") + parts.slice(1).join(" · ");
    return `<label class="ev ${it.kind}${it.done ? " done" : ""}">
      <input type="checkbox" data-n="${n}" data-tag="${esc(it.tag)}" ${it.done ? "checked" : ""} aria-label="完成：${esc(it.label)}">
      <div class="txt"><a href="${esc(resolve(it.href))}" target="_blank" rel="noopener"><b>${esc(main)}</b>${sub ? `<span>${esc(sub)}</span>` : ""}</a>${it.need.map((t) => `<span class="need">${esc(t)}</span>`).join("")}${
        (it.cat && (it.kind === "review" || it.pos || it.eg) ? `<span class="cat">${esc(it.kind === "review" ? it.cat + (it.pos ? " · " : "") : "")}${esc(it.pos)}${it.eg ? " · 灵神例题" : ""}</span>` : "")}${
        it.vid.map((v) => `<a class="vid${v.kind === "sol" || v.kind === "list" ? " sol" : ""}" href="${esc(resolve(v.href))}" target="_blank" rel="noopener">${v.kind === "doc" ? "" : v.kind === "sol" ? "✎ " : v.kind === "list" ? "☰ " : "▶ "}${esc(v.label)}</a>`).join("")}${
        it.refs.length ? `<div class="refs"><span class="refs-h">同类已做 · 选看</span>${it.refs.map((r) => `<a class="ref" href="${esc(resolve(r.href))}" target="_blank" rel="noopener">🔗 ${esc(r.label)}${r.when ? `<small>${esc(r.when)}</small>` : ""}</a>`).join("")}</div>` : ""}</div>
    </label>`;
  }

  // 每天按类别折叠：点一下展开，不用一直往下刷。展开状态记在浏览器里
  const GROUPS = [
    { key: "topic", name: "周日复盘", dot: "review" },
    { key: "review", name: "复习", dot: "review" },
    { key: "lesson", name: "知识点", dot: "lesson" },
    { key: "video", name: "视频", dot: "video" },
    { key: "problem", name: "新题", dot: "problem" },
  ];
  const OPEN_KEY = "algo-study:open";
  const openSet = new Set(JSON.parse(localStorage.getItem(OPEN_KEY) || "[]"));
  const groupOf = (it) => (it.kind === "review" && /^复习 · 知识点复盘/.test(it.label) ? "topic" : it.kind);

  function groupHTML(n, g, list) {
    if (!list.length) return "";
    const done = list.filter((x) => x.done).length;
    const id = `${n}:${g.key}`;
    return `<details class="grp" data-open-id="${id}"${openSet.has(id) ? " open" : ""}>
      <summary><svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg><i class="dot ${g.dot}"></i><span class="gname">${g.name}</span><span class="gpg${done === list.length ? " full" : ""}">${done}/${list.length}</span></summary>
      <div class="grp-list">${list.map((x) => eventHTML(n, x)).join("")}</div>
    </details>`;
  }

  // 新内容按类别分组：一个视频（或一个知识点、一个题组）和它的题放在一起；知识点小节归到后面紧接着的那一类
  function newGroupsHTML(n, list) {
    const groups = [];
    let pending = [];
    for (const it of list) {
      if (!it.cat) {
        if (it.kind === "lesson") { pending.push(it); continue; }
        const g = GROUPS.find((x) => x.key === it.kind) || GROUPS[4];
        groups.push({ key: g.key, name: g.name, dot: g.dot, items: [...pending, it] });
        pending = [];
        continue;
      }
      let g = groups.find((x) => x.cat === it.cat);
      if (!g) groups.push((g = { key: `cat:${it.cat}`, name: it.cat, cat: it.cat, dot: "problem", items: [] }));
      if (it.kind === "video") g.dot = "video";
      g.items.push(...pending, it);
      pending = [];
    }
    if (pending.length) groups.push({ key: "lesson", name: "知识点", dot: "lesson", items: pending });
    // 同名的普通分组（知识点、新题）合成一组
    const merged = [];
    for (const g of groups) {
      const same = !g.cat && merged.find((x) => !x.cat && x.key === g.key);
      same ? same.items.push(...g.items) : merged.push(g);
    }
    return merged.map((g) => groupHTML(n, g, g.items)).join("");
  }

  function render() {
    const byDate = Object.fromEntries(index.days.map((d) => [d.date, d]));
    const days = [...Array(7)].map((_, i) => addDays(weekStart, i));
    const end = days[6];
    $("#range").textContent =
      weekStart.getMonth() === end.getMonth()
        ? `${weekStart.getFullYear()} 年 ${weekStart.getMonth() + 1} 月 ${weekStart.getDate()}–${end.getDate()} 日`
        : `${weekStart.getMonth() + 1} 月 ${weekStart.getDate()} 日 – ${end.getMonth() + 1} 月 ${end.getDate()} 日`;
    if (selDay == null) {
      const t = days.findIndex((d) => iso(d) === todayISO);
      selDay = t >= 0 ? t : Math.max(0, days.findIndex((d) => byDate[iso(d)]));
    }
    const cols = days.map((dt, i) => {
      const d = byDate[iso(dt)];
      const items = d ? parseDay(texts[d.n]) : [];
      const doneN = items.filter((x) => x.done).length;
      const isToday = iso(dt) === todayISO;
      const head = `<button type="button" class="col-head${isToday ? " today" : ""}${i === selDay ? " sel" : ""}" data-sel="${i}">
          <span class="wd">${WEEK[dt.getDay()]}</span>
          <span class="dn">${dt.getDate()}</span>
          ${items.length ? `<span class="pg${doneN === items.length ? " full" : ""}">${doneN}/${items.length}</span>` : ""}
        </button>`;
      const mock = d && d.mock ? d.mock.map((m) => `<div class="mock"><span>可约 mock</span><b>${esc(m)}</b></div>`).join("") : "";
      const body = d ? `${mock}${GROUPS.slice(0, 2).map((g) => groupHTML(d.n, g, items.filter((x) => groupOf(x) === g.key))).join("")}${newGroupsHTML(d.n, items.filter((x) => x.kind !== "review"))}` : '<p class="off">不在计划内</p>';
      const rest = d && !items.length ? `<p class="off">${esc(d.title)}</p>` : "";
      return `<section class="col${isToday ? " today" : ""}${iso(dt) < todayISO ? " past" : ""}${i === selDay ? " sel" : ""}" aria-label="${dt.getMonth() + 1} 月 ${dt.getDate()} 日 ${WEEK[dt.getDay()]}">
        ${head}<div class="col-body">${body}${rest}</div></section>`;
    });
    $("#week").innerHTML = cols.join("");
    const first = mondayOf(parseDate(index.days[0].date));
    const last = parseDate(index.days[index.days.length - 1].date);
    $("#prev").disabled = weekStart <= first;
    $("#next").disabled = addDays(weekStart, 7) > last;
  }

  function goWeek(dt) {
    weekStart = mondayOf(dt);
    selDay = null;
    render();
  }

  // ---------- 交互 ----------
  $("#week").addEventListener("click", (e) => {
    const h = e.target.closest("[data-sel]");
    if (h) {
      selDay = +h.dataset.sel;
      render();
      return;
    }
    const cb = e.target.closest('input[type="checkbox"]');
    if (cb && !canWrite()) {
      e.preventDefault();
      openToken();
    }
  });
  $("#week").addEventListener("change", (e) => {
    const cb = e.target.closest('input[type="checkbox"]');
    if (!cb || !canWrite()) return;
    toggle(+cb.dataset.n, cb.dataset.tag, cb.checked);
    const ev = cb.closest(".ev");
    ev.classList.toggle("done", cb.checked);
    const grp = cb.closest(".grp");
    if (grp) {
      const a = grp.querySelectorAll(".ev").length, k = grp.querySelectorAll(".ev.done").length, gp = grp.querySelector(".gpg");
      gp.textContent = `${k}/${a}`;
      gp.classList.toggle("full", k === a);
    }
    const col = cb.closest(".col");
    const all = col.querySelectorAll(".ev").length;
    const done = col.querySelectorAll(".ev.done").length;
    const pg = col.querySelector(".pg");
    if (pg) {
      pg.textContent = `${done}/${all}`;
      pg.classList.toggle("full", done === all);
    }
  });
  $("#week").addEventListener("toggle", (e) => {
    const id = e.target.dataset && e.target.dataset.openId;
    if (!id) return;
    e.target.open ? openSet.add(id) : openSet.delete(id);
    localStorage.setItem(OPEN_KEY, JSON.stringify([...openSet]));
  }, true);
  $("#prev").addEventListener("click", () => goWeek(addDays(weekStart, -7)));
  $("#next").addEventListener("click", () => goWeek(addDays(weekStart, 7)));
  $("#today-btn").addEventListener("click", () => goWeek(new Date()));
  document.addEventListener("keydown", (e) => {
    if (e.target.closest("input, dialog") || e.metaKey || e.ctrlKey) return;
    if (e.key === "ArrowLeft" && !$("#prev").disabled) goWeek(addDays(weekStart, -7));
    if (e.key === "ArrowRight" && !$("#next").disabled) goWeek(addDays(weekStart, 7));
  });

  // ---------- 令牌（每个浏览器一次） ----------
  const dlg = $("#token-dialog");
  function openToken() {
    $("#token-repo").textContent = CFG.repo;
    $("#token-input").value = "";
    $("#token-msg").textContent = "";
    $("#token-clear").hidden = !token;
    dlg.showModal();
  }
  function syncTokenBtn() {
    const b = $("#token-btn");
    b.textContent = MOCK ? "测试模式" : token ? "已连接" : "连接 GitHub";
    b.classList.toggle("primary", !canWrite());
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
      await gh(`/contents/days/index.json?ref=${CFG.branch}`);   // 令牌本身能不能读这个仓库的文件
      localStorage.setItem(TOKEN_KEY, v);
      dlg.close();
      syncTokenBtn();
      await loadAll();
      render();
      setState("已连接，勾选会自动保存", "ok");
    } catch (e) {
      token = prev;
      msg.textContent =
        e.status === 401 ? "令牌无效，检查有没有复制完整。"
        : e.status === 404 ? `这个令牌没有选中 ${CFG.repo}：Repository access 选 Only select repositories → ${CFG.repo}。`
        : e.status === 403 ? `这个令牌不能写 ${CFG.repo}：Permissions 里 Contents 要选 Read and write。` : "连不上 GitHub，稍后再试。";
    }
  });
  $("#token-clear").addEventListener("click", () => {
    localStorage.removeItem(TOKEN_KEY);
    token = "";
    dlg.close();
    syncTokenBtn();
  });

  // ---------- 启动 ----------
  (async () => {
    syncTokenBtn();
    try {
      await loadAll();
    } catch (e) {
      return void ($("#week").innerHTML = `<p class="muted">读不到计划（${esc(e.message)}），刷新一下再试。</p>`);
    }
    const first = parseDate(index.days[0].date);
    const last = parseDate(index.days[index.days.length - 1].date);
    const now = new Date();
    goWeek(now < first ? first : now > last ? last : now);
    if (!canWrite()) setState("先点右上角「连接 GitHub」，勾选才会保存");
  })();
})();
