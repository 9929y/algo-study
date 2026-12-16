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
    525: ([("P", "560")], ("P", "438")),    # 连续数组：哈希 + 前缀和，先做「和为 K 的子数组」
    437: ([("P", "560")], ("P", "438")),    # 路径总和 III：树 + 前缀和 + 哈希，先做「和为 K 的子数组」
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
    76: ("滑动窗口 + 哈希表", ["D:1", "D:209"]), 560: ("前缀和 + 哈希表", ["D:1", "L:learn-array-prefix"]),
    525: ("前缀和 + 哈希表", ["D:1", "P:560"]), 437: ("二叉树 + 前缀和 + 哈希表", ["D:104", "P:560"]),
    15: ("排序 + 双指针", ["D:167"]), 234: ("快慢指针 + 反转链表", ["D:141", "P:206"]),
    148: ("合并链表 + 快慢指针", ["D:141", "D:21"]), 138: ("链表 + 哈希表", ["D:1", "P:206"]),
    146: ("双向链表 + 哈希表", ["D:1", "P:206"]), 2: ("链表 + 进位", ["P:206", "D:21"]),
    131: ("回溯 + 判断回文", ["D:78", "D:125"]), 79: ("回溯 + 网格搜索", ["D:200", "D:78"]),
    139: ("背包 + 哈希集合", ["D:322", "D:217"]), 337: ("二叉树 + 动态规划", ["D:104", "D:70"]),
    1377: ("树 + 深度优先搜索", ["D:104", "D:200"]), 900034: ("二叉树 + 动态规划", ["D:104", "D:70"]),
    968: ("二叉树 + 动态规划", ["D:104", "D:70"]), 56: ("排序 + 区间", ["L:learn-array-sort"]),
    452: ("排序 + 贪心", ["D:55", "D:56"]), 435: ("排序 + 贪心", ["D:55", "D:56"]),
    763: ("哈希表 + 贪心", ["D:1", "D:55"]), 69: ("二分查找", ["D:34"]),
    23: ("合并链表 + 堆", ["D:215", "D:21"]), 239: ("滑动窗口 + 单调队列", ["D:209", "L:video-monotonic-deque"]),
    402: ("贪心 + 单调栈", ["D:55", "D:739"]), 909: ("广度优先搜索 + 二维数组", ["D:200"]),
}
# 只是另一种解法，不会也能做
OPTIONAL = {300: "二分查找", 287: "二分查找", 42: "单调栈"}

# 模块顺序：树 → 堆 → 图 → 工具重温（TOOLS）→ 回溯 → 动态规划 → 贪心 → 区间 → 位运算与数学，新知识到这里学完；
# 然后做线性结构剩下的题：双指针 → 滑窗与前缀和 → 二分 → 栈与队列 → 链表 → 矩阵 → 字符串。
ORDER = [0, 1, 10, 12, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 2, 4, 3, 9, 7, 8, 5, 6]

# 工具重温：学回溯和动态规划之前，把后面要用的线性结构过一遍（灵神：前面的专题是后面的工具）。
# 每个知识点重温教案一小节，再做 1 道典型题；视频只附在题后，不单独排
TOOLS = ["L:learn-array-two-pointers", "L:learn-string-palindrome", "D:125", "L:learn-array-window", "D:209",
         "L:learn-array-prefix", "P:560", "L:learn-array-binary", "D:34", "L:stack-parentheses", "P:20",
         "L:linked-reversal", "P:206", "P:114"]
