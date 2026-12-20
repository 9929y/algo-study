"""学习单元与分组。

起点：数组（关联算法 1–6）、字符串、链表、栈与队列已经学过一遍，只排题（典型题型的例题先做），
题后附对应的 B 站视频；哈希正在学；树、堆、图和「算法思路」（回溯、动态规划、贪心、区间、位运算、数论）是新内容。

单元字段：
  name      单元名（也是方法笔记的文件名）
  lessons   教案小节：anchor 是教案锚点；exclude 去掉放到别的单元的子节
  episodes  对应《基础算法精讲》第几集（作为知识点排进日历）
  ref_episodes  已学章节：视频不单独排，附在题后面，卡住了再看
  demo      示范题（跟着教案「用原例推一遍」完整做一遍）
  home      热题 100 里「讲解在这个单元」的题。题目实际排在哪个单元，
            取它的知识点标签全部学过的单元和 home 里较晚的那个
  teaches   学完后，练习题标签里哪些知识点算学过
  signals   识别信号：看到什么样的题，就想到这个方法
"""

# 核心定义已学；这些标签不需要再等哪个单元
KNOWN = {"learn-python", "learn-array", "learn-string"}

# 教案标签漏掉的知识点：这些题实际要用到，没学之前不排
EXTRA_TOPICS = {
    427: ["learn-tree"],    # 建立四叉树：要自己建树节点、递归
    208: ["learn-tree"],    # 前缀树：教案只在字符串章加练里出现，本质是树
}

# 多知识点的题：所有要用到的知识点都学过、练过之后才出现。
# 题号 → (前置, 排在哪一项后面)：前置和位置都写成 (类型, 编号)，L 教案、D 典型题、P 新题。已经排在那一项后面的就不动。
# 排课按顺序来，所以挪到后面就不会提前出现；audit.py 会逐题核对前置。
NEEDS = {
    36: ([("L", "learn-graph-intro"), ("L", "heading-learn-bfsdfs"), ("D", "200")], ("P", "130")),   # 有效的数独：哈希 + 二维数组
    525: ([("P", "560")], ("P", "238")),    # 连续数组：哈希 + 前缀和，先做「和为 K 的子数组」
    437: ([("P", "560"), ("L", "tree-backtrack")], ("L", "tree-backtrack")),    # 路径总和 III：树 + 前缀和 + 哈希，先做「和为 K 的子数组」；回溯时要撤销计数，排在「树上回溯」之后
    33: ([("P", "153")], ("P", "162")),     # 搜索旋转排序数组：先会找峰值、找旋转点
    2: ([("P", "206"), ("D", "21")], ("D", "21")),   # 两数相加：链表，不用等数学那一节
    402: ([("D", "739")], ("P", "150")),    # 移掉 K 位数字：贪心 + 单调栈
    23: ([("D", "21")], ("P", "146")),      # 合并 K 个升序链表：堆 + 合并有序链表
}

# 混合题：题号 → (要先会什么, 对应的前置条目)。日历上写「需要：…」，audit.py 逐题核对前置都排在前面
COMBO = {
    543: ("二叉树 + 动态规划", ["D:104", "D:70"]), 124: ("二叉树 + 动态规划", ["D:104", "D:543"]),
    105: ("二叉树 + 哈希表", ["D:1", "D:104"]), 114: ("二叉树 + 改链表指针", ["D:104", "P:206"]),
    347: ("哈希表 + 堆", ["D:1", "D:215"]), 36: ("哈希表 + 二维数组", ["D:1", "D:200"]),
    3: ("滑动窗口 + 哈希表", ["D:1", "D:209"]), 438: ("滑动窗口 + 哈希表", ["D:1", "D:209"]),
    76: ("滑动窗口 + 哈希表", ["D:1", "D:209"]), 560: ("前缀和 + 哈希表", ["D:1"]),
    525: ("前缀和 + 哈希表", ["D:1", "P:560"]), 437: ("二叉树 + 前缀和 + 哈希表", ["D:104", "P:560"]),
    15: ("排序 + 双指针", ["D:167"]), 234: ("快慢指针 + 反转链表", ["D:141", "P:206"]),
    148: ("合并链表 + 快慢指针", ["D:141", "D:21"]), 138: ("链表 + 哈希表", ["D:1", "P:206"]),
    146: ("双向链表 + 哈希表", ["D:1", "P:206"]), 2: ("链表 + 进位", ["P:206", "D:21"]),
    131: ("回溯 + 判断回文", ["D:78", "D:125"]), 79: ("回溯 + 网格搜索", ["D:200", "D:78"]),
    139: ("背包 + 哈希集合", ["D:322", "D:217"]), 337: ("二叉树 + 动态规划", ["D:104", "D:70"]),
    1377: ("树 + 深度优先搜索", ["D:104", "D:200"]), 900034: ("二叉树 + 动态规划", ["D:104", "D:70"]),
    968: ("二叉树 + 动态规划", ["D:104", "D:70"]), 56: ("排序 + 区间", []),
    452: ("排序 + 贪心", ["D:55", "D:56"]), 435: ("排序 + 贪心", ["D:55", "D:56"]),
    763: ("哈希表 + 贪心", ["D:1", "D:55"]), 69: ("二分查找", ["D:34"]),
    23: ("合并链表 + 堆", ["D:215", "D:21"]), 239: ("滑动窗口 + 单调队列", ["D:209"]),
    402: ("贪心 + 单调栈", ["D:55", "D:739"]), 909: ("广度优先搜索 + 二维数组", ["D:200"]),
}
# 只是另一种解法，不会也能做
OPTIONAL = {300: "二分查找", 287: "二分查找", 42: "单调栈"}

