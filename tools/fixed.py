"""12/20–1/2（第 14–27 天）的固定计划，只做热题 100。12/28 重排：12/29–12/31 按灵神视频学新内容（第 6–8、14–20 集），不排复习，1/1 学完第 21–25 集，1/2 做完数组剩下的热题（不排复习），1/3 起由 plan.py 排。

新内容：先看灵神视频和代码随想录（从零学这个方法要读的页面），再做题。
复习：只列题目，题后挂灵神视频；先自己做，卡住了再看。「还没做过」的是前几天学的方法换一道新题练。
这几天不参与夜间自动重排：plan.py 会保留这些文件（和上面的勾），1/3 起的计划按「这几天都做完」接着排。
写入（会覆盖勾选，只在改这份计划时用）：python3 tools/plan.py --today auto --write-fixed
"""
import os
import re
from urllib.parse import quote

FIXED_FROM, FIXED_TO = 14, 27
C = "https://programmercarl.com/algo/"
L = "../lessons/算法知识.html#"


def frag(url, text):
    """链接直接跳到代码随想录页面里讲这一步的那句话，并高亮。"""
    return f"{url}#:~:text={quote(text)}"


# 代码随想录逐题页面：题后的「思考顺序」链接
CARL_PAGE = {
    1: ("两数之和", C + "hash-table/0001-two-sum.html"),
    20: ("有效的括号", C + "stack-queue/0020-valid-parentheses.html"),
    347: ("前 K 个高频元素", C + "stack-queue/0347-top-k-frequent-elements.html"),
    94: ("二叉树的递归遍历", C + "binary-tree/recursive-binary-tree-traversal.html"),
    104: ("二叉树的最大深度", C + "binary-tree/0104-maximum-depth-of-binary-tree.html"),
    226: ("翻转二叉树", C + "binary-tree/0226-invert-binary-tree.html"),
    101: ("对称二叉树", C + "binary-tree/0101-symmetric-tree.html"),
    236: ("二叉树的最近公共祖先", C + "binary-tree/0236-lowest-common-ancestor-of-a-binary-tree.html"),
    98: ("验证二叉搜索树", C + "binary-tree/0098-validate-binary-search-tree.html"),
    108: ("将有序数组转换为二叉搜索树", C + "binary-tree/0108-convert-sorted-array-to-binary-search-tree.html"),
    102: ("二叉树的层序遍历", C + "binary-tree/0102-binary-tree-level-order-traversal.html"),
    199: ("二叉树的层序遍历（里面有右视图）", C + "binary-tree/0102-binary-tree-level-order-traversal.html"),
    105: ("从中序与后序遍历序列构造二叉树（里面有前序 + 中序）", C + "binary-tree/0106-construct-binary-tree-from-inorder-and-postorder-traversal.html"),
    15: ("三数之和", C + "hash-table/0015-3sum.html"),
    206: ("翻转链表", C + "linked-list/0206-reverse-linked-list.html"),
    19: ("删除链表的倒数第 N 个节点", C + "linked-list/0019-remove-nth-node-from-end-of-list.html"),
    160: ("链表相交", C + "linked-list/interview-02-07-linked-list-intersection.html"),
    142: ("环形链表 II", C + "linked-list/0142-linked-list-cycle-ii.html"),
    54: ("螺旋矩阵 II（同一种转圈写法）", C + "array/0059-spiral-matrix-ii.html"),
    17: ("电话号码的字母组合", C + "backtracking/0017-letter-combinations-of-a-phone-number.html"),
    78: ("子集问题", C + "backtracking/0078-subsets.html"),
    131: ("分割回文串", C + "backtracking/0131-palindrome-partitioning.html"),
    39: ("组合总和", C + "backtracking/0039-combination-sum.html"),
    46: ("全排列", C + "backtracking/0046-permutations.html"),
    70: ("爬楼梯", C + "dynamic-programming/0070-climbing-stairs.html"),
    62: ("不同路径", C + "dynamic-programming/0062-unique-paths.html"),
    198: ("打家劫舍", C + "dynamic-programming/0198-house-robber.html"),
    53: ("最大子序和（动态规划）", C + "dynamic-programming/0053-maximum-subarray-dynamic-programming.html"),
    416: ("分割等和子集", C + "dynamic-programming/0416-partition-equal-subset-sum.html"),
    322: ("零钱兑换", C + "dynamic-programming/0322-coin-change.html"),
    279: ("完全平方数", C + "dynamic-programming/0279-perfect-squares.html"),
    139: ("单词拆分", C + "dynamic-programming/0139-word-break.html"),
    300: ("最长上升子序列", C + "dynamic-programming/0300-longest-increasing-subsequence.html"),
    1143: ("最长公共子序列", C + "dynamic-programming/1143-longest-common-subsequence.html"),
    72: ("编辑距离", C + "dynamic-programming/0072-edit-distance.html"),
    5: ("回文子串（同一种 dp 定义）", C + "dynamic-programming/0647-palindromic-substrings.html"),
    121: ("买卖股票的最佳时机", C + "dynamic-programming/0121-best-time-to-buy-and-sell-stock.html"),
    55: ("跳跃游戏", C + "greedy/0055-jump-game.html"),
    45: ("跳跃游戏 II", C + "greedy/0045-jump-game-ii.html"),
    763: ("划分字母区间", C + "greedy/0763-partition-labels.html"),
    56: ("合并区间", C + "greedy/0056-merge-intervals.html"),
    739: ("每日温度", C + "monotonic-stack/0739-daily-temperatures.html"),
    200: ("孤岛计数 · 深搜版（同一道题，卡码网格式）", C + "graph/kamacoder-0099-number-of-islands-dfs.html"),
    207: ("拓扑排序（同一种方法，卡码网格式）", C + "graph/kamacoder-0117-software-build.html"),
}

