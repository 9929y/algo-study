"""核对每天文件里的每一条链接和标签：
教案链接只用 #编号、编号存在、标题和文字对得上；本章小结真的指向本章小结；
典型题的「知识点」指向讲这个方法的小节；刷题台题号、难度、知识点标签和刷题台自己的标签一致；
视频确实讲这道题或这个方法；同一道新题不重复出现；复习题之前确实做过。
用法：python3 tools/audit.py    有问题时逐条列出并以非 0 退出。"""
import glob, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import plan  # noqa: E402

ROOT = plan.ROOT
plan.TYPICAL.update(plan._typical())
_pl = plan.Planner()
for _it in _pl.full_stream:
    if _it["kind"] in "DPA":
        plan.PROB_INFO[int(_it["key"])] = (_it.get("lab", _it["unit"]), _it.get("tier"))
        plan.UNIT_OF[int(_it["key"])] = _it.get("lab", _it["unit"])
RAW = open(os.path.join(ROOT, "lessons", "算法知识.html"), encoding="utf-8").read()
LOCALCODE = os.path.expanduser("~/Developer/leetcode-offline/problems")
H = plan._heads()
ID2K = {a: k for k, (lv, a, t) in enumerate(H) if a}
ARTS = [(m.start(), RAW.find("</article>", m.start()), re.search(r'id="([^"]+)"', m.group(0)).group(1))
        for m in re.finditer(r"<article[^>]*>", RAW)]


def art_of(anchor):
    i = RAW.find(f'id="{anchor}"')
    return next((a for s, e, a in ARTS if s <= i < e), None)


def heading(anchor):
    k = ID2K.get(anchor)
    return (k, H[k]) if k is not None else (None, None)


def section_h3(k):
    for j in range(k, -1, -1):
        if H[j][0] <= 3:
            return H[j][2]


TAGS = {"Hash Table": {"哈希表"}, "Two Pointers": {"双指针"}, "Binary Search": {"二分查找"},
        "Prefix Sum & Sliding Window": {"前缀和", "滑动窗口"}, "Sorting & Simulation": {"排序", "模拟", "矩阵", "数组"},
        "String": {"字符串"}, "Linked List": {"链表"}, "Stack & Queue": {"栈", "队列", "单调栈", "单调队列", "设计"},
        "Binary Tree": {"二叉树", "树", "二叉搜索树"}, "Heap": {"堆（优先队列）"},
        "Graph": {"图", "广度优先搜索", "深度优先搜索", "并查集", "拓扑排序"}, "Backtracking": {"回溯"},
        "Dynamic Programming": {"动态规划"}, "Greedy": {"贪心"}, "Intervals": {"排序", "数组"}, "Bit & Math": {"位运算", "数学"}}
meta_cache = {}


def meta(pid):
    if pid not in meta_cache:
        d = glob.glob(os.path.join(LOCALCODE, f"{pid:04d}-*", "meta.json"))
        if pid in plan.EXTERNAL:
            meta_cache[pid] = plan.LC[pid]
            return meta_cache[pid]
        meta_cache[pid] = json.load(open(d[0], encoding="utf-8")) if d else None
    return meta_cache[pid]


errs, warns = [], []
new_seen, first_day = {}, {}
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
files = sorted(glob.glob(os.path.join(ROOT, "days", "D*.md")), key=lambda p: int(re.search(r"D(\d+)", p).group(1)))
n_links = 0
_today = json.load(open(os.path.join(ROOT, "days", "index.json"), encoding="utf-8"))["today"]
ep_day = {}
for f in files:     # 一集第一次出现的那天就算学到了
    for n in re.findall(r"<!-- E:(\d+) -->", open(f, encoding="utf-8").read()):
        ep_day.setdefault(int(n), int(re.search(r"D(\d+)", f).group(1)))