# 模块顺序（主线）：树 → 堆 → 图 → 回溯 → 动态规划 → 贪心 → 区间 → 位运算与数学，新知识到这里学完；
# 然后做线性结构剩下的题：双指针 → 滑窗与前缀和 → 二分 → 栈与队列 → 链表 → 矩阵 → 字符串。
ORDER = [0, 1, 10, 12, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 2, 4, 3, 9, 7, 8, 5, 6]

# 基础模块（知识点已经学过，直接刷题）：一个模块连续做完再换下一个，不再每天穿插一道。
# 模块里按「题组」排：一个题组是同一个思路和它的变形。有灵神视频的题组，先做视频里的例题（按视频顺序），再做变形；
# 没有视频的题组先简单后中等。一个题组不拆到两天。困难题不在这里，第二轮再做。
# (模块名, 所属单元, [(题组名, 灵神第几集或 None, [题号…])])
BASIC = [
    ("栈与队列", 9, [
        ("栈和队列互相实现", None, [232, 225]),
        ("括号匹配与嵌套", None, [20, 394]),
        ("用栈模拟", None, [155, 150, 71]),
        ("单调栈", 26, [739]),
    ]),
    ("双指针", 2, [
        ("相向双指针", 1, [167, 15]),
        ("相向双指针：盛水与回文", 2, [11, 125]),
        ("读写指针：原地修改数组", None, [283, 26, 27, 80]),
    ]),
    ("滑动窗口与前缀和", 4, [
        ("不定长滑动窗口", 3, [209, 3, 713, 1004]),
        ("定长窗口与字符计数", None, [438, 567]),
        ("前缀和", None, [238, 560, 525, 437]),
    ]),
    ("二分查找", 3, [
        ("二分查找：红蓝染色", 4, [34, 35]),
        ("二分查找：峰值与旋转数组", 5, [162, 153, 33]),
        ("搜索二维矩阵", None, [74, 240]),
    ]),
    ("链表", 7, [
        ("反转链表", 6, [206, 92, 24]),
        ("快慢指针", 7, [876, 141, 142, 143, 234, 287]),
        ("删除链表节点", 8, [237, 19, 83, 82]),
        ("合并与相加", None, [21, 2, 148]),
        ("链表综合", None, [160, 61, 114, 138, 146]),
    ]),
    ("字符串", 6, [
        ("字符串遍历与匹配", None, [14, 58, 28, 6]),
        ("罗马数字互转", None, [13, 12]),
        ("前缀树", None, [208]),
    ]),
    ("矩阵与数组模拟", 5, [
        ("矩阵遍历与旋转", None, [54, 48, 73]),
        ("数组原地操作", None, [189, 75, 31]),
    ]),
]
# 教案小节和视频要放在一起的：(这几项, 放在哪一项前面, 单元)
PLACE = [
    # 第 23 集（树的直径与最大路径和）是树形动态规划的第一集：和它的题 543、124 接在第 22 集后、第 24 集前
    (["L:video-tree-dp", "E:23", "D:543", "P:124"], "E:24", 20),
    # 教案「最长递增子序列」紧接着第 20 集，「状态设计」（用股票举例）紧接着第 21 集
    (["L:learn-algo-dp-s3-video-dp-state"], "E:20", 19),
    (["L:video-dp-state"], "E:21", 19),
    # 教案「层序遍历」紧接着第 13 集
    (["L:tree-level-order"], "E:13", 11),
    # 教案新补的「两个序列」「状态机」两节：分别紧接在第 19 集（最长公共子序列）、第 21 集（股票）前
    (["L:dp-two-seq"], "E:19", 19),
    (["L:dp-state-machine"], "E:21", 19),
]
# 学这一项之前必须先学过的（audit.py 每次检查）。视频另外还必须按灵神的集数顺序
BEFORE = {
    "L:heading-learn-backtrack": ["E:9"], "E:14": ["L:heading-learn-backtrack"],
    "E:13": ["L:tree-level-order"], "L:learn-graph-intro": ["E:13"], "L:learn-heap-intro": ["L:learn-tree-intro"],
    "E:17": ["L:learn-array-dp-learn-knapsack-learn-dpadvanced-learn-algo-dp-s3-learn-dppatterns", "E:14"],
    "L:learn-knapsack-video-dp-interval": ["E:17"], "E:18": ["L:learn-knapsack-video-dp-interval"],
    "L:learn-algo-dp-s3-video-dp-state": ["E:17"], "E:20": ["L:learn-algo-dp-s3-video-dp-state"],
    "L:video-dp-state": ["E:17"], "E:21": ["L:video-dp-state"],
    "L:video-dp-interval": ["E:17", "E:18"], "E:22": ["L:video-dp-interval"],
    "L:video-tree-dp": ["E:17", "E:12"], "E:23": ["L:video-tree-dp", "E:17", "E:12"], "E:24": ["E:23"], "E:25": ["E:24"],
    "L:heading-learn-greedy": ["L:learn-heap-methods", "E:17"],
    "L:heading-learn-interval": ["L:heading-learn-greedy"],
}
# 视频 → 看完马上做的新题（至少 2 道，和视频同一天），按先后顺序。计划里没有的会补进来
PAIRS = {
    9: [104, 112], 10: [101, 226], 12: [236, 235], 23: [543, 124], 11: [94, 98, 230, 108], 13: [102, 199, 103],
    14: [78, 17, 131, 90, 113], 15: [77, 22, 39, 40], 16: [46, 47, 51],          # 每集前 2 道是视频例题，当天做；90、40、47 是「有重复元素」版，113 是 112 的「列出所有路径」版，隔几天再做
    17: [70, 198, 213, 62, 64, 63, 120],                                      # 213 是 198 的环形版
    18: [322, 416, 279, 139], 19: [1143, 72], 20: [300, 2826], 21: [121, 122],
    22: [516, 5], 24: [337, 1377], 25: [900034, 968],
}