# 题后直接挂教案小节：这道题用到的知识点当天没有单独的一组
LESSON = {
    136: ("位运算 · 按位异或与抵消", L + "learn-bit-s2"),
    146: ("双向链表", L + "linked-doubly"),
    215: ("堆 · 前 k 大", L + "algo-heap"),
    287: ("链表 · 环的入口", L + "algo-linked-entry"),
    543: ("二叉树 · 树的直径", L + "algo-tree-diameter"),
    560: ("前缀和 · 和为 k 的子数组个数", L + "algo-prefix-count"),
    15: ("相向双指针", L + "algo-twoptr"),
}

FINISH = "把这一类剩下的热题 100 全部做完。每组先看教案或视频，再自己解；卡住了再点题后的视频。"
# 视频讲到、但刷题台没有的题：链到力扣，用 C 标记，不进自动排程
DAY_ONLY = {25, 51, 52, 188, 124, 968}      # 视频讲到、但不在后续计划里的题：只在当天做，同样用 C 标记
NOT_LOCAL = {216: ("组合总和 III", "combination-sum-iii"), 494: ("目标和", "target-sum"),
             309: ("买卖股票的最佳时机含冷冻期", "best-time-to-buy-and-sell-stock-with-cooldown"),
             2246: ("相邻字符不同的最长路径", "longest-path-with-different-adjacent-characters")}
NOT_LOCAL_HARD = {2246}

