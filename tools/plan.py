"""按教案实际内容和每天 6 小时，排出每天的学习文件、总表和复习表。

第一次生成：
    python3 tools/plan.py

学到一半想按实际进度重排（比如今天要做第 9 天）：
    python3 tools/plan.py --today 9
第 1–8 天的文件保持原样，脚本读里面的勾选和 ✗，把没做完的内容和复习重新排进第 9 天以后。
"""
import argparse
import glob
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from units import KNOWN, UNITS  # noqa: E402

# ---------- 时间模型（分钟）----------
DAY_BUDGET = 360            # 每天 6 小时
LEARN_CAP = 180             # 一天新学内容（教案 + 视频）最多 3 小时，学太多当天记不住
NEW_CAP = 7                 # 一天热题新题最多 7 道
REVIEW_CAP = 150            # 一天复习最多 2.5 小时，超出的顺延一天
READ_SPEED = 180            # 教案正文每分钟读 180 字（边读边手算）
CODE_MIN = 0.5              # 每行代码 0.5 分钟（读懂并跟一遍）
TRACE_MIN = 10              # 每节额外 10 分钟：手算原例 + 合上教案默写模板
VIDEO_MIN = 30              # 每集视频按 30 分钟估（含暂停）
SKILL_MIN = 5               # 每集的每张方法卡片再加 5 分钟
SOLVE = {"简单": 30, "中等": 45, "困难": 70}     # 新题：尝试 + 提示/题解 + 通过后空白重写
REVIEW = {"简单": 12, "中等": 18, "困难": 28}    # 复习：空白重写
REVIEW_DECAY = [1, 1, 0.7, 0.5, 0.5]           # 越往后越熟，第 3 轮按 70%，第 4、5 轮按一半
NOTE_MIN = 5                # 每道新题整理 5 分钟（一句话关键 + 改一个条件）
MIXED_MIN = 25              # 混合练习每道 25 分钟（先判断方法再写）
MIXED_N = 6
MOCK_MIN = 45               # 模拟面试每题限时 45 分钟
GAPS = [1, 2, 4, 7, 16]     # 相邻两次复习间隔：第 1、3、7、14、30 天
EXTRA_GAPS = [3, 11]        # 加练题只复习两次：第 3、14 天
TAIL_DAYS = 10              # 新内容学完后再留 10 天巩固（复习 + 混合 + 模拟面试）

LOCAL = "http://127.0.0.1:8100/problems/"
LESSON = "../lessons/算法知识.html"


def r5(x):
    return int(math.ceil(x / 5.0) * 5)


def fmt(m):
    h, mm = divmod(int(m), 60)
    return f"{h} 小时 {mm} 分" if h and mm else (f"{h} 小时" if h else f"{mm} 分钟")


# ---------- 数据 ----------
SRC = json.load(open(os.path.join(ROOT, "data", "source.json"), encoding="utf-8"))
LC = {int(k): v for k, v in SRC["localcode"].items()}
EX = {e["id"]: e for e in SRC["exercises"]}
EPI = {e["number"]: e for e in SRC["course"]["episodes"]}
HOT = {e["id"] for e in SRC["exercises"] if "hot" in e["plans"]}


def lesson_key(item):
    return item["anchor"] + ("-" + "-".join(item["exclude"]) if item.get("exclude") else "")


def lesson_min(item):
    m = SRC["lessons"][lesson_key(item)]
    return r5(m["chars"] / READ_SPEED + m["code"] * CODE_MIN + TRACE_MIN)


def lesson_title(item):
    t = SRC["lessons"][lesson_key(item)]["title"]
    t = re.sub(r"（[A-Za-z].*?）$", "", t)
    if item.get("exclude"):
        t += "（本单元用到的前几节）"
    return t


def episode_min(n):
    return VIDEO_MIN + SKILL_MIN * len(EPI[n].get("skills", []))


def diff(pid):
    return LC[pid]["difficulty"]


def ptitle(pid):
    return f"{pid}. {LC[pid]['title']}"


# ---------- 学习流：教案 → 视频 → 热题，按单元顺序 ----------
def build_stream():
    stream = []
    for ui, u in enumerate(UNITS):
        for it in u["lessons"]:
            stream.append({"kind": "L", "key": lesson_key(it), "unit": ui, "min": lesson_min(it), "item": it})
        for n in u["episodes"]:
            stream.append({"kind": "E", "key": str(n), "unit": ui, "min": episode_min(n)})
        for pid in u["hot"]:
            stream.append({"kind": "P", "key": str(pid), "unit": ui, "min": SOLVE[diff(pid)] + NOTE_MIN})
    return stream