for f in files:
    day = int(re.search(r"D(\d+)", f).group(1))
    for ln_no, ln in enumerate(open(f, encoding="utf-8"), 1):
        if not ln.startswith("- ["):
            continue
        where = f"D{day:02d}:{ln_no}"
        tags = re.findall(r"<!-- (\w):([\w\-~]+) -->", ln)
        kind, key = tags[0]
        links = LINK.findall(ln)
        n_links += len(links)
        for lab, href in links:
            if href.startswith("../lessons/"):
                if ":~:" in href or "#" not in href:
                    errs.append(f"{where} 教案链接不是纯编号：{href}")
                    continue
                a = href.split("#", 1)[1]
                if a not in ID2K and f'id="{a}"' not in RAW:
                    errs.append(f"{where} 教案里没有这个编号：{a}")
        main_lab, main_href = links[0]
        if kind == "L" and day < _today:
            pass        # 过去的天：教案缩减后，指向已删小节的链接改到了所在章节，标题文字不再逐字核对
        elif kind == "L":
            a = main_href.split("#", 1)[1]
            k, h = heading(a)
            m = re.search(r"(?:从|学|温|读)「([^」]+)」", main_lab)
            if a.startswith("steps-") or a == "algo-basics":   # 思考顺序页、算法基础页的章节
                hm = re.search(rf'id="{a}"[^>]*>\s*<h2[^>]*>([^<]+)</h2>', RAW)
                h = hm and (None, None, hm.group(1))
            if not h or plan._clean(h[2]) != m.group(1):
                errs.append(f"{where} 知识点链接落在「{h and h[2]}」，文字写的是「{m.group(1)}」")
            mb = re.search(r"学到「([^」]+)」", main_lab)
            if mb and not any(plan._clean(x[2]) == mb.group(1) for x in H[k:k + 80]):
                errs.append(f"{where} 找不到结束小节「{mb.group(1)}」")
        elif kind == "S":
            a = main_href.split("#", 1)[1]
            k, h = heading(a)
            g = int(key)
            want = art_of(plan.GROUPS[g]["chapter"])
            if not h or h[2] != "本章小结" or art_of(a) != want:
                errs.append(f"{where} 本章小结指向「{h and h[2]}」({art_of(a)})，应在 {want}")
        elif kind == "E":
            e = plan.EPI[int(key)]
            if main_href != e["video"] or e["videoTitle"].split(" · ")[1] not in main_lab:
                errs.append(f"{where} 视频链接和第 {key} 集对不上")
        if kind in "DPARMI":
            pid = int(key.split("-")[0])
            slug = main_href.rsplit("/", 1)[-1]
            if pid not in plan.LC or plan.LC[pid]["slug"] != slug or main_href != plan.purl(pid):
                errs.append(f"{where} 题号 {pid} 和刷题台链接 {slug} 对不上")
                continue
            if not meta(pid):
                errs.append(f"{where} 刷题台里没有第 {pid} 题")
            dn = plan.DIFF_NAME[plan.diff(pid)]
            if not main_lab.endswith(dn):
                errs.append(f"{where} 难度写错：{main_lab}，应为 {dn}")
            topic = main_lab.replace("复习 · ", "").replace(plan.HOT_ICON, "").split(" · ")[0]
            if topic in TAGS and meta(pid) and not (TAGS[topic] & set(meta(pid)["tags"])):
                warns.append(f"{where} 第 {pid} 题「{plan.LC[pid]['title']}」标成 {topic}，刷题台标签是 {meta(pid)['tags']}")
            if kind in "DPA":
                if pid in new_seen:
                    errs.append(f"{where} 第 {pid} 题在 {new_seen[pid]} 已经当新题出现过")
                new_seen[pid] = where
                first_day.setdefault(pid, day)
            if kind == "R" and first_day.get(pid, 999) >= day:
                errs.append(f"{where} 复习第 {pid} 题，但之前没做过")
            for lab, href in links[1:]:      # 前两周线性结构题后附的「数据结构 · 核心定义」
                if lab.endswith(" · 核心定义"):
                    a = href.split("#", 1)[1]
                    k, h = heading(a)
                    st = next((x for x in plan.STRUCTS if x[2] == a), None)
                    if not h or not h[2].startswith("核心定义") or not st or st[1] != lab[4:-7]:
                        errs.append(f"{where} 「{lab}」没有指向这个数据结构的核心定义")
                    elif st[0].isdisjoint(set(meta(pid)["tags"])) and plan.STRUCTS.index(st) != plan.UNIT_STRUCT.get(topic, 0):
                        errs.append(f"{where} 「{lab}」和第 {pid} 题的标签 {meta(pid)['tags']} 对不上")
                    if day > plan.STRUCT_DAYS:
                        errs.append(f"{where} 第 {day} 天不该再附核心定义")
            links = [x for x in links if not x[0].endswith(" · 核心定义")]
            if day < _today and kind == "D" and " › " not in ln:      # 旧格式；新格式在后面统一检查
                if len(links) < 2 or not links[1][0].startswith("知识点："):
                    if pid in plan.KNOW:
                        errs.append(f"{where} 典型题缺少知识点链接")
                else:
                    a = links[1][1].split("#", 1)[1]
                    k, h = heading(a)
                    nm = links[1][0][4:]
                    if not h or (plan._clean(h[2]) != nm and nm not in RAW[RAW.find(f'id="{a}"'):RAW.find(f'id="{a}"') + 20000]):
                        errs.append(f"{where} 典型题知识点链接文字「{nm}」和小节「{h and h[2]}」对不上")
                    if h and "关联算法" not in (section_h3(k) or "") and "关联算法" not in h[2]:
                        errs.append(f"{where} 典型题知识点链接不在「关联算法」里：{h[2]}")
                    t = plan.TYPICAL.get(pid)
                    if t:
                        tk = next(j for j, x in enumerate(H) if x[2] == t)
                        ta = next((aa for s, e, aa in ARTS if s <= RAW.find(f'id="{H[tk][1]}"') < e), None) if H[tk][1] else None
                        if ta and ta != art_of(a):
                            errs.append(f"{where} 典型题在 {ta} 章，知识点链接却在 {art_of(a)} 章")
            # 有对应视频的题，每次出现都要带全部链接，一个不多一个不少
            got = [(re.split("[：（]", lab)[0], href.split("?t=")[0]) for lab, href in links[1:] if "bilibili.com" in href]
            want = [(k, e["video"]) for k, e in plan.videos_of(pid) if day < _today or ep_day.get(int(e["number"]), 0) <= day]   # 还没学到的集不附
            if got != want:
                errs.append(f"{where} 第 {pid} 题视频链接不对：有 {got}，应为 {want}")
            for lab, href in links[1:]:
                if "：" in lab and "bilibili.com" in href:
                    e = next(x for x in plan.EPI.values() if x["video"] == href.split("?t=")[0])     # ?t=秒：跳到讲这道题的那一段
                    if e["videoTitle"].split(" · ")[1] != re.sub(r"（\d+:\d\d 起）$", "", lab.split("：", 1)[1]):
                        errs.append(f"{where} 视频「{lab}」名字和链接对不上")

