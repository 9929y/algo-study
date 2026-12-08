/* 算法学习计划 · 打卡页
 * 数据就是仓库里的 days/DNN.md：打勾、等级、笔记都改写这些文件，重排脚本照样能读。
 * 连上 GitHub（细粒度令牌，存在本机浏览器）后通过 API 读写；没连时只读 Pages 上的副本。
 */
(() => {
  "use strict";

  // ---------- 配置 ----------
  const host = location.hostname.match(/^([\w-]+)\.github\.io$/i);
  const firstSeg = location.pathname.split("/").filter(Boolean)[0];
  const CFG = {
    owner: host ? host[1] : "9929y",
    repo: host && firstSeg ? firstSeg : "algo-study",
    branch: "main",
  };
  const API = `https://api.github.com/repos/${CFG.owner}/${CFG.repo}`;
  const MOCK = new URLSearchParams(location.search).has("mock"); // 本地测试：写入只存在浏览器里
  const TOKEN_KEY = `algo-study:token:${CFG.owner}/${CFG.repo}`;
  const LEVEL_KINDS = "RDPAMIX";
  const LEVELS = {
    1: "L1 看讲解才懂",
    2: "L2 看提示做出",
    3: "L3 独立做出并能讲清",
    4: "L4 在陌生题里认出并做出",
  };
  const MARK = /^(\s*)- \[([ xX])\](.*?)<!-- (\w):([\w-]+) -->(.*)$/;

  let token = localStorage.getItem(TOKEN_KEY) || "";
  let index = null; // days/index.json
  let current = null; // 当前打开的天号
  const files = {}; // path -> {base, sha, ops:[], saving, timer}

  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const pad = (n) => String(n).padStart(2, "0");
  const dayPath = (n) => `days/D${pad(n)}.md`;
  const canWrite = () => MOCK || !!token;

  // ---------- 读写 ----------
  const b64enc = (str) => {
    const bytes = new TextEncoder().encode(str);
    let bin = "";
    for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    return btoa(bin);
  };
  const b64dec = (b) => new TextDecoder().decode(Uint8Array.from(atob(b.replace(/\s/g, "")), (c) => c.charCodeAt(0)));
  const encPath = (p) => p.split("/").map(encodeURIComponent).join("/");

  async function gh(path, opts = {}) {
    const r = await fetch(API + path, {
      cache: "no-store",
      ...opts,
      headers: {
        Accept: "application/vnd.github+json",
        Authorization: `Bearer ${token}`,
        "X-GitHub-Api-Version": "2022-11-28",
        ...(opts.headers || {}),
      },
    });
    if (!r.ok) {
      const err = new Error(`GitHub ${r.status}`);
      err.status = r.status;
      throw err;
    }
    return r.status === 204 ? null : r.json();
  }

  async function readFile(path) {
    if (MOCK) {
      const t = localStorage.getItem(`mock:${path}`);
      if (t != null) return { text: t, sha: "mock" };
    }
    if (token && !MOCK) {
      const j = await gh(`/contents/${encPath(path)}?ref=${CFG.branch}`);
      return { text: b64dec(j.content), sha: j.sha };
    }
    const r = await fetch(`${path}?t=${Date.now()}`, { cache: "no-store" });
    if (!r.ok) throw Object.assign(new Error(`读取 ${path} 失败`), { status: r.status });
    return { text: await r.text(), sha: null };
  }

  async function writeFile(path, text, sha, message) {
    if (MOCK) {
      localStorage.setItem(`mock:${path}`, text);
      return "mock";
    }
    const j = await gh(`/contents/${encPath(path)}`, {
      method: "PUT",
      body: JSON.stringify({ message, content: b64enc(text), sha, branch: CFG.branch }),
    });
    return j.content.sha;
  }

  // 文件状态：base 是最近一次读到/存好的内容，ops 是还没存上去的改动
  const textOf = (f) => f.ops.reduce((t, op) => op(t), f.base);

  async function loadFile(path) {
    const { text, sha } = await readFile(path);
    files[path] = { base: text, sha, ops: [], saving: false, timer: null };
    return files[path];
  }

  function apply(path, op, message) {
    const f = files[path];
    f.ops.push(op);
    f.message = message;
    setState("有改动未保存…");
    clearTimeout(f.timer);
    f.timer = setTimeout(() => save(path), 1200);
  }

  async function save(path, retried = false) {
    const f = files[path];
    if (f.saving) {
      f.again = true;
      return;
    }
    if (!f.ops.length) return;
    f.saving = true;
    const n = f.ops.length;
    const text = textOf(f);
    setState("保存中…");
    try {
      f.sha = await writeFile(path, text, f.sha, f.message || "打卡");
      f.base = text;
      f.ops.splice(0, n);
      setState(f.ops.length ? "有改动未保存…" : MOCK ? "已保存（测试模式，只存在浏览器里）" : "已保存到 GitHub", f.ops.length ? "" : "ok");
    } catch (e) {
      if ((e.status === 409 || e.status === 422) && !retried) {
        // 别的地方改过这个文件：取最新内容，把没存的改动重新套上去
        const fresh = await readFile(path);
        f.base = fresh.text;
        f.sha = fresh.sha;
        f.saving = false;
        return save(path, true);
      }
      setState(e.status === 401 || e.status === 403 ? "令牌无效或没有写权限" : "保存失败，稍后会重试", "error");
      f.saving = false;
      clearTimeout(f.timer);
      f.timer = setTimeout(() => save(path), 8000);
      return;
    }
    f.saving = false;
    if (f.again || f.ops.length) {
      f.again = false;
      save(path);
    }
  }

  async function flushAll() {
    for (const [path, f] of Object.entries(files)) {
      clearTimeout(f.timer);
      if (f.ops.length) await save(path);
    }
  }

  const pending = () => Object.values(files).some((f) => f.ops.length || f.saving);
  window.addEventListener("beforeunload", (e) => {
    if (pending()) {
      e.preventDefault();
      e.returnValue = "";
    }
  });

  function setState(msg, kind = "") {
    const el = $("#save-state");
    el.textContent = msg;
    el.dataset.kind = kind;
  }

  // ---------- 解析当天 markdown ----------
  function parseTaskLine(ln) {
    const m = ln.match(MARK);
    if (!m) return null;
    const [, indent, mark, body, kind, key, tail] = m;
    const lv = (body + " " + tail).match(/(?:^|\s)L([1-4])(?=\s|$)/);
    let level = lv ? +lv[1] : null;
    if (/✗/.test(body + tail)) level = 1;
    const clean = body.replace(/\s+(L[1-4]|✗)\s*$/, "").trim();
    return { indent, done: mark.toLowerCase() === "x", body: clean, kind, key, tail, level };
  }

  function parseDay(text) {
    const day = { title: "", est: "", sections: [], notes: {} };
    let sec = null;
    let note = null;
    let details = null;
    text.split("\n").forEach((ln) => {
      if (ln.startsWith("# ")) return void (day.title = ln.slice(2).trim());
      if (ln.startsWith("> ")) return void (day.est = ln.slice(2).trim());
      if (ln.startsWith("## ")) {
        sec = { title: ln.slice(3).trim(), blocks: [] };
        note = null;
        day.sections.push(sec);
        return;
      }
      if (!sec) return; // 顶部「做完一项把…」的说明，页面上用图例代替
      if (sec.title === "笔记") {
        const h = ln.match(/^### (\d+)\. (.*)$/);
        if (h) return void (note = day.notes[h[1]] = { title: h[2], fields: [] });
        if (!note) return;
        let f = ln.match(/^(\d)\. (.*?)(?: 答：(.*))?$/);
        if (f) return void note.fields.push({ label: f[2], value: unwrap(f[3] || "") });
        f = ln.match(/^- (.*?：)(.*)$/);
        if (f) note.fields.push({ label: f[1].replace(/：$/, ""), value: unwrap(f[2]) });
        return;
      }
      if (ln.startsWith("<details>")) {
        const s = ln.match(/<summary>(.*?)<\/summary>/);
        details = { type: "details", summary: s ? s[1] : "看答案", items: [] };
        sec.blocks.push(details);
        return;
      }
      if (ln.startsWith("</details>")) return void (details = null);
      const t = parseTaskLine(ln);
      if (t) return void sec.blocks.push({ type: "task", ...t });
      if (ln.startsWith("- ") || ln === "-") {
        const item = ln.slice(2);
        if (details) return void details.items.push(item);
        const last = sec.blocks[sec.blocks.length - 1];
        if (last && last.type === "list") last.items.push(item);
        else sec.blocks.push({ type: "list", items: [item] });
        return;
      }
      if (ln.trim() && !ln.startsWith("<")) sec.blocks.push({ type: "p", text: ln.trim() });
    });
    return day;
  }

  // 笔记写进 md 时一行一条，换行存成 <br>
  const wrap = (s) => s.trim().replace(/\r?\n/g, "<br>");
  const unwrap = (s) => s.replace(/<br>/g, "\n");

  // ---------- 改写 markdown 的操作 ----------
  const opTask = (kind, key, done, level) => (text) =>
    text
      .split("\n")
      .map((ln) => {
        const t = parseTaskLine(ln);
        if (!t || t.kind !== kind || t.key !== key) return ln;
        return `${t.indent}- [${done ? "x" : " "}] ${t.body}${level ? ` L${level}` : ""} <!-- ${kind}:${key} -->${t.tail}`;
      })
      .join("\n");

  const opNote = (pid, idx, value) => (text) => {
    const lines = text.split("\n");
    let inNotes = false;
    let inPid = false;
    let k = -1;
    for (let i = 0; i < lines.length; i++) {
      const ln = lines[i];
      if (ln.startsWith("## ")) inNotes = ln.slice(3).trim() === "笔记";
      if (!inNotes) continue;
      const h = ln.match(/^### (\d+)\. /);
      if (h) {
        inPid = h[1] === pid;
        k = -1;
        continue;
      }
      if (!inPid) continue;
      let m = ln.match(/^(\d\. .*?)(?: 答：.*)?$/);
      if (m && /^\d\. /.test(ln)) {
        if (++k === idx) lines[i] = value ? `${m[1]} 答：${wrap(value)}` : m[1];
        continue;
      }
      m = ln.match(/^(- .*?：)(.*)$/);
      if (m && ++k === idx) lines[i] = `${m[1]}${wrap(value)}`;
    }
    return lines.join("\n");
  };

  const opStuck = (value) => (text) => {
    const lines = text.split("\n");
    const start = lines.findIndex((l) => l.trim() === "## 今天的卡点");
    if (start < 0) return text;
    let end = lines.findIndex((l, i) => i > start && l.startsWith("## "));
    if (end < 0) end = lines.length;
    const body = lines.slice(start + 1, end).filter((l) => !(l.startsWith("- ") || l === "-"));
    while (body.length && body[body.length - 1].trim() === "") body.pop();
    const items = value.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
    const out = [...body, "", ...(items.length ? items.map((s) => `- ${s}`) : ["- "]), ""];
    return [...lines.slice(0, start + 1), ...out, ...lines.slice(end)].join("\n");
  };

  // ---------- 渲染 ----------
  function resolveHref(href) {
    if (/^https?:/.test(href)) return href;
    const url = new URL(href, new URL("days/", location.href));
    const rel = url.pathname.split(`/${CFG.repo}/`).pop().replace(/^\//, "");
    if (/^notes\/.*\.md$/.test(decodeURIComponent(rel))) {
      return `https://github.com/${CFG.owner}/${CFG.repo}/edit/${CFG.branch}/${rel}`;
    }
    return url.href;
  }

  function inline(md) {
    let s = esc(md);
    s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, t, h) => `<a href="${esc(resolveHref(h.replace(/&amp;/g, "&")))}" target="_blank" rel="noopener">${t}</a>`);
    s = s.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
    return s;
  }

  const noteLabel = (filled, isOpen) => (isOpen ? "收起笔记" : filled ? "看笔记" : "写笔记");

  const CHECK_SVG = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.5l3 3 6-7"/></svg>';

  function taskHTML(t, day) {
    const parts = t.body.split(" · ");
    const links = [];
    const meta = [];
    let name = "";
    for (const p of parts) {
      const lk = p.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
      if (lk) links.push(lk);
      else if (!name) name = p;
      else meta.push(p);
    }
    const id = `t-${t.kind}-${t.key}`;
    const ro = canWrite() ? "" : "disabled";
    const chips = meta
      .map((m) => {
        const cls = m === "简单" ? "easy" : m === "中等" ? "medium" : m === "困难" ? "hard" : "";
        return `<span class="chip ${cls}">${inline(m)}</span>`;
      })
      .join("");
    const note = day.notes[t.key] && "DPA".includes(t.kind) ? day.notes[t.key] : null;
    const linkHTML =
      links.map(([, txt, href]) => `<a href="${esc(resolveHref(href))}" target="_blank" rel="noopener">${esc(txt)}</a>`).join("") +
      (note ? `<button type="button" class="note-toggle" aria-expanded="false" aria-controls="${id}-note">${noteLabel(note.fields.some((f) => f.value.trim()), false)}</button>` : "");
    const levels = LEVEL_KINDS.includes(t.kind)
      ? `<div class="levels" role="group" aria-label="掌握等级">${[1, 2, 3, 4]
          .map((l) => `<button type="button" data-l="${l}" aria-pressed="${t.level === l}" title="${LEVELS[l]}" ${ro}>L${l}</button>`)
          .join("")}</div>`
      : "";
    const noteHTML = note
      ? `<div class="note" id="${id}-note">${note.fields
          .map(
            (f, i) =>
              `<label for="${id}-f${i}">${esc(f.label)}</label><textarea id="${id}-f${i}" data-i="${i}" rows="1" ${canWrite() ? "" : "readonly"}>${esc(f.value)}</textarea>`
          )
          .join("")}</div>`
      : "";
    return `<li class="task${t.done ? " done" : ""}" data-kind="${t.kind}" data-key="${esc(t.key)}" data-level="${t.level || ""}">
      <div class="task-row">
        <label class="check"><input type="checkbox" id="${id}" ${t.done ? "checked" : ""} ${ro} aria-label="完成：${esc(name.replace(/\[([^\]]+)\]\([^)]+\)/g, "$1"))}"><span class="box">${CHECK_SVG}</span></label>
        <div class="task-main">
          <div class="task-name">${inline(name)}</div>
          ${chips ? `<div class="task-meta">${chips}</div>` : ""}
          ${linkHTML ? `<div class="task-links">${linkHTML}</div>` : ""}
        </div>
        ${levels}
      </div>
      ${noteHTML}
    </li>`;
  }

  function sectionHTML(sec, day) {
    if (sec.title === "笔记") return ""; // 笔记挂在每道题下面
    if (sec.title === "今天的卡点") {
      const intro = sec.blocks.filter((b) => b.type === "p").map((b) => `<p class="sec-intro">${inline(b.text)}</p>`).join("");
      const val = sec.blocks
        .filter((b) => b.type === "list")
        .flatMap((b) => b.items)
        .map((s) => s.trim())
        .filter(Boolean)
        .join("\n");
      return `<section class="sec stuck"><h2>今天的卡点</h2>${intro}
        <label class="visually-hidden" for="stuck">今天的卡点</label>
        <textarea id="stuck" placeholder="一行写一个卡点" ${canWrite() ? "" : "readonly"}>${esc(val)}</textarea></section>`;
    }
    const tasks = sec.blocks.filter((b) => b.type === "task");
    const doneN = tasks.filter((t) => t.done).length;
    let html = `<section class="sec"><h2>${esc(sec.title)}${tasks.length ? `<span class="count" data-count>${doneN}/${tasks.length}</span>` : ""}</h2>`;
    let open = false;
    const close = () => {
      if (open) html += "</ol>";
      open = false;
    };
    for (const b of sec.blocks) {
      if (b.type === "task") {
        if (!open) html += '<ol class="tasks">';
        open = true;
        html += taskHTML(b, day);
        continue;
      }
      close();
      if (b.type === "p") {
        const lead = /^\*\*.+\*\*/.test(b.text);
        html += `<p class="${lead ? "lead" : "sec-intro"}">${inline(b.text)}</p>`;
      } else if (b.type === "list") {
        html += `<ul class="qs">${b.items.map((i) => `<li>${inline(i)}</li>`).join("")}</ul>`;
      } else if (b.type === "details") {
        html += `<details class="reveal"><summary>${inline(b.summary)}</summary><ul>${b.items.map((i) => `<li>${inline(i)}</li>`).join("")}</ul></details>`;
      }
    }
    close();
    return html + "</section>";
  }

  function render(n, text) {
    const day = parseDay(text);
    const info = index.days.find((d) => d.n === n);
    const isToday = n === index.today;
    const kicker = isToday ? "今天" : n < index.today ? "已经过去的一天" : "还没到";
    const notice = canWrite()
      ? ""
      : `<div class="notice"><p>现在是只读模式。连接 GitHub 之后，勾选、等级和笔记会直接存回仓库。</p><button class="btn" type="button" data-open-token>连接 GitHub</button></div>`;
    const end =
      isToday && canWrite()
        ? `<div class="end"><p>做完今天的内容，或者今天到此为止，就点<b>结束今天</b>。没做完的会顺延，复习按你标的等级重新排。</p><button class="btn primary" type="button" id="end-btn">结束今天</button></div>`
        : "";
    $("#main").innerHTML = `<article class="day">
      <header class="day-head">
        <p class="day-kicker">第 ${n} 天 · ${kicker}</p>
        <h1>${esc((day.title || info?.title || "").replace(/^第 \d+ 天 · /, ""))}</h1>
        <p class="day-est">${inline(day.est)}</p>
        <div class="progress"><div class="progress-track"><div class="progress-fill" id="pfill"></div></div><span id="ptext"></span></div>
      </header>
      ${notice}
      <ul class="legend">${Object.values(LEVELS)
        .map((s) => `<li><b>${s.slice(0, 2)}</b>${s.slice(3)}</li>`)
        .join("")}<li>做题和复习完成后点等级，会顺便打勾</li></ul>
      ${day.sections.map((s) => sectionHTML(s, day)).join("")}
      ${end}
    </article>`;
    updateProgress();
    $("#bar-label").textContent = `第 ${n} 天`;
    $("#prev").disabled = n <= 1;
    $("#next").disabled = n >= index.days[index.days.length - 1].n;
    document.title = `第 ${n} 天 · 算法学习计划`;
  }

  function updateProgress() {
    const all = [...document.querySelectorAll(".task")];
    const done = all.filter((t) => t.classList.contains("done"));
    const pct = all.length ? Math.round((done.length / all.length) * 100) : 0;
    const left = all
      .filter((t) => !t.classList.contains("done"))
      .reduce((s, t) => s + (+(t.textContent.match(/约 (\d+) 分钟/) || [0, 0])[1]), 0);
    $("#pfill").style.width = `${pct}%`;
    $("#ptext").textContent = all.length ? `${done.length}/${all.length} 项${left ? ` · 还剩约 ${fmt(left)}` : ""}` : "";
    document.querySelectorAll(".sec").forEach((sec) => {
      const c = sec.querySelector("[data-count]");
      if (!c) return;
      const ts = sec.querySelectorAll(".task");
      c.textContent = `${sec.querySelectorAll(".task.done").length}/${ts.length}`;
    });
    const dot = document.querySelector(`.rail a[data-n="${current}"] .dot`);
    if (dot && current !== index.today) dot.className = `dot ${pct === 100 ? "done" : pct ? "part" : ""}`;
  }

  const fmt = (m) => (m >= 60 ? `${Math.floor(m / 60)} 小时${m % 60 ? ` ${m % 60} 分` : ""}` : `${m} 分钟`);

  function renderRail() {
    const html = [];
    index.days.forEach((d) => {
      if ((d.n - 1) % 7 === 0) html.push(`<li class="week" aria-hidden="true">第 ${Math.floor((d.n - 1) / 7) + 1} 周</li>`);
      const st = d.n === index.today ? "today" : d.status === "✅" ? "done" : d.status ? "part" : "";
      const label = d.n === index.today ? "（今天）" : d.status === "✅" ? "（已完成）" : d.status ? "（部分完成）" : "";
      html.push(
        `<li><a href="#d${d.n}" data-n="${d.n}"><span class="n">第 ${d.n} 天</span><span class="t">${esc(d.title)}</span><span class="dot ${st}" aria-label="${label}"></span></a></li>`
      );
    });
    $("#day-list").innerHTML = html.join("");
  }

  async function open(n) {
    n = Math.max(1, Math.min(n, index.days[index.days.length - 1].n));
    current = n;
    document.querySelectorAll(".rail a[aria-current]").forEach((a) => a.removeAttribute("aria-current"));
    const cur = document.querySelector(`.rail a[data-n="${n}"]`);
    if (cur) {
      cur.setAttribute("aria-current", "page");
      cur.scrollIntoView({ block: "nearest" });
    }
    const path = dayPath(n);
    try {
      // 有没存上的改动就用内存里的；否则每次重新读，拿到最新内容
      const busy = files[path] && (files[path].ops.length || files[path].saving);
      const f = busy ? files[path] : await loadFile(path);
      render(n, textOf(f));
    } catch (e) {
      $("#main").innerHTML = `<p class="empty">读不到第 ${n} 天的文件（${esc(e.message)}）。</p>`;
    }
    if (location.hash !== `#d${n}`) history.replaceState(null, "", `#d${n}`);
    closeRail();
    $("#main").focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  }

  // ---------- 交互 ----------
  function taskChange(li, done, level) {
    const path = dayPath(current);
    li.classList.toggle("done", done);
    li.querySelector('input[type="checkbox"]').checked = done;
    li.dataset.level = level || "";
    li.querySelectorAll(".levels button").forEach((b) => b.setAttribute("aria-pressed", String(+b.dataset.l === level)));
    apply(path, opTask(li.dataset.kind, li.dataset.key, done, level), `第 ${current} 天打卡`);
    updateProgress();
  }

  $("#main").addEventListener("change", (e) => {
    const cb = e.target.closest('.check input[type="checkbox"]');
    if (cb) {
      const li = cb.closest(".task");
      const level = cb.checked ? +li.dataset.level || null : null;
      return taskChange(li, cb.checked, level);
    }
    const ta = e.target.closest(".note textarea");
    if (ta) {
      const li = ta.closest(".task");
      return apply(dayPath(current), opNote(li.dataset.key, +ta.dataset.i, ta.value), `第 ${current} 天笔记`);
    }
    if (e.target.id === "stuck") apply(dayPath(current), opStuck(e.target.value), `第 ${current} 天卡点`);
  });

  $("#main").addEventListener("click", (e) => {
    const lb = e.target.closest(".levels button");
    if (lb) {
      const li = lb.closest(".task");
      const l = +lb.dataset.l;
      const same = +li.dataset.level === l;
      return taskChange(li, same ? li.classList.contains("done") : true, same ? null : l);
    }
    const nt = e.target.closest(".note-toggle");
    if (nt) {
      const li = nt.closest(".task");
      const isOpen = li.classList.toggle("open");
      nt.setAttribute("aria-expanded", String(isOpen));
      nt.textContent = noteLabel([...li.querySelectorAll(".note textarea")].some((t) => t.value.trim()), isOpen);
      if (isOpen) li.querySelector(".note textarea")?.focus();
      return;
    }
    if (e.target.closest("[data-open-token]")) return openToken();
    if (e.target.id === "end-btn") return openEnd();
  });

  $("#prev").addEventListener("click", () => open(current - 1));
  $("#next").addEventListener("click", () => open(current + 1));
  $("#day-list").addEventListener("click", (e) => {
    const a = e.target.closest("a[data-n]");
    if (!a) return;
    e.preventDefault();
    open(+a.dataset.n);
  });
  window.addEventListener("hashchange", () => {
    const m = location.hash.match(/^#d(\d+)$/);
    if (m && +m[1] !== current) open(+m[1]);
  });
  document.addEventListener("keydown", (e) => {
    if (e.target.closest("input, textarea, dialog") || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === "ArrowLeft" && current > 1) open(current - 1);
    if (e.key === "ArrowRight") open(current + 1);
  });

  // 窄屏抽屉
  const rail = $("#rail");
  const scrim = $("#scrim");
  const toggle = $(".rail-toggle");
  function closeRail() {
    rail.classList.remove("open");
    scrim.hidden = true;
    toggle.setAttribute("aria-expanded", "false");
  }
  toggle.addEventListener("click", () => {
    const o = rail.classList.toggle("open");
    scrim.hidden = !o;
    toggle.setAttribute("aria-expanded", String(o));
  });
  scrim.addEventListener("click", closeRail);
  document.addEventListener("keydown", (e) => e.key === "Escape" && closeRail());

  // ---------- 令牌 ----------
  const tokenDialog = $("#token-dialog");
  function openToken() {
    $("#token-repo").textContent = CFG.repo;
    $("#token-input").value = "";
    $("#token-msg").textContent = "";
    $("#token-clear").hidden = !token;
    tokenDialog.showModal();
  }
  function syncTokenBtn() {
    $("#token-btn").textContent = MOCK ? "测试模式" : token ? "已连接 GitHub" : "连接 GitHub";
    if (!canWrite()) setState("只读", "");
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
      tokenDialog.close();
      syncTokenBtn();
      setState("已连接", "ok");
      for (const k of Object.keys(files)) delete files[k];
      open(current || index.today);
    } catch (e) {
      token = prev;
      msg.textContent =
        e.status === 401 ? "令牌无效，检查一下有没有复制完整。" : e.status === 403 || e.status === 404 ? `这个令牌没有 ${CFG.repo} 的写权限。` : "连不上 GitHub，稍后再试。";
    }
  });
  $("#token-clear").addEventListener("click", () => {
    localStorage.removeItem(TOKEN_KEY);
    token = "";
    tokenDialog.close();
    syncTokenBtn();
    open(current || index.today);
  });

  // ---------- 结束今天：触发云端重排 ----------
  const endDialog = $("#end-dialog");
  function openEnd() {
    const undone = document.querySelectorAll(".task:not(.done)").length;
    $("#end-text").textContent = undone
      ? `还有 ${undone} 项没打勾。结束后它们会顺延到后面的天，复习按你标的等级重新排，整个过程大约 1 分钟。`
      : "今天的内容都做完了。结束后会按你标的等级重新排后面的复习，大约 1 分钟。";
    endDialog.showModal();
  }
  endDialog.addEventListener("close", async () => {
    if (endDialog.returnValue !== "ok") return;
    const n = index.today;
    const btn = $("#end-btn");
    if (btn) btn.disabled = true;
    try {
      await flushAll();
      if (pending()) throw new Error("还有改动没存上");
      setState("正在重排…");
      if (!MOCK) {
        const since = new Date(Date.now() - 5000).toISOString();
        await gh("/actions/workflows/replan.yml/dispatches", {
          method: "POST",
          body: JSON.stringify({ ref: CFG.branch, inputs: { today: String(n + 1) } }),
        });
        await waitRun(since);
      }
      await loadIndex();
      for (const k of Object.keys(files)) delete files[k];
      renderRail();
      setState(`已重排，现在是第 ${index.today} 天`, "ok");
      open(index.today);
    } catch (e) {
      setState(e.message || "重排失败", "error");
      if (btn) btn.disabled = false;
    }
  });

  async function waitRun(since) {
    for (let i = 0; i < 60; i++) {
      await new Promise((r) => setTimeout(r, 5000));
      const j = await gh(`/actions/workflows/replan.yml/runs?event=workflow_dispatch&per_page=1&created=>=${since}`);
      const run = j.workflow_runs && j.workflow_runs[0];
      if (run && run.status === "completed") {
        if (run.conclusion !== "success") throw new Error("重排失败，去仓库的 Actions 页看原因");
        return;
      }
    }
    throw new Error("重排超时，过几分钟刷新页面看看");
  }

  // ---------- 启动 ----------
  async function loadIndex() {
    const { text } = await readFile("days/index.json");
    index = JSON.parse(text);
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
      } else {
        $("#main").innerHTML = `<p class="empty">读不到计划（${esc(e.message)}）。</p>`;
        return;
      }
    }
    renderRail();
    const m = location.hash.match(/^#d(\d+)$/);
    open(m ? +m[1] : index.today);
  })();
})();