# 每天：新内容分成几组（一组 = 一个方法：视频 + 入门材料 + 题），复习列题和分类
# 组：(类别名, 题标签用的英文模块名, [灵神集数], [(入门材料标题, 链接)], [题号])
# 复习题：(题号, 类别名, 英文模块名, 是否还没做过)；「还没做过」= 前几天学的方法换一道新题练
# 12/26 重排：12/21–12/25 没学，剩下的 62 道分到 12/26–12/31
LL, BT, DP, BS = "Linked List", "Binary Tree", "Dynamic Programming", "Binary Search"
PW, BK, SQ, SM = "Prefix Sum & Sliding Window", "Backtracking", "Stack & Queue", "Sorting & Simulation"
# 12/20 以前已经做过的题：放在组里时写成复习
DONE_BEFORE = {3, 438, 104, 101, 226, 199, 98, 94, 230, 108, 236, 102, 105}
DAYS = {
    20: {
        "title": "第 3–8 集 · 滑动窗口、二分、链表",
        "groups": [
            ("滑动窗口", PW, [3], [("教案：滑动窗口", L + "algo-window")], [3, 438]),
            ("二分边界", BS, [4], [
                ("教案：二分查找（开区间写法）", L + "algo-binary"),
                ("代码随想录：二分查找（只看怎么拆题；边界按灵神第 4 集的开区间写）", C + "array/0704-binary-search.html")], [34, 35]),
            ("二分变式 · 旋转数组", BS, [5], [], [153, 33]),
            ("反转链表", LL, [6], [
                ("代码随想录：链表理论基础", C + "linked-list/linked-list-basics.html"),
                ("教案：链表 · 核心定义", L + "learn-linked")], [206, 24]),
            ("快慢指针", LL, [7], [("教案：链表的常用方法（反转、快慢指针、合并）", L + "algo-linked")], [141, 142, 234]),
            ("删除与合并", LL, [8], [
                ("代码随想录：虚拟头结点（移除链表元素）", frag(C + "linked-list/0203-remove-linked-list-elements.html", "设置一个虚拟头结点在进行删除操作"))], [19, 21]),
        ],
        "review": [],
    },
    21: {
        "title": "第 9–13、23 集 · 二叉树、前缀和",
        "groups": [
            ("DFS · 递归求值", BT, [9], [("教案：二叉树 · 核心定义", L + "learn-tree"), ("教案：二叉树的递归与遍历", L + "algo-tree")], [104]),
            ("DFS · 对称与右视图", BT, [10], [], [101, 226, 199]),
            ("中序遍历与 BST", BT, [11], [], [98, 94, 230, 108]),
            ("最近公共祖先", BT, [12], [], [236]),
            ("BFS · 层序遍历", BT, [13], [], [102]),
            ("树的直径", BT, [23], [], [543]),
            ("构造与改造二叉树", BT, [], [], [105, 114]),
            ("前缀和", PW, [], [
                ("教案：前缀和", L + "algo-prefix"),
                ("代码随想录：区间和（前缀和入门）", C + "array/kamacoder-0058-range-sum.html")], [560, 238]),
            ("DFS + 前缀和", BT, [], [], [437]),
        ],
        "review": [(34, "二分边界", BS, False), (206, "反转链表", LL, False), (74, "二分边界", BS, True)],
    },
    22: {
        "title": "第 14–17 集 · 回溯、动态规划入门",
        "groups": [
            ("子集型回溯", BK, [14], [
                ("教案：回溯", L + "algo-backtrack"),
                ("代码随想录：回溯算法理论基础（回溯三部曲）", frag(C + "backtracking/backtracking-basics.html", "回溯函数模板返回值以及参数"))], [17, 78, 131]),
            ("组合型回溯", BK, [15], [], [22, 39]),
            ("排列型回溯", BK, [16], [], [46, 79]),
            ("动态规划入门", DP, [17], [
                ("教案：动态规划", L + "algo-dp"),
                ("代码随想录：动态规划理论基础（动规五部曲）", frag(C + "dynamic-programming/dynamic-programming-basics.html", "确定dp数组（dp table）以及下标的含义"))],
             [198, 70]),
        ],
        "review": [(33, "二分变式 · 旋转数组", BS, False), (142, "快慢指针", LL, False), (394, "栈 · 嵌套解析", SQ, False),
                   (240, "二分边界", BS, True), (2, "删除与合并", LL, True), (136, "位运算 · 异或", "Bit & Math", True)],
    },
    # 12/29–12/31：不排复习，只学新的。一组 = 一个视频 + 视频里讲到的全部题（含难题和热题 100 以外的题），题名直接写出来
    23: {
        "title": "第 6–8 集 · 链表",
        "by_video": True,
        "groups": [
            ("反转链表", LL, [6], [
                ("代码随想录：链表理论基础", C + "linked-list/linked-list-basics.html"),
                ("教案：链表的常用方法（反转、快慢指针、合并）", L + "algo-linked")], [206, 92, 25]),
            ("快慢指针", LL, [7], [], [876, 141, 142, 143]),
            ("删除链表节点", LL, [8], [
                ("代码随想录：虚拟头结点（移除链表元素）", frag(C + "linked-list/0203-remove-linked-list-elements.html", "设置一个虚拟头结点在进行删除操作"))], [237, 19, 83, 82]),
        ],
        "review": [],
    },
    24: {
        "title": "第 14 集 · 子集型回溯",
        "by_video": True,
        "groups": [
            ("子集型回溯", BK, [14], [
                ("教案：回溯", L + "algo-backtrack"),
                ("代码随想录：回溯算法理论基础（回溯三部曲）", frag(C + "backtracking/backtracking-basics.html", "回溯函数模板返回值以及参数"))], [17, 78, 131]),
        ],
        "review": [],
    },
    25: {
        "title": "第 17–20 集 · 动态规划：入门、背包、子序列",
        "by_video": True,
        "groups": [
            ("动态规划入门", DP, [17], [
                ("教案：动态规划", L + "algo-dp"),
                ("代码随想录：动态规划理论基础（动规五部曲）", frag(C + "dynamic-programming/dynamic-programming-basics.html", "确定dp数组（dp table）以及下标的含义"))], [198, 70, 118, 62, 64]),
            ("背包", DP, [18], [
                ("教案：动态规划 · 0/1 背包", L + "algo-dp-8"),
                ("教案：动态规划 · 完全背包", L + "algo-dp-10")], [494, 416, 322, 279, 139]),
            ("最长公共子序列与编辑距离", DP, [19], [("教案：动态规划 · 两个序列", L + "algo-dp-13")], [1143, 72]),
            ("最长递增子序列", DP, [20], [("教案：动态规划 · 最长递增子序列", L + "algo-dp-14")], [300]),
        ],
        "review": [],
    },
    # 1/1 先补 12/30 没做完的第 15、16 集，再学第 21–25 集；树形和难题放最后（视频讲到的全部题；543 已做过不再列，53、152、121、5 是同方法的热题）
    26: {
        "title": "第 15–16 集 · 回溯；第 21–25 集 · 动态规划：股票、区间、树形",
        "by_video": True,
        "groups": [
            ("组合型回溯", BK, [15], [], [77, 216, 22, 39]),
            ("排列型回溯", BK, [16], [], [46, 79]),
            ("最大子数组", DP, [], [("教案：动态规划 · 最大子数组和与最大乘积", L + "algo-dp-subarray")], [53, 152]),
            ("股票买卖", DP, [21], [("教案：动态规划 · 状态机", L + "algo-dp-15")], [121, 122, 309]),
            ("区间动态规划", DP, [22], [
                ("教案：动态规划 · 区间", L + "algo-dp-16"),
                ("教案：动态规划 · 最长回文子串", L + "algo-dp-17")], [516, 1039, 5]),
            ("树的直径与最大路径和", DP, [23], [("教案：二叉树 · 树的直径", L + "algo-tree-diameter")], [124, 2246]),
            ("树上打家劫舍", DP, [24], [("教案：动态规划 · 树形", L + "algo-dp-18")], [337]),
            ("监控二叉树", DP, [25], [], [968]),
            ("股票买卖 · 限制交易次数", DP, [], [], [188]),
            ("N 皇后", BK, [], [], [51, 52]),
        ],
        "review": [],
    },
    # 1/2 起按数据结构收第一遍，先排到 1/2；只排还没做的热题 100，不排复习
    27: {
        "title": "数组 · 剩下的热题全部做完",
        "by_video": True, "intro": FINISH,
        "groups": [
            ("数组 · 矩阵", SM, [], [("代码随想录：螺旋矩阵 II（按圈处理）", C + "array/0059-spiral-matrix-ii.html")], [48, 54, 73]),
            ("数组 · 原地操作", SM, [], [], [189, 31]),
            ("数组 · 前缀和", PW, [], [("教案：前缀和", L + "algo-prefix")], [238, 560]),
            ("数组 · 二分查找", BS, [], [("教案：二分查找（开区间写法）", L + "algo-binary")], [74, 153]),
            ("数组 · 贪心与区间", "Greedy", [], [("教案：贪心", L + "algo-greedy"), ("教案：区间", L + "algo-interval")], [55, 45, 763, 56]),
        ],
        "review": [],
    },
}