# 教案小节和视频要放在一起的：(这几项, 放在哪一项前面, 单元)
PLACE = [
    # 第 23 集（树的直径与最大路径和）是树形动态规划的第一集：和它的题 543、124 接在第 22 集后、第 24 集前
    (["L:video-tree-dp", "E:23", "D:543", "P:124"], "E:24", 20),
    # 教案「最长递增子序列」紧接着第 20 集，「状态设计」（用股票举例）紧接着第 21 集
    (["L:learn-algo-dp-s3-video-dp-state"], "E:20", 19),
    (["L:video-dp-state"], "E:21", 19),
]
# 学这一项之前必须先学过的（audit.py 每次检查）。视频另外还必须按灵神的集数顺序
BEFORE = {
    "L:heading-learn-backtrack": ["E:9"], "E:14": ["L:heading-learn-backtrack"],
    "L:learn-graph-intro": ["E:13"], "L:learn-heap-intro": ["L:learn-tree-intro"],
    "E:17": ["L:learn-array-dp-learn-knapsack-learn-dpadvanced-learn-algo-dp-s3", "E:14"],
    "L:learn-knapsack-video-dp-interval": ["E:17"], "E:18": ["L:learn-knapsack-video-dp-interval"],
    "L:learn-algo-dp-s3-video-dp-state": ["E:17"], "E:20": ["L:learn-algo-dp-s3-video-dp-state", "L:learn-array-binary"],
    "L:video-dp-state": ["E:17"], "E:21": ["L:video-dp-state"],
    "L:video-dp-interval": ["E:17", "E:18"], "E:22": ["L:video-dp-interval"],
    "L:video-tree-dp": ["E:17", "E:12"], "E:23": ["L:video-tree-dp", "E:17", "E:12"], "E:24": ["E:23"], "E:25": ["E:24"],
    "L:learn-dpadvanced": ["L:heading-learn-bit", "E:18", "E:25"],
    "L:heading-learn-greedy": ["L:learn-heap-methods", "E:17"],
    "L:heading-learn-interval": ["L:learn-array-sort", "L:heading-learn-greedy"],
}
TOOLS_BEFORE = 15       # 排在这个单元（回溯）前面

# 视频 → 看完马上做的新题（至少 2 道，和视频同一天），按先后顺序。计划里没有的会补进来
PAIRS = {
    9: [104, 112], 10: [101, 226], 12: [236, 235], 23: [543, 124], 11: [94, 98, 230, 108], 13: [102, 199, 103],
    14: [78, 17, 131], 15: [77, 39, 22], 16: [46, 51],
    17: [70, 198, 62, 64, 63, 120], 18: [322, 416, 279, 139], 19: [1143, 72], 20: [300, 2826], 21: [121, 122],
    22: [516, 5], 24: [337, 1377], 25: [900034, 968],
}

# 没有视频的知识点：学完这一节马上做的题
LESSON_PAIRS = {
    "heading-learn-bfsdfs": [200, 994, 130],          # 网格和图的搜索
    "graph-topological": [207, 210],                  # 拓扑排序
    "learn-ranges": [547, 399],                       # 并查集
}

# 为了凑够每个视频 2 道题补的、刷题台里没有的题：直接去力扣做（都是灵神视频的例题或课后作业）
EXTERNAL = {
    235: ("lowest-common-ancestor-of-a-binary-search-tree", "二叉搜索树的最近公共祖先", "中等", ["树", "二叉搜索树", "二叉树"]),
    2826: ("sorting-three-groups", "将三个组排序", "中等", ["数组", "二分查找", "动态规划"]),
    516: ("longest-palindromic-subsequence", "最长回文子序列", "中等", ["字符串", "动态规划"]),
    1039: ("minimum-score-triangulation-of-polygon", "多边形三角剖分的最低得分", "中等", ["数组", "动态规划"]),
    337: ("house-robber-iii", "打家劫舍 III", "中等", ["树", "动态规划", "二叉树"]),
    1377: ("frog-position-after-t-seconds", "T 秒后青蛙的位置", "困难", ["树", "深度优先搜索", "图"]),
    968: ("binary-tree-cameras", "监控二叉树", "困难", ["树", "动态规划", "二叉树"]),
    900034: ("er-cha-shu-ran-se-UGC", "LCP 34. 二叉树染色", "中等", ["树", "动态规划", "二叉树"]),
}

