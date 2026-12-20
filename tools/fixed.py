"""12/20–12/31（第 14–25 天）的固定计划：每天一个新模块、一个旧模块，只做热题 100；12/25 是复习日。

新模块：先看灵神视频和代码随想录（从零学这个方法要读的页面），再看教案，最后做题。
旧模块：只列题目，题后挂灵神视频；先自己做，卡住了再看。
这几天不参与夜间自动重排：plan.py 会保留这些文件（和上面的勾），1/1 起的计划按「这几天都做完」接着排。
写入（会覆盖勾选，只在改这份计划时用）：python3 tools/plan.py --today auto --write-fixed
"""
import os
import re
from urllib.parse import quote

FIXED_FROM, FIXED_TO = 14, 25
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

# 每天：新模块分成几组（一组 = 一个方法：视频 + 入门材料 + 题），旧模块列题和分类
# 组：(类别名, 题标签用的英文模块名, [灵神集数], [(入门材料标题, 链接)], [题号])
# 旧模块题：(题号, 类别名, 英文模块名, 是否还没做过)
DAYS = {
    14: {
        "new": "双指针 + 滑动窗口", "old": "哈希",
        "groups": [
            ("相向双指针", "Two Pointers", [1], [
                ("代码随想录：三数之和（看「双指针」解法）", C + "hash-table/0015-3sum.html")], [15, 75]),
            ("盛水容器", "Two Pointers", [2], [], [11]),
            ("滑动窗口", "Prefix Sum & Sliding Window", [3], [
                ("代码随想录：滑动窗口三问（长度最小的子数组）", frag(C + "array/0209-minimum-size-subarray-sum.html", "窗口内是什么"))], [3, 438]),
            ("位运算 · 异或", "Bit & Math", [], [
                ("教案：位运算 · 按位异或与抵消（先用字典做一遍，再改写成异或）", L + "learn-bit-s2")], [136]),
        ],
        "review": [(1, "哈希 · 查表找配对", "Hash Table", False), (49, "哈希 · 按键分组", "Hash Table", False),
                   (128, "哈希 · 集合查找", "Hash Table", False), (169, "哈希 · 计数", "Hash Table", True)],
    },
    15: {
        "new": "二分（灵神开区间写法）", "old": "栈与堆",
        "groups": [
            ("二分边界", "Binary Search", [4], [
                ("代码随想录：二分查找（只看怎么拆题；边界按灵神第 4 集的开区间写）", C + "array/0704-binary-search.html")], [34, 35, 240]),
            ("二分变式 · 旋转数组", "Binary Search", [5], [], [153, 33, 74]),
        ],
        "review": [(20, "栈 · 括号匹配", "Stack & Queue", False), (155, "栈 · 设计", "Stack & Queue", False),
                   (394, "栈 · 嵌套解析", "Stack & Queue", False), (215, "堆 · 前 k 大", "Heap", False),
                   (347, "堆 · 前 k 高频", "Heap", False)],
    },
    16: {
        "new": "链表 · 反转、删除、合并", "old": "双指针 + 滑动窗口",
        "groups": [
            ("反转链表", "Linked List", [6], [
                ("代码随想录：链表理论基础", C + "linked-list/linked-list-basics.html"),
                ("教案：链表 · 核心定义", L + "learn-linked"),
                ("代码随想录：翻转链表", C + "linked-list/0206-reverse-linked-list.html")], [206, 24]),
            ("删除与合并", "Linked List", [8], [
                ("代码随想录：虚拟头结点（移除链表元素）", frag(C + "linked-list/0203-remove-linked-list-elements.html", "设置一个虚拟头结点在进行删除操作"))], [19, 21, 2]),
        ],
        "review": [(11, "相向双指针", "Two Pointers", False), (15, "相向双指针", "Two Pointers", False),
                   (3, "滑动窗口", "Prefix Sum & Sliding Window", False), (438, "滑动窗口", "Prefix Sum & Sliding Window", False),
                   (189, "数组 · 三次反转", "Sorting & Simulation", True)],
    },
    17: {
        "new": "链表 · 快慢指针与综合", "old": "二分",
        "groups": [
            ("快慢指针", "Linked List", [7], [
                ("代码随想录：环形链表 II", C + "linked-list/0142-linked-list-cycle-ii.html")], [141, 142, 234, 287]),
            ("链表综合", "Linked List", [], [
                ("代码随想录：链表总结篇", C + "linked-list/linked-list-summary.html")], [160, 148, 138, 146]),
        ],
        "review": [(34, "二分边界", "Binary Search", False), (33, "二分变式 · 旋转数组", "Binary Search", False),
                   (153, "二分变式 · 旋转数组", "Binary Search", False), (240, "二分边界", "Binary Search", False)],
    },
    18: {
        "new": "前缀和", "old": "树（全部复习）",
        "groups": [
            ("前缀和", "Prefix Sum & Sliding Window", [], [
                ("代码随想录：区间和（前缀和入门）", C + "array/kamacoder-0058-range-sum.html")], [560, 238]),
        ],
        "review": [(104, "DFS · 递归求值", "Binary Tree", False), (226, "DFS · 递归求值", "Binary Tree", False),
                   (101, "DFS · 递归求值", "Binary Tree", False), (236, "DFS · 子树向上返回信息", "Binary Tree", False),
                   (543, "DFS · 子树向上返回信息", "Binary Tree", True), (114, "DFS · 改造树的结构", "Binary Tree", True),
                   (94, "中序遍历与 BST", "Binary Tree", False), (98, "中序遍历与 BST", "Binary Tree", False),
                   (230, "中序遍历与 BST", "Binary Tree", False), (108, "中序遍历与 BST", "Binary Tree", False),
                   (102, "BFS · 层序遍历", "Binary Tree", False), (199, "BFS · 层序遍历", "Binary Tree", False),
                   (105, "构造二叉树", "Binary Tree", False), (437, "DFS + 前缀和", "Binary Tree", True)],
    },
    19: {
        "new": None, "old": "复习日 · 学过的每个模块抽 2 道",
        "groups": [],
        "review": [(128, "哈希", "Hash Table", False), (169, "哈希", "Hash Table", False),
                   (155, "栈", "Stack & Queue", False), (394, "栈", "Stack & Queue", False),
                   (215, "堆", "Heap", False), (347, "堆", "Heap", False),
                   (543, "树", "Binary Tree", False), (114, "树", "Binary Tree", False),
                   (75, "双指针", "Two Pointers", False), (283, "双指针", "Two Pointers", False),
                   (3, "滑动窗口", "Prefix Sum & Sliding Window", False), (438, "滑动窗口", "Prefix Sum & Sliding Window", False),
                   (35, "二分", "Binary Search", False), (74, "二分", "Binary Search", False),
                   (234, "链表", "Linked List", False), (138, "链表", "Linked List", False),
                   (560, "前缀和", "Prefix Sum & Sliding Window", False), (238, "前缀和", "Prefix Sum & Sliding Window", False)],
    },
    20: {
        "new": "回溯", "old": "链表",
        "groups": [
            ("子集型回溯", "Backtracking", [14], [
                ("代码随想录：回溯算法理论基础（回溯三部曲）", frag(C + "backtracking/backtracking-basics.html", "回溯函数模板返回值以及参数"))], [17, 78, 131]),
            ("组合型回溯", "Backtracking", [15], [], [22, 39]),
            ("排列型回溯", "Backtracking", [16], [], [46, 79]),
        ],
        "review": [(206, "反转链表", "Linked List", False), (19, "删除与合并", "Linked List", False),
                   (142, "快慢指针", "Linked List", False), (148, "链表综合", "Linked List", False),
                   (146, "链表综合", "Linked List", False)],
    },
    21: {
        "new": "动态规划入门", "old": "前缀和",
        "groups": [
            ("动态规划入门", "Dynamic Programming", [17], [
                ("代码随想录：动态规划理论基础（动规五部曲）", frag(C + "dynamic-programming/dynamic-programming-basics.html", "确定dp数组（dp table）以及下标的含义")),
                ("代码随想录：做不出来时怎么排错", frag(C + "dynamic-programming/dynamic-programming-basics.html", "这道题目我举例推导状态转移公式了么"))],
             [198, 70, 64, 118, 62, 53]),
        ],
        "review": [(560, "前缀和", "Prefix Sum & Sliding Window", False), (238, "前缀和", "Prefix Sum & Sliding Window", False),
                   (437, "DFS + 前缀和", "Binary Tree", False), (31, "数组 · 下一个排列", "Sorting & Simulation", True)],
    },
    22: {
        "new": "背包", "old": "回溯",
        "groups": [
            ("背包", "Dynamic Programming", [18], [
                ("代码随想录：0-1 背包理论基础（一）", C + "dynamic-programming/zero-one-knapsack-basics-part-1.html"),
                ("代码随想录：0-1 背包理论基础（二）· 一维数组", C + "dynamic-programming/zero-one-knapsack-basics-part-2.html"),
                ("代码随想录：完全背包理论基础", C + "dynamic-programming/complete-knapsack-basics.html"),
                ("代码随想录：背包的遍历顺序", frag(C + "dynamic-programming/knapsack-summary.html", "如果求组合数就是外层for循环遍历物品"))],
             [322, 416, 279, 139, 152]),
        ],
        "review": [(78, "子集型回溯", "Backtracking", False), (39, "组合型回溯", "Backtracking", False),
                   (46, "排列型回溯", "Backtracking", False), (131, "子集型回溯", "Backtracking", False),
                   (79, "排列型回溯", "Backtracking", False)],
    },
    23: {
        "new": "子序列", "old": "动态规划入门",
        "groups": [
            ("双序列 · 最长公共子序列与编辑距离", "Dynamic Programming", [19], [], [1143, 72]),
            ("最长递增子序列", "Dynamic Programming", [20], [], [300]),
            ("回文子串", "Dynamic Programming", [], [], [5]),
        ],
        "review": [(198, "动态规划入门", "Dynamic Programming", False), (62, "动态规划入门", "Dynamic Programming", False),
                   (64, "动态规划入门", "Dynamic Programming", False), (53, "动态规划入门", "Dynamic Programming", False)],
    },
    24: {
        "new": "贪心 + 单调栈", "old": "背包",
        "groups": [
            ("贪心", "Greedy", [], [
                ("代码随想录：贪心算法理论基础（怎么判断能不能用贪心）", frag(C + "greedy/greedy-basics.html", "最好用的策略就是举反例"))],
             [121, 55, 45, 763, 56]),
            ("单调栈", "Stack & Queue", [26], [
                ("代码随想录：单调栈两问（每日温度）", frag(C + "monotonic-stack/0739-daily-temperatures.html", "单调栈里存放的元素是什么"))], [739]),
        ],
        "review": [(322, "背包", "Dynamic Programming", False), (416, "背包", "Dynamic Programming", False),
                   (139, "背包", "Dynamic Programming", False), (279, "背包", "Dynamic Programming", False)],
    },
    25: {
        "new": "矩阵 + 图", "old": "子序列",
        "groups": [
            ("矩阵", "Sorting & Simulation", [], [
                ("代码随想录：螺旋矩阵 II（按圈处理、边界左闭右开）", C + "array/0059-spiral-matrix-ii.html")], [48, 54, 73]),
            ("网格图 · DFS 与 BFS", "Graph", [], [
                ("教案：图 · 核心定义", L + "learn-graph"),
                ("代码随想录：图论理论基础", C + "graph/graph-theory-basics.html"),
                ("代码随想录：深搜三部曲", frag(C + "graph/depth-first-search-basics.html", "确认递归函数，参数")),
                ("代码随想录：广搜框架", frag(C + "graph/breadth-first-search-basics.html", "只要加入队列，立刻标记"))], [200, 994]),
            ("拓扑排序与前缀树", "Graph", [], [
                ("代码随想录：拓扑排序", C + "graph/kamacoder-0117-software-build.html")], [207, 208]),
        ],
        "review": [(300, "最长递增子序列", "Dynamic Programming", False), (1143, "双序列", "Dynamic Programming", False),
                   (72, "双序列", "Dynamic Programming", False), (5, "回文子串", "Dynamic Programming", False)],
    },
}