# 复习按「类别」排：同一个思路的题算一类（基础模块的题组 → 视频配的题 → 知识点配的题 → 这里 → 本题视频 → 教案里的同一小节）。
# 这里是不同来源、但其实是同一个思路的题，手动合成一类
CAT_MERGE = {
    "前 k 大与前 k 高频": [215, 347],
    "字母异位词": [242, 49],
    "存在重复元素": [217, 219],
    "区间选择（按结束位置排序）": [435, 452],
    "打家劫舍": [198, 213, 337],
}

# 没有视频的知识点：学完这一节马上做的题
LESSON_PAIRS = {
    "heading-learn-bfsdfs": [200, 994, 130],          # 网格和图的搜索
    "graph-topological": [207, 210],                  # 拓扑排序
    "learn-ranges": [547, 399],                       # 并查集
    # 位运算：讲完马上做。191、338、190 是 2026-12-19 补的位运算题（教案本章加练里的题，刷题台有）
    "heading-learn-bit-learn-bit-s4": [136, 191, 338, 190, 67],
}

# 为了凑够每个视频 2 道题补的题（都是灵神视频的例题或课后作业）。2026-12-18 起刷题台里也有了，链接去刷题台；
# 这里仍单独列出，因为排程按「补充题」处理它们
EXTERNAL = {
    235: ("lowest-common-ancestor-of-a-binary-search-tree", "二叉搜索树的最近公共祖先", "中等", ["树", "二叉搜索树", "二叉树"]),
    2826: ("sorting-three-groups", "将三个组排序", "中等", ["数组", "二分查找", "动态规划"]),
    516: ("longest-palindromic-subsequence", "最长回文子序列", "中等", ["字符串", "动态规划"]),
    1039: ("minimum-score-triangulation-of-polygon", "多边形三角剖分的最低得分", "中等", ["数组", "动态规划"]),
    337: ("house-robber-iii", "打家劫舍 III", "中等", ["树", "动态规划", "二叉树"]),
    1377: ("frog-position-after-t-seconds", "T 秒后青蛙的位置", "困难", ["树", "深度优先搜索", "图"]),
    968: ("binary-tree-cameras", "监控二叉树", "困难", ["树", "动态规划", "二叉树"]),
    225: ("implement-stack-using-queues", "用队列实现栈", "简单", ["栈", "设计", "队列"]),
    713: ("subarray-product-less-than-k", "乘积小于 K 的子数组", "中等", ["数组", "二分查找", "前缀和", "滑动窗口"]),
    876: ("middle-of-the-linked-list", "链表的中间结点", "简单", ["链表", "双指针"]),
    237: ("delete-node-in-a-linked-list", "删除链表中的节点", "中等", ["链表"]),
    83: ("remove-duplicates-from-sorted-list", "删除排序链表中的重复元素", "简单", ["链表"]),
    900034: ("er-cha-shu-ran-se-UGC", "LCP 34. 二叉树染色", "中等", ["树", "动态规划", "二叉树"]),
}

# 螺旋上升：困难题和灵神题单里难度分超过 1700 的题，放到所有模块的基础题做完以后（第二轮）
ROUND2_RATED = {1039: 2130, 402: 1800, 417: 1900, 909: 2020, 875: 1766}

# 学过一遍的线性结构：每个模块开头先花约 20 分钟重温教案里的这几小节（单元 → 教案锚点）
RECAP = {}              # 基础知识点都学过了，不再单独排重温；改成每个模块开头读「套路索引」（PATTERN_START）

# 2026-12-19 起按灵神的顺序一个模块一个模块学：栈与队列、堆（进行中）→ 双指针 → 滑窗与前缀和 → 二分 → 图 → 回溯 → 动态规划
# → 贪心、区间 → 位运算与数学 → 链表 → 字符串与矩阵。基础模块（units.BASIC 的序号）分成两段插进主线
BASIC_EARLY = [0, 1, 2, 3, 4]   # 栈与队列、双指针、滑窗与前缀和、二分、链表：插在图前面（12/31 前看完灵神第 1–8、26、27 集）
BASIC_LATE = [5, 6]             # 字符串、矩阵：放在位运算后面
BASIC_EXTRA_EP = {(0, 3): [27]}   # 第 27 集（单调队列）没有自己的题组：跟在第 26 集（单调栈）后面看
# 每个模块开头先读教案「套路索引」里这个模块的表：(基础模块序号 或 主线单元序号) → (锚点, 学/重温, 分钟)
PATTERN_START = {
    ("B", 1): ("pattern-twoptr", "重温", 20), ("B", 2): ("pattern-window", "学", 30), ("B", 3): ("pattern-binary", "学", 25),
    ("U", 14): ("pattern-graph", "学", 10), ("U", 15): ("pattern-backtrack", "学", 10), ("U", 17): ("pattern-dp", "学", 15),
    ("U", 21): ("pattern-greedy", "学", 10), ("U", 23): ("pattern-bit", "学", 10),
    ("B", 4): ("pattern-linked", "重温", 20), ("B", 5): ("pattern-string", "重温", 15),
}