# 螺旋上升：困难题和灵神题单里难度分超过 1700 的题，放到所有模块的基础题做完以后（第二轮）
ROUND2_RATED = {1039: 2130, 402: 1800, 417: 1900, 909: 2020, 875: 1766}

# 学过一遍的线性结构：每个模块开头先花约 20 分钟重温教案里的这几小节（单元 → 教案锚点）
RECAP = {
    2: ["learn-array-two-pointers"], 4: ["learn-array-prefix", "learn-array-window"], 3: ["learn-array-binary"],
    9: ["stack-parentheses", "video-monotonic-stack", "video-monotonic-deque"],
    7: ["linked-reversal", "linked-fast-slow"], 8: ["linked-merge"],
    5: ["learn-array-matrix"], 22: ["learn-array-sort"], 6: ["learn-string-palindrome", "string-center-expansion"],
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
    {'group': 3, 'name': '树：层序遍历与二叉搜索树', 'lessons': [], 'episodes': [11, 13], 'ref_episodes': [], 'demo': 102, 'home': [102, 199, 108, 98, 230], 'teaches': [], 'signals': ['按层处理、每层的最右边、最短深度 → 层序遍历（队列）', '二叉搜索树 → 中序遍历是有序的', '验证 BST → 每个节点带着上下界往下走']},
    {'group': 3, 'name': '树：分治、直径与最近公共祖先', 'lessons': [{'anchor': 'tree-divide-conquer'}, {'anchor': 'heading-learn-treesadvanced'}], 'episodes': [12, 23], 'ref_episodes': [], 'demo': 543, 'home': [543, 105, 114, 236, 437, 124], 'teaches': ['learn-treesadvanced'], 'signals': ['路径可以「拐弯」经过某个节点 → 后序遍历，返回单边最大，同时更新全局答案', '两个节点最近的共同祖先 → 左右子树各找到一个的那个节点', '从遍历序列还原树 → 先找根，再分左右']},
    {'group': 4, 'name': '堆', 'lessons': [{'anchor': 'learn-heap-intro'}, {'anchor': 'learn-heap-methods'}], 'episodes': [], 'ref_episodes': [], 'demo': 215, 'home': [215, 347, 23, 295], 'teaches': ['learn-heap'], 'signals': ['前 k 大 / 第 k 大 → 大小为 k 的小顶堆', '数据不断加入，随时要最大/最小 → 堆', '多条有序序列合并 → 堆里放每条的当前头']},
    {'group': 5, 'name': '图：搜索与拓扑排序', 'lessons': [{'anchor': 'learn-graph-intro'}, {'anchor': 'heading-learn-bfsdfs'}, {'anchor': 'graph-topological'}, {'anchor': 'learn-ranges'}], 'episodes': [], 'ref_episodes': [], 'demo': 200, 'home': [200, 994, 207], 'teaches': ['learn-graph', 'learn-graphalgo', 'learn-ranges'], 'signals': ['网格里数连通的块 → DFS/BFS 染色', '最少几步、同时扩散 → BFS（多源时一开始全部入队）', '有先后依赖、能不能全部完成 → 拓扑排序', '不断合并、问是否连通 → 并查集']},
    {'group': 6, 'name': '回溯：子集与组合', 'lessons': [{'anchor': 'heading-learn-backtrack'}, {'anchor': 'tree-backtrack'}], 'episodes': [14, 15], 'ref_episodes': [], 'demo': 78, 'home': [17, 78, 22, 39, 131], 'teaches': ['learn-backtrack'], 'signals': ['要列出「所有」方案，而不是数个数或求最值 → 回溯', '每个元素选或不选 → 子集型', '从中选 k 个、凑出目标和 → 组合型，可以剪枝']},
    {'group': 6, 'name': '回溯：排列与 N 皇后', 'lessons': [], 'episodes': [16], 'ref_episodes': [], 'demo': 46, 'home': [46, 79, 51], 'teaches': [], 'signals': ['所有顺序都要 → 排列型，用 used 标记', '在棋盘或网格上逐格试探 → 回溯 + 撤销标记']},
    {'group': 7, 'name': '动态规划：从记忆化到递推', 'lessons': [{'anchor': 'learn-array-dp', 'exclude': ['learn-knapsack', 'learn-dpadvanced', 'learn-algo-dp-s3']}], 'episodes': [17], 'ref_episodes': [], 'demo': 70, 'home': [70, 118, 198, 62, 64, 53, 152], 'teaches': ['learn-dp'], 'signals': ['求方案数或最优值，并且大问题能拆成重叠的小问题 → 动态规划', '先写暴力递归，发现重复计算 → 记忆化 → 改成递推', '网格只能向右/向下 → 二维 dp']},
    {'group': 7, 'name': '动态规划：背包', 'lessons': [{'anchor': 'learn-knapsack', 'exclude': ['video-dp-interval']}], 'episodes': [18], 'ref_episodes': [], 'demo': 322, 'home': [322, 279, 416, 139], 'teaches': ['learn-knapsack'], 'signals': ['每样东西选或不选，凑出容量 → 0/1 背包', '每样东西可以用无限次 → 完全背包', '「能不能凑出」「最少几个」「有几种凑法」→ 背包的三种问法']},
    {'group': 7, 'name': '动态规划：双前缀、递增子序列与状态机', 'lessons': [{'anchor': 'learn-algo-dp-s3', 'exclude': ['video-dp-state']}, {'anchor': 'video-dp-state'}], 'episodes': [19, 20, 21], 'ref_episodes': [], 'demo': 1143, 'home': [1143, 72, 300, 32], 'teaches': ['learn-dpadvanced'], 'signals': ['两个字符串比较 → dp[i][j] 看两个前缀', '最长递增子序列 → dp 或贪心 + 二分', '每天有几种状态（持有/不持有/冷冻）→ 状态机 dp']},
    {'group': 7, 'name': '区间动态规划与树形动态规划', 'lessons': [{'anchor': 'video-dp-interval'}, {'anchor': 'video-tree-dp'}], 'episodes': [22, 24, 25], 'ref_episodes': [], 'demo': None, 'home': [], 'teaches': [], 'signals': ['答案由一段区间 [i, j] 决定 → 区间 dp，按长度从小到大算', '树上每个节点「选或不选」→ 树形 dp，返回两个值']},
    {'group': 8, 'name': '贪心', 'lessons': [{'anchor': 'heading-learn-greedy'}], 'episodes': [], 'ref_episodes': [], 'demo': 55, 'home': [121, 55, 45, 763], 'teaches': ['learn-greedy'], 'signals': ['每一步选当前最好的，并且能说清为什么不会后悔 → 贪心', '能不能到达、最少几步 → 维护最远能到的位置', '成对抵消、只出现一次 → 异或']},
    {'group': 8, 'name': '区间问题', 'lessons': [{'anchor': 'heading-learn-interval'}], 'episodes': [], 'ref_episodes': [], 'demo': 56, 'home': [56], 'teaches': ['learn-interval'], 'signals': ['一堆区间要合并、求重叠 → 先按起点排序', '安排最多不重叠的活动 → 按结束时间排序再贪心']},
    {'group': 8, 'name': '位运算与数论', 'lessons': [{'anchor': 'heading-learn-bit'}, {'anchor': 'learn-dpadvanced'}, {'anchor': 'heading-learn-math'}], 'episodes': [], 'ref_episodes': [], 'demo': 136, 'home': [136, 169], 'teaches': ['learn-bit', 'learn-math'], 'signals': ['成对抵消、只出现一次 → 异或', '大数取模、最大公约数 → 数论小技巧']},
]
