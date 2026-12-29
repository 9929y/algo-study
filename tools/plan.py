"""按「起点 × 教案材料 × 学习科学 × 记忆法则」排出每天的学习文件。

第一次生成：
    python3 tools/plan.py

学到一半按实际进度重排（比如接下来要做第 9 天）：
    python3 tools/plan.py --today 9
第 1–8 天的文件保持原样。脚本读里面的勾和掌握等级（L1–L4），
把没做完的内容和该复习的题重新排进第 9 天以后。
"""
import argparse
import datetime
import html
import glob
import json
import math
import os
import re
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixed  # noqa: E402  12/20–12/31 的固定计划
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from units import (BASIC_EXTRA_EP, CAT_MERGE, COMBO, DROP, EXTERNAL, EXTRA_TOPICS, FAMILIES, GROUPS, KNOWN, LESSON_PAIRS, NEEDS, OPTIONAL, ORDER, PAIRS, RECAP, ROUND2_RATED, SIDE_TOPICS,
                   BASIC, PLACE, BEFORE, POINTS, THEMES, THEME_OF, BASIC_EARLY, BASIC_LATE, PATTERN_START,
                   UNITS)  # noqa: E402

# ---------- 时间模型（分钟）----------
WORK = 300              # 每天专注 5 小时；每 50 分钟休息 10 分钟，合计 6 小时
FIRST_WORK = 180        # 第 1 天（2026-12-07）只有约 3.5 小时
START = datetime.date(2026, 12, 7)   # 第 1 天的日期
LONG_WORK = 500                       # 10 小时（含休息）= 专注 500 分钟
LONG_UNTIL = datetime.date(2027, 1, 17)   # 12/8 到这天每天 10 小时，之后回到 6 小时
SPRINT = (datetime.date(2026, 12, 17), datetime.date(2026, 12, 31))   # 这段时间每天约 11 小时（含休息），1/1 前学完第一轮
SPRINT_WORK = 555                     # 专注 9 小时多 + 休息，合计 11 小时
SPRINT_VIDEOS = 2                     # 一天最多 2 集视频
SPRINT_NEW = 10                       # 这段时间一天新题最多 10 道
ROUND_DAY = 26                        # 第 26 天（1/1）开始按模块复习；没做完的基础题放进对应模块那天
AFTER_MOVE_FROM = datetime.date(2027, 1, 20)   # 搬家后每天 8 小时（专注 400 分钟）
AFTER_MOVE_WORK = 400
FREE_DAYS = {datetime.date(2026, 12, 12): "没空 · 休息", datetime.date(2027, 1, 19): "搬家 · 休息"}   # 这几天什么都不排
# 刚开始每道题要慢慢啃：按已经做过的题数放宽新题和复习的时间
RAMP = [(15, 1.6), (40, 1.3), (70, 1.15)]   # 前 15 道 ×1.6，到第 40 道 ×1.3，到第 70 道 ×1.15，之后 ×1（只放慢新题，复习不放慢）
PACE_DAYS = 3           # 按最近 3 天实际勾掉的比例，调整后面每天排多少（最低 60%，最高 130%）
PACE_MIN = 0.6
PACE_MAX = 1.3
PACE_STEP = 0.05        # 最近几天每全部做完一天，后面每天多排 5%；提前做了后面几天的内容，按实际多做的比例多排
# 三个阶段：学（新知识为主，每天只复习一两个知识点）→ 按模块集中复习（同时做第二轮难题）→ 混合练习
LEARN_SHARE = 0.6       # 学的阶段：教案和视频最多占一天的六成
REVIEW_SHARE = {"learn": 0.25}   # 复习每天的上限（约 2.3 小时）；用不完的时间排新内容
NEAR_N = (2, 3)         # 昨天学的新题：抽 2 道；昨天做了 5 道以上抽 3 道
OLD_N = 3               # 一个旧知识点抽 3 道
OLD_GAP = [3, 4, 7, 16]     # 旧知识点回来的间隔：学完后约第 3、7、14、30 天；每次抽最久没做、遍数最少的题
OLD_TOPICS = 2          # 平时一天一个旧知识点；有题拖太久（超过间隔的 OLD_LATE 倍）才加第二个
OLD_LATE = 1.6
HARD_BACK = 3           # 主题复习阶段：前几天刚做的难题，只做过一遍的题，一天最多提前回来 3 道
THEME_ROUNDS = 2        # 主题复习两轮以后，改成打乱主题的混合练习
TOPIC_MIN = 8           # 每个知识点（Hash Table、Binary Tree……）至少 8 道题，从刷题台已有的题里补
WEEK = "一二三四五六日"
NEW_CAP = 6             # 一天新题最多 6 道
READ_SPEED = 180        # 教案每分钟读 180 字（边读边在纸上画）
CODE_MIN = 0.5          # 每行代码 0.5 分钟
TRACE_MIN = 10          # 每节加 10 分钟：手算示例 + 合上教案默写模板
VIDEO_MIN = 30          # 每集视频按 30 分钟估
SKILL_MIN = 5           # 每张方法卡片加 5 分钟（读核心思路和模板）
SOLVE = {"简单": 30, "中等": 45, "困难": 70}    # 新题：思考 + 提示 + 通过 + 空白重写
DEMO_MIN = 40           # 示范题：跟着推一遍 + 空白重写
NOTE_MIN = 5            # 每道题写笔记
REVIEW = {"简单": 10, "中等": 15, "困难": 25}   # 复习：空白重写（做过的题比第一次快）
REVIEW_DECAY = [1, 0.8, 0.5, 0.35, 0.35]   # 第 1 次复习完整重写；第 3 次起只口述思路 + 写核心几行
REVIEW_NEXT_DAY = 2 / 3     # 昨天刚做过的，按 2/3 算
RECALL_MIN = 2          # 回忆热身每个问题 2 分钟
WRAP_MIN = 15           # 单元整理（填方法笔记）
SUMMARY_MIN = 40        # 组末：读本章小结 + 写对比笔记
ASSESS_MIN = 45         # 阶段检测每题限时 45 分钟
MOCK_MIN = 45
TOPIC_REVIEW_MIN = 60       # 每周日：复盘这一周学完的知识点（翻笔记、教案小结，回答对比问题）
TOPIC_DAY = 6               # 周日（Monday = 0）
PASSES = {"简单": 3, "中等": 7, "困难": 7}   # 每道题一共做几遍（含第一次）：学完后按模块一轮轮补。全部达标计划才结束，不设固定结束日期
EXTRA_CAP = 7               # 第一轮剩下的基础题，一天最多补 7 道
ROUND2_CAP = 3              # 第二轮（难题）一天最多 3 道
TOOL_FROM = 11              # 基础模块从第 11 天（12/17）开始
CAT_GAP = [1, 2, 4, 7, 16, 30, 60]   # 一类题第 k 次碰过以后，隔几天再碰：学完后约第 1、3、7、14、30 天（艾宾浩斯）
VARIANT_GAP = 2             # 一类题当天只做前 2 道（视频例题、最直接的变形），其余变形至少隔 2 天再做，当作这一类的复习
VARIANT_BATCH = 3           # 隔几天回来做变形时，一次最多 3 道
BASIC_A_DAY = 2             # 主线（新知识）为主；基础模块每天先做 2 道（按题组），主线排完还有时间再多做；1/1 还没做完的放进第二轮
RECAP_MIN = 20              # 线性模块开头重温知识点，每个单元约 20 分钟
MAX_MODULES = 2             # 一天最多两个模块（新知识、新题），变形题不算
PASS_GAP = 3                # 补遍数时，离上一次做至少隔 3 天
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


def day_of(d):
    return START + datetime.timedelta(days=d - 1)


def base_work(d):
    """这一天计划的专注分钟数（不含休息）。"""
    dt = day_of(d)
    if dt in FREE_DAYS:
        return 0
    if d == 1:
        return FIRST_WORK
    if SPRINT[0] <= dt <= SPRINT[1]:
        return SPRINT_WORK
    if dt <= LONG_UNTIL:
        return LONG_WORK
    return AFTER_MOVE_WORK if dt >= AFTER_MOVE_FROM else WORK