# 线性模块的周日复盘：编号接在 GROUPS 后面（打卡文件里的 K:编号），只影响复盘，不影响选题
SIDE_TOPICS = {
    9: {"units": [2, 4, 3], "en": "Two Pointers, Sliding Window & Binary Search", "chapter": "learn-array-practice",
        "compare": ["子数组、子串问题：前缀和、滑动窗口、双指针分别在什么条件下用？", "二分的循环不变量是什么？结束时 left 和 right 各指向哪里？"]},
    10: {"units": [9], "en": "Stack & Queue", "chapter": "learn-stack-practice",
         "compare": ["什么题用栈，什么题用单调栈、单调队列？栈里存的是值还是下标？"]},
    11: {"units": [7, 8], "en": "Linked List", "chapter": "learn-linked-practice",
         "compare": ["反转、快慢指针、虚拟头节点各解决什么问题？"]},
    12: {"units": [5], "en": "Sorting & Simulation", "chapter": "learn-array-practice",
         "compare": ["二维数组怎么按行、按列、按圈遍历？怎么避免改错同一行？"]},
    13: {"units": [6], "en": "String", "chapter": "learn-string-practice",
         "compare": ["判断回文和找最长回文子串，指针的移动方向有什么不同？"]},
}

# 数据结构家族：一道题用到两个以上家族，才算「组合题」（T3）
FAMILIES = {
    "哈希": {"learn-hash", "learn-set"},
    "链表": {"learn-linked"},
    "栈队列": {"learn-stack", "learn-queue", "learn-monotonic"},
    "堆": {"learn-heap"},
    "树": {"learn-tree", "learn-treesadvanced"},
    "图": {"learn-graph", "learn-graphalgo", "learn-ranges"},
}

GROUPS = [
    {'name': '哈希', 'chapter': 'learn-hash-practice', 'summary': True, 'compare': ['什么时候用字典记「值 → 次数/位置」，什么时候只用集合记「在不在」？']},
    {'name': '数组与字符串（已学，做题）', 'chapter': 'learn-array-practice', 'summary': False, 'side': True, 'compare': ['子数组、子串问题：前缀和、滑动窗口、双指针分别在什么条件下用？']},
    {'name': '链表、栈与队列（已学，做题）', 'chapter': 'learn-linked-practice', 'summary': False, 'side': True, 'compare': ['快慢指针、虚拟头节点、单调栈各解决什么问题？']},
    {'name': '树', 'chapter': 'learn-tree-practice', 'summary': True, 'compare': ['前序、中序、后序、层序：各自适合解决什么问题？', '递归函数的返回值怎么设计？「向下传参数」和「向上返回结果」各在哪些题里用？']},
    {'name': '堆', 'chapter': 'learn-heap-practice', 'summary': True, 'compare': ['前 k 大为什么用小顶堆？']},
    {'name': '图', 'chapter': 'learn-graph-practice', 'summary': True, 'compare': ['什么时候用 DFS、什么时候用 BFS、什么时候用拓扑排序？']},
    {'name': '回溯', 'chapter': 'learn-backtrack', 'summary': False, 'compare': ['DFS 和回溯有什么区别？什么时候需要「撤销选择」？']},
    {'name': '动态规划', 'chapter': 'learn-algo-dp', 'summary': False, 'compare': ['动态规划的状态怎么定义？举三道题，写出它们的状态和转移。', '同一道题：暴力递归 → 记忆化 → 递推，每一步省掉了什么？', '动态规划和贪心、回溯的区别是什么？']},
    {'name': '贪心、区间、位运算与数论', 'chapter': 'learn-greedy', 'summary': False, 'compare': ['什么样的题可以贪心？你怎么确认贪心不会出错？']},
]