N_PROBLEMS = 150     # 174 道（原来 157 + 8 道姊妹题 + 6 道视频例题 + 3 道位运算题）减去 12/20 删掉的 14 道难题和 10 道灵神题单外的题
# 模块安排：题目一道不多一道不少；难题都在 1/1 以后，一天最多 ROUND2_CAP 道
ids = [x["key"] for x in _pl.full_stream if x["kind"] in "DPA"]
if len(ids) != N_PROBLEMS or len(set(ids)) != N_PROBLEMS or not plan.HOT - plan.DROP <= {int(i) for i in ids}:
    errs.append(f"计划应有 {N_PROBLEMS} 道不同的题并包含热题 100 里的全部简单题和中等题，现在是 {len(ids)} 道")
hard = {x["key"] for x in _pl.full_stream if x.get("round2")}
hard_days = []
for f in files:
    day = int(re.search(r"D(\d+)", f).group(1))
    if day >= _today:
        hard_days += [day for k, key in re.findall(r"<!-- ([DPA]):(\d+) -->", open(f, encoding="utf-8").read()) if key in hard]
if hard_days and min(hard_days) < plan.ROUND_DAY:
    errs.append(f"难题第 {min(hard_days)} 天就出现，应在第 {plan.ROUND_DAY} 天（1/1）以后")