def extra_pool():
    """加练候选：已学单元那几集的例题/作业，以及面试经典 150 里知识点都学过的题。"""
    pool = []
    seen = set(HOT)
    for ui, u in enumerate(UNITS):
        for n in u["episodes"]:
            e = EPI[n]
            for pid in e["examples"] + [h["id"] for h in e["homework"]]:
                if isinstance(pid, int) and pid in LC and pid not in seen:
                    seen.add(pid)
                    pool.append({"pid": pid, "unit": ui, "need": None, "src": f"第 {n} 集"})
    for e in SRC["exercises"]:
        pid = e["id"]
        if "interview" in e["plans"] and pid in LC and pid not in seen:
            seen.add(pid)
            pool.append({"pid": pid, "unit": None, "need": set(e["topics"]), "src": "面试经典 150"})
    return pool


# ---------- 读回已完成的天（--today 重排时用）----------
MARK = re.compile(r"^\s*- \[([ xX])\](.*?)<!-- (\w):([\w\-]+) -->\s*(✗|x)?", re.M)


def read_frozen(upto):
    """读第 1..upto 天的文件，返回每天的完成情况。"""
    days = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "days", "D*.md"))):
        d = int(re.search(r"D(\d+)", path).group(1))
        if d > upto:
            continue
        rows = []
        for m in MARK.finditer(open(path, encoding="utf-8").read()):
            done = m.group(1).lower() == "x"
            failed = "✗" in m.group(2) or m.group(5) == "✗"
            rows.append((m.group(3), m.group(4), done, failed))
        days[d] = rows
    return days


