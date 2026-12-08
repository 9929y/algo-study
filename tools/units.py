"""学习单元与分组。

起点：数组、字符串、链表、栈与队列、哈希这 5 章的「核心定义」已经学完，
关联算法一节都还没学，也没做过题。

单元字段：
  name      单元名（也是方法笔记的文件名）
  lessons   教案小节：anchor 是教案锚点；exclude 去掉放到别的单元的子节
  episodes  对应《基础算法精讲》第几集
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
    {"name": "数组与字符串的方法", "chapter": "learn-array-practice",
     "compare": ["子数组、子串问题：前缀和、滑动窗口、双指针分别在什么条件下用？各举一道你做过的题。",
                 "什么时候用哈希表「记住见过的东西」，什么时候先排序再用双指针？",
                 "二分查找要求什么性质？「二分答案」和「二分位置」有什么不同？"]},
    {"name": "链表", "chapter": "learn-linked-practice",
     "compare": ["虚拟头节点解决了什么问题？哪些题不用它会出错？",
                 "快慢指针能找中点、判环、找倒数第 k 个，三者的指针速度和停止条件分别是什么？"]},
    {"name": "栈、队列、堆与贪心", "chapter": "learn-heap-practice",
     "compare": ["单调栈和堆都能「找最大/最小」，区别在哪？各适合什么题？",
                 "什么样的题可以贪心？你怎么确认贪心不会出错？"]},
    {"name": "树", "chapter": "learn-tree-practice",
     "compare": ["前序、中序、后序、层序：各自适合解决什么问题？",
                 "递归函数的返回值怎么设计？「向下传参数」和「向上返回结果」各在哪些题里用？"]},
    {"name": "回溯与图", "chapter": "learn-graph-practice",
     "compare": ["DFS 和回溯有什么区别？什么时候需要「撤销选择」？",
                 "BFS 为什么能求最短步数？什么时候用 DFS、什么时候用 BFS、什么时候用拓扑排序？"]},
    {"name": "动态规划", "chapter": "learn-array-dp",
     "compare": ["动态规划的状态怎么定义？举三道题，写出它们的状态和转移。",
                 "同一道题：暴力递归 → 记忆化 → 递推，每一步省掉了什么？",
                 "动态规划和贪心、回溯的区别是什么？"]},
]

UNITS = [
    # ---- 第 1 组：数组与字符串的方法 ----
    {"group": 0, "name": "哈希：频次、配对与分组",
     "lessons": [{"anchor": "learn-hash-intro"}, {"anchor": "learn-hash-choose"}, {"anchor": "hash-pair-lookup"}, {"anchor": "hash-grouping"}],
     "episodes": [], "demo": 1, "home": [1, 49], "teaches": ["learn-hash"],
     "signals": ["要反复查「某个值出现过没有、出现几次、在哪」", "两数凑成目标：一边走一边查「另一半」",
                 "要把「本质相同」的东西归到一组（排序后的字母、特征值当键）"]},
    {"group": 0, "name": "哈希：窗口频次与集合查重",
     "lessons": [{"anchor": "learn-hash-methods", "exclude": ["learn-hash-choose", "hash-pair-lookup", "hash-grouping"]}],
     "episodes": [], "demo": 217, "home": [128], "teaches": ["learn-set"],
     "signals": ["只问「有没有出现过」，不需要次数或位置 → 集合", "找连续整数、去重 → 先放进集合再查",
                 "连续一段里的字符次数 → 窗口 + 频次表"]},
    {"group": 0, "name": "线性查找与双指针",
     "lessons": [{"anchor": "learn-array-intro"}, {"anchor": "learn-linear-search"}, {"anchor": "learn-array-two-pointers"}],
     "episodes": [1, 2], "demo": 167, "home": [283, 11, 15, 42], "teaches": ["learn-twoptr"],
     "signals": ["数组有序，找一对或一组数凑成目标 → 两端相向移动", "原地删除、移动、压缩 → 读写两个指针",
                 "比较两端、每次能排除一端 → 相向双指针"]},
    {"group": 0, "name": "二分查找",
     "lessons": [{"anchor": "learn-array-binary"}], "episodes": [4, 5], "demo": 35,
     "home": [35, 34, 74, 240, 153, 33, 4], "teaches": ["learn-binary"],
     "signals": ["有序数组里找位置、找边界", "答案有单调性：越大越容易满足（二分答案）",
                 "「旋转过的有序数组」「山峰」：每次能判断答案在哪半边"]},
    {"group": 0, "name": "前缀和与滑动窗口",
     "lessons": [{"anchor": "learn-array-prefix"}, {"anchor": "learn-array-window"}, {"anchor": "learn-string-window"}],
     "episodes": [3], "demo": 209, "home": [238, 560, 3, 438, 76], "teaches": ["learn-prefix", "learn-window"],
     "signals": ["反复求一段的和 → 前缀和", "「和为 k 的子数组有几个」→ 前缀和 + 哈希表",
                 "最长/最短的连续一段，满足某个条件，且条件随扩大单调变化 → 滑动窗口"]},
    {"group": 0, "name": "排序、模拟与区间",
     "lessons": [{"anchor": "learn-array-sort"}, {"anchor": "heading-learn-interval"}],
     "episodes": [], "demo": 56, "home": [189, 75, 73, 54, 48, 56, 31, 41], "teaches": ["learn-simulation", "learn-interval"],
     "signals": ["题目把步骤说得很清楚，照做就行 → 模拟（重点在下标和边界）", "一堆区间要合并、求重叠 → 先按起点排序",
                 "矩阵旋转、螺旋读取 → 一层一层处理"]},
    {"group": 0, "name": "字符串的关联算法",
     "lessons": [{"anchor": "learn-string-intro"}, {"anchor": "learn-string-palindrome"}, {"anchor": "string-center-expansion"},
                 {"anchor": "learn-string-counting"}, {"anchor": "heading-learn-stringalgo"}],
     "episodes": [], "demo": 125, "home": [5, 208], "teaches": ["learn-stringalgo"],
     "signals": ["判断回文 → 两端往中间比", "找最长回文子串 → 以每个位置为中心往外扩",
                 "大量单词查前缀 → 前缀树（Trie）"]},
    # ---- 第 2 组：链表 ----
    {"group": 1, "name": "链表：反转与快慢指针",
     "lessons": [{"anchor": "learn-linked-intro"}, {"anchor": "learn-linked-methods", "exclude": ["linked-merge", "linked-arithmetic", "linked-intersection"]}],
     "episodes": [6, 7], "demo": 206, "home": [206, 141, 234, 19, 142, 25], "teaches": ["learn-linked"],
     "signals": ["要把链表（或其中一段）倒过来 → 三个指针 prev / cur / next", "找中点、判断有没有环 → 快慢指针",
                 "删倒数第 k 个 → 前后指针隔开 k 步", "可能删掉头节点 → 虚拟头节点"]},
    {"group": 1, "name": "链表：合并、进位、相交与双向链表",
     "lessons": [{"anchor": "linked-merge"}, {"anchor": "linked-arithmetic"}, {"anchor": "linked-intersection"},
                 {"anchor": "linked-doubly"}],
     "episodes": [8], "demo": 21, "home": [21, 160, 2, 24, 138, 148, 146, 287], "teaches": [],
     "signals": ["两条有序链合成一条 → 虚拟头 + 每次接小的那个", "逐位相加 → 记住进位",
                 "两条链的交点 → 两个指针走完自己再走对方", "要 O(1) 删除任意节点 → 双向链表"]},
    # ---- 第 3 组：栈、队列、堆与贪心 ----
    {"group": 2, "name": "栈与队列：括号、单调栈、单调队列",
     "lessons": [{"anchor": "learn-stack-intro"}, {"anchor": "learn-stack-methods"}], "episodes": [26, 27], "demo": 20,
     "home": [20, 155, 394, 739, 84, 239], "teaches": ["learn-stack", "learn-queue", "learn-monotonic"],
     "signals": ["括号配对、嵌套结构、「最近的一个」→ 栈", "下一个更大/更小的元素 → 单调栈",
                 "窗口里的最大/最小值 → 单调队列"]},
    {"group": 2, "name": "堆",
     "lessons": [{"anchor": "learn-heap-intro"}, {"anchor": "learn-heap-methods"}], "episodes": [], "demo": 215,
     "home": [215, 347, 23, 295], "teaches": ["learn-heap"],
     "signals": ["前 k 大 / 第 k 大 → 大小为 k 的小顶堆", "数据不断加入，随时要最大/最小 → 堆",
                 "多条有序序列合并 → 堆里放每条的当前头"]},
    {"group": 2, "name": "贪心、位运算与数论",
     "lessons": [{"anchor": "heading-learn-greedy"}, {"anchor": "heading-learn-bit"}, {"anchor": "heading-learn-math"}],
     "episodes": [], "demo": 55, "home": [121, 55, 45, 763, 169, 136], "teaches": ["learn-greedy", "learn-bit", "learn-math"],
     "signals": ["每一步选当前最好的，并且能说清为什么不会后悔 → 贪心", "能不能到达、最少几步 → 维护最远能到的位置",
                 "成对抵消、只出现一次 → 异或"]},
    # ---- 第 4 组：树 ----
    {"group": 3, "name": "树：核心定义与深度优先",
     "lessons": [{"anchor": "learn-tree-intro"},
                 {"anchor": "learn-tree-methods", "exclude": ["tree-level-order", "tree-divide-conquer", "tree-backtrack",
                                                              "video-tree-dp", "heading-learn-treesadvanced"]}],
     "episodes": [9, 10], "demo": 104, "home": [94, 104, 226, 101], "teaches": ["learn-tree", "learn-bfsdfs"],
     "signals": ["答案可以由「左子树的答案 + 右子树的答案」得到 → 递归", "要按某种顺序访问所有节点 → 前/中/后序遍历",
                 "比较两棵树或一棵树的两边 → 同时递归两个节点"]},
    {"group": 3, "name": "树：层序遍历与二叉搜索树",
     "lessons": [{"anchor": "tree-level-order"}], "episodes": [11, 13], "demo": 102,
     "home": [102, 199, 108, 98, 230], "teaches": [],
     "signals": ["按层处理、每层的最右边、最短深度 → 层序遍历（队列）", "二叉搜索树 → 中序遍历是有序的",
                 "验证 BST → 每个节点带着上下界往下走"]},
    {"group": 3, "name": "树：分治、直径与最近公共祖先",
     "lessons": [{"anchor": "tree-divide-conquer"}, {"anchor": "heading-learn-treesadvanced"}],
     "episodes": [12, 23], "demo": 543, "home": [543, 105, 114, 236, 437, 124], "teaches": ["learn-treesadvanced"],
     "signals": ["路径可以「拐弯」经过某个节点 → 后序遍历，返回单边最大，同时更新全局答案",
                 "两个节点最近的共同祖先 → 左右子树各找到一个的那个节点", "从遍历序列还原树 → 先找根，再分左右"]},
    # ---- 第 5 组：回溯与图 ----
    {"group": 4, "name": "回溯：子集与组合",
     "lessons": [{"anchor": "heading-learn-backtrack"}, {"anchor": "tree-backtrack"}],
     "episodes": [14, 15], "demo": 78, "home": [17, 78, 22, 39, 131], "teaches": ["learn-backtrack"],
     "signals": ["要列出「所有」方案，而不是数个数或求最值 → 回溯", "每个元素选或不选 → 子集型",
                 "从中选 k 个、凑出目标和 → 组合型，可以剪枝"]},
    {"group": 4, "name": "回溯：排列与 N 皇后",
     "lessons": [], "episodes": [16], "demo": 46, "home": [46, 79, 51], "teaches": [],
     "signals": ["所有顺序都要 → 排列型，用 used 标记", "在棋盘或网格上逐格试探 → 回溯 + 撤销标记"]},
    {"group": 4, "name": "图：搜索与拓扑排序",
     "lessons": [{"anchor": "learn-graph-intro"}, {"anchor": "heading-learn-bfsdfs"}, {"anchor": "graph-topological"},
                 {"anchor": "learn-ranges"}],
     "episodes": [], "demo": 200, "home": [200, 994, 207], "teaches": ["learn-graph", "learn-graphalgo", "learn-ranges"],
     "signals": ["网格里数连通的块 → DFS/BFS 染色", "最少几步、同时扩散 → BFS（多源时一开始全部入队）",
                 "有先后依赖、能不能全部完成 → 拓扑排序", "不断合并、问是否连通 → 并查集"]},
    # ---- 第 6 组：动态规划 ----
    {"group": 5, "name": "动态规划：从记忆化到递推",
     "lessons": [{"anchor": "learn-array-dp", "exclude": ["learn-knapsack", "learn-dpadvanced"]}],
     "episodes": [17], "demo": 70, "home": [70, 118, 198, 62, 64, 53, 152], "teaches": ["learn-dp"],
     "signals": ["求方案数或最优值，并且大问题能拆成重叠的小问题 → 动态规划",
                 "先写暴力递归，发现重复计算 → 记忆化 → 改成递推", "网格只能向右/向下 → 二维 dp"]},
    {"group": 5, "name": "动态规划：背包",
     "lessons": [{"anchor": "learn-knapsack"}], "episodes": [18], "demo": 322, "home": [322, 279, 416, 139],
     "teaches": ["learn-knapsack"],
     "signals": ["每样东西选或不选，凑出容量 → 0/1 背包", "每样东西可以用无限次 → 完全背包",
                 "「能不能凑出」「最少几个」「有几种凑法」→ 背包的三种问法"]},
    {"group": 5, "name": "动态规划：双前缀、递增子序列与状态机",
     "lessons": [{"anchor": "learn-dpadvanced"}], "episodes": [19, 20, 21], "demo": 1143, "home": [1143, 72, 300, 32],
     "teaches": ["learn-dpadvanced"],
     "signals": ["两个字符串比较 → dp[i][j] 看两个前缀", "最长递增子序列 → dp 或贪心 + 二分",
                 "每天有几种状态（持有/不持有/冷冻）→ 状态机 dp"]},
    {"group": 5, "name": "区间动态规划与树形动态规划",
     "lessons": [{"anchor": "video-tree-dp"}], "episodes": [22, 24, 25], "demo": None, "home": [], "teaches": [],
     "signals": ["答案由一段区间 [i, j] 决定 → 区间 dp，按长度从小到大算", "树上每个节点「选或不选」→ 树形 dp，返回两个值"]},
]