def with_breaks(work):
    return work + 10 * (int(work) // 50)


# ---------- 数据 ----------
SRC = json.load(open(os.path.join(ROOT, "data", "source.json"), encoding="utf-8"))
LC = {int(k): v for k, v in SRC["localcode"].items()}
IN_LOCAL = set(LC)          # 刷题台里有的题（补充题后来也加进了刷题台）
LC.update({pid: {"slug": s, "title": t, "difficulty": d, "tags": g, "lists": []} for pid, (s, t, d, g) in EXTERNAL.items()})


def purl(pid):
    """做题链接：刷题台有的去刷题台，没有的去力扣。"""
    return (LOCAL if pid in IN_LOCAL else "https://leetcode.cn/problems/") + LC[pid]["slug"]


try:        # 灵茶山艾府（endlesscheng）在力扣中国站的题解：tools/lingshen.py 抓取
    LING = {int(k): v for k, v in json.load(open(os.path.join(ROOT, "data", "lingshen.json"), encoding="utf-8")).items() if v}
except FileNotFoundError:
    LING = {}


def _load_lists():
    """data/lingshen_lists.txt：灵神 12 份题单里每道题的位置（题单、小节、题单里这道题的文字）。"""
    lists, at = {}, {}
    for ln in open(os.path.join(ROOT, "data", "lingshen_lists.txt"), encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.startswith("@"):
            k, name, url = ln[1:].split("|")
            lists[k] = (name, url)
        elif ln[:1].isdigit():
            pid, k, sec, text = ln.split("|")
            at[int(pid)] = (k, sec, text)
    return lists, at
LISTS, LIST_AT = _load_lists()


def ling_suffix(p, blind=False):
    """题后的「灵神题单」链接：打开题单并直接定位到这一题（文字定位，Chrome/Edge 支持）。
    要自己判断方法的那些天（blind）不写小节名，免得剧透。"""
    return ""   # 12/20：用户不要题单链接（增加阅读负担），题单只用来选题和分组，位置表留在 data/lingshen_lists.txt
    if p not in LIST_AT:
        return ""
    k, sec, text = LIST_AT[p]
    name, url = LISTS[k]
    label = "灵神题单" if blind else f"灵神题单：{name} {sec}"
    return f" · [{label}]({url}#:~:text={quote(text)})"
EX = {e["id"]: e for e in SRC["exercises"]}
for _pid, _extra in EXTRA_TOPICS.items():
    EX[_pid]["topics"] = sorted(set(EX[_pid]["topics"]) | set(_extra))
EPI = {e["number"]: e for e in SRC["course"]["episodes"]}
HOT = {e["id"] for e in SRC["exercises"] if "hot" in e["plans"]}
HOT_ICON = "🔥 "      # 热题 100 的题在标题前加这个图标

TEACH = {}
for _ui, _u in enumerate(UNITS):
    for _t in _u["teaches"]:
        TEACH.setdefault(_t, _ui)
HOME = {pid: ui for ui, u in enumerate(UNITS) for pid in u["home"]}
EPI_UNIT = {n: ui for ui, u in enumerate(UNITS) for n in u["episodes"] + u.get("ref_episodes", [])}
RANK = {ui: i for i, ui in enumerate(ORDER)}
# 选题和归类固定用这个顺序：调整模块先后（ORDER）时，原有 148 道题和它们所属的单元都不变
PICK_ORDER = [0, 1, 10, 12, 11, 14, 15, 16, 17, 18, 19, 20, 21, 22, 2, 3, 4, 9, 13, 7, 8, 5, 6, 23]
PICK_RANK = {ui: i for i, ui in enumerate(PICK_ORDER)}
GROUP_UNITS = {g: [ui for ui, u in enumerate(UNITS) if u["group"] == g] for g in range(len(GROUPS))}


def diff(pid):
    return LC[pid]["difficulty"]


def ptitle(pid):
    return LC[pid]["title"] if pid >= 900000 else f"{pid}. {LC[pid]['title']}"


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
    # 已学章节（数组、字符串、链表、栈与队列）早就会了，不决定题排在哪；只有它们时才排进它们自己的单元
    fresh = [u for u in units if not GROUPS[UNITS[u]["group"]].get("side")]
    units = fresh or units
    ready = max(units, key=PICK_RANK.get) if units else 2          # 只用到数组/字符串基本操作的题，放在第一个算法单元
    unit = max(ready, HOME.get(pid, ready), key=PICK_RANK.get)
    if diff(pid) == "困难":
        tier = "T4"
    elif len(families(topics)) >= 2:
        tier = "T3"
    else:
        tier = "T1" if diff(pid) == "简单" else "T2"
    return unit, tier


# 每个单元在刷题台「相关标签」里对应的标签：用来给题目选一个和刷题台一致的知识点名
UNIT_TAGS = {"Hash Table": {"哈希表"}, "Two Pointers": {"双指针"}, "Binary Search": {"二分查找"},
             "Prefix Sum & Sliding Window": {"前缀和", "滑动窗口"}, "Sorting & Simulation": {"排序", "模拟", "矩阵"},
             "String": {"字符串"}, "Linked List": {"链表"}, "Stack & Queue": {"栈", "队列", "单调栈", "单调队列"},
             "Binary Tree": {"二叉树", "树", "二叉搜索树"}, "Heap": {"堆（优先队列）"},
             "Graph": {"图", "广度优先搜索", "深度优先搜索", "并查集", "拓扑排序"}, "Backtracking": {"回溯"},
             "Dynamic Programming": {"动态规划"}, "Greedy": {"贪心"}, "Intervals": {"排序"}, "Bit & Math": {"位运算", "数学"}}


def lc_tags(pid):
    """刷题台的「相关标签」。"""
    return set(LC.get(pid, {}).get("tags", []))   # extract.py 从刷题台抄进 data/source.json，夜里在 GitHub 上重排也能用


def label_unit(pid, topics, unit):
    """题目标签写哪个知识点：教案把它列为某单元的代表题就写那个单元；
    否则在它用到的已学单元里，挑一个和刷题台标签对得上的（越靠后越具体）。"""
    if pid in HOME:
        return HOME[pid]
    tags = lc_tags(pid)
    if not tags or UNIT_TAGS[TOPIC_EN[unit]] & tags:
        return unit
    cands = sorted({TEACH[t] for t in topics if t in TEACH and t not in KNOWN}, reverse=True)
    for ui in cands:
        if UNIT_TAGS[TOPIC_EN[ui]] & tags:
            return ui
    if "字符串" in tags:
        return next(ui for ui in range(len(UNITS)) if TOPIC_EN[ui] == "String")
    return unit


def build_catalog():
    cat = {}
    for e in SRC["exercises"]:
        pid = e["id"]
        if pid not in LC:
            continue
        c = classify(pid, e["topics"])
        if c:
            src = "热题 100" if pid in HOT else ("面试经典 150" if "interview" in e["plans"] else "教案练习")
            cat[pid] = {"pid": pid, "unit": c[0], "tier": c[1], "src": src, "lab": label_unit(pid, e["topics"], c[0])}
    for n, e in EPI.items():
        if n not in EPI_UNIT:
            continue
        for pid in e["examples"] + [h["id"] for h in e["homework"]]:
            if isinstance(pid, int) and pid in LC and pid not in EXTERNAL and pid not in cat:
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
        target = -(-TOPIC_MIN // TOPIC_EN.count(TOPIC_EN[ui]))     # 一个知识点分几个单元时平摊
        for c in cands:
            total = len(have) + (1 if u["demo"] else 0)
            if total >= target and not need_easy:
                break
            if need_easy and c["tier"] != "T1" and total >= target:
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
    """两条队列。
    学：没学过的单元的教案、视频、典型题型（每个单元 1 道，学完当场确认看懂）。
    刷：所有其余的题，按单元顺序一类一类集中做，同一类里先简单后中等，困难题和综合题放在这一组最后。"""
    queue = []
    last_of = {g: max(uis, key=RANK.get) for g, uis in GROUP_UNITS.items()}
    for ui in ORDER:
        u = UNITS[ui]
        g = u["group"]
        for a in RECAP.get(ui, []):
            queue.append({"kind": "L", "key": a, "unit": ui, "min": r5(RECAP_MIN / len(RECAP[ui])), "recap": True})
        for it in u["lessons"]:
            total = lesson_min(it)
            parts = max(1, math.ceil(total / SPLIT_MIN))
            for i in range(parts):
                key = lesson_key(it) + (f"~{i + 1}" if parts > 1 else "")
                queue.append({"kind": "L", "key": key, "unit": ui, "min": r5(total / parts), "item": it,
                              "part": (i + 1, parts) if parts > 1 else None})
        for n in u["episodes"]:
            queue.append({"kind": "E", "key": str(n), "unit": ui,
                          "min": VIDEO_MIN + SKILL_MIN * len(EPI[n].get("skills", []))})
        if u["demo"]:
            queue.append({"kind": "D", "key": str(u["demo"]), "unit": ui, "min": DEMO_MIN + NOTE_MIN, "tier": "D"})
        core[ui].sort(key=lambda c: ({"简单": 0, "中等": 1, "困难": 2}[diff(c["pid"])], c["tier"], src_rank(c), c["pid"]))
        for c in core[ui]:
            queue.append({"kind": "P", "key": str(c["pid"]), "unit": ui, "tier": c["tier"],
                          "min": SOLVE[diff(c["pid"])] + NOTE_MIN, "src": c["src"], "lab": c.get("lab", ui)})
        # 线性模块的综合题、检测题跟着自己的单元；其余大章节的放在整章最后
        side = GROUPS[g].get("side")
        if side or ui == last_of[g]:
            if ui == last_of[g] and GROUPS[g].get("summary", True):
                queue.append({"kind": "S", "key": str(g), "unit": ui, "min": SUMMARY_MIN, "group": g})
            for c in [c for c in group_end[g] if not side or c["unit"] == ui]:
                queue.append({"kind": "P", "key": str(c["pid"]), "unit": ui, "tier": c["tier"],
                              "min": SOLVE[diff(c["pid"])] + NOTE_MIN, "src": c["src"], "group_end": True, "lab": c.get("lab", c["unit"])})
            for c in [c for c in assess[g] if not side or c["unit"] == ui]:
                queue.append({"kind": "A", "key": str(c["pid"]), "unit": ui, "min": ASSESS_MIN, "lab": c.get("lab", c["unit"])})
    queue = pair_videos(queue)
    tag = lambda x: f"{x['kind']}:{x['key']}"
    for tags, before, ui in PLACE:
        own = [dict(next(x for x in queue if tag(x) == t), unit=ui) for t in tags]
        queue = [x for x in queue if tag(x) not in tags]
        i = next(i for i, x in enumerate(queue) if tag(x) == before)
        queue[i:i] = own
    have = {x["key"] for x in queue if x["kind"] in "DPA"}
    for p in EXTERNAL:                  # 不再配视频的补充题：放回它自己的单元（1039 → 区间动态规划，第二轮做）
        if str(p) not in have:
            queue.append({"kind": "P", "key": str(p), "unit": 20, "tier": "T2", "min": SOLVE[diff(p)] + NOTE_MIN, "lab": 20})
    queue = place_patterns(place_after_needs(place_tools(queue)))
    queue = [x for x in queue if not (x["kind"] in "DPA" and int(x["key"]) in DROP)]
    for x in queue:
        if x["kind"] in "DPA" and (diff(int(x["key"])) == "困难" or int(x["key"]) in ROUND2_RATED):
            x["round2"] = True
    return [x for x in queue if not x.get("round2")] + [x for x in queue if x.get("round2")], []


def pair_videos(queue):
    """每个视频、每节知识点后面紧跟它自己的题（units.PAIRS、LESSON_PAIRS），不再等整个单元都学完。"""
    for (kind, n), pids in [(("E", n), p) for n, p in PAIRS.items()] + [(("L", a), p) for a, p in LESSON_PAIRS.items()]:
        own = {str(p) for p in pids}
        found = {x["key"]: x for x in queue if x["kind"] in "DPA" and x["key"] in own}
        queue = [x for x in queue if not (x["kind"] in "DPA" and x["key"] in own)]
        j = max(j for j, x in enumerate(queue) if x["kind"] == kind and x["key"].split("~")[0] == str(n))
        ui = queue[j]["unit"]
        items = []
        for p in pids:
            x = found.get(str(p)) or {"key": str(p), "kind": "P", "tier": "T1" if diff(p) == "简单" else "T2", "src": f"第 {n} 集", "lab": ui}
            k = "D" if x["kind"] == "D" else "P"
            items.append(dict(x, kind=k, unit=ui, video=n, group_end=False,
                              min=(DEMO_MIN if k == "D" else SOLVE[diff(p)]) + NOTE_MIN))
        queue[j + 1:j + 1] = items
    return queue


# 题号 → (模块, 题组, 第几题, 题组共几题)；units.BASIC 里的基础模块
FAMILY = {p: (mi, fi, k + 1, len(ps)) for mi, (_, _, fams) in enumerate(BASIC) for fi, (_, _, ps) in enumerate(fams) for k, p in enumerate(ps)}


def place_tools(queue):
    """基础模块（units.BASIC）：放在队列最前面，一个模块一个模块、一个题组一个题组地排。"""
    at = {x["key"]: x for x in queue if x["kind"] in "DPA"}
    own = []
    for mi, (_, ui, fams) in enumerate(BASIC):
        for fi, (_, ep, pids) in enumerate(fams):
            for n in ([ep] if ep else []) + BASIC_EXTRA_EP.get((mi, fi), []):   # 灵神这一集的视频排在题组前面
                own.append({"kind": "E", "key": str(n), "unit": ui, "tool": mi, "fam": (mi, fi),
                            "min": VIDEO_MIN + SKILL_MIN * len(EPI[n].get("skills", []))})
            for k, p in enumerate(pids):
                x = at.get(str(p)) or {"kind": "P", "key": str(p), "tier": "T1" if diff(p) == "简单" else "T2",
                                       "src": f"第 {ep} 集" if ep else "同组变形", "lab": ui}
                kind = "D" if x["kind"] == "D" else "P"
                lab = x.get("lab", x.get("unit", ui)) if str(p) in at and x.get("unit") != 20 else ui
                own.append(dict(x, kind=kind, unit=ui, lab=lab, tool=mi, fam=(mi, fi), group_end=False,
                                min=(DEMO_MIN if kind == "D" else SOLVE[diff(p)]) + NOTE_MIN))
    mine = {x["key"] for x in own if x["kind"] in "DPA"}
    rest = [x for x in queue if not (x["kind"] in "DPA" and x["key"] in mine)]
    left = [x["key"] for x in rest if x["kind"] in "DPA" and x["unit"] in {ui for _, ui, _ in BASIC} | {8}
            and diff(int(x["key"])) != "困难" and int(x["key"]) not in ROUND2_RATED]
    assert not left, f"基础模块里还有题没分进题组：{left}"
    # 一条线按灵神的顺序：栈与队列、双指针、滑窗、二分插在图前面；链表、字符串、矩阵放在最后（units.BASIC_EARLY / BASIC_LATE）
    early = [x for x in own if x["tool"] in BASIC_EARLY]
    late = [x for x in own if x["tool"] in BASIC_LATE]
    i = next(i for i, x in enumerate(rest) if x["unit"] == 14)
    return rest[:i] + early + rest[i:] + late


def place_patterns(queue):
    """每个模块开头先读教案「套路索引」里这个模块的表（units.PATTERN_START）。"""
    for (kind, k), (anchor, mode, mins) in PATTERN_START.items():
        if kind == "B":
            i = next(i for i, x in enumerate(queue) if x.get("tool") == k)
            ui = BASIC[k][1]
        else:
            i = next(i for i, x in enumerate(queue) if x["unit"] == k and x.get("tool") is None)
            ui = k
        queue.insert(i, {"kind": "L", "key": anchor, "unit": ui, "min": mins, "recap": True, "pat": mode})
    # 12/20 加的「算法基础 · 复杂度分析」：12/21 学，排在滑动窗口模块开头前面
    i = next(i for i, x in enumerate(queue) if x["kind"] == "L" and x["key"] == "pattern-window")
    queue.insert(i, {"kind": "L", "key": "algo-basics", "unit": queue[i]["unit"], "min": 30, "recap": True, "pat": "学"})
    return queue


def place_after_needs(queue):
    """多知识点的题挪到它最后一个前置知识点后面（units.NEEDS）。"""
    for pid, (_, after) in NEEDS.items():
        i = next((i for i, x in enumerate(queue) if x["kind"] in "DPA" and x["key"] == str(pid)), None)
        if i is None:
            continue
        j = next(j for j, x in enumerate(queue) if (x["kind"], x["key"]) == after)
        if i > j:
            continue                # 本来就排在前置后面
        s = queue.pop(i)
        j -= 1
        s = dict(s, kind="P", unit=queue[j]["unit"], tier=s.get("tier", "T2"), group_end=False)   # 标签 lab 不变，仍写它自己的知识点
        s["min"] = SOLVE[diff(pid)] + NOTE_MIN
        queue.insert(j + 1, s)
    return queue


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


LINE = re.compile(r"^\s*- \[([ xX])\](.*)$", re.M)
TAG = re.compile(r"<!-- (\w):([\w\-~]+) -->")


def read_frozen(upto):
    """读回已经过去的天：每个标记一行记录（合并显示的几节教案共用一个勾）。"""
    days = {}
    for d in range(1, upto + 1):
        p = os.path.join(ROOT, "days", f"D{d:02d}.md")
        if not os.path.exists(p):
            continue
        text = open(p, encoding="utf-8").read()
        rows = []
        for m in LINE.finditer(text):
            done = m.group(1).lower() == "x"
            lv = re.search(r"\bL([1-4])\b", re.sub(r"\(.*?\)|<!--.*?-->", "", m.group(2)))
            level = int(lv.group(1)) if lv else None
            for kind, key in TAG.findall(m.group(2)):
                rows.append({"done": done, "kind": kind, "key": key, "level": level, "failed": level == 1})
        days[d] = {"text": text, "rows": rows}
    return days


# ---------- 类别：同一个思路的题算一类，复习按类别排 ----------
_CAT = {}


def cat_of(pid):
    """基础模块的题组 → 手动合并 → 视频配的题 → 知识点配的题 → 本题视频 → 教案同一小节 → 单独一类。"""
    if pid in _CAT:
        return _CAT[pid]
    c = None
    if pid in FAMILY:
        c = ("B", FAMILY[pid][0], FAMILY[pid][1])
    if c is None:
        c = next((("M", n) for n, ps in CAT_MERGE.items() if pid in ps), None)
    if c is None:
        c = next((("E", n) for n, ps in PAIRS.items() if pid in ps), None)
    if c is None:
        c = next((("L", a) for a, ps in LESSON_PAIRS.items() if pid in ps), None)
    if c is None:
        c = next((("E", int(e["number"])) for k, e in videos_of(pid) if k == "本题视频"), None)
    if c is None and pid in POINTS:
        c = ("K", POINTS[pid][0])
    _CAT[pid] = c or ("S", pid)
    return _CAT[pid]


# 教案缩成「数据结构核心定义 + 算法基础」时删掉的小节：编号 → 原标题。类别名还沿用原来的叫法
REMOVED_TITLES = json.load(open(os.path.join(ROOT, "data", "removed_lesson_titles.json"), encoding="utf-8"))
LESSON_CAT_NAME = {"heading-learn-bit-learn-bit-s4": "位运算的固定写法"}


def cat_name(c):
    if c[0] == "B":
        return BASIC[c[1]][2][c[2]][0]
    if c[0] == "M":
        return c[1]
    if c[0] == "E":
        return f"第 {c[1]} 集 · {EPI[c[1]]['videoTitle'].split(' · ')[1]}"
    if c[0] in "LK":
        _heads()
        if c[1] not in _AT:            # 去掉了几个子节的整章（lesson_key 带 exclude），或教案缩减时删掉的小节：用原来的标题
            return LESSON_CAT_NAME.get(c[1]) or REMOVED_TITLES[c[1]]
        return _clean(_HEADS[_AT[c[1]]][2])
    return ptitle(c[1])


# ---------- 排程 ----------
class Planner:
    def __init__(self):
        self.cat = build_catalog()
        self.core, self.group_end, self.assess, self.extras = select(self.cat)
        self.stream, self.side = build_stream(self.core, self.group_end, self.assess)   # 学、刷两条队列
        gone = lambda x: x["kind"] == "L" and not (has_anchor(x["key"]) and has_anchor(x.get("item", {}).get("anchor", x["key"])))
        self.stream = [x for x in self.stream if not gone(x)]      # 教案里已经删掉的小节不再排
        self.side = [x for x in self.side if not gone(x)]
        self.full_stream = self.stream + self.side
        self.order = {}             # 题号 → 在学习流里的位置：复习按这个顺序排
        self.members = {}           # 类别 → 这一类的题（按学习顺序）
        for i, x in enumerate(self.full_stream):
            if x["kind"] in "DPA":
                p = int(x["key"])
                if p not in self.order:
                    self.order[p] = i
                    self.members.setdefault(cat_of(p), []).append(p)
        hard = {int(x["key"]) for x in self.full_stream if x["kind"] in "DPA" and x.get("round2")}
        # 每类的前 2 道（不含难题）当天一起做；其余是变形，隔几天再做
        self.lead = {p for ps in self.members.values() for p in [q for q in ps if q not in hard][:2]}
        self.cat_days = {}          # 类别 → 碰过这一类的日子（做新题或复习）
        self.cat_last_new = {}      # 类别 → 最近一次做这一类新题的那天
        self.cat_batch = {}         # 类别 → 哪天开始了一批变形
        self.cat_count = {}         # (类别, 天) → 那天做了几道这一类的新题
        self.seen_days = {}         # 题号 → 做过（新题、复习）的日子
        self.drill_total = sum(1 for x in self.full_stream if x["kind"] in "DPA")
        self.done = set()           # (kind, key)
        self.rev = {}               # pid -> {"r": 复习过几次, "again": 没做好时哪天必须再来}
        self.first = {}             # pid -> 第一次做的那天
        self.last_seen = {}
        self.passes = {}            # pid -> 一共做了几遍（新题、复习、混合练习、模拟面试都算）
        self.unit_of = {}
        self.recall_queue = []      # 昨天学的内容的问题，今天早上回忆
        self.days = []
        self.round_from = None      # 这一轮主题复习从哪天之后算起：之后做过的题算这一轮已经复习
        self.round_no = 0
        self.topic_day = {}         # 知识点（组）→ 学完的那天，用来排周日复盘

    # --- 状态 ---
    def unit_learned(self, ui):
        u = UNITS[ui]
        need = [("L", lesson_key(i)) for i in u["lessons"]] + [("E", str(n)) for n in u["episodes"]]
        if not need:                    # 已学章节只排题：做完示范题（典型题型）就算这一章回到手上
            need = [("D", str(u["demo"]))] if u["demo"] else []
        return all(k in self.done for k in need)

    def taught(self, ui):
        """这个单元的教案和视频都学完了（已学章节没有，直接算学过）。"""
        return all((x["kind"], x["key"]) in self.done for x in self.full_stream if x["unit"] == ui and x["kind"] in "LE" and not x.get("recap"))

    def units_done(self):
        return [ui for ui in range(len(UNITS)) if self.unit_learned(ui)]

    def note_topics(self, d):
        """记下这天学完了哪些知识点（教案、视频、本章小结都做完；已学章节不算）。"""
        topics = [(g, uis, "LES") for g, uis in GROUP_UNITS.items() if not GROUPS[g].get("side")]
        topics += [(g, t["units"], "LDP") for g, t in SIDE_TOPICS.items()]      # 线性模块：基础题都做完
        for g, uis, kinds in topics:
            if g in self.topic_day:
                continue
            items = [x for x in self.full_stream if x["unit"] in uis and x["kind"] in kinds and not x.get("round2")
                     and not (x.get("recap") and kinds == "LES")]
            if items and all((x["kind"], x["key"]) in self.done for x in items):
                self.topic_day[g] = d

    def topics_due(self, d):
        """学完之后的第一个周日复盘；那天没做完就顺延到后面几天。"""
        out = []
        for g, ld in sorted(self.topic_day.items(), key=lambda x: (x[1], x[0])):
            if ("K", str(g)) in self.done:
                continue
            first = ld + 1 + (TOPIC_DAY - day_of(ld + 1).weekday()) % 7
            if first <= d:
                out.append(g)
        return out

    def saw(self, pid, d):
        self.last_seen[pid] = d
        self.passes[pid] = self.passes.get(pid, 0) + 1
        self.cat_days.setdefault(cat_of(pid), set()).add(d)
        self.seen_days.setdefault(pid, []).append(d)

    def cat_target(self, c):
        qs = self.members.get(c) or [q for q in [c[1]] if q in LC and q not in DROP]
        return max((PASSES[diff(q)] for q in qs), default=0)    # 整类都已删掉（如 217、242）：不再复习

    def cat_lacking(self, c):
        return self.cat_target(c) - len(self.cat_days.get(c, ()))

    def lacking(self, pid):
        """这道题所在的一类还差几遍才达标：做同一类的变形题也算一遍。"""
        if pid in DROP:                 # 已删的题（做过的 14、205、217、242）：不再复习
            return 0
        return self.cat_lacking(cat_of(pid))

    def live(self):
        """还要继续复习的题：已删的题（做过的 14、205、217、242）不算。"""
        return [p for p in self.rev if p not in DROP]

    def finished(self):
        """新题做完，每道题的遍数也都够了。"""
        return not self.stream and all(self.lacking(p) <= 0 for p in self.rev)

    def solved(self, pid, d, unit=None):
        self.rev[pid] = {"r": 0, "again": None}
        self.first[pid] = d
        c = cat_of(pid)
        last = self.cat_last_new.get(c)
        if pid not in self.lead and last is not None and d - last >= VARIANT_GAP:
            self.cat_batch[c] = d
        self.cat_last_new[c] = d
        self.cat_count[(c, d)] = self.cat_count.get((c, d), 0) + 1
        self.saw(pid, d)
        if unit is not None:
            self.unit_of[pid] = unit

    def reviewed(self, pid, d, level=3):
        st = self.rev.get(pid)
        if not st:
            return
        if level <= 1:                  # 没做出来：明天再来，从头算
            st["r"], st["again"] = 0, d + 1
        elif level == 2:                # 勉强做出来：隔一天再来
            st["again"] = d + 2
        else:
            st["r"] += 2 if level == 4 else 1
            st["again"] = None
        self.saw(pid, d)

    # --- 挑今天复习什么。知识点决定哪天复习，遍数决定抽哪道题；全部从打卡记录推出来，不另存状态 ---
    def topic(self, pid):
        u = self.unit_of.get(pid)
        return TOPIC_EN[u] if u is not None else "综合"

    def late(self, pid, d):
        """离上一次做过了几倍的间隔；到 1 就该复习了。"""
        return (d - self.last_seen[pid]) / OLD_GAP[min(self.rev[pid]["r"], len(OLD_GAP) - 1)]

    def review_min(self, pid, d):
        r = self.rev[pid]["r"]
        f = REVIEW_NEXT_DAY if r == 0 and d - self.last_seen[pid] <= 1 else REVIEW_DECAY[min(r, 4)]
        return max(5, r5(REVIEW[diff(pid)] * f))

    def again(self, d):
        return sorted((p for p, s in self.rev.items() if p not in DROP and s["again"] and s["again"] <= d), key=lambda p: (self.rev[p]["again"], p))

    def held(self, s, d):
        """新题今天先不做：前置题还没做，或者是同一类的变形、离上次做这一类不到 2 天。"""
        p = int(s["key"])
        pending = lambda q: q not in self.rev and any(x["kind"] in "DPA" and x["key"] == str(q) for x in self.stream)
        if any(t[0] in "DPA" and pending(int(t[2:])) for t in COMBO.get(p, ("", []))[1]):
            return True
        if any(k in "DP" and pending(int(key)) for k, key in NEEDS.get(p, ([], None))[0]):
            return True
        if p in self.lead:
            return False
        c = cat_of(p)
        last = self.cat_last_new.get(c)
        if last is None or d - last >= VARIANT_GAP:
            return False
        return not (self.cat_batch.get(c) == d and self.cat_count.get((c, d), 0) < VARIANT_BATCH)

    def variant_today(self, c, d):
        """这一类今天有变形题可做：做变形就算这一类的复习，不另外复习原题。"""
        return any(x["kind"] in "DPA" and not x.get("round2") and cat_of(int(x["key"])) == c and not self.held(x, d)
                   for x in self.stream[:40])

    def cat_due(self, c, d):
        days = self.cat_days.get(c)
        if not days or d in days or self.cat_lacking(c) <= 0:
            return None
        return d - (max(days) + CAT_GAP[min(len(days), len(CAT_GAP)) - 1])

    def pick_learn(self, d):
        """按类别复习：一类题第 1、3、7、14、30 天左右回来一次；那天有这一类的变形题就做变形，没有就从做过的题里挑最久没做的一道。"""
        out = self.again(d)
        due = [(self.cat_due(c, d), c) for c in self.cat_days]
        due = [(late, c) for late, c in due if late is not None and late >= 0 and not self.variant_today(c, d)]
        due.sort(key=lambda x: (-x[0], self.order.get(self.members.get(x[1], [0])[0], 0)))
        have = {cat_of(p) for p in out}
        for _, c in due:
            if c in have:
                continue
            cand = [p for p in self.members.get(c, []) if p in self.rev]
            if cand:
                out.append(min(cand, key=lambda p: (self.passes[p], self.last_seen[p], self.order.get(p, 0))))
        return out

    def one_per_cat(self, picks):
        seen, out = set(), []
        for p in picks:
            if cat_of(p) not in seen:
                seen.add(cat_of(p))
                out.append(p)
        return out

    def theme(self, pid):
        """这道题属于第几个复习主题（units.THEMES）。基础模块同一题组的题跟着组里第一题，复习时不拆开。"""
        if pid in FAMILY:
            mi, fi, k, _ = FAMILY[pid]
            first = next((q for q in BASIC[mi][2][fi][2] if q not in DROP), pid)    # 组里第一题被删了就看下一题
            if first != pid:
                return self.theme(first)
        if pid in THEME_OF:
            return THEME_OF[pid]
        t = self.topic(pid)
        if t == "综合":
            x = next(x for x in self.full_stream if x["kind"] in "DPA" and x["key"] == str(pid))
            t = TOPIC_EN[x.get("lab", x["unit"])]
        return next(i for i, (_, ts) in enumerate(THEMES) if t in ts)

    def theme_left(self):
        """这一轮每个主题还没复习的题（不含这一轮才第一次做的难题）。"""
        left = {}
        for p in self.live():
            if self.lacking(p) > 0 and self.last_seen[p] <= (self.round_from or 0):
                left.setdefault(self.theme(p), []).append(p)
        return left

    def note_round(self, d):
        """全部从打卡记录推：基础新题做完的那天开始第一轮；7 个主题都轮到了，就开始下一轮。"""
        left = [x for x in self.stream if not x.get("round2")]
        if left:
            if d < ROUND_DAY - 1 or any(x["kind"] not in "DPA" for x in left):
                return
            for x in left:              # 知识点都学完了，只剩基础题：放进对应模块那天做
                x["round2"] = x["extra"] = True
        if self.round_from is None or not self.theme_left():
            self.round_from = d
            self.round_no += 1

    def pick_module(self, d):
        """主题复习阶段：一天一个主题，7 天一轮；前一天没做完的先补上。"""
        out = self.again(d)
        # 刚做的难题隔两三天先回来一次；别的题只做过一遍又等了 7 天以上的，也不等轮到它的主题
        out += sorted((p for p in self.live() if p not in out and self.passes[p] == 1 and d - self.last_seen[p] >= (2 if self.last_seen[p] > self.round_from else 7)),
                      key=lambda p: (self.last_seen[p], p))[:HARD_BACK]
        left = self.theme_left()
        order = sorted(left)
        # 已经做过一半以上的主题算「做过了」：漏掉的几道今天补上，再做下一个主题
        size = {t: sum(1 for p in self.live() if self.theme(p) == t and self.first[p] <= self.round_from) for t in order}
        tail = [t for t in order if len(left[t]) < size[t] / 2]
        self.today_theme = tail + [t for t in order if t not in tail][:1]
        for t in self.today_theme:
            out += sorted((p for p in left[t] if p not in out), key=lambda p: (self.last_seen[p], self.passes[p], p))
        return self.one_per_cat(out)        # 同一类只做一道（最久没做的）

    def pick_mixed(self, d):
        """混合练习：同一个模块的题不挨着，自己判断用什么方法。"""
        pool = sorted((p for p in self.live() if self.lacking(p) > 0 and d - self.last_seen[p] >= PASS_GAP),
                      key=lambda p: (self.last_seen[p], self.passes[p], p))
        out = self.again(d)
        pool = [p for p in pool if p not in out]
        while pool:
            last = self.topic(out[-1]) if out else None
            p = next((p for p in pool if self.topic(p) != last), pool[0])
            pool.remove(p)
            out.append(p)
        return self.one_per_cat(out)

    def questions_for(self, item):
        if item.get("recap"):
            return []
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
        sprint = SPRINT[0] <= day_of(d) <= SPRINT[1]      # 冲刺这段按定好的时长排，不按完成情况增减
        self.cap = int(base_work(d) * (1.0 if sprint else getattr(self, "pace", 1.0)))
        day["seq"] = []
        if day_of(d) in FREE_DAYS:
            day["free"] = FREE_DAYS[day_of(d)]
            day["work"], day["used"] = 0, 0
            self.days.append(day)
            return
        self.no_ramp = d == 1           # 第 1 天已经开始做了，不改
        base = any(not x.get("round2") for x in self.stream)
        mixed = not self.stream and self.round_no > THEME_ROUNDS
        phase = "learn" if base else ("mixed" if mixed else "module")
        day["phase"] = phase
        day["blind"] = mixed            # 混合练习只给题名，不给知识点名：自己判断用什么方法

        # 0. 周日：复盘这一周学完的知识点（翻之前的笔记和教案）
        tops = self.topics_due(d)
        for g in tops:
            t = r5(TOPIC_REVIEW_MIN / len(tops))
            item = {"group": g, "min": t}
            day.setdefault("topics", []).append(item)
            day["seq"].append(("K", item))
            self.done.add(("K", str(g)))
            used += t

        # 1. 混合练习阶段隔天一场模拟面试：一道中等题 + 一道难题
        if mixed and d % 2 == 0:
            pool = [p for p in self.pick_mixed(d) if diff(p) != "简单"]
            for p in [p for p in pool if diff(p) == "中等"][:1] + [p for p in pool if diff(p) == "困难"][:1]:
                day["mock"].append({"pid": p, "min": MOCK_MIN})
                day["seq"].append(("I", day["mock"][-1]))
                used += MOCK_MIN
                self.rev[p]["r"] += 1
                self.saw(p, d)

        # 2. 复习
        self.today_theme = []
        picks = {"learn": self.pick_learn, "module": self.pick_module, "mixed": self.pick_mixed}[phase](d)
        # 当天要做的难题先留出时间
        cap = int(self.cap * REVIEW_SHARE["learn"]) if base else self.cap - used - self.hard_min(phase)
        rv = 0
        for pid in picks:
            t = self.review_min(pid, d)
            if rv + t > cap:
                break
            day["reviews"].append({"pid": pid, "round": self.rev[pid]["r"] + 1, "min": t})
            rv += t
        used += rv
        if not mixed:                   # 按学的顺序排：同一模块、同一题组的题挨在一起，和第一次做的顺序一样
            day["reviews"].sort(key=lambda r: self.order.get(r["pid"], 10 ** 6))
        day["theme"] = [THEMES[t][0] for t in self.today_theme[-1:]]     # 标题只写今天的主要主题，补漏的不写
        day["round"] = self.round_no
        day["topics_in"] = list(dict.fromkeys(self.topic(r["pid"]) for r in day["reviews"]))
        for r in day["reviews"]:
            self.reviewed(r["pid"], d, 3)
            day["seq"].append(("R", r))

        # 3. 新内容
        used = self._learn(day, d, used)
        day["work"] = used
        day["used"] = with_breaks(used)
        self.days.append(day)

    def hard_today(self):
        """今天这个模块要第一次做的题：第一轮剩下的基础题 + 最多 3 道难题；难题多的模块，剩下的等下一轮再到这个模块时做。"""
        own = [x for x in self.stream if x.get("round2") and (self.round_no > THEME_ROUNDS or self.theme(int(x["key"])) in self.today_theme)]
        ready = lambda x: all(int(t[2:]) in self.rev for t in COMBO.get(int(x["key"]), ("", []))[1] if t[0] in "DPA")     # 前置题做过才排
        hard = [x for x in own if not x.get("extra") and ready(x) and (self.round_no > THEME_ROUNDS or self.theme(int(x["key"])) == self.today_theme[-1])]
        return [x for x in own if x.get("extra")][:EXTRA_CAP] + hard[:ROUND2_CAP]

    def hard_min(self, phase):
        return sum(x["min"] for x in self.hard_today()) if phase == "module" else 0

    def _learn(self, day, d, used):
        if day["phase"] != "learn":
            own = self.hard_today()
            rest = [x for x in self.stream if not any(x is y for y in own)]
            used = self._take(own, day, d, used, self.cap, ROUND2_CAP + EXTRA_CAP, {"learn": 0, "new": 0}, self.cap)
            self.stream = own + rest
            return used
        new_cap = max(2, round(NEW_CAP * self.cap / WORK))
        if any(x["kind"] in "LE" and not x.get("recap") for x in self.stream):
            new_cap = min(new_cap, SPRINT_NEW if SPRINT[0] <= day_of(d) <= SPRINT[1] else NEW_CAP)
        cnt = {"learn": 0, "new": 0}
        # 基础模块先做完（一个模块连续几天）；做完那天还有时间，接着学主线（堆 → 图 → 回溯 → 动态规划 …）
        tools = []          # 2026-12-19 起一条线：基础模块已经按灵神的顺序插进主线（place_tools），不再每天穿插
        main = [x for x in self.stream if not x.get("round2")]
        hard = [x for x in self.stream if x.get("round2")]       # 难题这一轮不排
        fresh = any(x["kind"] in "LE" and not x.get("recap") for x in main)
        if tools and d >= TOOL_FROM:
            used = self._take(tools, day, d, used, self.cap, min(new_cap, BASIC_A_DAY) if BASIC_A_DAY and fresh else new_cap, cnt, self.cap)
        if not tools or d < TOOL_FROM or (BASIC_A_DAY and fresh):
            used = self._take(main, day, d, used, self.cap, new_cap, cnt, int(self.cap * LEARN_SHARE) if fresh else self.cap)
            if tools and BASIC_A_DAY:       # 主线排完还有时间：基础模块接着往下做
                used = self._take(tools, day, d, used, self.cap, new_cap, cnt, self.cap)
        self.stream = tools + main + hard
        if day["ge"] or day["assess"] or day["summary"]:
            day["kind"] = "group"
        return used

    def _take(self, queue, day, d, used, cap, new_cap, cnt, learn_limit):
        i = 0
        while i < len(queue):
            s = queue[i]
            if s["kind"] in "DPA" and self.held(s, d):
                i += 1              # 变形题等几天再做；后面的照常往下排
                continue
            # 一天最多两个模块（一个收尾、一个开头）；之前模块隔几天回来的变形题算那一类的复习，不占名额
            var = s["kind"] in "DPA" and self.cat_last_new.get(cat_of(int(s["key"]))) not in (None, d)
            if s["kind"] in "LESDPA" and not var:
                mods = {TOPIC_EN[x["unit"]] for k, x in day["seq"] if k in "LESDPA" and not x.get("variant")}
                if TOPIC_EN[s["unit"]] not in mods and len(mods) >= MAX_MODULES:
                    break
            if s["kind"] in "LES" and cnt["learn"] + s["min"] > learn_limit and cnt["learn"] > 0:
                break
            if s["kind"] in "DPA" and cnt["new"] >= new_cap:
                break
            t = r5(s["min"] * self.ramp()) if s["kind"] in "DPA" else s["min"]
            if used + t > cap:
                break
            if s["kind"] == "E" and sum(k == "E" for k, _ in day["seq"]) >= SPRINT_VIDEOS:
                break
            if s["kind"] == "E" and cnt["learn"] + cnt["new"] > 0:      # 视频和它的前 2 道题要在同一天做完，放不下就整组留到明天
                def fits(e):
                    two = [x for x in queue if x["kind"] in "DPA" and x.get("video") == int(e["key"])][:2]
                    return (used + e["min"] + sum(r5(x["min"] * self.ramp()) for x in two) <= cap
                            and cnt["new"] + len(two) <= new_cap and cnt["learn"] + e["min"] <= learn_limit)
                if not fits(s):
                    break               # 放不下就留到明天；不拿后面的视频来填，保证按灵神的集数顺序学
            s = dict(s, min=t, variant=var)
            queue.pop(i)
            day["seq"].append((s["kind"], s))
            self.done.add((s["kind"], s["key"]))
            used += s["min"]
            k = s["kind"]
            if k == "S":
                cnt["learn"] += s["min"]
            if k in "LE":
                cnt["learn"] += s["min"]
                day["learn"].append(s)
                qs = self.questions_for(s)
                day["today_q"] += qs
                self.recall_queue += qs
            elif k == "D":
                cnt["new"] += 1
                day["demo"].append(s)
                self.solved(int(s["key"]), d, s.get("lab", s["unit"]))
            elif k == "P":
                cnt["new"] += 1
                (day["ge"] if s.get("group_end") else day["practice"]).append(s)
                self.solved(int(s["key"]), d, s.get("lab", s["unit"]))
            elif k == "A":
                cnt["new"] += 1
                day["assess"].append(s)
                self.solved(int(s["key"]), d, s.get("lab", s["unit"]))
            elif k == "W":
                day["wrap"].append(s)
            elif k == "S":
                day["summary"].append(s)
        return used

    # --- 重放已完成的天 ---
    def _item(self, kind, key):
        for s in self.full_stream:
            if s["kind"] == kind and s["key"] == key:
                return s
        return None

    def ramp(self):
        if getattr(self, "no_ramp", False):
            return 1.0
        n = len(self.rev)
        return next((f for upto, f in RAMP if n < upto), 1.0)

    def set_pace(self, frozen):
        # 最近几天实际完成的比例：做得比计划慢，后面每天就少排一点
        # 一项都没勾的天不算（多半是没连上 GitHub、没记录），免得整个计划被误降速
        recent = [frozen[d]["rows"] for d in sorted(frozen) if any(x["done"] or x["failed"] for x in frozen[d]["rows"])][-PACE_DAYS:]
        tot = sum(1 for r in recent for x in r if not x.get("ahead"))
        if tot:
            done = sum(1 for r in recent for x in r if x["done"] or x["failed"])
            ratio = done / tot
            if ratio < 0.9:
                self.pace = max(PACE_MIN, ratio / 0.9)
            else:
                # 全部做完的天越多、提前做得越多，后面每天排得越多
                full = sum(1 for r in recent if all(x["done"] or x["failed"] for x in r if not x.get("ahead")))
                self.pace = min(PACE_MAX, max(1.0, ratio, 1.0 + PACE_STEP * full))

    def replay(self, frozen):
        for d in sorted(frozen):
            rows = frozen[d]["rows"]
            for r in rows:
                k, key = r["kind"], r["key"]
                if k in "LEDPAWS":
                    if not r["done"]:
                        continue
                    same = lambda s: s["key"] == key and (s["kind"] == k or (k in "DP" and s["kind"] in "DP"))   # 固定计划里新题都写 P
                    self.done.update({(x, key) for x in "DP"} if k in "DP" else {(k, key)})
                    self.stream = [s for s in self.stream if not same(s)]
                    self.side = [s for s in self.side if not same(s)]
                    if k in "DPA":
                        pid = int(key)
                        s = self._item(k, key)
                        self.solved(pid, d, s.get("lab", s["unit"]) if s else None)
                elif k == "K" and r["done"]:
                    self.done.add((k, key))
                elif k == "X" and r["done"]:
                    pid = int(key)
                    self.extras = [c for c in self.extras if c["pid"] != pid]
                elif k == "R":
                    pid = int(key.split("-")[0])
                    if r["done"] or r["failed"]:
                        self.reviewed(pid, d, r["level"] or 3)
                elif k in "MI" and r["done"]:
                    pid = int(key)
                    self.saw(pid, d)
                    if pid in self.rev:
                        self.rev[pid]["r"] += 1
                        if r["level"] in (1, 2):
                            self.rev[pid]["again"] = d + 1
            self.note_topics(d)
            self.note_round(d)
            self.recall_queue = []
            for r in rows:
                if r["kind"] in "LE" and r["done"]:
                    s = self._item(r["kind"], r["key"])
                    if s:
                        self.recall_queue += self.questions_for(s)

    def run(self, today=1, frozen=None, pace_src=None):
        if pace_src is not None or frozen:
            self.set_pace(frozen if pace_src is None else pace_src)
        if frozen:
            self.replay(frozen)
        d = today
        while True:
            self.plan_day(d)
            self.note_topics(d)
            self.note_round(d)
            if self.finished():
                break
            d += 1
            if d > 200:
                sys.exit("排程超过 200 天，检查参数")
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
            f"[去做]({purl(pid)}){ling_suffix(pid)}{ex} <!-- {'D' if tier == 'D' else 'P'}:{pid} -->")


def day_date(n):
    dt = START + datetime.timedelta(days=n - 1)
    return f"{dt.month} 月 {dt.day} 日 周{WEEK[dt.weekday()]}"


TOPIC_EN = ["Hash Table", "Hash Table", "Two Pointers", "Binary Search", "Prefix Sum & Sliding Window",
            "Sorting & Simulation", "String", "Linked List", "Linked List", "Stack & Queue",
            "Binary Tree", "Binary Tree", "Binary Tree", "Heap", "Graph", "Backtracking", "Backtracking",
            "Dynamic Programming", "Dynamic Programming", "Dynamic Programming", "Dynamic Programming",
            "Greedy", "Intervals", "Bit & Math"]
GROUP_EN = ["Hash Table", "Array & String", "Linked List, Stack & Queue", "Binary Tree", "Heap", "Graph",
            "Backtracking", "Dynamic Programming", "Greedy, Intervals, Bit & Math"]


_HEADS = None


def _heads():
    """教案里所有标题：(级别, 锚点, 原文标题)，按出现顺序。"""
    global _HEADS
    if _HEADS is None:
        raw = open(os.path.join(ROOT, "lessons", "算法知识.html"), encoding="utf-8", errors="ignore").read()
        raw = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw, flags=re.S)
        heads = []
        for m in re.finditer(r"<h([2-6])([^>]*)>(.*?)</h\1>", raw, re.S):
            a = re.search(r'id="([^"]+)"', m.group(2))
            t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m.group(3)))).strip()
            heads.append([int(m.group(1)), a.group(1) if a else "", t, m.start()])
        # 有的锚点挂在外层 section 上：算到紧跟着的那个标题
        _HEADS = [tuple(h[:3]) for h in heads]
        _AT.clear()
        for i, h in enumerate(heads):          # 标题自己的 id
            if h[1]:
                _AT[h[1]] = i
        for m in re.finditer(r'id="([^"]+)"', raw):   # 挂在外层 section 上的 id：算到后面第一个标题
            if m.group(1) not in _AT:
                k = next((i for i, h in enumerate(heads) if h[3] > m.start()), None)
                if k is not None:
                    _AT[m.group(1)] = k
    return _HEADS