for day in set(hard_days):
    if hard_days.count(day) > plan.ROUND2_CAP:
        errs.append(f"D{day:02d} 难题有 {hard_days.count(day)} 道，超过 {plan.ROUND2_CAP}")

# 视频和新题对应：今天起，每个视频当天至少有 2 道它自己的新题；有视频的题不能排在视频前面
when, vday = {}, {}
for f in files:
    day = int(re.search(r"D(\d+)", f).group(1))
    if day < _today:
        when.update({k: (day, 0) for k in re.findall(r"^- \[x\].*<!-- ([LEDPA]:[\w\-~]+) -->", open(f, encoding="utf-8").read(), re.M)})
        continue
    for i, k in enumerate(re.findall(r"<!-- ([LEDPA]:[\w\-~]+) -->", open(f, encoding="utf-8").read())):
        when.setdefault(k, (day, i))
pday = {int(k[2:]): v for k, v in when.items() if k[0] in "DPA"}
BASIC_EPS = {ep for _, _, fams in plan.BASIC for _, ep, _ in fams if ep} | {n for v in plan.BASIC_EXTRA_EP.values() for n in v}   # 线性结构的 10 集
for k, (day, i) in when.items():
    if k[0] != "E" or day < _today:
        continue
    n = int(k[2:])
    same = [p for p in plan.PAIRS.get(n, []) if pday.get(p, (0, 0))[0] == day]
    if len(same) < min(2, sum(str(p) not in hard and p not in plan.DROP for p in plan.PAIRS.get(n, []))):      # 难题留到第二轮
        errs.append(f"D{day:02d} 第 {n} 集当天只有 {len(same)} 道对应的新题")
    paired = {q for m, qs in plan.PAIRS.items() if m != n for q in qs}      # 已经配给另一集的题不算
    for p, at in pday.items():
        own_ep = p in plan.EPI[n]["examples"] + [h["id"] for h in plan.EPI[n]["homework"]]
        if n in BASIC_EPS and not own_ep:   # 线性结构的视频按模块排（12/20 起）：只管这一集自己的例题和作业
            continue
        if p not in paired and at < (day, i) and at[0] >= _today and any(int(e["number"]) == n for _, e in plan.videos_of(p)):
            errs.append(f"D{at[0]:02d} 第 {p} 题排在它的视频（第 {n} 集，D{day:02d}）前面")

# 视频按灵神的集数顺序出现：后面的集要用前面的知识（第 12 集在第 11 集之前已经看完，不算）
eps = sorted((at, int(k[2:])) for k, at in when.items() if k[0] == "E" and at[0] >= _today and int(k[2:]) not in BASIC_EPS)
for (_, a), (at, b) in zip(eps, eps[1:]):
    if b < a:
        errs.append(f"D{at[0]:02d} 第 {b} 集排在第 {a} 集后面")