# ---------- 排程 ----------
class Planner:
    def __init__(self):
        self.stream = build_stream()
        self.pool = extra_pool()
        self.learned = set(KNOWN)
        self.units_done = set()
        self.done_items = set()          # (kind, key)
        self.rev = {}                    # pid -> {"next": day, "r": round_idx, "extra": bool}
        self.last_seen = {}              # pid -> day
        self.first_day = {}              # pid -> day first solved
        self.unit_of = {}                # pid -> unit index
        self.carry = []                  # 顺延的复习 pid
        self.days = []

    # 状态更新
    def solved(self, pid, d, extra=False):
        gaps = EXTRA_GAPS if extra else GAPS
        self.rev[pid] = {"next": d + gaps[0], "r": 0, "extra": extra}
        self.first_day.setdefault(pid, d)
        self.last_seen[pid] = d

    def reviewed(self, pid, d, ok):
        st = self.rev[pid]
        gaps = EXTRA_GAPS if st["extra"] else GAPS
        if ok:
            st["r"] += 1
            st["next"] = d + gaps[st["r"]] if st["r"] < len(gaps) else None
        else:
            st["r"] = 0
            st["next"] = d + 1
        self.last_seen[pid] = d

    def mark_stream_done(self, kind, key):
        self.done_items.add((kind, key))
        for s in self.stream:
            if s["kind"] == kind and s["key"] == key:
                self.stream.remove(s)
                break
        self._update_units()

    def _update_units(self):
        remaining = {s["unit"] for s in self.stream if s["kind"] in "LE"}
        for ui, u in enumerate(UNITS):
            if ui not in remaining and ui not in self.units_done:
                started = any((k, x) in self.done_items for k, x in
                              [("L", lesson_key(i)) for i in u["lessons"]] + [("E", str(n)) for n in u["episodes"]])
                if started or (not u["lessons"] and not u["episodes"]):
                    self.units_done.add(ui)
                    self.learned |= set(u["teaches"])

    def due(self, d):
        out = [p for p, st in self.rev.items() if st["next"] is not None and st["next"] <= d]
        return sorted(set(out), key=lambda p: (self.rev[p]["next"], self.rev[p]["r"]))

    # 一天
    def plan_day(self, d):
        weekly = d % 7 == 0
        finished = not self.stream
        day = {"n": d, "reviews": [], "learn": [], "new": [], "extras": [], "mixed": [], "mock": [], "weekly": weekly}
        used = 0

        cap = REVIEW_CAP + (60 if weekly or finished else 0)
        for pid in self.due(d):
            r = min(self.rev[pid]["r"], len(REVIEW_DECAY) - 1)
            t = r5(REVIEW[diff(pid)] * REVIEW_DECAY[r]) if not self.rev[pid]["extra"] else REVIEW[diff(pid)]
            if used + t > cap:
                break                     # 超出的仍是到期状态，明天自动排在最前
            day["reviews"].append({"pid": pid, "round": self.rev[pid]["r"] + 1, "extra": self.rev[pid]["extra"], "min": t})
            used += t
        for r in day["reviews"]:
            self.reviewed(r["pid"], d, True)

        if weekly or finished:
            used = self._consolidate(day, d, used, mock=finished and d % 2 == 0)
        else:
            used = self._learn(day, d, used)
        used = self._fill_extras(day, d, used)
        day["used"] = used
        self.days.append(day)

    def _learn(self, day, d, used):
        learn_min, new_n = 0, 0
        while self.stream:
            s = self.stream[0]
            if s["kind"] in "LE":
                if learn_min + s["min"] > LEARN_CAP and learn_min > 0:
                    break
            elif new_n >= NEW_CAP:
                break
            if used + s["min"] > DAY_BUDGET:
                break
            self.stream.pop(0)
            self.done_items.add((s["kind"], s["key"]))
            used += s["min"]
            if s["kind"] in "LE":
                learn_min += s["min"]
                day["learn"].append(s)
            else:
                new_n += 1
                pid = int(s["key"])
                self.unit_of[pid] = s["unit"]
                day["new"].append(s)
                self.solved(pid, d)
            self._update_units()
        return used

    def _consolidate(self, day, d, used, mock):
        done = [p for p in self.first_day if p in HOT and p not in {r["pid"] for r in day["reviews"]}]
        done.sort(key=lambda p: (self.last_seen.get(p, 0), p))
        if mock:
            meds = [p for p in done if diff(p) == "中等"]
            hards = [p for p in done if diff(p) == "困难"]
            for p in (meds[:1] + hards[:1]):
                day["mock"].append({"pid": p, "min": MOCK_MIN})
                used += MOCK_MIN
                self.last_seen[p] = d
            used += 15
            done = [p for p in done if p not in {m["pid"] for m in day["mock"]}]
        picked, units = [], set()
        for p in done:
            u = self.unit_of.get(p)
            if u in units and len(units) < len(set(self.unit_of.values())):
                continue
            if used + MIXED_MIN > DAY_BUDGET or len(picked) >= MIXED_N:
                break
            picked.append(p)
            units.add(u)
            used += MIXED_MIN
        for p in picked:
            self.last_seen[p] = d
            day["mixed"].append({"pid": p, "min": MIXED_MIN})
        return used

    def _fill_extras(self, day, d, used):
        recent = set()
        for ui in sorted(self.units_done, reverse=True)[:3]:
            recent |= set(UNITS[ui]["teaches"])
        cands = []
        for c in self.pool:
            if c["unit"] is not None:
                ok = c["unit"] in self.units_done
                score = (0, -c["unit"])
            else:
                ok = c["need"] <= self.learned
                score = (1, -len(c["need"] & recent))
            if ok:
                cands.append((score, c))
        cands.sort(key=lambda x: (x[0], {"简单": 0, "中等": 1, "困难": 2}[diff(x[1]["pid"])]))
        for _, c in cands:
            t = SOLVE[diff(c["pid"])] + NOTE_MIN
            if used + t > DAY_BUDGET:
                continue
            if DAY_BUDGET - used < 30:
                break
            self.pool.remove(c)
            day["extras"].append({"pid": c["pid"], "src": c["src"], "min": t})
            used += t
            self.solved(c["pid"], d, extra=True)
        return used

    def run(self, today=1, frozen=None):
        frozen = frozen or {}
        for d in range(1, today):
            rows = frozen.get(d, [])
            for kind, key, done, failed in rows:
                if kind in "LEP" and done:
                    self.mark_stream_done(kind, key)
                    if kind == "P":
                        pid = int(key)
                        self.unit_of[pid] = next(i for i, u in enumerate(UNITS) if pid in u["hot"])
                        self.solved(pid, d)
                elif kind == "X" and done:
                    self.pool = [c for c in self.pool if c["pid"] != int(key)]
                    self.solved(int(key), d, extra=True)
                elif kind == "R":
                    pid = int(key.split("-")[0])
                    if pid in self.rev and (done or failed):
                        self.reviewed(pid, d, ok=done and not failed)
                elif kind in "MI" and done:
                    self.last_seen[int(key)] = d
        d = today
        end = None
        while True:
            self.plan_day(d)
            if not self.stream and end is None:
                end = d + TAIL_DAYS
            if end is not None and d >= end:
                break
            d += 1
            if d > 120:
                sys.exit("排程超过 120 天，检查时间参数")
        return self.days


