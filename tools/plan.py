"""按「起点 × 教案材料 × 学习科学 × 记忆法则」排出每天的学习文件。

第一次生成：
    python3 tools/plan.py

学到一半按实际进度重排（比如接下来要做第 9 天）：
    python3 tools/plan.py --today 9
第 1–8 天的文件保持原样。脚本读里面的勾和掌握等级（L1–L4），
把没做完的内容和该复习的题重新排进第 9 天以后。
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
from units import EXTRA_TOPICS, FAMILIES, GROUPS, KNOWN, UNITS  # noqa: E402

# ---------- 时间模型（分钟）----------
WORK = 300              # 每天专注 5 小时；每 50 分钟休息 10 分钟，合计 6 小时
LEARN_CAP = 150         # 一天新学内容（教案 + 视频）最多 2.5 小时
NEW_CAP = 6             # 一天新题最多 6 道
REVIEW_CAP = 150        # 一天复习最多 2.5 小时，超出的顺延
READ_SPEED = 180        # 教案每分钟读 180 字（边读边在纸上画）
CODE_MIN = 0.5          # 每行代码 0.5 分钟
TRACE_MIN = 10          # 每节加 10 分钟：手算示例 + 合上教案默写模板
VIDEO_MIN = 30          # 每集视频按 30 分钟估
SKILL_MIN = 5           # 每张方法卡片加 5 分钟（读核心思路和模板）
SOLVE = {"简单": 30, "中等": 45, "困难": 70}    # 新题：思考 + 提示 + 通过 + 空白重写
DEMO_MIN = 40           # 示范题：跟着推一遍 + 空白重写
NOTE_MIN = 5            # 每道题写笔记
REVIEW = {"简单": 10, "中等": 15, "困难": 25}   # 复习：空白重写（做过的题比第一次快）
REVIEW_DECAY = [1, 0.8, 0.5, 0.35, 0.35]       # 第 3 轮起只口述思路 + 写核心几行
RECALL_MIN = 2          # 回忆热身每个问题 2 分钟
WRAP_MIN = 15           # 单元整理（填方法笔记）
SUMMARY_MIN = 40        # 组末：读本章小结 + 写对比笔记
ASSESS_MIN = 45         # 阶段检测每题限时 45 分钟
MIXED_MIN = 25          # 混合练习每题
MIXED_N = 6
MOCK_MIN = 45
GAPS = [1, 2, 4, 7, 16]     # 复习间隔：做完后第 1、3、7、14、30 天
EXTRA_GAPS = [3, 11]        # 选做题只复习两次：第 3、14 天
TAIL_DAYS = 10              # 新内容学完后的巩固天数
SUPPLEMENT_TO = 4           # 每个方法至少 4 道正式题（含示范题），热题不够才补
SPLIT_MIN = 80              # 教案一节超过 80 分钟就拆成几次读，避免一次读太久

LOCAL = "http://127.0.0.1:8100/problems/"
LESSON = "../lessons/算法知识.html"
TIER_NAME = {"D": "示范", "T1": "入门", "T2": "巩固", "T3": "组合", "T4": "挑战"}


def r5(x):
    return int(math.ceil(x / 5.0) * 5)


def fmt(m):
    if isinstance(m, str):
        return m
    h, mm = divmod(int(m), 60)
    return f"{h} 小时 {mm} 分" if h and mm else (f"{h} 小时" if h else f"{mm} 分钟")


def with_breaks(work):
    return work + 10 * (int(work) // 50)


# ---------- 数据 ----------
SRC = json.load(open(os.path.join(ROOT, "data", "source.json"), encoding="utf-8"))
LC = {int(k): v for k, v in SRC["localcode"].items()}
EX = {e["id"]: e for e in SRC["exercises"]}
for _pid, _extra in EXTRA_TOPICS.items():
    EX[_pid]["topics"] = sorted(set(EX[_pid]["topics"]) | set(_extra))
EPI = {e["number"]: e for e in SRC["course"]["episodes"]}
HOT = {e["id"] for e in SRC["exercises"] if "hot" in e["plans"]}

TEACH = {}
for _ui, _u in enumerate(UNITS):
    for _t in _u["teaches"]:
        TEACH.setdefault(_t, _ui)
HOME = {pid: ui for ui, u in enumerate(UNITS) for pid in u["home"]}
EPI_UNIT = {n: ui for ui, u in enumerate(UNITS) for n in u["episodes"]}
GROUP_UNITS = {g: [ui for ui, u in enumerate(UNITS) if u["group"] == g] for g in range(len(GROUPS))}


def diff(pid):
    return LC[pid]["difficulty"]


def ptitle(pid):
    return f"{pid}. {LC[pid]['title']}"


def disguised(pid):
    return EX[pid]["reader_title"] if pid in EX and EX[pid].get("reader_title") else LC[pid]["title"]


def lesson_key(item):
    return item["anchor"] + ("-" + "-".join(item["exclude"]) if item.get("exclude") else "")


def lesson_info(item):
    return SRC["lessons"][lesson_key(item)]


def lesson_min(item):
    m = lesson_info(item)
    return r5(m["chars"] / READ_SPEED + m["code"] * CODE_MIN + TRACE_MIN)


def lesson_title(item):
    t = re.sub(r"（[A-Za-z].*?）$", "", lesson_info(item)["title"])
    if item.get("exclude"):
        t += "（本单元用到的部分）"
    return t


def clean_q(q):
    return re.sub(r"^[：:\s]+", "", q)


# ---------- 题目目录：每道题排在哪个单元、哪一层 ----------
def families(topics):
    fam = {name for name, tags in FAMILIES.items() if set(topics) & tags}
    if fam & {"树", "图"}:
        fam.discard("栈队列")       # 树和图的遍历本来就要用栈或队列，不算组合
    return fam


def classify(pid, topics):
    """返回 (单元, 层级)；知识点里有没教的就返回 None。"""
    units = []
    for t in topics:
        if t in KNOWN:
            continue
        if t not in TEACH:
            return None
        units.append(TEACH[t])
    ready = max(units) if units else 2          # 只用到数组/字符串基本操作的题，放在第一个算法单元
    unit = max(ready, HOME.get(pid, -1))
    if diff(pid) == "困难":
        tier = "T4"
    elif len(families(topics)) >= 2:
        tier = "T3"
    else:
        tier = "T1" if diff(pid) == "简单" else "T2"
    return unit, tier


def build_catalog():
    cat = {}
    for e in SRC["exercises"]:
        pid = e["id"]
        if pid not in LC:
            continue
        c = classify(pid, e["topics"])
        if c:
            src = "热题 100" if pid in HOT else ("面试经典 150" if "interview" in e["plans"] else "教案练习")
            cat[pid] = {"pid": pid, "unit": c[0], "tier": c[1], "src": src}
    for n, e in EPI.items():
        if n not in EPI_UNIT:
            continue
        for pid in e["examples"] + [h["id"] for h in e["homework"]]:
            if isinstance(pid, int) and pid in LC and pid not in cat:
                tier = "T4" if diff(pid) == "困难" else ("T1" if diff(pid) == "简单" else "T2")
                cat[pid] = {"pid": pid, "unit": EPI_UNIT[n], "tier": tier, "src": f"第 {n} 集"}
    return cat


def src_rank(c):
    return 0 if c["src"] == "热题 100" else (1 if c["src"].startswith("第") else (2 if c["src"] == "面试经典 150" else 3))


def select(cat):
    """每个单元：示范题 + 入门/巩固题（热题全选，不足 5 道从别处补）；每组：组合题、挑战题、阶段检测。"""
    core = {ui: [] for ui in range(len(UNITS))}
    group_end = {g: [] for g in range(len(GROUPS))}
    used = set()
    for u in UNITS:
        if u["demo"]:
            used.add(u["demo"])
    for pid, c in cat.items():
        if pid in HOT and pid not in used:
            if c["tier"] in ("T3", "T4"):
                group_end[UNITS[c["unit"]]["group"]].append(c)
            else:
                core[c["unit"]].append(c)
            used.add(pid)
    for ui, u in enumerate(UNITS):
        have = core[ui]
        cands = sorted([c for p, c in cat.items() if p not in used and c["unit"] == ui and c["tier"] in ("T1", "T2")],
                       key=lambda c: (c["tier"], src_rank(c), c["pid"]))
        need_easy = not any(c["tier"] == "T1" for c in have) and not (u["demo"] and diff(u["demo"]) == "简单")
        for c in cands:
            total = len(have) + (1 if u["demo"] else 0)
            if total >= 8 or (total >= SUPPLEMENT_TO and not need_easy):
                break
            if need_easy and c["tier"] != "T1" and total >= SUPPLEMENT_TO:
                continue
            have.append(c)
            used.add(c["pid"])
            if c["tier"] == "T1":
                need_easy = False
        have.sort(key=lambda c: (c["tier"], src_rank(c), c["pid"]))
    for g in group_end:
        group_end[g].sort(key=lambda c: (c["tier"], {"简单": 0, "中等": 1, "困难": 2}[diff(c["pid"])], c["pid"]))
    assess = {}
    for g, uis in GROUP_UNITS.items():
        pool = [c for p, c in cat.items() if p not in used and c["unit"] in uis and c["tier"] == "T2" and p in EX]
        pool.sort(key=lambda c: (-c["unit"], src_rank(c), c["pid"]))
        picked, seen_units = [], set()
        for c in pool:
            if c["unit"] in seen_units:
                continue
            picked.append(c)
            seen_units.add(c["unit"])
            if len(picked) == 2:
                break
        for c in picked:
            used.add(c["pid"])
        assess[g] = picked
    extras = [c for p, c in cat.items() if p not in used and c["tier"] in ("T1", "T2")]
    extras.sort(key=lambda c: (src_rank(c), c["tier"], c["pid"]))
    return core, group_end, assess, extras


# ---------- 学习流 ----------
def build_stream(core, group_end, assess):
    st = []
    for g, uis in GROUP_UNITS.items():
        for ui in uis:
            u = UNITS[ui]
            for it in u["lessons"]:
                total = lesson_min(it)
                parts = max(1, math.ceil(total / SPLIT_MIN))
                for i in range(parts):
                    key = lesson_key(it) + (f"~{i + 1}" if parts > 1 else "")
                    st.append({"kind": "L", "key": key, "unit": ui, "min": r5(total / parts), "item": it,
                               "part": (i + 1, parts) if parts > 1 else None})
            for n in u["episodes"]:
                st.append({"kind": "E", "key": str(n), "unit": ui,
                           "min": VIDEO_MIN + SKILL_MIN * len(EPI[n].get("skills", []))})
            if u["demo"]:
                st.append({"kind": "D", "key": str(u["demo"]), "unit": ui, "min": DEMO_MIN + NOTE_MIN, "tier": "D"})
            for c in core[ui]:
                st.append({"kind": "P", "key": str(c["pid"]), "unit": ui, "tier": c["tier"],
                           "min": SOLVE[diff(c["pid"])] + NOTE_MIN, "src": c["src"]})
            st.append({"kind": "W", "key": str(ui), "unit": ui, "min": WRAP_MIN})
        last = uis[-1]
        st.append({"kind": "|", "key": f"start{g}", "unit": last, "min": 0})      # 组末综合日从新的一天开始
        st.append({"kind": "S", "key": str(g), "unit": last, "min": SUMMARY_MIN, "group": g})
        for c in group_end[g]:
            st.append({"kind": "P", "key": str(c["pid"]), "unit": last, "tier": c["tier"],
                       "min": SOLVE[diff(c["pid"])] + NOTE_MIN, "src": c["src"], "group_end": True})
        for c in assess[g]:
            st.append({"kind": "A", "key": str(c["pid"]), "unit": last, "min": ASSESS_MIN})
        st.append({"kind": "|", "key": f"end{g}", "unit": last, "min": 0})
    return st


# ---------- 读回已完成的天 ----------
MARK = re.compile(r"^\s*- \[([ xX])\](.*?)<!-- (\w):([\w\-]+) -->(.*)$", re.M)


def parse_line(m):
    body = m.group(2) + " " + m.group(5)
    lv = re.search(r"\bL([1-4])\b", body)
    level = int(lv.group(1)) if lv else None
    if "✗" in body:
        level = 1
    return {"done": m.group(1).lower() == "x", "kind": m.group(3), "key": m.group(4), "level": level,
            "failed": level == 1}


def read_frozen(upto):
    days = {}
    for d in range(1, upto + 1):
        p = os.path.join(ROOT, "days", f"D{d:02d}.md")
        if os.path.exists(p):
            text = open(p, encoding="utf-8").read()
            days[d] = {"text": text, "rows": [parse_line(m) for m in MARK.finditer(text)]}
    return days


# ---------- 排程 ----------
class Planner:
    def __init__(self):
        self.cat = build_catalog()
        self.core, self.group_end, self.assess, self.extras = select(self.cat)
        self.full_stream = build_stream(self.core, self.group_end, self.assess)
        self.stream = list(self.full_stream)
        self.done = set()           # (kind, key)
        self.rev = {}               # pid -> {"next", "r", "extra"}
        self.last_seen = {}
        self.unit_of = {}
        self.recall_queue = []      # 昨天学的内容的问题，今天早上回忆
        self.days = []

    # --- 状态 ---
    def unit_learned(self, ui):
        u = UNITS[ui]
        need = [("L", lesson_key(i)) for i in u["lessons"]] + [("E", str(n)) for n in u["episodes"]]
        return bool(need) and all(k in self.done for k in need)

    def units_done(self):
        return [ui for ui in range(len(UNITS)) if self.unit_learned(ui)]

    def solved(self, pid, d, unit=None, extra=False):
        gaps = EXTRA_GAPS if extra else GAPS
        self.rev[pid] = {"next": d + gaps[0], "r": 0, "extra": extra}
        self.last_seen[pid] = d
        if unit is not None:
            self.unit_of[pid] = unit

    def reviewed(self, pid, d, level=3):
        st = self.rev.get(pid)
        if not st:
            return
        gaps = EXTRA_GAPS if st["extra"] else GAPS
        if level <= 1:
            st["r"], st["next"] = 0, d + 1
        elif level == 2:
            st["next"] = d + gaps[min(st["r"], len(gaps) - 1)]
        else:
            st["r"] += 2 if level == 4 else 1
            st["next"] = d + gaps[st["r"]] if st["r"] < len(gaps) else None
        self.last_seen[pid] = d

    def due(self, d):
        out = [p for p, s in self.rev.items() if s["next"] is not None and s["next"] <= d]
        return sorted(out, key=lambda p: (self.rev[p]["next"], self.rev[p]["r"], p))

    def questions_for(self, item):
        if item["kind"] == "L" and item.get("part") and item["part"][0] < item["part"][1]:
            return []                       # 一节分几次读时，读完最后一部分再回答
        if item["kind"] == "L":
            where = f"教案「{lesson_title(item['item'])}」"
            qs = [{"q": clean_q(c["q"]), "where": where} for c in lesson_info(item["item"])["checks"]]
            return qs or [{"q": f"「{lesson_title(item['item'])}」解决什么问题？核心步骤是什么？默写模板的关键几行。",
                           "where": where}]
        if item["kind"] == "E":
            n = int(item["key"])
            return [{"q": s["recap"], "where": f"第 {n} 集「{s['title']}」"} for s in EPI[n].get("skills", [])
                    if s.get("recap")]
        return []

    # --- 一天 ---
    def plan_day(self, d):
        day = {"n": d, "reviews": [], "recall": [], "learn": [], "demo": [], "practice": [], "wrap": [],
               "summary": [], "ge": [], "assess": [], "mixed": [], "mock": [], "extras": [], "kind": "learn",
               "today_q": []}
        used = 0
        consolidating = not any(s["kind"] != "|" for s in self.stream)
        mixed_day = consolidating or (d % 7 == 0 and d >= 14 and len(self.units_done()) >= 3)
        if consolidating:
            day["kind"] = "mock" if d % 2 == 0 else "mixed"
        elif mixed_day:
            day["kind"] = "mixed"

        # 1. 回忆热身：前一天学的内容 + 到期复习
        if d == 1:
            day["recall"] = [{"q": "不看资料，写出列表、字典、集合各自怎样创建、读取、添加、修改、删除和遍历。",
                              "where": "教案五章的「核心定义」", "min": 10}]
            used += 10
        else:
            for q in self.recall_queue[:5]:
                day["recall"].append({**q, "min": RECALL_MIN})
                used += RECALL_MIN
        self.recall_queue = []
        cap = REVIEW_CAP + (30 if mixed_day else 0)
        rv = 0
        for pid in self.due(d):
            st = self.rev[pid]
            t = REVIEW[diff(pid)] if st["extra"] else r5(REVIEW[diff(pid)] * REVIEW_DECAY[min(st["r"], 4)])
            if rv + t > cap:
                break
            day["reviews"].append({"pid": pid, "round": st["r"] + 1, "extra": st["extra"], "min": t})
            rv += t
        used += rv
        for r in day["reviews"]:
            self.reviewed(r["pid"], d, 3)

        # 2. 当天主体
        if mixed_day:
            used = self._mixed(day, d, used, mock=(day["kind"] == "mock"))
        else:
            used = self._learn(day, d, used)
        if not day["ge"] and not day["assess"]:
            used = self._extras(day, d, used)
        day["work"] = used
        day["used"] = with_breaks(used)
        self.days.append(day)

    def _learn(self, day, d, used):
        learn_min, new_n, took = 0, 0, False
        while self.stream:
            s = self.stream[0]
            if s["kind"] == "|":
                if s["key"].startswith("start") and took:
                    break                       # 组末综合日另起一天
                self.stream.pop(0)
                if s["key"].startswith("end") and took:
                    break                       # 组末之后，下一个单元也另起一天
                continue
            if s["kind"] in "LE" and learn_min + s["min"] > LEARN_CAP and learn_min > 0:
                break
            if s["kind"] in "DPA" and new_n >= NEW_CAP:
                break
            if used + s["min"] > WORK:
                break
            self.stream.pop(0)
            self.done.add((s["kind"], s["key"]))
            used += s["min"]
            k = s["kind"]
            took = took or k in "LEDPA"
            if k in "LE":
                learn_min += s["min"]
                day["learn"].append(s)
                qs = self.questions_for(s)
                day["today_q"] += qs
                self.recall_queue += qs
            elif k == "D":
                new_n += 1
                day["demo"].append(s)
                self.solved(int(s["key"]), d, s["unit"])
            elif k == "P":
                new_n += 1
                (day["ge"] if s.get("group_end") else day["practice"]).append(s)
                self.solved(int(s["key"]), d, s["unit"])
            elif k == "A":
                new_n += 1
                day["assess"].append(s)
                self.solved(int(s["key"]), d, s["unit"])
            elif k == "W":
                day["wrap"].append(s)
            elif k == "S":
                day["summary"].append(s)
        if day["ge"] or day["assess"] or day["summary"]:
            day["kind"] = "group"
        return used

    def _mixed(self, day, d, used, mock):
        reviewed = {r["pid"] for r in day["reviews"]}
        pool = [p for p in self.unit_of if p not in reviewed]
        pool.sort(key=lambda p: (self.last_seen.get(p, 0), p))
        if mock:
            meds = [p for p in pool if diff(p) == "中等"]
            hards = [p for p in pool if diff(p) == "困难"]
            for p in meds[:1] + hards[:1]:
                day["mock"].append({"pid": p, "min": MOCK_MIN})
                used += MOCK_MIN
                self.last_seen[p] = d
            used += 15
            pool = [p for p in pool if p not in {m["pid"] for m in day["mock"]}]
        picked, units = [], set()
        n_units = len(set(self.unit_of.values()))
        for p in pool:
            if len(picked) >= MIXED_N or used + MIXED_MIN > WORK:
                break
            u = self.unit_of.get(p)
            if u in units and len(units) < n_units:
                continue
            picked.append(p)
            units.add(u)
            used += MIXED_MIN
        for p in picked:
            self.last_seen[p] = d
            day["mixed"].append({"pid": p, "min": MIXED_MIN})
        return used

    def _extras(self, day, d, used):
        learned = set(self.units_done())
        cands = [c for c in self.extras if c["unit"] in learned]
        cands.sort(key=lambda c: (-c["unit"], c["tier"], src_rank(c), c["pid"]))
        for c in cands:
            if WORK - used < 35:
                break
            t = SOLVE[diff(c["pid"])] + NOTE_MIN
            if used + t > WORK:
                continue
            self.extras.remove(c)
            day["extras"].append({"pid": c["pid"], "src": c["src"], "min": t, "unit": c["unit"]})
            used += t
        return used

    # --- 重放已完成的天 ---
    def _item(self, kind, key):
        for s in self.full_stream:
            if s["kind"] == kind and s["key"] == key:
                return s
        return None

    def replay(self, frozen):
        for d in sorted(frozen):
            rows = frozen[d]["rows"]
            for r in rows:
                k, key = r["kind"], r["key"]
                if k in "LEDPAWS":
                    if not r["done"]:
                        continue
                    self.done.add((k, key))
                    self.stream = [s for s in self.stream if not (s["kind"] == k and s["key"] == key)]
                    if k in "DPA":
                        pid = int(key)
                        s = self._item(k, key)
                        self.solved(pid, d, s["unit"] if s else None)
                elif k == "X" and r["done"]:
                    pid = int(key)
                    self.extras = [c for c in self.extras if c["pid"] != pid]
                elif k == "R":
                    pid = int(key.split("-")[0])
                    if r["done"] or r["failed"]:
                        self.reviewed(pid, d, r["level"] or 3)
                elif k in "MI" and r["done"]:
                    pid = int(key)
                    self.last_seen[pid] = d
                    if pid in self.rev and r["level"] in (1, 2):
                        self.rev[pid]["next"] = d + 1
                    elif pid in self.rev and r["level"] == 4:
                        self.reviewed(pid, d, 3)
            self.recall_queue = []
            for r in rows:
                if r["kind"] in "LE" and r["done"]:
                    s = self._item(r["kind"], r["key"])
                    if s:
                        self.recall_queue += self.questions_for(s)

    def run(self, today=1, frozen=None):
        if frozen:
            self.replay(frozen)
        d, end = today, None
        while True:
            self.plan_day(d)
            if not any(s["kind"] != "|" for s in self.stream) and end is None:
                end = d + TAIL_DAYS
            if end is not None and d >= end:
                break
            d += 1
            if d > 150:
                sys.exit("排程超过 150 天，检查参数")
        return self.days


# ---------- 输出 ----------
UNIT_OF = {}


def note_name(ui):
    return f"{ui + 1:02d}-{UNITS[ui]['name'].replace('：', '-').replace('、', '-')}.md"


def day_title(day):
    if day.get("title"):
        return day["title"]
    if day["kind"] == "mock":
        return "模拟面试 + 复习 + 混合练习"
    if day["kind"] == "mixed":
        return "复习 + 混合练习（练识别题型）"
    names = []
    for s in day["learn"] + day["demo"] + day["practice"]:
        n = UNITS[s["unit"]]["name"]
        if n not in names:
            names.append(n)
    if day["kind"] == "group":
        g = UNITS[(day["summary"] + day["ge"] + day["assess"])[0]["unit"]]["group"]
        title = f"组末综合：{GROUPS[g]['name']}"
        return title if not names else "、".join(names) + " · " + title
    return "、".join(names) if names else "复习 + 选做"


def problem_line(pid, s, tier):
    ex = f" · [教案练习]({LESSON}#{EX[pid]['anchor']})" if pid in EX else ""
    src = f" · {s['src']}" if s.get("src") and s["src"] != "热题 100" else ""
    return (f"- [ ] {ptitle(pid)} · {TIER_NAME[tier]} · {diff(pid)}{src} · 约 {s['min']} 分钟 · "
            f"[去做]({LOCAL}{LC[pid]['slug']}){ex} <!-- {'D' if tier == 'D' else 'P'}:{pid} -->")


def write_day(day):
    d = day["n"]
    L = [f"# 第 {d} 天 · {day_title(day)}", ""]
    blocks = [("回忆", sum(q["min"] for q in day["recall"])), ("复习", sum(r["min"] for r in day["reviews"])),
              ("学习", sum(s["min"] for s in day["learn"])),
              ("做题", sum(s["min"] for s in day["demo"] + day["practice"] + day["ge"] + day["assess"])),
              ("混合/模拟", sum(s["min"] for s in day["mixed"] + day["mock"]) + (15 if day["mock"] else 0)),
              ("整理", sum(s["min"] for s in day["wrap"] + day["summary"])),
              ("选做", sum(s["min"] for s in day["extras"]))]
    parts = [f"{label} {fmt(m)}" for label, m in blocks if m]
    L += [f"> 预计 **{fmt(day['used'])}**（专注 {fmt(day['work'])}，每 50 分钟休息 10 分钟）：" + " · ".join(parts), ""]
    L += ["做完一项把 `[ ]` 改成 `[x]`，做题和复习的行末再写掌握等级：`L1` 看讲解才懂 · `L2` 看提示做出 · "
          "`L3` 独立做出并能讲清 · `L4` 在陌生题里认出来并做出。", ""]

    if day["recall"] or day["reviews"]:
        L += ["## 1. 回忆热身", "", "先不看任何资料。想不起来也先想一会儿，再去对答案：提取的过程本身就在加深记忆。", ""]
        if day["recall"]:
            lead = "之前学过的核心定义" if day["n"] == 1 else "昨天学的内容"
            L += [f"**{lead}，先口头回答**（括号里是对答案的地方）：", ""]
            L += [f"- {q['q']}（{q['where']}）" for q in day["recall"]]
            L.append("")
        if day["reviews"]:
            L += ["**到期复习**：不看题解和教案。第 1、2 轮清空代码从头写到通过；第 3 轮起先口述思路，再写出核心几行，"
                  "写不出来就完整重写并标 L1。", ""]
            for r in day["reviews"]:
                tag = "选做题" if r["extra"] else f"第 {r['round']} 轮"
                L.append(f"- [ ] {ptitle(r['pid'])} · {tag} · 约 {r['min']} 分钟 · [去写]({LOCAL}{LC[r['pid']]['slug']})"
                         f" <!-- R:{r['pid']}-{r['round']} -->")
            L.append("")

    if day["learn"]:
        L += [f"## 2. 学（{fmt(sum(s['min'] for s in day['learn']))}）", "",
              "读法：知识点梳理 → 示例演示（拿纸自己画出每一步）→ 结果分析。每读完一节，合上教案默写模板。", ""]
        for s in day["learn"]:
            if s["kind"] == "L":
                it = s["item"]
                part = f"（第 {s['part'][0]}/{s['part'][1]} 部分）" if s.get("part") else ""
                L.append(f"- [ ] 教案「{lesson_title(it)}」{part} · 约 {s['min']} 分钟 · [打开]({LESSON}#{it['anchor']})"
                         f" <!-- L:{s['key']} -->")
            else:
                e = EPI[int(s["key"])]
                L.append(f"- [ ] 视频 {e['videoTitle']} · 约 {s['min']} 分钟 · [B 站]({e['video']}) · "
                         f"[教案里的这一集]({LESSON}#course-lesson-{int(s['key']):02d}) <!-- E:{s['key']} -->")
        L.append("")
        if day["today_q"]:
            L += ["**学完马上合上教案回答**（答不出就回去看，再合上重答）：", ""]
            L += [f"- {q['q']}" for q in day["today_q"]]
            L.append("")

    if day["demo"]:
        L += ["## 3. 示范题", "", "跟着教案练习题里的「用原例推一遍」完整推一遍，然后关掉教案，清空代码自己写到通过。", ""]
        L += [problem_line(int(s["key"]), s, "D") for s in day["demo"]]
        L.append("")

    if day["practice"]:
        L += ["## 4. 练习", "",
              "入门题可以按「LocalCode 提示 1 → 提示 2 → 教案「再想一步」→ 参考思路」一级一级看；"
              "巩固题先独立想 15 分钟再看提示。通过后对照教案的「答案检查」。", ""]
        L += [problem_line(int(s["key"]), s, s["tier"]) for s in day["practice"]]
        L.append("")

    if day["summary"] or day["ge"] or day["assess"]:
        L += ["## 组末综合", ""]
        for s in day["summary"]:
            g = GROUPS[s["group"]]
            fn = f"{s['group'] + 1}-{g['name']}.md"
            L.append(f"- [ ] 读[本章小结]({LESSON}#{g['chapter']})，写对比笔记 [{fn}](../notes/compare/{fn}) · "
                     f"约 {s['min']} 分钟 <!-- S:{s['key']} -->")
        if day["ge"]:
            L += ["", "**组合题和挑战题**：这一组的方法都学完了，现在做用到多个知识点的题和困难题。", ""]
            L += [problem_line(int(s["key"]), s, s["tier"]) for s in day["ge"]]
        if day["assess"]:
            L += ["", "**阶段检测**：没做过的题，只给换了说法的题名。不看提示，每题限时 45 分钟。"
                  "先写下你判断的方法和理由。做不出来标 L1，第二天会再排。", ""]
            for s in day["assess"]:
                p = int(s["key"])
                L.append(f"- [ ] {disguised(p)} · [开始]({LOCAL}{LC[p]['slug']}) <!-- A:{p} -->")
            L += ["", "<details><summary>做完再看：是哪几题</summary>", ""]
            L += [f"- {ptitle(int(s['key']))}" for s in day["assess"]]
            L += ["", "</details>"]
        L.append("")

    if day["mock"]:
        L += ["## 模拟面试", "", "只看题意，每题限时 45 分钟，边写边说思路。结束后花 15 分钟复盘。", ""]
        L += [f"- [ ] {disguised(s['pid'])} · [开始]({LOCAL}{LC[s['pid']]['slug']}) <!-- I:{s['pid']} -->"
              for s in day["mock"]]
        L.append("")
    if day["mixed"]:
        L += ["## 混合练习：练识别题型", "",
              "题名换了说法，不告诉你用什么方法。先回答 4 个问题（输入是什么结构？问的是什么？有没有单调性？"
              "暴力解是什么、怎么优化？），写下你选的方法，再动手。认出来并做出就标 L4。", ""]
        L += [f"- [ ] {disguised(s['pid'])} · [开始]({LOCAL}{LC[s['pid']]['slug']}) <!-- M:{s['pid']} -->"
              for s in day["mixed"]]
        L += ["", "<details><summary>做完再看：是哪几题</summary>", ""]
        L += [f"- {ptitle(s['pid'])}（{UNITS[UNIT_OF[s['pid']]]['name']}）" for s in day["mixed"]]
        L += ["", "</details>", ""]

    if day["extras"]:
        L += ["## 选做", "", "还有空余时间，就用刚学的方法再做一道同类题。累了就跳过，不影响后面的安排，也不进复习。", ""]
        for s in day["extras"]:
            p = s["pid"]
            L.append(f"- [ ] {ptitle(p)} · {diff(p)} · {s['src']} · 约 {s['min']} 分钟 · [去做]({LOCAL}{LC[p]['slug']})"
                     f" <!-- X:{p} -->")
        L.append("")

    note_pids = [int(s["key"]) for s in day["demo"] + day["practice"] + day["ge"]]
    if note_pids:
        L += ["## 笔记", "", "每题都写。用自己的话写出来，比重读答案记得牢。", ""]
        for p in note_pids:
            L += [f"### {ptitle(p)}", "",
                  "1. 输入是什么数据结构？",
                  "2. 问的是什么：找解 / 有没有 / 最值 / 有多少种？",
                  "3. 有没有单调性？能不能写成状态递推？",
                  "4. 暴力解是什么？怎么优化到现在的解法？",
                  "- 关键（一句话）：",
                  "- 改一个条件（改掉哪个条件，这个方法就不行了）：", ""]

    if day["wrap"]:
        L += ["## 单元整理", ""]
        for s in day["wrap"]:
            ui = int(s["key"])
            L.append(f"- [ ] 填写方法笔记 [{UNITS[ui]['name']}](../notes/patterns/{note_name(ui)})："
                     f"适用场景、模板、常见陷阱、代表题 · 约 {s['min']} 分钟 <!-- W:{ui} -->")
        L.append("")

    L += ["## 今天的卡点", "", f"卡在哪一步就写下来。需要帮忙时，用教案里的 [AI 陪练提示词]({LESSON}#heading-tutor)，"
          "一次只要一个提示。", "", "- ", ""]
    with open(os.path.join(ROOT, "days", f"D{d:02d}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def write_notes(pl):
    os.makedirs(os.path.join(ROOT, "notes", "patterns"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "notes", "compare"), exist_ok=True)
    for ui, u in enumerate(UNITS):
        path = os.path.join(ROOT, "notes", "patterns", note_name(ui))
        if os.path.exists(path):
            continue                    # 你写过的笔记不覆盖
        reps = ([u["demo"]] if u["demo"] else []) + [c["pid"] for c in pl.core[ui]]
        L = [f"# {u['name']}", "", "## 识别信号（看到这些，想到这个方法）", ""]
        L += [f"- {s}" for s in u["signals"]]
        L += ["", "## 适用场景（用自己的话）", "", "- ", "", "## 模板（凭记忆写，不要复制）", "", "```python", "", "```", "",
              "## 常见陷阱", "", "- ", "", "## 代表题（每题一句关键）", ""]
        L += [f"- {ptitle(p)}：" for p in reps]
        L += ["", "## 容易和谁混淆、怎么区分", "", "- ", ""]
        open(path, "w", encoding="utf-8").write("\n".join(L))
    for gi, g in enumerate(GROUPS):
        path = os.path.join(ROOT, "notes", "compare", f"{gi + 1}-{g['name']}.md")
        if os.path.exists(path):
            continue
        L = [f"# 对比笔记：{g['name']}", "", "组末综合那天，读完本章小结后回答。每题都举你做过的题为例。", ""]
        for q in g["compare"]:
            L += [f"## {q}", "", "", ""]
        open(path, "w", encoding="utf-8").write("\n".join(L))


def write_readme(days):
    def pids(d):
        return [int(s["key"]) for s in d.get("demo", []) + d.get("practice", []) + d.get("ge", [])]
    allp = {p for d in days for p in pids(d)}
    learn_end = max((d["n"] for d in days if d.get("learn") or d.get("practice") or d.get("ge")
                     or (d.get("title") and "学" in d.get("title", ""))), default=0)
    L = ["# 算法学习计划", "",
         "教案：[`lessons/算法知识.html`](lessons/算法知识.html)（用浏览器打开）。"
         "刷题：LocalCode，先双击 `~/Developer/leetcode-offline/start.command`。", "",
         "**起点**：数组、字符串、链表、栈与队列、哈希 5 章的核心定义已学，关联算法和刷题从零开始。  ",
         f"**主线**：热题 100（{len(allp & HOT)} 道）。某个方法的入门题不够时，从面试经典 150 和 27 集例题里补，"
         f"正式题共 {len(allp)} 道。第 {learn_end} 天学完全部方法，之后 {TAIL_DAYS} 天巩固。", "",
         "## 每天怎么用", "",
         "打开打卡页：**https://9929y.github.io/algo-study/** 。第一次点右上角「连接 GitHub」，填一个只能访问本仓库的细粒度令牌"
         "（Contents、Actions 两项设为 Read and write），之后这台浏览器就记住了。", "",
         "1. 页面默认打开今天，从上往下做：回忆热身 → 学 → 示范题 → 练习 → 单元整理。",
         "2. 做完一项就打勾；做题和复习点 `L1`–`L4`（会顺便打勾）。每道题下面「写笔记」填 4 个问题、关键和改一个条件。",
         "3. 所有改动自动存回 `days/` 里当天的文件，不用手动提交。",
         "4. 今天结束时点页面底部的「结束今天」：GitHub Actions 会按你打的勾和等级重排后面的天（约 1 分钟），"
         "没做完的顺延，复习按等级重新安排，已做的天不动。", "",
         "也可以在本机直接改 md 文件，再运行 `python3 tools/plan.py --today 下一天` 重排。", "",
         "## 为什么这样排", "",
         "| 规则 | 依据 |", "|---|---|",
         "| 每个方法：先学（教案 + 视频）→ 合上教案回答问题、默写模板 → 跟着做示范题 → 入门题 → 巩固题 | 先看完整样例再独立做，提示逐步减少（样例效应）；学完马上回忆（测试效应） |",
         "| 一道题用到的知识点全部学过才排；只用一个知识点的简单题先做，中等题其次 | 控制认知负荷，循序渐进 |",
         "| 困难题、用到两种以上数据结构的组合题（如链表 + 哈希），放到这一组都学完后的「组末综合」 | 先把单个方法练熟，再练组合 |",
         "| 每天第一件事：回答昨天学的问题，再空白重写到期的题 | 睡眠后回忆巩固效果最好；主动回忆比重读有效 |",
         "| 每道题在第 1、3、7、14、30 天复习，间隔按你标的等级调整 | 间隔重复 |",
         "| 第 2 周起每 7 天一次混合练习：只给换了说法的题名，自己判断方法 | 交错练习，训练识别题型；要先学过几种方法才有得比 |",
         "| 每题回答 4 个问题、写一句关键和「改一个条件」；每个单元填方法笔记；每组写对比笔记 | 自我解释和精细加工，最后形成自己的题型分类 |",
         f"| 每天专注 {WORK // 60} 小时，每 50 分钟休息 10 分钟；一天新学内容不超过 {fmt(LEARN_CAP)}，新题不超过 {NEW_CAP} 道 | 注意力和工作记忆有限 |",
         "", "## 掌握等级", "",
         "| 等级 | 含义 | 下次复习 |", "|---|---|---|",
         "| L1 | 看了讲解才懂（或复习没写出来） | 第二天从头再来 |",
         "| L2 | 看了提示才做出来 | 间隔不变，再练一次 |",
         "| L3 | 独立做出来，并能讲清为什么 | 进入下一个间隔 |",
         "| L4 | 在混合练习或阶段检测里，认出没见过的题并做出来 | 跳过一轮 |",
         "", "只勾不写等级按 L3 算。", "",
         "## 卡住了怎么办", "",
         "1. 按顺序看提示：LocalCode 提示 1 → 提示 2 → 教案练习题的「再想一步」→「参考思路」。",
         "2. 还不行，用教案里的 [AI 陪练提示词](lessons/算法知识.html#heading-tutor)：一次只要一个提示，自己写完再让它检查代码。",
         "3. 把卡点写进当天文件最后的「今天的卡点」，这道题标 L1。", "",
         "## 时间是怎么估的", "",
         f"- 教案：按每节的实际字数和代码行数算，每分钟读 {READ_SPEED} 字，每行代码 {CODE_MIN} 分钟，每节加 {TRACE_MIN} 分钟手算和默写。",
         f"- 视频：每集 {VIDEO_MIN} 分钟，每张方法卡片加 {SKILL_MIN} 分钟。",
         f"- 示范题 {DEMO_MIN} 分钟；新题：简单 {SOLVE['简单']}、中等 {SOLVE['中等']}、困难 {SOLVE['困难']} 分钟；每题笔记 {NOTE_MIN} 分钟。",
         f"- 复习：简单 {REVIEW['简单']}、中等 {REVIEW['中等']}、困难 {REVIEW['困难']} 分钟（第 1、2 轮完整重写）；第 3 轮起只口述思路 + 写核心几行，时间约为一半到三分之一。",
         "", "## 文件", "",
         "- `days/`：每天一个文件", "- `notes/patterns/`：每个方法一份笔记（你来填）", "- `notes/compare/`：每组的对比笔记",
         "- `review.md`：每道题的复习安排", "- `tools/`：排计划的脚本；`data/source.json` 是从教案和 LocalCode 抽出的数据", "",
         f"## 总表（{len(days)} 天）", "",
         "| 天 | 内容 | 预计 | 复习 | 新题 | 完成 |", "|---|---|---|---|---|---|"]
    for d in days:
        n_new = len(d.get("demo", []) + d.get("practice", []) + d.get("ge", []) + d.get("assess", []))
        L.append(f"| [第 {d['n']} 天](days/D{d['n']:02d}.md) | {day_title(d)} | {fmt(d['used'])} | {len(d['reviews'])} | "
                 f"{n_new} | {d.get('status', '')} |")
    L.append("")
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write("\n".join(L))


def write_review(days):
    first, revs, unit = {}, {}, {}
    for d in days:
        for s in d.get("demo", []) + d.get("practice", []) + d.get("ge", []):
            first.setdefault(int(s["key"]), d["n"])
            unit[int(s["key"])] = s.get("unit")
        for r in d["reviews"]:
            revs.setdefault(r["pid"], []).append(d["n"])
    L = ["# 复习表", "", "每道正式题第一次做在哪天、之后哪几天复习。按全部标 L3 估算，你标了 L1/L2 后重排会变。", "",
         "| 题 | 单元 | 首做 | 复习 |", "|---|---|---|---|"]
    for pid in sorted(first, key=lambda p: (first[p], p)):
        u = unit.get(pid)
        L.append(f"| {ptitle(pid)} | {UNITS[u]['name'] if u is not None else ''} | 第 {first[pid]} 天 | "
                 f"{'、'.join(f'第 {x} 天' for x in revs.get(pid, [])) or '—'} |")
    L.append("")
    open(os.path.join(ROOT, "review.md"), "w", encoding="utf-8").write("\n".join(L))


def frozen_summary(n, fz):
    text, rows = fz["text"], fz["rows"]
    title = re.search(r"^# 第 \d+ 天 · (.*)$", text, re.M).group(1)
    used = re.search(r"预计 \*\*(.*?)\*\*", text)
    day = {"n": n, "title": title, "used": used.group(1) if used else "", "reviews": [], "demo": [], "practice": [],
           "ge": [], "assess": []}
    for r in rows:
        if not (r["done"] or r["failed"]):
            continue
        if r["kind"] == "R":
            day["reviews"].append({"pid": int(r["key"].split("-")[0])})
        elif r["kind"] in "DP":
            day["practice"].append({"key": r["key"]})
        elif r["kind"] == "A":
            day["assess"].append({"key": r["key"]})
    ok = all(r["done"] or r["failed"] or r["kind"] in "XM" for r in rows)
    day["status"] = "✅" if rows and ok else "部分完成"
    return day


def write_index(all_days, today):
    """给网页用：每天的标题、时长、完成状态，以及接下来该做第几天。"""
    rows = []
    for d in all_days:
        used = d["used"] if isinstance(d["used"], str) else fmt(d["used"])
        rows.append({"n": d["n"], "title": d.get("title") or day_title(d), "used": used,
                     "status": d.get("status", "")})
    with open(os.path.join(ROOT, "days", "index.json"), "w", encoding="utf-8") as f:
        json.dump({"today": today, "days": rows}, f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", type=int, default=1, help="接下来要做第几天；之前的天按文件里的勾和等级读回")
    a = ap.parse_args()
    frozen = read_frozen(a.today - 1) if a.today > 1 else {}
    pl = Planner()
    days = pl.run(a.today, frozen)
    UNIT_OF.update(pl.unit_of)
    os.makedirs(os.path.join(ROOT, "days"), exist_ok=True)
    for p in glob.glob(os.path.join(ROOT, "days", "D*.md")):
        if int(re.search(r"D(\d+)", p).group(1)) >= a.today:
            os.remove(p)
    for day in days:
        write_day(day)
    write_notes(pl)
    all_days = [frozen_summary(d, frozen[d]) for d in sorted(frozen)] + days
    write_readme(all_days)
    write_review(all_days)
    write_index(all_days, a.today)
    learn_end = max((d["n"] for d in days if d["learn"] or d["practice"] or d["ge"]), default=0)
    print(f"已生成第 {a.today}–{days[-1]['n']} 天；第 {learn_end} 天学完全部方法")


if __name__ == "__main__":
    main()