UNITS = [
    {'group': 0, 'name': '哈希：频次、配对与分组', 'lessons': [{'anchor': 'learn-hash-intro'}, {'anchor': 'learn-hash-choose'}, {'anchor': 'hash-pair-lookup'}, {'anchor': 'hash-grouping'}], 'episodes': [], 'ref_episodes': [], 'demo': 1, 'home': [1, 49], 'teaches': ['learn-hash'], 'signals': ['要反复查「某个值出现过没有、出现几次、在哪」', '两数凑成目标：一边走一边查「另一半」', '要把「本质相同」的东西归到一组（排序后的字母、特征值当键）']},
    {'group': 0, 'name': '哈希：窗口频次与集合查重', 'lessons': [{'anchor': 'learn-hash-methods', 'exclude': ['learn-hash-choose', 'hash-pair-lookup', 'hash-grouping']}], 'episodes': [], 'ref_episodes': [], 'demo': 217, 'home': [128], 'teaches': ['learn-set'], 'signals': ['只问「有没有出现过」，不需要次数或位置 → 集合', '找连续整数、去重 → 先放进集合再查', '连续一段里的字符次数 → 窗口 + 频次表']},
    {'group': 1, 'name': '线性查找与双指针', 'lessons': [], 'episodes': [], 'ref_episodes': [1, 2], 'demo': 167, 'home': [283, 11, 15, 42], 'teaches': ['learn-twoptr'], 'signals': ['数组有序，找一对或一组数凑成目标 → 两端相向移动', '原地删除、移动、压缩 → 读写两个指针', '比较两端、每次能排除一端 → 相向双指针']},
    {'group': 1, 'name': '二分查找', 'lessons': [], 'episodes': [], 'ref_episodes': [4, 5], 'demo': 34, 'home': [35, 34, 74, 240, 153, 33, 4], 'teaches': ['learn-binary'], 'signals': ['有序数组里找位置、找边界', '答案有单调性：越大越容易满足（二分答案）', '「旋转过的有序数组」「山峰」：每次能判断答案在哪半边']},
    {'group': 1, 'name': '前缀和与滑动窗口', 'lessons': [], 'episodes': [], 'ref_episodes': [3], 'demo': 209, 'home': [238, 560, 3, 438, 76], 'teaches': ['learn-prefix', 'learn-window'], 'signals': ['反复求一段的和 → 前缀和', '「和为 k 的子数组有几个」→ 前缀和 + 哈希表', '最长/最短的连续一段，满足某个条件，且条件随扩大单调变化 → 滑动窗口']},
    {'group': 1, 'name': '排序与模拟', 'lessons': [], 'episodes': [], 'ref_episodes': [], 'demo': None, 'home': [189, 75, 73, 54, 48, 31, 41], 'teaches': ['learn-simulation'], 'signals': ['题目把步骤说得很清楚，照做就行 → 模拟（重点在下标和边界）', '一堆区间要合并、求重叠 → 先按起点排序', '矩阵旋转、螺旋读取 → 一层一层处理']},
    {'group': 1, 'name': '字符串的关联算法', 'lessons': [], 'episodes': [], 'ref_episodes': [], 'demo': 125, 'home': [5, 208], 'teaches': ['learn-stringalgo'], 'signals': ['判断回文 → 两端往中间比', '找最长回文子串 → 以每个位置为中心往外扩', '大量单词查前缀 → 前缀树（Trie）']},
    {'group': 2, 'name': '链表：反转与快慢指针', 'lessons': [], 'episodes': [], 'ref_episodes': [6, 7], 'demo': 141, 'home': [206, 141, 234, 19, 142, 25], 'teaches': ['learn-linked'], 'signals': ['要把链表（或其中一段）倒过来 → 三个指针 prev / cur / next', '找中点、判断有没有环 → 快慢指针', '删倒数第 k 个 → 前后指针隔开 k 步', '可能删掉头节点 → 虚拟头节点']},
    {'group': 2, 'name': '链表：合并、进位、相交与双向链表', 'lessons': [], 'episodes': [], 'ref_episodes': [8], 'demo': 21, 'home': [21, 160, 2, 24, 138, 148, 146, 287], 'teaches': [], 'signals': ['两条有序链合成一条 → 虚拟头 + 每次接小的那个', '逐位相加 → 记住进位', '两条链的交点 → 两个指针走完自己再走对方', '要 O(1) 删除任意节点 → 双向链表']},
    {'group': 2, 'name': '栈与队列：括号、单调栈、单调队列', 'lessons': [], 'episodes': [], 'ref_episodes': [26, 27], 'demo': 739, 'home': [20, 155, 394, 739, 84, 239], 'teaches': ['learn-stack', 'learn-queue', 'learn-monotonic'], 'signals': ['括号配对、嵌套结构、「最近的一个」→ 栈', '下一个更大/更小的元素 → 单调栈', '窗口里的最大/最小值 → 单调队列']},
    {'group': 3, 'name': '树：核心定义与深度优先', 'lessons': [{'anchor': 'learn-tree-intro'}, {'anchor': 'learn-tree-methods', 'exclude': ['tree-level-order', 'tree-divide-conquer', 'tree-backtrack', 'video-tree-dp', 'heading-learn-treesadvanced']}], 'episodes': [9, 10], 'ref_episodes': [], 'demo': 104, 'home': [94, 104, 226, 101], 'teaches': ['learn-tree', 'learn-bfsdfs'], 'signals': ['答案可以由「左子树的答案 + 右子树的答案」得到 → 递归', '要按某种顺序访问所有节点 → 前/中/后序遍历', '比较两棵树或一棵树的两边 → 同时递归两个节点']},
    {'group': 3, 'name': '树：层序遍历与二叉搜索树', 'lessons': [{'anchor': 'tree-level-order'}], 'episodes': [11, 13], 'ref_episodes': [], 'demo': 102, 'home': [102, 199, 108, 98, 230], 'teaches': [], 'signals': ['按层处理、每层的最右边、最短深度 → 层序遍历（队列）', '二叉搜索树 → 中序遍历是有序的', '验证 BST → 每个节点带着上下界往下走']},
    {'group': 3, 'name': '树：分治、直径与最近公共祖先', 'lessons': [{'anchor': 'tree-divide-conquer'}, {'anchor': 'heading-learn-treesadvanced'}], 'episodes': [12, 23], 'ref_episodes': [], 'demo': 543, 'home': [543, 105, 114, 236, 437, 124], 'teaches': ['learn-treesadvanced'], 'signals': ['路径可以「拐弯」经过某个节点 → 后序遍历，返回单边最大，同时更新全局答案', '两个节点最近的共同祖先 → 左右子树各找到一个的那个节点', '从遍历序列还原树 → 先找根，再分左右']},
    {'group': 4, 'name': '堆', 'lessons': [{'anchor': 'learn-heap-intro'}, {'anchor': 'learn-heap-methods'}], 'episodes': [], 'ref_episodes': [], 'demo': 215, 'home': [215, 347, 23, 295], 'teaches': ['learn-heap'], 'signals': ['前 k 大 / 第 k 大 → 大小为 k 的小顶堆', '数据不断加入，随时要最大/最小 → 堆', '多条有序序列合并 → 堆里放每条的当前头']},
    {'group': 5, 'name': '图：搜索与拓扑排序', 'lessons': [{'anchor': 'learn-graph-intro'}, {'anchor': 'heading-learn-bfsdfs'}, {'anchor': 'graph-topological'}, {'anchor': 'learn-ranges'}], 'episodes': [], 'ref_episodes': [], 'demo': 200, 'home': [200, 994, 207], 'teaches': ['learn-graph', 'learn-graphalgo', 'learn-ranges'], 'signals': ['网格里数连通的块 → DFS/BFS 染色', '最少几步、同时扩散 → BFS（多源时一开始全部入队）', '有先后依赖、能不能全部完成 → 拓扑排序', '不断合并、问是否连通 → 并查集']},
    {'group': 6, 'name': '回溯：子集与组合', 'lessons': [{'anchor': 'heading-learn-backtrack'}, {'anchor': 'tree-backtrack'}], 'episodes': [14, 15], 'ref_episodes': [], 'demo': 78, 'home': [17, 78, 22, 39, 131], 'teaches': ['learn-backtrack'], 'signals': ['要列出「所有」方案，而不是数个数或求最值 → 回溯', '每个元素选或不选 → 子集型', '从中选 k 个、凑出目标和 → 组合型，可以剪枝']},
    {'group': 6, 'name': '回溯：排列与 N 皇后', 'lessons': [], 'episodes': [16], 'ref_episodes': [], 'demo': 46, 'home': [46, 79, 51], 'teaches': [], 'signals': ['所有顺序都要 → 排列型，用 used 标记', '在棋盘或网格上逐格试探 → 回溯 + 撤销标记']},
    {'group': 7, 'name': '动态规划：从记忆化到递推', 'lessons': [{'anchor': 'learn-array-dp', 'exclude': ['learn-knapsack', 'learn-dpadvanced', 'learn-algo-dp-s3', 'learn-dppatterns']}, {'anchor': 'dp-grid'}], 'episodes': [17], 'ref_episodes': [], 'demo': 70, 'home': [70, 118, 198, 62, 64, 53, 152], 'teaches': ['learn-dp'], 'signals': ['求方案数或最优值，并且大问题能拆成重叠的小问题 → 动态规划', '先写暴力递归，发现重复计算 → 记忆化 → 改成递推', '网格只能向右/向下 → 二维 dp']},
    {'group': 7, 'name': '动态规划：背包', 'lessons': [{'anchor': 'learn-knapsack', 'exclude': ['video-dp-interval']}, {'anchor': 'dp-partition'}], 'episodes': [18], 'ref_episodes': [], 'demo': 322, 'home': [322, 279, 416, 139], 'teaches': ['learn-knapsack'], 'signals': ['每样东西选或不选，凑出容量 → 0/1 背包', '每样东西可以用无限次 → 完全背包', '「能不能凑出」「最少几个」「有几种凑法」→ 背包的三种问法']},
    {'group': 7, 'name': '动态规划：双前缀、递增子序列与状态机', 'lessons': [{'anchor': 'learn-algo-dp-s3', 'exclude': ['video-dp-state']}, {'anchor': 'video-dp-state'}, {'anchor': 'dp-two-seq'}, {'anchor': 'dp-state-machine'}], 'episodes': [19, 20, 21], 'ref_episodes': [], 'demo': 1143, 'home': [1143, 72, 300, 32], 'teaches': ['learn-dpadvanced'], 'signals': ['两个字符串比较 → dp[i][j] 看两个前缀', '最长递增子序列 → dp 或贪心 + 二分', '每天有几种状态（持有/不持有/冷冻）→ 状态机 dp']},
    {'group': 7, 'name': '区间动态规划与树形动态规划', 'lessons': [{'anchor': 'video-dp-interval'}, {'anchor': 'video-tree-dp'}], 'episodes': [22, 24, 25], 'ref_episodes': [], 'demo': None, 'home': [], 'teaches': [], 'signals': ['答案由一段区间 [i, j] 决定 → 区间 dp，按长度从小到大算', '树上每个节点「选或不选」→ 树形 dp，返回两个值']},
    {'group': 8, 'name': '贪心', 'lessons': [{'anchor': 'heading-learn-greedy'}], 'episodes': [], 'ref_episodes': [], 'demo': 55, 'home': [121, 55, 45, 763], 'teaches': ['learn-greedy'], 'signals': ['每一步选当前最好的，并且能说清为什么不会后悔 → 贪心', '能不能到达、最少几步 → 维护最远能到的位置', '成对抵消、只出现一次 → 异或']},
    {'group': 8, 'name': '区间问题', 'lessons': [{'anchor': 'heading-learn-interval'}], 'episodes': [], 'ref_episodes': [], 'demo': 56, 'home': [56], 'teaches': ['learn-interval'], 'signals': ['一堆区间要合并、求重叠 → 先按起点排序', '安排最多不重叠的活动 → 按结束时间排序再贪心']},
    {'group': 8, 'name': '位运算与数论', 'lessons': [{'anchor': 'heading-learn-bit', 'exclude': ['learn-bit-s4']}, {'anchor': 'heading-learn-math', 'exclude': ['learn-math-s5', 'learn-math-s6']}], 'episodes': [], 'ref_episodes': [], 'demo': 136, 'home': [136, 169], 'teaches': ['learn-bit', 'learn-math'], 'signals': ['成对抵消、只出现一次 → 异或', '大数取模、最大公约数 → 数论小技巧']},
]