# ---------- 输出 ----------
def unit_names(day):
    names = []
    for s in day["learn"] + day["new"]:
        n = UNITS[s["unit"]]["name"]
        if n not in names:
            names.append(n)
    return names


def day_title(day):
    if day["mock"]:
        return "模拟面试 + 复习 + 混合练习"
    if day["weekly"] or (not day["learn"] and not day["new"] and day["mixed"]):
        return "复习 + 混合练习"
    names = unit_names(day)
    return "、".join(names) if names else "复习 + 加练"


def write_day(day):
    d = day["n"]
    L = [f"# 第 {d} 天 · {day_title(day)}", ""]
    parts = []
    rv = sum(r["min"] for r in day["reviews"])
    ln = sum(s["min"] for s in day["learn"])
    nw = sum(s["min"] for s in day["new"])
    ex = sum(s["min"] for s in day["extras"])
    mx = sum(s["min"] for s in day["mixed"]) + sum(s["min"] for s in day["mock"]) + (15 if day["mock"] else 0)
    for label, m in [("复习", rv), ("学习", ln), ("新题", nw), ("模拟与混合", mx), ("加练", ex)]:
        if m:
            parts.append(f"{label} {fmt(m)}")
    L += [f"> 预计 **{fmt(day['used'])}**：" + " · ".join(parts), ""]
    L += ["做完一项把 `[ ]` 改成 `[x]`。复习没写出来，就在那一行末尾加 ✗。", ""]

    if day["reviews"]:
        L += [f"## 复习（{fmt(rv)}）", "", "打开题目，清空代码，不看题解和教案，从头写到通过。", ""]
        for r in day["reviews"]:
            tag = "加练题" if r["extra"] else f"第 {r['round']} 轮"
            L.append(f"- [ ] {ptitle(r['pid'])} · {tag} · 约 {r['min']} 分钟 · [去写]({LOCAL}{LC[r['pid']]['slug']})"
                     f" <!-- R:{r['pid']}-{r['round']} -->")
        L.append("")

    if day["learn"]:
        L += [f"## 学习（{fmt(ln)}）", "", "读完一节，拿纸手算一遍原例，再合上教案默写模板。", ""]
        for s in day["learn"]:
            if s["kind"] == "L":
                it = s["item"]
                L.append(f"- [ ] 教案「{lesson_title(it)}」 · 约 {s['min']} 分钟 · [打开]({LESSON}#{it['anchor']})"
                         f" <!-- L:{s['key']} -->")
            else:
                e = EPI[int(s["key"])]
                L.append(f"- [ ] 视频 {e['videoTitle']} · 约 {s['min']} 分钟 · [B 站]({e['video']}) · "
                         f"[教案里的这一集]({LESSON}#course-lesson-{int(s['key']):02d}) <!-- E:{s['key']} -->")
        L.append("")

    if day["new"]:
        L += [f"## 新题（{fmt(nw)}）", "",
              "先自己想 15 分钟，没思路看教案练习题里的「再想一步」，再不行看参考思路。通过后清空代码再写一遍。", ""]
        for s in day["new"]:
            pid = int(s["key"])
            ex_link = f" · [教案练习]({LESSON}#{EX[pid]['anchor']})" if pid in EX else ""
            L.append(f"- [ ] {ptitle(pid)} · {diff(pid)} · 约 {s['min']} 分钟 · [去做]({LOCAL}{LC[pid]['slug']}){ex_link}"
                     f" <!-- P:{pid} -->")
        L.append("")

    if day["mock"]:
        L += [f"## 模拟面试（{fmt(sum(s['min'] for s in day['mock']) + 15)}）", "",
              "只看题意，每题限时 45 分钟，边写边说思路。结束后花 15 分钟复盘。", ""]
        for s in day["mock"]:
            p = s["pid"]
            name = EX[p]["reader_title"] if p in EX else LC[p]["title"]
            L.append(f"- [ ] {name} · [开始]({LOCAL}{LC[p]['slug']}) <!-- I:{p} -->")
        L.append("")

    if day["mixed"]:
        L += [f"## 混合练习（{fmt(sum(s['min'] for s in day['mixed']))}）", "",
              "题名换了说法，不告诉你用什么方法。先写下你判断的方法和理由，再动手。", ""]
        for s in day["mixed"]:
            p = s["pid"]
            name = EX[p]["reader_title"] if p in EX else LC[p]["title"]
            L.append(f"- [ ] {name} · [开始]({LOCAL}{LC[p]['slug']}) <!-- M:{p} -->")
        L += ["", "<details><summary>做完再看：这些是哪几题</summary>", ""]
        L += [f"- {s['pid']}. {LC[s['pid']]['title']}（{UNITS[UNIT_OF_HOT[s['pid']]]['name']}）" for s in day["mixed"]]
        L += ["", "</details>", ""]

    if day["extras"]:
        L += [f"## 加练 · 选做（{fmt(ex)}）", "", "今天有空余时间，用刚学的方法做几道同类题。时间不够可以跳过。", ""]
        for s in day["extras"]:
            p = s["pid"]
            L.append(f"- [ ] {ptitle(p)} · {diff(p)} · {s['src']} · 约 {s['min']} 分钟 · [去做]({LOCAL}{LC[p]['slug']})"
                     f" <!-- X:{p} -->")
        L.append("")

    notes = [s for s in day["new"]] + [{"key": str(s["pid"])} for s in day["extras"]]
    if notes:
        L += ["## 笔记", "", "每题一句：关键在哪；再写一个「改掉哪个条件，这个方法就不行了」。", ""]
        for s in notes:
            L += [f"- {ptitle(int(s['key']))}", "  - 关键：", "  - 改一个条件："]
        L.append("")
    L += ["## 今天的卡点", "", "- ", ""]
    with open(os.path.join(ROOT, "days", f"D{d:02d}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


UNIT_OF_HOT = {pid: ui for ui, u in enumerate(UNITS) for pid in u["hot"]}


def write_readme(days):
    total_new = sum(len(d["new"]) for d in days)
    L = ["# 算法学习计划", "",
         "教案：[`lessons/算法知识.html`](lessons/算法知识.html)（用浏览器打开）。刷题：LocalCode，先双击 `~/Developer/leetcode-offline/start.command`。", "",
         "起点：数组、字符串、链表、栈与队列、哈希这 5 章的核心定义已学完。从各章的「关联算法」开始，主线是热题 100，"
         "按教案顺序学一个单元、马上做这个单元的题，再按间隔复习。", "",
         "## 每天怎么用", "",
         "1. 打开 `days/` 里今天的文件，按顺序做：复习 → 学习 → 新题 → 加练（选做）。",
         "2. 做完一项把 `[ ]` 改成 `[x]`；复习没写出来，在那一行末尾加 ✗。笔记写在文件最后。",
         "3. 提交：`git add -A && git commit -m \"第 N 天\" && git push`。", "",
         "总表的「完成」一栏不用手填，运行重排时会按每天文件里的勾自动标上。", "",
         "## 落后或提前了怎么办", "",
         "运行一次重排，参数是你接下来要做的那一天：", "",
         "```bash", "python3 tools/plan.py --today 9", "```", "",
         "第 1–8 天的文件不动。脚本会读里面的勾和 ✗：没做完的新题和教案挪到第 9 天以后，",
         "打了 ✗ 的题从第 1 轮重新复习，没勾的复习题排到第 9 天最前面。后面每天的时间重新分配。", "",
         "## 时间是怎么算的", "",
         f"- 每天 {DAY_BUDGET // 60} 小时。先排到期复习（最多 {fmt(REVIEW_CAP)}），剩下的时间按顺序排新内容，再有空余就排加练。",
         f"- 教案按实际字数和代码行数估：每分钟读 {READ_SPEED} 字，每行代码 {CODE_MIN} 分钟，每节再加 {TRACE_MIN} 分钟手算和默写。",
         f"- 视频每集按 {VIDEO_MIN} 分钟估，每张方法卡片加 {SKILL_MIN} 分钟。",
         f"- 新题：简单 {SOLVE['简单']}、中等 {SOLVE['中等']}、困难 {SOLVE['困难']} 分钟，另加 {NOTE_MIN} 分钟写笔记。",
         f"- 复习（空白重写）：简单 {REVIEW['简单']}、中等 {REVIEW['中等']}、困难 {REVIEW['困难']} 分钟；第 3 轮按 70%，第 4、5 轮按一半。",
         f"- 一天新学内容最多 {fmt(LEARN_CAP)}、新题最多 {NEW_CAP} 道，多了当天记不住。",
         "- 每道热题在做完后的第 1、3、7、14、30 天复习；没写出来就从第 1 轮重来。加练题只在第 3、14 天复习，没做过的加练题，复习也跳过。",
         "- 每 7 天一次复习 + 混合练习日（题名换了说法，不提示方法）。新内容学完后有 10 天巩固，隔天一次模拟面试。", "",
         f"## 总表（{len(days)} 天，热题 100 新题 {total_new} 道）", "",
         "| 天 | 内容 | 预计 | 复习 | 新题 | 加练 | 完成 |", "|---|---|---|---|---|---|---|"]
    for d in days:
        L.append(f"| [第 {d['n']} 天](days/D{d['n']:02d}.md) | {day_title(d)} | {fmt(d['used'])} | {len(d['reviews'])} | "
                 f"{len(d['new'])} | {len(d['extras'])} | {d.get('status', '')} |")
    L.append("")
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def write_review(days):
    first, revs = {}, {}
    for d in days:
        for s in d["new"]:
            first[int(s["key"])] = d["n"]
        for r in d["reviews"]:
            revs.setdefault(r["pid"], []).append(d["n"])
    L = ["# 复习表", "", "每道热题第一次做在哪天、之后哪几天复习。每天的文件里已经列好了，这张表用来看全局。", "",
         "| 题 | 单元 | 首做 | 复习安排 |", "|---|---|---|---|"]
    for pid in sorted(first, key=lambda p: (first[p], p)):
        days_s = "、".join(f"第 {x} 天" for x in revs.get(pid, [])) or "—"
        L.append(f"| {ptitle(pid)} | {UNITS[UNIT_OF_HOT[pid]]['name']} | 第 {first[pid]} 天 | {days_s} |")
    L.append("")
    with open(os.path.join(ROOT, "review.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", type=int, default=1, help="接下来要做的是第几天；之前的天按文件里的勾选读回")
    a = ap.parse_args()
    frozen = read_frozen(a.today - 1) if a.today > 1 else {}
    old = {}
    if a.today > 1:
        for d in range(1, a.today):
            p = os.path.join(ROOT, "days", f"D{d:02d}.md")
            old[d] = open(p, encoding="utf-8").read()
    pl = Planner()
    days = pl.run(a.today, frozen)
    os.makedirs(os.path.join(ROOT, "days"), exist_ok=True)
    for p in glob.glob(os.path.join(ROOT, "days", "D*.md")):
        if int(re.search(r"D(\d+)", p).group(1)) >= a.today:
            os.remove(p)
    for day in days:
        write_day(day)
    # 总表和复习表要包括已冻结的天：用冻结天的摘要
    all_days = [frozen_summary(d, old[d]) for d in sorted(old)] + days
    write_readme(all_days)
    write_review(all_days)
    print(f"已生成第 {a.today}–{days[-1]['n']} 天；新内容在第 {max(d['n'] for d in days if d['new'] or d['learn']) if any(d['new'] or d['learn'] for d in days) else '-'} 天学完")


def frozen_summary(n, text):
    """已做过的天：从文件里读回标题和条目，用于总表和复习表。"""
    title = re.search(r"^# 第 \d+ 天 · (.*)$", text, re.M).group(1)
    used = re.search(r"预计 \*\*(.*?)\*\*", text)
    rows = MARK.findall(text)
    day = {"n": n, "reviews": [], "learn": [], "new": [], "extras": [], "mixed": [], "mock": [], "weekly": False,
           "title": title, "used": used.group(1) if used else "",
           "status": "✅" if rows and all(r[0].lower() == "x" or "✗" in r[1] or r[4] == "✗" or r[2] in "XM" for r in rows) else "部分完成"}
    for check, _, kind, key, _ in rows:
        if check.lower() != "x":
            continue                      # 没做完的已经挪到后面的天里
        if kind == "R":
            day["reviews"].append({"pid": int(key.split("-")[0])})
        elif kind == "P":
            day["new"].append({"key": key})
        elif kind == "X":
            day["extras"].append({"pid": int(key)})
    return day


_day_title = day_title
_fmt = fmt


def day_title(day):  # noqa: F811
    return day.get("title") or _day_title(day)


def fmt(m):  # noqa: F811
    return m if isinstance(m, str) else _fmt(m)


if __name__ == "__main__":
    main()
