"""从教案 HTML 和 LocalCode 题库抽出排计划要用的数据，写进 data/。

教案或题库更新后重跑一次：
    python3 tools/extract.py
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LESSON = os.path.join(ROOT, "lessons", "算法知识.html")
LOCALCODE = os.path.expanduser(os.environ.get("LOCALCODE", "~/Developer/leetcode-offline"))


def load_html():
    s = open(LESSON, encoding="utf-8", errors="ignore").read()
    s = re.sub(r'data:[^"\')\s]{200,}', "DATA", s)
    return s


def course_json(raw):
    """教案里内嵌的 27 集课程数据（例题、作业、视频）。"""
    for block in re.findall(r"<script[^>]*>(.*?)</script>", raw, re.S):
        if '"episodes"' in block:
            return json.loads(block.strip())
    sys.exit("教案里没找到 27 集课程数据")


def exercises(raw):
    """练习题：每题的知识点标签、所属题单、换个说法的题名。"""
    out = []
    for tag in re.findall(r'<section[^>]*class="exercise"[^>]*>', raw):
        a = dict(re.findall(r'data-([a-z-]+)="([^"]*)"', tag))
        m = re.match(r"#(\d+)", a.get("title", ""))
        if not m:
            continue
        out.append({
            "id": int(m.group(1)),
            "anchor": re.search(r'id="([^"]+)"', tag).group(1),
            "title": html.unescape(a["title"]),
            "reader_title": html.unescape(a.get("reader-title", "")),
            "topics": a.get("topics", "").split(),
            "plans": a.get("plans", "").split(),
        })
    return out


class Sections:
    """按锚点量出教案某一节的正文字数和代码行数。"""

    def __init__(self, raw):
        s = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw, flags=re.S)
        self.s = s
        self.h = [(m.start(), int(m.group(1)), html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip())
                  for m in re.finditer(r"<h([2-6])[^>]*>(.*?)</h\1>", s, re.S)]

    def _span(self, anchor):
        m = re.search(r'id="%s"' % re.escape(anchor), self.s)
        if not m:
            sys.exit(f"教案里没有锚点 {anchor}")
        p = m.start()
        before = [k for k, h in enumerate(self.h) if h[0] <= p]
        if before and p - self.h[before[-1]][0] < 120:
            k = before[-1]
        else:
            k = next(k for k, h in enumerate(self.h) if h[0] >= p)
        level, j = self.h[k][1], k + 1
        while j < len(self.h) and self.h[j][1] > level:
            j += 1
        end = self.h[j][0] if j < len(self.h) else len(self.s)
        return self.h[k][2], self.s[self.h[k][0]:end]

    @staticmethod
    def _measure(seg):
        # 每段代码在页面里有「原文」和「重点标注」两份，只数原文
        code = sum(c.count("\n") + 1 for a, c in re.findall(r"<pre([^>]*)>(.*?)</pre>", seg, re.S)
                   if "annotation-code" not in a)
        txt = re.sub(r"<pre.*?</pre>", "", seg, flags=re.S)
        txt = re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", "", txt)))
        return len(txt), code

    @staticmethod
    def _checks(seg):
        """教案里的「想一想」：第一段是问题，第二段是答案。"""
        out = []
        for block in re.findall(r'<div class="understanding-check">(.*?)</div>', seg, re.S):
            paras = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", p))).strip()
                     for p in re.findall(r"<p>(.*?)</p>", block, re.S)]
            if paras:
                q = re.sub(r"^想一想\s*", "", paras[0])
                out.append({"q": q, "a": " ".join(paras[1:])})
        return out

    def measure(self, anchor, exclude=()):
        title, seg = self._span(anchor)
        chars, code = self._measure(seg)
        checks = self._checks(seg)
        for ex in exclude:
            ex_seg = self._span(ex)[1]
            c2, k2 = self._measure(ex_seg)
            chars, code = chars - c2, code - k2
            drop = {c["q"] for c in self._checks(ex_seg)}
            checks = [c for c in checks if c["q"] not in drop]
        return {"anchor": anchor, "title": title, "chars": chars, "code": code, "checks": checks}


def localcode_problems():
    out = {}
    pdir = os.path.join(LOCALCODE, "problems")
    for d in sorted(os.listdir(pdir)):
        meta = os.path.join(pdir, d, "meta.json")
        if os.path.exists(meta):
            m = json.load(open(meta, encoding="utf-8"))
            out[m["id"]] = {"slug": m["slug"], "title": m["title"], "difficulty": m["difficulty"],
                            "lists": m.get("lists", []), "tags": m.get("tags", [])}
    return out


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from units import UNITS

    raw = load_html()
    sec = Sections(raw)
    lessons = {}
    for u in UNITS:
        for item in u["lessons"]:
            key = item["anchor"] + ("-" + "-".join(item.get("exclude", ())) if item.get("exclude") else "")
            lessons[key] = sec.measure(item["anchor"], item.get("exclude", ()))
    data = {
        "course": course_json(raw),
        "exercises": exercises(raw),
        "lessons": lessons,
        "localcode": localcode_problems(),
    }
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "source.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"练习题 {len(data['exercises'])} 道，教案小节 {len(lessons)} 个，LocalCode 题目 {len(data['localcode'])} 道")


if __name__ == "__main__":
    main()
