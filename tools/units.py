"""学习单元：按什么顺序学教案、配哪几集视频、做哪些热题 100。

起点：数组、字符串、链表、栈与队列、哈希这 5 章的「核心定义」已经学完，
所以从各章的「关联算法」开始。

每个单元：
  name      单元名
  lessons   教案小节（anchor 是教案里的锚点；exclude 用来去掉放到后面单元的子节）
  episodes  对应《基础算法精讲》第几集
  hot       这个单元的热题 100（按由易到难排）
  teaches   学完这个单元后，练习题里哪些知识点标签算「学过」（用来挑加练题）
"""

# 5 章核心定义已学，这些标签一开始就算学过
KNOWN = {"learn-python", "learn-array", "learn-string", "learn-hash"}

UNITS = [
    {"name": "哈希的关联算法", "lessons": [{"anchor": "learn-hash-methods"}], "episodes": [],
     "hot": [1, 49, 128], "teaches": ["learn-set"]},
    {"name": "线性查找与双指针", "lessons": [{"anchor": "learn-linear-search"}, {"anchor": "learn-array-two-pointers"}],
     "episodes": [1, 2], "hot": [283, 11, 15, 42], "teaches": ["learn-twoptr"]},
    {"name": "二分查找", "lessons": [{"anchor": "learn-array-binary"}], "episodes": [4, 5],
     "hot": [35, 34, 74, 240, 153, 33, 4], "teaches": ["learn-binary"]},
    {"name": "前缀和与滑动窗口", "lessons": [{"anchor": "learn-array-prefix"}, {"anchor": "learn-array-window"},
                                    {"anchor": "learn-string-window"}],
     "episodes": [3], "hot": [238, 560, 3, 438, 76], "teaches": ["learn-prefix", "learn-window"]},
    {"name": "排序、模拟与区间", "lessons": [{"anchor": "learn-array-sort"}, {"anchor": "heading-learn-interval"}],
     "episodes": [], "hot": [189, 75, 73, 54, 48, 56, 31, 41], "teaches": ["learn-simulation", "learn-interval", "learn-ranges"]},
    {"name": "字符串的关联算法", "lessons": [{"anchor": "learn-string-palindrome"}, {"anchor": "string-center-expansion"},
                                    {"anchor": "learn-string-counting"}, {"anchor": "heading-learn-stringalgo"}],
     "episodes": [], "hot": [5, 208], "teaches": ["learn-stringalgo"]},
    {"name": "链表：反转与快慢指针",
     "lessons": [{"anchor": "learn-linked-methods", "exclude": ["linked-merge", "linked-arithmetic", "linked-intersection"]}],
     "episodes": [6, 7], "hot": [206, 141, 234, 19, 142, 25], "teaches": ["learn-linked"]},
    {"name": "链表：合并、进位、相交与双向链表",
     "lessons": [{"anchor": "linked-merge"}, {"anchor": "linked-arithmetic"}, {"anchor": "linked-intersection"},
                 {"anchor": "linked-doubly"}],
     "episodes": [8], "hot": [21, 160, 2, 24, 138, 148, 146, 287], "teaches": []},
    {"name": "栈与队列：括号、单调栈、单调队列", "lessons": [{"anchor": "learn-stack-methods"}], "episodes": [26, 27],
     "hot": [20, 155, 394, 739, 84, 239], "teaches": ["learn-stack", "learn-queue", "learn-monotonic"]},
    {"name": "堆", "lessons": [{"anchor": "learn-heap-intro"}, {"anchor": "learn-heap-methods"}], "episodes": [],
     "hot": [215, 347, 23, 295], "teaches": ["learn-heap"]},
    {"name": "贪心、位运算与数论",
     "lessons": [{"anchor": "heading-learn-greedy"}, {"anchor": "heading-learn-bit"}, {"anchor": "heading-learn-math"}],
     "episodes": [], "hot": [121, 55, 45, 763, 169, 136], "teaches": ["learn-greedy", "learn-bit", "learn-math"]},
    {"name": "树：核心定义与深度优先",
     "lessons": [{"anchor": "learn-tree-intro"},
                 {"anchor": "learn-tree-methods", "exclude": ["tree-level-order", "tree-divide-conquer", "tree-backtrack",
                                                              "video-tree-dp", "heading-learn-treesadvanced"]}],
     "episodes": [9, 10], "hot": [94, 104, 226, 101], "teaches": ["learn-tree", "learn-bfsdfs"]},
    {"name": "树：层序遍历与二叉搜索树", "lessons": [{"anchor": "tree-level-order"}], "episodes": [11, 13],
     "hot": [102, 199, 108, 98, 230], "teaches": []},
    {"name": "树：分治、直径与最近公共祖先",
     "lessons": [{"anchor": "tree-divide-conquer"}, {"anchor": "heading-learn-treesadvanced"}],
     "episodes": [12, 23], "hot": [543, 105, 114, 236, 437, 124], "teaches": ["learn-treesadvanced"]},
    {"name": "回溯：子集与组合", "lessons": [{"anchor": "heading-learn-backtrack"}, {"anchor": "tree-backtrack"}],
     "episodes": [14, 15], "hot": [17, 78, 22, 39, 131], "teaches": ["learn-backtrack"]},
    {"name": "回溯：排列与 N 皇后", "lessons": [], "episodes": [16], "hot": [46, 79, 51], "teaches": []},
    {"name": "图：搜索与拓扑排序",
     "lessons": [{"anchor": "learn-graph-intro"}, {"anchor": "heading-learn-bfsdfs"}, {"anchor": "graph-topological"}],
     "episodes": [], "hot": [200, 994, 207], "teaches": ["learn-graph", "learn-graphalgo"]},
    {"name": "动态规划：从记忆化到递推",
     "lessons": [{"anchor": "learn-array-dp", "exclude": ["learn-knapsack", "learn-dpadvanced"]}],
     "episodes": [17], "hot": [70, 118, 198, 62, 64, 53, 152], "teaches": ["learn-dp"]},
    {"name": "动态规划：背包", "lessons": [{"anchor": "learn-knapsack"}], "episodes": [18],
     "hot": [322, 279, 416, 139], "teaches": ["learn-knapsack"]},
    {"name": "动态规划：双前缀、递增子序列与状态机", "lessons": [{"anchor": "learn-dpadvanced"}],
     "episodes": [19, 20, 21], "hot": [1143, 72, 300, 32], "teaches": ["learn-dpadvanced"]},
    {"name": "区间动态规划与树形动态规划", "lessons": [{"anchor": "video-tree-dp"}], "episodes": [22, 24, 25],
     "hot": [], "teaches": []},
]