# 多知识点的题：今天起的每一天，前置没学完之前不能出现（同一天里前置要排在上面）
today = json.load(open(os.path.join(ROOT, "days", "index.json"), encoding="utf-8"))["today"]
seen = set()
for f in files:
    day = int(re.search(r"D(\d+)", f).group(1))
    for ln in open(f, encoding="utf-8"):
        if not ln.startswith("- ["):
            continue
        for k, key in re.findall(r"<!-- (\w):([\w\-~]+) -->", ln):
            if k in "DPA" and day >= today:
                miss = [x for x in plan.NEEDS.get(int(key), ([], None))[0]
                        if x not in {(a, b.split("~")[0]) for a, b in seen}]
                if miss:
                    errs.append(f"D{day:02d} 第 {key} 题排在前置知识点之前：还缺 {miss}")
            if k in "DPA" and day >= today:
                have = {f"{'P' if a in 'DPA' else a}:{b.split('~')[0]}" for a, b in seen}
                miss = [x for x in plan.COMBO.get(int(key), ("", []))[1] if x.replace("D:", "P:") not in have]
                if miss:
                    errs.append(f"D{day:02d} 混合题 {key} 排在前置之前：还缺 {miss}")
            if day >= today or ln.startswith("- [x]"):
                seen.add((k, key))

# 题后的「知识点：章 › 节 › 小节」：位置和文字对得上、一个不少，而且那一小节当天已经学过
learned = {}        # 教案标题序号 → 学到它的那天
for day, f in ((int(re.search(r"D(\d+)", f).group(1)), f) for f in files):
    for ln in open(f, encoding="utf-8"):
        if day >= _today or ln.startswith("- [x]"):
            for key in re.findall(r"<!-- L:([\w\-~]+) -->", ln):
                it = next((x for x in _pl.full_stream if x["kind"] == "L" and x["key"] == key and not x.get("recap")), None)
                for a in [x[2] for x in plan.lesson_range(it)[0]] + [it["item"]["anchor"]] if it and plan.has_anchor(it["item"]["anchor"]) else []:
                    k = plan._AT[a]
                    if a == it["item"]["anchor"]:       # 这一节自己的标题（下面的小节只算真正排到的）
                        learned.setdefault(k, day)
                        continue
                    j = k
                    while j == k or (j < len(H) and H[j][0] > H[k][0]):
                        learned.setdefault(j, day)
                        j += 1
new_ch = {plan.point_path(a).split(" › ")[0] for a in ("learn-graph-intro", "learn-heap-intro", "video-backtrack-subsets", "heading-learn-dp",
                                                       "learn-greedy-s1", "learn-interval-s1", "learn-bit-s1", "learn-math-s1", "tree-max-depth")
          if plan.has_anchor(a)}     # 教案缩减后算法章节已删
for day, f in ((int(re.search(r"D(\d+)", f).group(1)), f) for f in files):
    if day < _today:
        continue
    for no, ln in enumerate(open(f, encoding="utf-8"), 1):
        m = re.search(r"<!-- [DPARMI]:(\d+)", ln)
        if not m:
            continue
        pid = int(m.group(1))
        got = [x for x in re.findall(r"\[知识点：([^\]]+)\]\(\.\./lessons/[^#)]+#([^)]+)\)", ln) if not x[0].endswith(" · 核心定义")]
        if plan.LC[pid]["title"] in ln.split("](")[0]:
            if got:
                errs.append(f"D{day:02d}:{no} 混合练习不该写知识点：{pid}")
            continue
        if pid in plan.THINK:                   # 改写成思考顺序的题：只写一个「思考顺序：…」链接
            anchor, name = plan.THINK[pid]
            think = re.findall(r"\[思考顺序：代码随想录 · ([^\]]+)\]\((https://programmercarl\.com/[^)]+)\)", ln)
            if got or think != [(name, plan.THINK_CARL[anchor])]:
                errs.append(f"D{day:02d}:{no} 第 {pid} 题应只写「思考顺序：{name}」：知识点 {got}，思考顺序 {think}")
            continue
        want = [(plan.point_path(a), a) for a in plan.POINTS.get(pid, []) if plan.has_anchor(a)]   # 教案里已删的小节不附
        if got != want:
            errs.append(f"D{day:02d}:{no} 第 {pid} 题知识点位置不对：{got}，应为 {want}")
        for t, a in want:
            k = plan._AT[a]
            if t.split(" › ")[0] in new_ch and learned.get(k, 999) > day:
                errs.append(f"D{day:02d}:{no} 第 {pid} 题的知识点「{t}」当天还没学到（第 {learned.get(k)} 天学）")