_AT = {}    # 锚点 → 它所在（或紧跟着）的标题序号


def _clean(t):
    t = re.sub(r"^[\d.]+\s*", "", t)
    return re.sub(r"（[^）]*[A-Za-z][^）]*）$", "", t).strip()


def lesson_range(s):
    """这一行教案从哪个小标题学到哪个小标题：返回 [(原文标题, 干净标题), ...]。"""
    H = _heads()
    item = s["item"]
    k = _AT[item["anchor"]]
    lv = H[k][0]
    drop = {_AT[a] for a in item.get("exclude", ())}
    kids = []
    for j in range(k + 1, len(H)):
        if H[j][0] <= lv:
            break
        if H[j][0] == lv + 1 and j not in drop:
            kids.append(H[j])
    if not kids:
        kids = [H[k]]
    if s.get("part"):
        i, n = s["part"]
        size = -(-len(kids) // n)
        kids = kids[(i - 1) * size:i * size] or kids[-1:]
    return [(h[2], _clean(h[2]), h[1] or item["anchor"]) for h in kids], H[k][2]


def has_anchor(anchor):
    """教案里还有没有这个编号（教案缩成「数据结构核心定义 + 算法基础」以后，算法章节都删了）。"""
    _heads()
    return anchor in _AT


def lesson_link(anchor):
    """教案是单页应用，只认 #编号：每个小标题都有自己的 id，直接跳过去。"""
    assert anchor in _AT, anchor
    return f"{LESSON}#{anchor}"


def chapter_of(anchor):
    raw = _lesson_raw()
    i = raw.find(f'id="{anchor}"')
    return re.search(r'id="([^"]+)"', raw[raw.rfind("<article", 0, i):]).group(1)


def same_chapter(a, b):
    return chapter_of(a) == chapter_of(b)


def summary_link(anchor):
    """「本章小结」：跳到这一章自己的小结小标题（id = 章节编号-summary）。"""
    raw = _lesson_raw()
    i = raw.find(f'id="{anchor}"')
    if i < 0:
        return f"{LESSON}#structures"       # 这一章已经从教案里删掉了
    art = re.search(r'id="([^"]+)"', raw[raw.rfind("<article", 0, i):]).group(1)
    sid = f"{art}-summary"
    return f"{LESSON}#{sid}" if f'id="{sid}"' in raw else f"{LESSON}#{art}"


_RAW = None


def _lesson_raw():
    global _RAW
    if _RAW is None:
        _RAW = open(os.path.join(ROOT, "lessons", "算法知识.html"), encoding="utf-8").read()
    return _RAW


def section_name(s):
    """教案小节名：去掉编号；「关联算法（本单元用到的部分）」这类泛称换成这个单元讲的内容。"""
    t = re.sub(r"^\d+(\.\d+)?\.?\s*", "", lesson_title(s["item"]))
    u = UNITS[s["unit"]]["name"]
    if "关联算法" in t or "本单元用到的部分" in t:
        t = u.split("：", 1)[1] if "：" in u else "常用方法"
    if s.get("part"):
        t += "（前半）" if s["part"] == (1, 2) else "（后半）" if s["part"] == (2, 2) else f"（第 {s['part'][0]} 段）"
    return t


def short_title(day):
    """日历格子标题：当天新学的知识点（英文）。"""
    if day.get("free"):
        return day["free"]
    if not day["seq"]:
        return "没有到期的题 · 休息"
    if day.get("phase") == "module":
        return " · ".join([f"第 {day['round'] + 1} 轮"] + day["theme"]) if day.get("theme") else "第二轮难题"
    if day["mock"]:
        return "模拟面试"
    if day.get("phase") == "mixed":
        return "混合练习"
    names = []
    for k, s in day["seq"]:
        if s.get("variant"):
            continue                    # 变形题算复习，不写进当天的模块名
        if s.get("tool") is not None:
            if TOPIC_EN[s["unit"]] not in names:
                names.append(TOPIC_EN[s["unit"]])
            continue
        if k in "LE" and TOPIC_EN[s["unit"]] not in names:
            names.append(TOPIC_EN[s["unit"]])
        if k == "S" and GROUP_EN[s["group"]] not in names:
            names.append(GROUP_EN[s["group"]])
    for k, s in day["seq"]:             # 只做新题、没有新知识点的模块也写上（变形题除外）
        if k in "DPA" and not s.get("variant") and TOPIC_EN[s["unit"]] not in names:
            names.append(TOPIC_EN[s["unit"]])
    if day.get("topics"):
        names.append("周日复盘")
    if names:
        return " · ".join(names)
    news = [s for k, s in day["seq"] if k in "DPA"]
    return f"{TOPIC_EN[news[0]['unit']]} 练习" if news else "复习"


DIFF_NAME = {"简单": "简单题", "中等": "中等题", "困难": "难题"}
FAMILY_EN = {"哈希": "Hash Table", "链表": "Linked List", "栈队列": "Stack & Queue", "堆": "Heap", "树": "Binary Tree",
             "图": "Graph"}
PROB_INFO = {}   # pid -> (单元, 层级)，main 里从排程里填


def _typical():
    """教案「典型题型」里每道例题的标题原文（核对用：知识点链接要和例题在同一章）。"""
    out = {}
    by_title = {LC[p]["title"].replace(" ", ""): p for p in LC}
    by_slug = {LC[p]["slug"]: p for p in LC}
    section = ""
    for lv, anchor, t in _heads():
        if lv <= 3:
            section = t
        m = re.match(r"^\d+\.\s*(.+)（([^（）]*[A-Za-z][^（）]*)）$", t)
        if not m or lv != 4 or "典型题型" not in section:     # 只认「典型题型」里的例题，关联算法里同名的小节已经学过
            continue
        slug = re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", m.group(2).lower())).strip("-")
        pid = by_slug.get(slug) or by_title.get(m.group(1).replace(" ", ""))
        if pid and pid not in out:
            out[pid] = t
    return out


TYPICAL = {}

# 典型题 → 教案「关联算法」里讲这个方法的那一小节（人工核对过：小节正文讲的就是这道题用的方法）
KNOW = {
    34: "learn-array-binary", 167: "learn-array-two-pointers", 209: "learn-array-window", 304: "learn-array-prefix",
    125: "learn-string-palindrome", 5: "string-center-expansion", 3: "learn-string-window", 76: "learn-string-window",
    876: "linked-fast-slow", 141: "linked-fast-slow", 19: ("learn-linked-methods", "固定间距的两个引用"), 21: "linked-merge",
    496: "video-monotonic-stack", 739: "video-monotonic-stack", 239: "video-monotonic-deque",
    1: "hash-pair-lookup", 49: "hash-grouping",
    104: "tree-max-depth", 98: "tree-depth-order", 102: "tree-level-order", 113: "tree-backtrack",
    1046: "learn-heap--priority-queue", 215: "heap-top-k", 703: "heap-top-k", 347: "heap-top-frequent", 23: "heap-merge",
    200: "learn-graph--dfs-and-grid-neighbors", 286: "learn-graph--distance-and-multi-source-bfs",
    207: "graph-topological", 684: "learn-ranges", 743: "graph-dijkstra",
}


def know_link(pid):
    """返回 (小节名, 链接)。"""
    v = KNOW[pid]
    a, name = v if isinstance(v, tuple) else (v, None)
    k = _AT[a]
    return name or _clean(_heads()[k][2]), lesson_link(a)


RELATED = {int(k): v for k, v in json.load(open(os.path.join(ROOT, "data", "related_videos.json"), encoding="utf-8")).items()
           if k.isdigit()}


def videos_of(pid):
    """这道题对应的灵神视频 [(本题 / 同方法, 那一集)]：例题排前面，然后是课后作业和同方法的题。"""
    ids = lambda xs: {x["id"] if isinstance(x, dict) else x for x in xs or []}
    exact = [EPI[n] for n in sorted(EPI, key=int) if pid in ids(EPI[n]["examples"])]
    method = [EPI[n] for n in sorted(EPI, key=int) if EPI[n] not in exact
              and (pid in ids(EPI[n]["homework"]) | ids(EPI[n].get("extra")) or int(n) in RELATED.get(pid, []))]
    return [("本题视频", e) for e in exact] + [("同方法视频", e) for e in method]


CHAPTER = {}     # 题号 → (第几集, 视频里从第几秒开始讲这道题)，来自 B 站视频自带的章节
for _ln in open(os.path.join(ROOT, "data", "video_chapters.txt"), encoding="utf-8"):
    if _ln[:1].isdigit():
        _p, _n, _s = map(int, _ln.split("|"))
        CHAPTER[_p] = (_n, _s)


def video_at(pid, e):
    """视频链接：如果这一集里有讲这道题的章节，直接跳到那一段（?t=秒），标签后面写从几分几秒开始。"""
    n, s = CHAPTER.get(pid, (None, 0))
    if n != int(e["number"]) or s == 0:
        return e["video"], ""
    return f"{e['video']}?t={s}", f"（{s // 60}:{s % 60:02d} 起）"


def video_suffix(pid, blind=False, later=()):
    """题后的视频链接；later 里的集当天还没学到，先不附。要自己判断方法的那些天（blind）只写「本题视频」，不写方法名，免得剧透。
    本题视频直接跳到视频里讲这道题的那一段。"""
    out = ""
    for kind, e in videos_of(pid):
        if int(e["number"]) in later:
            continue
        url, at = video_at(pid, e) if kind == "本题视频" else (e["video"], "")
        out += f" · [{kind}{'' if blind else '：' + e['videoTitle'].split(' · ')[1]}{at}]({url})"
    return out


VIDEO_LINK = re.compile(r" · \[(?:本题|同方法)?视频(?:[：（][^\]]*)?\]\(https://www\.bilibili\.com/[^)]*\)")


def video_backfill(today=0):
    """已经过去的天和今天的文件也补上视频链接；勾选状态不动。今天起，还没学到的集不附在题后。"""
    ep_day, num = {}, lambda p: int(re.search(r"D(\d+)\.md", p).group(1))
    paths = sorted(glob.glob(os.path.join(ROOT, "days", "D*.md")), key=num)
    for path in paths:
        for n in re.findall(r"<!-- E:(\d+) -->", open(path, encoding="utf-8").read()):
            ep_day.setdefault(int(n), num(path))      # 第一次出现的那天就算学到了（之后可能再出现一次，比如固定计划里重看）
    for path in paths:
        later = {n for n, d in ep_day.items() if d > num(path) >= today}
        if fixed.FIXED_FROM <= num(path) <= fixed.FIXED_TO:
            later = set()       # 固定计划那几天：题后的视频全部挂上（旧模块先做题，卡住了再看）
        text = open(path, encoding="utf-8").read()
        out = []
        for line in text.split("\n"):
            m = re.search(r" <!-- [DPARMI]:(\d+)(?:-\d+)? -->", line)
            if m and line.startswith("- ["):
                blind = LC[int(m.group(1))]["title"] in line.split("](")[0] and not fixed.DAYS.get(num(path), {}).get("by_video")
                body = VIDEO_LINK.sub("", line[:m.start()])
                line = body + video_suffix(int(m.group(1)), blind, later) + line[m.start():]
            out.append(line)
        new = "\n".join(out)
        if new != text:
            open(path, "w", encoding="utf-8").write(new)


def problem_label(pid):
    """Hash Table · 简单题；组末那种跨两种数据结构的题写成 综合题 · A + B。"""
    unit, tier = PROB_INFO.get(pid, (UNIT_OF.get(pid), None))
    if tier == "T3":
        fam = [FAMILY_EN[f] for f in FAMILY_EN if f in families(EX[pid]["topics"])]
        if len(fam) >= 2:
            return f"{HOT_ICON if pid in HOT else ''}综合题 · {' + '.join(fam)} · {DIFF_NAME[diff(pid)]}"
    topic = TOPIC_EN[unit] if unit is not None else "综合"
    return f"{HOT_ICON if pid in HOT else ''}{topic} · {DIFF_NAME[diff(pid)]}"


# 前两周做线性结构的题时，题后附上这道题用到的数据结构在教案里的「核心定义」（含核心性质、核心实现），忘了能马上翻回去
STRUCT_DAYS = 14
LINEAR_UNITS = range(10)        # TOPIC_EN 里 Hash Table … Stack & Queue
STRUCTS = [  # (LocalCode 标签, 名称, 教案锚点)
    ({"数组"}, "数组", "learn-array-intro"),
    ({"字符串"}, "字符串", "learn-string--core-definition"),
    ({"链表"}, "链表", "learn-linked-intro"),
    ({"栈", "队列", "单调栈", "单调队列"}, "栈与队列", "learn-stack-intro"),
    ({"哈希表"}, "哈希表", "learn-hash-intro"),
]
UNIT_STRUCT = {"String": 1, "Linked List": 2, "Stack & Queue": 3, "Hash Table": 4}


def struct_suffix(pid, unit, n):
    if n > STRUCT_DAYS or unit not in LINEAR_UNITS or pid in POINTS or pid in THINK:      # 已经写了具体小节，就不再附整章的核心定义
        return ""
    tags = lc_tags(pid)
    hit = [i for i, (t, _, _) in enumerate(STRUCTS) if t & tags] or [UNIT_STRUCT.get(TOPIC_EN[unit], 0)]
    return "".join(f" · [知识点：{STRUCTS[i][1]} · 核心定义]({lesson_link(STRUCTS[i][2])})" for i in hit if has_anchor(STRUCTS[i][2]))


def point_path(anchor):
    """教案里的具体位置：章 › 节 › 小节。"""
    H = _heads()
    k = _AT[anchor]
    skip = {"关联算法", "核心定义", "核心实现", "典型题型"}
    path, lv = [_clean(H[k][2])], H[k][0]
    for j in range(k - 1, -1, -1):
        if H[j][0] < lv:
            lv = H[j][0]
            name = _clean(H[j][2]).split(" · ")[0]
            if name not in skip:
                path.append(name)
            if lv == 2:
                break
    if len(path) > 3:                   # 中间层太多时只留 章 › 倒数第二级 › 小节
        path = [path[0], path[2], path[-1]]
    return " › ".join(reversed(path))


# 已经改写成「思考顺序」的题：题后只写一个链接，指向它所属的那套思考顺序（教案 #thinking 页），不再写知识点小节
THINK = {}
for _ps, _anchor, _name in [((739, 402), "steps-monostack", "单调栈"),
                            ((26, 27, 80, 283), "steps-twoptr-rw", "读写指针"),
                            ((167, 15, 11, 125, 240), "steps-twoptr-ends", "相向双指针"),
                            ((94, 98, 101, 104, 105, 108, 112, 113, 114, 226, 230, 235, 236, 437, 543), "steps-tree", "二叉树递归三部曲")]:
    for _p in _ps:
        THINK[_p] = (_anchor, _name)


# 教案里的「思考顺序」页已经删掉，改链代码随想录里讲这套步骤的那一句
THINK_CARL = {
    "steps-monostack": fixed.frag(fixed.C + "monotonic-stack/0739-daily-temperatures.html", "单调栈里存放的元素是什么"),
    "steps-twoptr-rw": fixed.frag(fixed.C + "array/0027-remove-element.html", "快指针：寻找新数组的元素"),
    "steps-twoptr-ends": fixed.C + "hash-table/0015-3sum.html",
    "steps-tree": fixed.frag(fixed.C + "binary-tree/recursive-binary-tree-traversal.html", "确定递归函数的参数和返回值"),
}


def point_suffix(pid, blind=False):
    """题目要用的知识点在教案里的具体位置。打乱模块的混合练习不写，自己判断用什么方法。
    改写成思考顺序的题只写「思考顺序：…」（链到代码随想录）。教案里已经删掉的小节不写。"""
    if pid in THINK:
        return "" if blind else f" · [思考顺序：代码随想录 · {THINK[pid][1]}]({THINK_CARL[THINK[pid][0]]})"
    return "" if blind else "".join(f" · [知识点：{point_path(a)}]({lesson_link(a)})" for a in POINTS.get(pid, []) if has_anchor(a))


def need_text(pid):
    """混合题写清楚要先会什么；可选解法单独写，不会也能做。"""
    out = f" · 需要：{COMBO[pid][0]}" if pid in COMBO else ""
    return out + (f" · 可选解法：{OPTIONAL[pid]}" if pid in OPTIONAL else "")


PL = None       # main 里排完以后填上：显示同类已做的题要用


def fam_suffix(pid):
    """题后写上类别：哪一类、第几道；灵神视频里的例题注明集数。"""
    c = cat_of(pid)
    ms = PL.members.get(c, [pid]) if PL else [pid]
    if len(ms) < 2:
        return ""
    k = ms.index(pid) + 1 if pid in ms else 0
    ep = BASIC[c[1]][2][c[2]][1] if c[0] == "B" else (c[1] if c[0] == "E" else None)
    eg = f" · 灵神第 {ep} 集例题" if ep and pid in EPI[ep]["examples"] else ""
    return f" · 类别「{cat_name(c)}」第 {k}/{len(ms)} 道{eg}"


def ref_lines(pid, n):
    """同一类里这天以前做过的题：列在下面，想看之前怎么写的可以点开。选看，不打勾、不算时间。"""
    if not PL:
        return []
    out = []
    for q in PL.members.get(cat_of(pid), []):
        before = [x for x in PL.seen_days.get(q, []) if x < n]
        if q != pid and before:
            dt = day_of(max(before))
            out.append(f"  - 🔗 同类已做（选看）：[{ptitle(q)}]({purl(q)}) · 上次 {dt.month}/{dt.day}")
    return out


# 周日复盘（K:编号）对应的套路索引表：GROUPS 和 SIDE_TOPICS 的编号
K_PATTERN = {4: "pattern-heap", 5: "pattern-graph", 6: "pattern-backtrack", 7: "pattern-dp", 8: "pattern-greedy",
             9: "pattern-twoptr", 10: "pattern-stack", 11: "pattern-linked", 12: "pattern-string", 13: "pattern-string"}


def day_blocks(day):
    """复习在前（先回忆），新内容在后（学一段知识点，马上做它的题）。每行一件事，写清知识点和类型。"""
    review, new = [], []
    seq = day["seq"]
    i = 0
    while i < len(seq):
        k, s = seq[i]
        if k == "L" and s.get("pat"):
            _heads()
            name = _clean(_HEADS[_AT[s["key"]]][2])
            if s["key"] == "algo-basics":
                new.append(f"- [ ] [算法基础 · 读「{name}」（约 {s['min']} 分钟），之后每道题写完都估一下时间和空间复杂度]({lesson_link(s['key'])}) <!-- L:{s['key']} -->")
            elif s["key"].startswith("steps-"):
                new.append(f"- [ ] [思考顺序 · 先学「{name}」的思考顺序和例题（约 {s['min']} 分钟），这个模块的题都按这几步写]({lesson_link(s['key'])}) <!-- L:{s['key']} -->")
            else:
                new.append(f"- [ ] [套路索引 · 读「{name}」的表（{s['pat']}，约 {s['min']} 分钟），再做例题]({lesson_link(s['key'])}) <!-- L:{s['key']} -->")
        elif k == "L" and s.get("recap"):
            _heads()
            name = _clean(_HEADS[_AT[s["key"]]][2])
            new.append(f"- [ ] [重温知识点：{TOPIC_EN[s['unit']]} · 重温「{name}」]({lesson_link(s['key'])}) <!-- L:{s['key']} -->")
        elif k == "L":
            grp = [s]           # 同一单元连续几节教案合成一行：从哪儿学到哪儿
            while (i + 1 < len(seq) and seq[i + 1][0] == "L" and not seq[i + 1][1].get("recap") and seq[i + 1][1]["unit"] == s["unit"]
                   and same_chapter(seq[i + 1][1]["item"]["anchor"], grp[-1]["item"]["anchor"])):
                i += 1
                grp.append(seq[i][1])
            first, anchor_raw = lesson_range(grp[0])
            last, _ = lesson_range(grp[-1])
            a, b = first[0][1], last[-1][1]
            span = f"从「{a}」学到「{b}」" if a != b else f"学「{a}」"
            tags = " ".join(f"<!-- L:{x['key']} -->" for x in grp)
            href = lesson_link(first[0][2])
            topic = "Dynamic Programming" if s["key"].startswith("learn-dpadvanced") else TOPIC_EN[s["unit"]]
            new.append(f"- [ ] [知识点：{topic} · {span}]({href}) {tags}")
        elif k == "E":
            e = EPI[int(s["key"])]
            name = e["videoTitle"].split(" · ")[1]
            new.append(f"- [ ] [{TOPIC_EN[s['unit']]} · 视频：{name}]({e['video']}) · 类别「{cat_name(('E', int(s['key'])))}」 <!-- E:{s['key']} -->")
        elif k == "S":
            g = s["group"]
            new.append(f"- [ ] [{GROUP_EN[g]} · 本章小结]({summary_link(GROUPS[g]['chapter'])}) <!-- S:{s['key']} -->")
        elif k == "D" and int(s["key"]) in TYPICAL:
            p = int(s["key"])
            lab = problem_label(p).replace(" · ", " · 典型题型 · ", 1)
            ka = KNOW[p][0] if isinstance(KNOW[p], tuple) else KNOW[p]
            kn, kh = know_link(p) if has_anchor(ka) else (None, None)
            new.append(f"- [ ] [{lab}]({purl(p)}){fam_suffix(p)}{ling_suffix(p)}{need_text(p)}{point_suffix(p) or (f' · [知识点：{kn}]({kh})' if kh else '')}"
                       f"{struct_suffix(p, PROB_INFO.get(p, (s['unit'],))[0], day['n'])}{video_suffix(p)} <!-- {k}:{p} -->")
            new += ref_lines(p, day["n"])
        elif k in "DPA":
            p = int(s["key"])
            new.append(f"- [ ] [{problem_label(p)}]({purl(p)}){fam_suffix(p)}{ling_suffix(p)}{need_text(p)}{point_suffix(p)}"
                       f"{struct_suffix(p, s.get('lab', s.get('unit')), day['n'])}{video_suffix(p)} <!-- {k}:{p} -->")
            new += ref_lines(p, day["n"])
        elif k == "K":
            g = s["group"]
            side = SIDE_TOPICS.get(g)
            en, info = (side["en"], side) if side else (GROUP_EN[g], GROUPS[g])
            qs = " / ".join(info.get("compare", []))
            ask = f" · 翻笔记和本章小结，回答：{qs}" if qs else " · 翻笔记和本章小结"
            pa = K_PATTERN.get(g)
            pa = pa if pa and has_anchor(pa) else None
            if pa:
                ask += "；再打开套路索引，遮住套路名，只看「怎么认出来」说出该用哪种套路"
            more = f" · [知识点：套路索引]({lesson_link(pa)})" if pa else ""
            review.append(f"- [ ] [复习 · 知识点复盘：{en} · 约 {s['min']} 分钟{ask}]"
                          f"({summary_link(info['chapter'])}){more} <!-- K:{g} -->")
        elif k in "RMI":
            p = s["pid"]
            tag = f"R:{p}-{s['round']}" if k == "R" else f"{k}:{p}"
            if day.get("blind"):        # 不写知识点：看题名自己判断用什么方法；视频链接留着，但不写方法名
                review.append(f"- [ ] [复习 · {HOT_ICON if p in HOT else ''}{LC[p]['title']} · {DIFF_NAME[diff(p)]}]({purl(p)}){ling_suffix(p, blind=True)}{video_suffix(p, blind=True)} <!-- {tag} -->")
            else:
                review.append(f"- [ ] [复习 · {problem_label(p)}]({purl(p)}){fam_suffix(p)}{ling_suffix(p)}{need_text(p)}{point_suffix(p)}"
                              f"{struct_suffix(p, PROB_INFO.get(p, (UNIT_OF.get(p),))[0], day['n'])}{video_suffix(p)} <!-- {tag} -->")
                review += ref_lines(p, day["n"])
        i += 1
    return {"复习": review, "新内容": new}


def write_day(day):
    d = day["n"]
    L = [f"# {day_date(d)} · 第 {d} 天 · {short_title(day)}", ""]
    for sec, lines in day_blocks(day).items():
        if lines:
            L += [f"## {sec}", ""] + lines + [""]
    with open(os.path.join(ROOT, "days", f"D{d:02d}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def write_readme(days):
    L = ["# 算法学习计划", "",
         "打卡页：**https://9929y.github.io/algo-study/**", "",
         "**12/20–12/31 是固定计划**：只做热题 100（不含困难题），12/31 前做完第一遍。12/21–12/25 没学，剩下的 62 道分到 12/26–12/31：12/26 看灵神第 3–8 集，12/27 二叉树，12/28–12/30 看完第 14–27 集，12/31 矩阵和图。每天的复习里有几道「还没做过」的题，用来练前几天学的方法。二分统一用灵神的开区间写法。这几天不参与自动重排，1/1 以后的计划按「这几天都做完」接着排。", "",
         "每天从上往下做：先复习，再学知识点、做新题。勾一下就自动保存；每天凌晨 3 点（洛杉矶时间）按勾选自动重排后面的天。", "",
         "12/20 起：题目以热题 100 为主（全部简单题和中等题），另外的题都来自灵神的 12 份算法题单或他视频的课后题，计划里不再有难题，一共 150 道。每道题后面的「☰ 灵神题单：…」点开会直接定位到这道题在灵神题单里的位置（用 Chrome 或 Edge 打开）；灵神视频讲过的题，后面附「本题视频」或「同方法视频」。", "",
         "第一轮按灵神的顺序一个模块一个模块学：栈与队列、堆 → 双指针 → 滑动窗口与前缀和 → 二分 → 链表 → 图 → 回溯 → 动态规划 → 贪心、区间 → 位运算与数学 → 字符串与矩阵。每个线性结构模块开头先看灵神讲这个模块的视频（单调栈第 26 集、单调队列第 27 集、双指针第 1–2 集、滑动窗口第 3 集、二分第 4–5 集、链表第 6–8 集），再做配套的题。一天最多两个模块（一个收尾、一个开头），之前模块隔几天回来的变形题算复习，不占名额。每个模块第一条是「套路索引」：先读教案套路索引页里这个模块的表，标「学」的是新方法，标「重温」的是学过的基础。同一个思路和它的变形放在一起，题后写明「类别「…」第几道」；有灵神视频的先做视频里的例题。忘了就点题目后面的「知识点：章 › 节 › 小节」。第二轮按模块分类再过一遍；第三轮再按模块过一遍，之后打乱模块混合练习。", "",
         "每个视频当天都配它自己的新题（难题除外）。混合题写明「需要：A + B」，几个知识点都学过、典型题做过之后才出现；没打勾的前置会先顺延，混合题跟着往后推。第 16、23、24、25 集里的难题（51、124、1377、968）不做，视频照常看。", "",
         "复习按「类别」：同一个思路的题算一类（一个灵神视频配的题、一个题组，或教案里同一个知识点）。看视频那天只做视频例题和最直接的变形，更难的变形隔 2–3 天再做，做变形就算这一类的复习。一类题在学完后第 1、3、7、14、30 天左右各回来一次（艾宾浩斯）；那天没有新变形，就从这一类做过的题里挑最久没做的一道。每道题下面「🔗 同类已做」列出这一类以前做过的题和上次做的日期，选看，不打勾、不算时间。遍数按类别算：同一类做过几天就算几遍。1/1 起按灵神「完整题单」的分类每天一个模块，7 天一轮，同一类只做一道；难题放在对应模块那天，一天最多 3 道。两轮以后改成混合练习，只写题名，自己判断用什么方法。复习时先说出这道题属于哪种套路、为什么，再动手写。每周日复盘学完的模块：回答对比问题，再打开套路索引，遮住套路名，只看「怎么认出来」说出该用哪种套路。", "",
         "遍数：每一类至少 3 遍，有中等题或难题的类别目标 7 遍（含第一次）。不设固定结束日期，全部达标才结束。", "",
         "时间：12/17 到 12/31 每天约 11 小时（含休息），其余到 1/17 每天 10 小时，1/18 6 小时，1/19 搬家不排，1/20 起每天 8 小时。前几十道新题按更慢的速度排；复习省下的时间自动多排新知识；最近 3 天没做完的多，后面每天就自动少排一些（最低 60%）；每天都做完、或者提前做了后面几天的内容，后面每天就自动多排（最高 130%）。", "",
         "刷题链接要先在 Mac 上启动 LocalCode（双击 `~/Developer/leetcode-offline/start.command`）。", "",
         "| 日期 | 第几天 | 内容 | 完成 |", "|---|---|---|---|"]
    for d in days:
        t = d.get("title") or short_title(d)
        L.append(f"| {day_date(d['n'])} | [第 {d['n']} 天](days/D{d['n']:02d}.md) | {t} | {d.get('status', '')} |")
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
    title = re.search(r"第 \d+ 天 · (.*)$", text, re.M).group(1)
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
    day["status"] = "" if not rows else "✅" if ok else "部分完成"
    return day


# 连在一起的知识点一起约 mock：这组的简单题、中等题都做满 3 遍，第二天就可以约
MOCK_SETS = [["Hash Table", "Two Pointers", "Binary Search"], ["Prefix Sum & Sliding Window", "Sorting & Simulation", "String"],
             ["Linked List", "Stack & Queue"], ["Binary Tree"], ["Heap", "Graph"], ["Backtracking"],
             ["Dynamic Programming"], ["Greedy", "Intervals", "Bit & Math"]]
MOCK_ROUND = 2      # 第 2 次复习 = 一共做了 3 遍


def mock_days():
    """从已经写好的每天文件里找：每组的题哪天做满 3 遍，取最晚的一天，后一天标「可约 mock」。"""
    topic, hard, easy, last = {}, set(), set(), {}
    for f in sorted(glob.glob(os.path.join(ROOT, "days", "D*.md"))):
        n = int(re.search(r"D(\d+)", f).group(1))
        for line in open(f, encoding="utf-8"):
            m = re.search(r"\[(?:复习 · )?([^\]·]+?) · ([^\]]+)\]", line)
            if not m:
                continue
            for k, key in re.findall(r"<!-- (\w):([\w\-~]+) -->", line):
                if k in "DP":
                    topic[key] = m.group(1).strip()
                    if "难" in m.group(2):
                        hard.add(key)
                    elif "简单" in m.group(2):
                        easy.add(key)
                elif k == "R":
                    pid, r = key.split("-")
                    if int(r) == MOCK_ROUND:
                        last[pid] = max(last.get(pid, 0), n)
    out = {}
    for names in MOCK_SETS:
        pids = [p for p, t in topic.items() if t in names and p not in hard]
        if pids and all(p in last for p in pids):
            out.setdefault(max(last[p] for p in pids) + 1, []).append(" + ".join(names))
    return out


def ling_backfill():
    """日历里不放灵神题解（学习台里有）：把旧天文件里留下的链接删掉，勾选状态不动。"""
    for path in glob.glob(os.path.join(ROOT, "days", "D*.md")):
        text = open(path, encoding="utf-8").read()
        new = re.sub(r" · \[灵神题解\]\([^)]*\)", "", text)
        if new != text:
            open(path, "w", encoding="utf-8").write(new)


def write_index(all_days, today):
    """给网页用：每天的日期、主题、完成状态，以及接下来该做第几天。"""
    rows = []
    mocks = mock_days()
    for d in all_days:
        dt = START + datetime.timedelta(days=d["n"] - 1)
        row = {"n": d["n"], "date": dt.isoformat(), "title": d.get("title") or short_title(d),
               "status": d.get("status", "")}
        if d["n"] in mocks:
            row["mock"] = mocks[d["n"]]
        rows.append(row)
    with open(os.path.join(ROOT, "days", "index.json"), "w", encoding="utf-8") as f:
        json.dump({"today": today, "days": rows}, f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default="1", help="接下来要做第几天；auto = 按今天的日期算。之前的天按文件里的勾读回")
    ap.add_argument("--keep-today", action="store_true", help="白天改计划时用：今天的文件不动，从明天开始重排")
    ap.add_argument("--write-fixed", action="store_true", help="重写 12/20–12/31 的固定计划文件（会清掉这几天的勾，只在改 tools/fixed.py 后用）")
    a = ap.parse_args()
    if a.today == "auto":
        os.environ.setdefault("TZ", "America/Los_Angeles")
        if hasattr(__import__("time"), "tzset"):
            __import__("time").tzset()
        a.today = max(1, (datetime.date.today() - START).days + 1)
        cur = read_frozen(a.today).get(a.today)
        if cur and any(r["done"] for r in cur["rows"]):
            a.keep_today = True     # GitHub 的定时任务常常拖到白天甚至晚上才跑：今天已经打过勾，就不动今天，只排明天以后
    a.today = int(a.today)
    frozen = read_frozen(a.today - 1) if a.today > 1 else {}
    start, plan_frozen = a.today, frozen
    cur = os.path.join(ROOT, "days", f"D{a.today:02d}.md")
    pace_src = None
    if a.today <= fixed.FIXED_TO:
        # 12/20–12/31 是固定计划（tools/fixed.py）：文件和勾都保留，不重排；1/1 起按「这几天都做完」接着排
        if a.write_fixed:
            fixed.write_days(sys.modules[__name__], a.today + 1 if a.keep_today else a.today)
        frozen = read_frozen(fixed.FIXED_TO)
        plan_frozen = {d: (v if d < a.today else dict(v, rows=[dict(r, done=True) for r in v["rows"]])) for d, v in frozen.items()}
        pace_src = {d: v for d, v in frozen.items() if d < a.today}
        start = fixed.FIXED_TO + 1
    elif (a.keep_today or a.today == 1) and os.path.exists(cur):
        # 白天手动重排：今天的文件（和已经打的勾）不动，后面按「今天全部做完」接着排；凌晨重排时再按实际勾选修正
        frozen = read_frozen(a.today)
        plan_frozen = dict(frozen)
        plan_frozen[a.today] = dict(frozen[a.today], rows=[dict(r, done=True) for r in frozen[a.today]["rows"]])
        start = a.today + 1
    # 提前做的：后面几天文件里已经勾掉的项（重排会重写这些文件），算作最后一个已过去的天做的
    if pace_src is None:
        pace_src = {d: v for d, v in frozen.items() if d < a.today or not (a.keep_today or a.today == 1)}   # 今天还没做完，不算节奏
    if plan_frozen:
        last = max(plan_frozen)
        ahead = [dict(r, ahead=True) for n, fz in read_frozen(200).items() if n > last
                 for r in fz["rows"] if r["done"] or r["failed"]]
        if ahead:
            # 写回最后一个已过去的天的文件里，后面再重排时还记得这些做过了
            lines = [m.group(0).strip() for n, fz in read_frozen(200).items() if n > last
                     for m in LINE.finditer(fz["text"]) if m.group(1).lower() == "x"]
            lp = os.path.join(ROOT, "days", f"D{last:02d}.md")
            with open(lp, "a", encoding="utf-8") as f:
                f.write("\n## 提前做的\n\n" + "\n".join(lines) + "\n")
            plan_frozen = dict(plan_frozen)
            plan_frozen[last] = dict(plan_frozen[last], rows=plan_frozen[last]["rows"] + ahead)
            if pace_src:
                pl_last = max(pace_src)
                pace_src = dict(pace_src)
                pace_src[pl_last] = dict(pace_src[pl_last], rows=pace_src[pl_last]["rows"] + ahead)
    global PL
    pl = PL = Planner()
    days = pl.run(start, plan_frozen, pace_src)
    UNIT_OF.update(pl.unit_of)
    TYPICAL.update(_typical())
    for it in pl.full_stream:
        if it["kind"] in "DPA":
            PROB_INFO[int(it["key"])] = (it.get("lab", it["unit"]), it.get("tier"))   # 排在组末，但标签写这道题自己的知识点
    os.makedirs(os.path.join(ROOT, "days"), exist_ok=True)
    for p in glob.glob(os.path.join(ROOT, "days", "D*.md")):
        if int(re.search(r"D(\d+)", p).group(1)) >= start:
            os.remove(p)
    for day in days:
        write_day(day)
    all_days = [frozen_summary(d, frozen[d]) for d in sorted(frozen)] + days
    write_readme(all_days)
    write_review(all_days)
    ling_backfill()
    video_backfill(a.today if isinstance(a.today, int) else int(a.today))
    write_index(all_days, a.today)
    learn_end = max((d["n"] for d in days if d["learn"] or d["practice"] or d["ge"]), default=0)
    learn_done = max((d["n"] for d in days if d["learn"]), default=0)
    print(f"节奏 {getattr(pl, 'pace', 1.0):.0%}；已生成第 {start}–{days[-1]['n']} 天；第 {learn_done} 天学完全部知识点，第 {learn_end} 天刷完全部新题")


if __name__ == "__main__":
    main()