# 每道题要用的知识点在教案里的具体位置（最小一级的小标题），按先后重要程度；混合题每个知识点各一个。
# 教案里没有专门小节的（1143、72、208、41）不写，看题后的视频或刷题台讲解
_W, _A, _G, _T, _H = "learn-array--", "learn-algo-dp--", "learn-graph--", "learn-tree--", "learn-hash--"
POINTS = {
    1: ["hash-pair-lookup"], 205: [_H + "key-value-mapping"], 242: ["learn-hash-choose"], 49: ["hash-grouping"],
    217: ["learn-set"], 219: [_H + "sliding-window-frequency-counting"], 128: ["learn-set"],
    104: ["tree-max-depth"], 112: ["tree-depth-order"], 101: ["tree-depth-order"], 226: ["tree-depth-order"],
    236: ["video-tree-lca"], 235: ["video-tree-lca", _T + "bst-search"], 94: ["tree-depth-order"],
    98: ["tree-depth-order", _T + "binary-search-tree"], 230: ["tree-depth-order", _T + "binary-search-tree"],
    108: ["tree-divide-conquer", _T + "binary-search-tree"], 102: ["tree-level-order"], 199: ["tree-level-order"], 103: ["tree-level-order"],
    105: ["tree-divide-conquer", _H + "key-value-mapping"], 114: ["tree-depth-order", "learn-linked--linked-list-insertion"],
    215: ["heap-top-k"], 373: ["heap-merge"], 347: ["heap-top-frequent", "learn-hash-choose"],
    200: [_G + "dfs-and-grid-neighbors"], 994: [_G + "distance-and-multi-source-bfs"], 130: [_G + "dfs-and-grid-neighbors"],
    36: ["learn-set"], 207: ["graph-topological"], 210: ["graph-topological"], 547: ["learn-ranges"],
    399: ["learn-ranges", _G + "direction-weight"],
    125: ["learn-string-palindrome"], 209: [_W + "variable-size-window"], 560: [_W + "prefix-sum-frequency"], 34: [_W + "lower-bound"],
    20: ["stack-parentheses"], 206: ["linked-reversal"],
    78: ["video-backtrack-subsets"], 17: ["learn-backtrack-s5"], 131: ["video-backtrack-subsets", "learn-string-palindrome"],
    77: ["video-backtrack-choices"], 39: ["video-backtrack-choices"], 22: ["video-backtrack-choices", "stack-parentheses"],
    46: ["video-backtrack-choices"], 51: ["video-backtrack-choices", "learn-set"],
    79: ["video-backtrack-choices", _G + "dfs-and-grid-neighbors"],
    70: [_A + "climbing-stairs"], 198: ["video-dp-house-robber"], 62: [_A + "climbing-stairs"], 64: [_A + "climbing-stairs"],
    63: [_A + "climbing-stairs"], 120: [_A + "climbing-stairs", _A + "space-optimization"],
    53: [_A + "space-optimization"], 152: [_A + "space-optimization"],
    322: ["video-knapsack-repeat"], 416: ["video-knapsack-once"], 279: ["video-knapsack-repeat"], 139: ["video-knapsack-repeat", "learn-set"],
    300: ["learn-algo-dp-s3", _W + "lower-bound"], 2826: ["learn-algo-dp-s3"], 121: ["video-dp-state"], 122: ["video-dp-state"],
    516: ["video-dp-interval"], 5: ["string-center-expansion"], 543: ["video-tree-diameter"], 124: [_T + "unrooted-trees-and-maximum-path-sum"],
    337: ["video-tree-dp"], 1377: ["tree-depth-order", _G + "depth-first-search-dfs"], 900034: ["video-tree-dp"], 968: ["video-tree-dp"],
    55: ["learn-greedy-s3"], 45: ["learn-greedy-s3"], 763: ["learn-greedy-s3", _H + "key-value-mapping"], 12: ["learn-greedy-s1"],
    134: ["learn-greedy-s3"], 56: ["learn-interval-s1", _W + "in-place-sorting"], 228: ["learn-interval-s1"], 57: ["learn-interval-s1"],
    452: ["learn-interval-s4", _W + "in-place-sorting"], 435: ["learn-interval-s3", "learn-greedy-s2"],
    136: ["learn-bit-s2"], 191: ["bit-lowbit"], 338: ["bit-lowbit"], 190: ["bit-count"], 118: [_A + "climbing-stairs"], 169: ["learn-hash-choose"], 9: ["learn-math-s1"], 66: ["linked-arithmetic"],
    67: ["bit-count"], 69: [_W + "binary-search-on-answer"], 50: ["learn-math-s3"],
    167: [_W + "opposite-end-pairing"], 283: [_W + "read-write-pointers"], 26: [_W + "read-write-pointers"], 27: [_W + "read-write-pointers"],
    80: [_W + "read-write-pointers"], 14: ["learn-string--search-traversal-and-join"], 58: ["learn-string--search-traversal-and-join"],
    11: [_W + "pointer-movement-rules"], 15: [_W + "opposite-end-pairing", _W + "in-place-sorting"],
    3: ["learn-string-window", _W + "variable-size-window"], 238: [_W + "prefix-sum-basics"],
    438: [_W + "fixed-size-window", _H + "sliding-window-frequency-counting"], 437: [_W + "prefix-sum-frequency", "tree-backtrack"],
    525: [_W + "prefix-sum-frequency"], 1004: [_W + "variable-size-window"],
    35: [_W + "lower-bound"], 74: [_W + "lower-bound"], 153: ["video-rotated-search"], 240: [_W + "pointer-movement-rules"],
    162: [_W + "lower-bound"], 33: ["video-rotated-search"],
    739: ["video-monotonic-stack", "video-monotonic-window"], 232: ["learn-queue"], 155: ["learn-stack--stack-operations"],
    394: ["stack-parentheses"], 71: ["learn-stack--stack-operations"], 150: ["learn-stack--stack-operations"],
    141: ["linked-cycle"], 234: ["linked-fast-slow", "linked-reversal"], 19: ["linked-fast-slow", "linked-dummy"], 142: ["linked-cycle"],
    61: ["linked-fast-slow"], 21: ["linked-merge"], 2: ["linked-arithmetic"], 160: ["linked-intersection"], 24: ["linked-reversal", "linked-dummy"],
    287: ["linked-cycle"], 138: ["linked-traverse", _H + "key-value-mapping"],
    146: ["linked-doubly", _H + "key-value-mapping"],
    13: [_W + "simulation-loop-invariant"], 31: [_W + "simulation-loop-invariant"], 48: [_W + "previous-state-boundaries"],
    54: [_W + "simulation-loop-invariant"], 73: [_W + "previous-state-boundaries"], 75: [_W + "previous-state-boundaries"],
    148: ["learn-linked--linked-list-merge-sort"], 189: [_W + "previous-state-boundaries"], 6: [_W + "simulation-loop-invariant"],
    28: ["learn-string--kmp-prefix-function"], 295: ["learn-heap--priority-queue"], 909: [_G + "unweighted-shortest-path"],
    417: [_G + "dfs-and-grid-neighbors"], 32: ["stack-parentheses"], 76: ["learn-string-window", _W + "variable-size-window"],
    875: [_W + "binary-search-on-answer"], 4: [_W + "lower-bound"], 402: ["video-monotonic-stack", "learn-greedy-s2"],
    42: ["video-monotonic-stack", _W + "opposite-end-pairing"], 84: ["video-monotonic-stack"], 239: ["video-monotonic-deque"],
    25: ["linked-reversal"], 225: ["learn-queue"], 92: ["linked-reversal"], 876: ["linked-fast-slow"], 143: ["linked-fast-slow", "linked-reversal"],
    237: ["linked-traverse"], 83: ["linked-dummy"], 82: ["linked-dummy"], 713: [_W + "variable-size-window"],
    567: [_W + "fixed-size-window", _H + "sliding-window-frequency-counting"], 213: ["video-dp-house-robber"],
    90: ["video-backtrack-subsets"], 40: ["video-backtrack-choices"], 47: ["video-backtrack-choices"], 113: ["tree-backtrack"], 23: ["heap-merge", "linked-merge"], 1039: ["video-dp-interval"],
}