def day_lines(n, plan, rounds):
    """生成第 n 天的 Markdown。rounds：题号 → 之前复习过几次（写 R:题号-第几次）。"""
    spec = DAYS[n]
    title = f"新：{spec['new']} · 旧：{spec['old']}" if spec["new"] else spec["old"]
    head = (f"旧模块：{spec['old']}。先自己做，卡住了再点题后的灵神视频。" if spec["new"] else
            "复习日：学过的每个模块各抽 2 道，不学新内容。先自己做，卡住了再点题后的灵神视频。")
    out = [f"# {plan.day_date(n)} · 第 {n} 天 · {title}", "", "## 复习", "", head, ""]
    for pid, cat, en, fresh in spec["review"]:
        lab = f"复习 · {plan.HOT_ICON if pid in plan.HOT else ''}{en} · {'还没做过 · ' if fresh else ''}{plan.DIFF_NAME[plan.diff(pid)]}"
        if fresh:
            tag = f"P:{pid}"
        else:
            rounds[pid] = rounds.get(pid, 0) + 1
            tag = f"R:{pid}-{rounds[pid]}"
        step = f" · [思考顺序：代码随想录 · {CARL_PAGE[pid][0]}]({CARL_PAGE[pid][1]})" if pid in CARL_PAGE else ""
        out.append(f"- [ ] [{lab}]({plan.purl(pid)}) · 类别「{cat}」{step}{plan.video_suffix(pid)} <!-- {tag} -->")
    if not spec["new"]:
        out.append("")
        return "\n".join(out)
    out += ["", "## 新内容", "",
            f"新模块：{spec['new']}。每组按顺序：先看灵神视频和代码随想录，再做题。", ""]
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
            lab = f"{plan.HOT_ICON if pid in plan.HOT else ''}{en} · {plan.DIFF_NAME[plan.diff(pid)]}"
            eg = next((f" · 灵神第 {e} 集例题" for e in eps if pid in ex[e]), " · 同方法练习" if eps else "")
            step = f" · [思考顺序：代码随想录 · {CARL_PAGE[pid][0]}]({CARL_PAGE[pid][1]})" if pid in CARL_PAGE else ""
            out.append(f"- [ ] [{lab}]({plan.purl(pid)}) · 类别「{cat}」 第 {i}/{len(pids)} 道{eg}{step}{plan.video_suffix(pid)} <!-- P:{pid} -->")
    out.append("")
    return "\n".join(out)


def write_days(plan, start):
    """写第 start–FIXED_TO 天（之前的天保留勾选，不重写）。"""
    rounds = {}
    for d in range(1, FIXED_TO + 1):
        p = os.path.join(plan.ROOT, "days", f"D{d:02d}.md")
        if d >= max(start, FIXED_FROM):
            with open(p, "w", encoding="utf-8") as f:
                f.write(day_lines(d, plan, rounds))
        elif os.path.exists(p):
            for pid, r in re.findall(r"<!-- R:(\d+)-(\d+) -->", open(p, encoding="utf-8").read()):
                rounds[int(pid)] = max(rounds.get(int(pid), 0), int(r))
