"""抓取灵茶山艾府（力扣中国站用户 endlesscheng）对计划里每道题的题解链接，写入 data/lingshen.json。

用法：python3 tools/lingshen.py
先翻完他发过的全部题解（力扣 solutionArticles 接口），再按题目 slug 对上计划里的题。
同一道题有多篇时按发布顺序保留（接口返回从新到旧，这里倒过来：先发的主题解在前）。
"""
import glob, json, os, re, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "lingshen.json")
USER, PAGE = "endlesscheng", 50
Q = ("query q($u:String!,$skip:Int!,$first:Int!){solutionArticles(userSlug:$u,skip:$skip,first:$first)"
     "{totalNum edges{node{slug title topic{id} question{questionTitleSlug}}}}}")


def all_solutions():
    got, skip, total = [], 0, None
    while total is None or skip < total:
        body = json.dumps({"query": Q, "variables": {"u": USER, "skip": skip, "first": PAGE}}).encode()
        req = urllib.request.Request("https://leetcode.cn/graphql/", body, {
            "content-type": "application/json", "Referer": "https://leetcode.cn/", "User-Agent": "Mozilla/5.0"})
        d = json.load(urllib.request.urlopen(req, timeout=30))["data"]["solutionArticles"]
        total = d["totalNum"]
        if not d["edges"]:
            break
        got += [e["node"] for e in d["edges"]]
        skip += PAGE
        time.sleep(0.3)
    return got


def main():
    lc = json.load(open(os.path.join(ROOT, "data", "source.json"), encoding="utf-8"))["localcode"]
    text = "".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(ROOT, "days", "*.md")))
    pids = sorted({int(x) for x in re.findall(r"<!-- [DPARMI]:(\d+)", text)})
    by_slug = {}
    for n in reversed(all_solutions()):
        qs = n["question"]["questionTitleSlug"]
        by_slug.setdefault(qs, []).append(
            {"title": n["title"], "url": f"https://leetcode.cn/problems/{qs}/solutions/{n['topic']['id']}/{n['slug']}/"})
    out = {str(p): by_slug.get(lc[str(p)]["slug"], []) for p in pids}
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{sum(1 for v in out.values() if v)}/{len(out)} 道题有灵神题解；缺：",
          [p for p, v in out.items() if not v])


if __name__ == "__main__":
    main()