# 新题做完以后按灵神「完整题单」的分类复习：一天一个主题，7 天一轮，等得久的主题先来。对应的第二轮难题放在同一天
THEMES = [
    ("常用数据结构", ["Hash Table", "Prefix Sum & Sliding Window", "Stack & Queue", "Heap"]),
    ("链表、树与回溯", ["Linked List", "Binary Tree", "Backtracking"]),
    ("滑动窗口、双指针与字符串", ["Two Pointers", "String"]),
    ("动态规划", ["Dynamic Programming"]),
    ("图与二分", ["Graph", "Binary Search"]),
    ("贪心、区间与单调栈", ["Greedy", "Intervals"]),
    ("位运算与数学", ["Bit & Math", "Sorting & Simulation"]),
]
# 标签和题单分类不一样的题：题号 → 第几个主题
THEME_OF = {
    124: 3,                       # 二叉树最大路径和：树形动态规划
    209: 2, 438: 2, 3: 2, 76: 2, 1004: 2, 75: 2, 148: 1,                # 滑动窗口、双指针、链表
    739: 5, 402: 5, 42: 5, 84: 5, 12: 5, 169: 5,                        # 单调栈、贪心
    547: 0, 208: 0, 36: 0, 41: 0, 437: 0, 239: 0, 23: 0, 295: 0,        # 并查集、字典树、哈希、前缀和、单调队列、堆
    118: 3, 32: 3, 5: 2, 14: 2, 58: 2, 6: 2, 69: 4,
}

# 12/19 起不再安排：全部难题（热题 100 的 12 道 + 968、1377），以及灵神 12 份题单里找不到的 10 道题。
# 已经做过的 14、205、217、242 留在过去的日子里，之后不再复习。
DROP_HARD = {4, 23, 25, 32, 41, 42, 51, 76, 84, 124, 239, 295, 968, 1377}
DROP_OFF_LIST = {6, 14, 36, 50, 58, 66, 67, 205, 217, 242}
DROP = DROP_HARD | DROP_OFF_LIST