def day_lines(n, plan, rounds):
    """生成第 n 天的 Markdown。rounds：题号 → 之前复习过几次（写 R:题号-第几次）。"""
    spec = DAYS[n]
    out = [f"# {plan.day_date(n)} · 第 {n} 天 · {spec['title']}", ""]
    if spec["review"]:
        out += ["## 复习", "", "先自己做，卡住了再点题后的灵神视频。标「还没做过」的，是用前几天学的方法做一道新题。", ""]
    for pid, cat, en, fresh in spec["review"]:
        lab = f"复习 · {plan.HOT_ICON if pid in plan.HOT else ''}{en} · {'还没做过 · ' if fresh else ''}{plan.DIFF_NAME[plan.diff(pid)]}"
        if fresh:
            tag = f"P:{pid}"
        else:
            rounds[pid] = rounds.get(pid, 0) + 1
            tag = f"R:{pid}-{rounds[pid]}"
        step = f" · [思考顺序：代码随想录 · {CARL_PAGE[pid][0]}]({CARL_PAGE[pid][1]})" if pid in CARL_PAGE else ""
        if pid in LESSON:
            step += f" · [知识点：{LESSON[pid][0]}]({LESSON[pid][1]})"
        out.append(f"- [ ] [{lab}]({plan.purl(pid)}) · 类别「{cat}」{step}{plan.video_suffix(pid)} <!-- {tag} -->")
    by_video = spec.get("by_video")
    intro = spec.get("intro") or "一组是一个视频，配上它讲到的题和同方法的热题：先看视频，跟着把题学一遍，再自己解一遍。" if by_video else "每组按顺序：先看灵神视频和代码随想录，再做题。标「复习」的题以前做过，看完视频再做一遍。"
    out += ["", "## 新内容", "", intro, ""]
    k = 0
    for cat, en, eps, reads, pids in spec["groups"]:
        for e in eps:
            ep = plan.EPI[e]
            name = re.sub(r"^第 \d+ 集 · ", "", ep["videoTitle"])
            out.append(f"- [ ] [{en} · 视频：灵神第 {e} 集 · {name}]({ep['video']}) · 类别「{cat}」 <!-- E:{e} -->")
        for i, (lab, href) in enumerate(reads):
            k += 1
            out.append(f"- [ ] [{lab}]({href}) · 类别「{cat}」 <!-- C:d{n}-{k} -->")
        ex = {e: {x["id"] if isinstance(x, dict) else x for x in plan.EPI[e]["examples"]} for e in eps}
        for i, pid in enumerate(pids, 1):
            if pid in NOT_LOCAL:
                name, slug = NOT_LOCAL[pid]
                k += 1
                s, at = plan.CHAPTER.get(pid, (0, 0))[1], ""
                if s:
                    at = f"（{s // 60}:{s % 60:02d} 起）"
                e = plan.EPI[eps[0]]
                out.append(f"- [ ] [{pid}. {name} · {en} · {'难题' if pid in NOT_LOCAL_HARD else '中等题'} · 力扣](https://leetcode.cn/problems/{slug}) · 类别「{cat}」 第 {i}/{len(pids)} 道 · 灵神第 {eps[0]} 集例题"
                           f" · [本题视频：{e['videoTitle'].split(' · ')[1]}{at}]({e['video']}{f'?t={s}' if s else ''}) <!-- C:d{n}-{k} -->")
                continue
            again = pid in DONE_BEFORE
            if again:
                rounds[pid] = rounds.get(pid, 0) + 1
            tag = f"R:{pid}-{rounds[pid]}" if again else f"P:{pid}"
            lab = f"{'复习 · ' if again else ''}{plan.HOT_ICON if pid in plan.HOT else ''}{en} · {plan.DIFF_NAME[plan.diff(pid)]}"
            if by_video:
                lab = f"{plan.HOT_ICON if pid in plan.HOT else ''}{plan.ptitle(pid)} · {en} · {plan.DIFF_NAME[plan.diff(pid)]}"
            eg = next((f" · 灵神第 {e} 集例题" for e in eps if pid in ex[e]), " · 同方法练习" if eps else "")
            step = f" · [思考顺序：代码随想录 · {CARL_PAGE[pid][0]}]({CARL_PAGE[pid][1]})" if pid in CARL_PAGE else ""
            if pid in LESSON:
                step += f" · [知识点：{LESSON[pid][0]}]({LESSON[pid][1]})"
            if pid in DAY_ONLY:
                k += 1
                tag = f"C:d{n}-{k}"
            out.append(f"- [ ] [{lab}]({plan.purl(pid)}) · 类别「{cat}」 第 {i}/{len(pids)} 道{eg}{step}{plan.video_suffix(pid)} <!-- {tag} -->")
    out.append("")
    return "\n".join(out)


def write_days(plan, start):
    """写第 start–FIXED_TO 天（之前的天保留勾选，不重写）。"""
    rounds = {}
    for d in range(1, FIXED_TO + 1):
        p = os.path.join(plan.ROOT, "days", f"D{d:02d}.md")
        if d >= start and d in DAYS:
            with open(p, "w", encoding="utf-8") as f:
                f.write(day_lines(d, plan, rounds))
        elif os.path.exists(p):
            for pid, r in re.findall(r"- \[x\].*<!-- R:(\d+)-(\d+) -->", open(p, encoding="utf-8").read()):
                rounds[int(pid)] = max(rounds.get(int(pid), 0), int(r))