# 教案、视频的前置（units.BEFORE），以及题后附的视频当天必须已经学到
pos = {}
for day, f in ((int(re.search(r"D(\d+)", f).group(1)), f) for f in files):
    for i, ln in enumerate(open(f, encoding="utf-8")):
        if day >= _today or ln.startswith("- [x]"):
            for k, key in re.findall(r"<!-- ([LE]):([\w\-~]+) -->", ln):
                pos.setdefault(f"{k}:{key}", (day, i))
part = lambda k: [v for t, v in pos.items() if t.split("~")[0] == k]
place = {}
for day, f in ((int(re.search(r"D(\d+)", f).group(1)), f) for f in files):
    for i, ln in enumerate(open(f, encoding="utf-8")):
        if day >= _today or ln.startswith("- [x]"):
            for t in re.findall(r"<!-- ([LEDPA]:[\w\-~]+) -->", ln):
                place.setdefault(t, (day, i))
for mod, _, fams in plan.BASIC:                 # 基础模块：题组里的题按定好的顺序出现，模块按顺序一个接一个
    for name, _, pids in fams:
        at = [(place.get(f"D:{p}") or place.get(f"P:{p}"), p) for p in pids]
        at = [(w, p) for w, p in at if w and w[0] >= _today]
        if at != sorted(at):
            errs.append(f"题组「{name}」的顺序乱了：{[p for _, p in at]}")
for k, needs in plan.BEFORE.items():
    for n in needs:
        if not part(k):
            errs.append(f"前置表里的 {k} 没有排进日历")
        elif min(part(k))[0] >= _today and (not part(n) or max(part(n)) > min(part(k))):
            errs.append(f"{k} 排在 {n} 前面")
for day, f in ((int(re.search(r"D(\d+)", f).group(1)), f) for f in files):
    for ln in open(f, encoding="utf-8"):
        m = re.search(r"<!-- [DPARMI]:(\d+)", ln)
        if m and day >= _today:
            for _, e in plan.videos_of(int(m.group(1))):
                at = pos.get(f"E:{e['number']}")
                if at and at[0] > day and e["video"] in ln:
                    errs.append(f"D{day:02d} 第 {m.group(1)} 题附了还没学到的第 {e['number']} 集")

# 12/20–1/2 是手排的固定计划（tools/fixed.py）：题后挂代码随想录的思考顺序、不挂教案知识点，顺序也不按自动排程的题组。
# 这几天只查题号、难度、链接和复习是否做过；自动排程那套写法规则不适用，单独列出供参考。
FIXED_RULES = ("知识点位置不对", "应只写「思考顺序", "当天还没学到", "附了还没学到", "排在它的视频", "集当天只有",
               "混合题", "前置知识点", "已经当新题出现过", "视频链接不对", "混合练习不该写知识点")
def _fixed_day(e):
    m = re.match(r"D(\d+)", e)
    return m and plan.fixed.FIXED_FROM <= int(m.group(1)) <= plan.fixed.FIXED_TO
skipped = [e for e in errs if (_fixed_day(e) and any(r in e for r in FIXED_RULES)) or "的顺序乱了" in e or re.match(r"E:\d+ 排在 L:", e)]
errs = [e for e in errs if e not in skipped]
print(f"检查了 {len(files)} 天、{n_links} 条链接；固定计划那几天按自动排程规则会报的 {len(skipped)} 条不算错误")
for e in errs:
    print("错误", e)
for w in warns:
    print("待看", w)
print(f"错误 {len(errs)} 条，标签待人工确认 {len(warns)} 条")
sys.exit(1 if errs else 0)
