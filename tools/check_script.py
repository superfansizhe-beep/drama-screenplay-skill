#!/usr/bin/env python3
"""剧本格式校验器（Structural 层）
用法: python3 check_script.py <剧本.txt> [--movie]
- 自动识别线别：正文含 INT./EXT. → 电影线；否则按火山剧创声明式格式校验
- 硬性项(FAIL) 对应平台带 * 必填；软性项(WARN) 对应建议项，只提示不判失败
退出码: 0 = PASS（可含 WARN）  1 = FAIL
"""
import re
import sys

CJK_NUM = r"(?:\d+|[一二三四五六七八九十]+)"


def load(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def check_short_drama(text: str):
    fails, warns = [], []
    lines = text.splitlines()

    if not re.search(r"《[^》]+》", "\n".join(lines[:3])):
        fails.append("缺剧名（首 3 行内需《》）")
    if not re.search(r"剧情简介", text):
        warns.append("缺剧情简介（建议项）")
    if not re.search(r"人物小传", text):
        warns.append("缺人物小传（建议项）")

    # 集数行
    eps = re.findall(rf"^第\s*{CJK_NUM}\s*集", text, re.M)
    if not eps:
        fails.append("缺集数行（第 N 集，每集开头单独成行）")

    # 场次编号：唯一（兼容「1-1」与官方示例2 的「第 1-1 场」两种写法）
    scenes = [s.replace(" ", "") for s in
              re.findall(r"^\s*(?:第\s*)?(\d+\s*-\s*\d+)(?:\s*场)?", text, re.M)]
    if not scenes:
        fails.append("缺场次编号（集-场，如 1-1 或 第 1-1 场）")
    elif len(scenes) != len(set(scenes)):
        dup = sorted({s for s in scenes if scenes.count(s) > 1})
        fails.append(f"场次编号重复: {','.join(dup)}")

    # 每个场次行需 日/夜 + 内/外（同行或下一行）
    for m in re.finditer(r"^\s*(?:第\s*)?\d+\s*-\s*\d+(?:\s*场)?[^\n]*", text, re.M):
        seg = m.group(0) + "\n" + text[m.end(): m.end() + 80]
        tag = m.group(0).strip()[:12]
        if not re.search(r"(日|夜)", seg):
            if re.search(r"(晨|昏)", seg):
                warns.append(f"场次 {tag} 时间为晨/昏，平台文档仅列日/夜（未验证是否可解析）")
            else:
                fails.append(f"场次 {tag} 缺时间（日/夜）")
        if not re.search(r"(内|外)", seg):
            fails.append(f"场次 {tag} 缺内外景（内/外）")

    # 人物行数量 ≥ 场次数
    chars = re.findall(r"^人物[：:]", text, re.M)
    if scenes and len(chars) < len(scenes):
        fails.append(f"「人物：」行不足（{len(chars)}/{len(scenes)} 场）")

    # 画面字段：非场次/非台词/非元信息的正文行（平台标 * 必填；△ 为可选引导符）
    def _meta(l: str) -> bool:
        s = l.strip()
        return (not s
                or re.match(r"^\s*(?:第\s*)?\d+\s*-\s*\d+(?:\s*场)?", l)
                or re.match(rf"^第\s*{CJK_NUM}\s*集", l)
                or re.match(r"^人物[：:]", l)
                or re.match(r"^\S{1,12}(（[^）]*）|\([^)]*\))?[：:]\s*\S", l)
                or re.match(r"^(剧情简介|人物小传|《)", s))

    visuals = [l for l in lines if not _meta(l)]
    if not visuals:
        fails.append("缺画面字段（每段独立成行的视觉描述）")
    if not re.search(r"^△", text, re.M):
        warns.append("无 △ 引导（平台可选符号，推荐用于画面行）")

    spoken = [ln for ln in lines if re.match(r"^\S{1,12}(（[^）]*）| \([^)]*\))?[：:]\s*\S", ln)]
    if not spoken:
        fails.append("缺台词行（人名（情绪）：台词）")

    if text.count("【闪回】") != text.count("【闪出】"):
        fails.append(f"【闪回】/【闪出】未成对（{text.count('【闪回】')}:{text.count('【闪出】')}）")

    return fails, warns, {"集": len(eps), "场次": len(scenes), "台词行": len(spoken)}


SLUG = r"^(?:INT|EXT|内景|外景|內景)[\.\s：:]"


def check_movie(text: str):
    fails, warns = [], []
    slugs = re.findall(SLUG + r"[^\n]*", text, re.M | re.I)
    if not slugs:
        fails.append("缺 slugline（INT./EXT. 开头）")
    no_time = [s for s in slugs if not re.search(r"(日|夜|晨|昏|DAY|NIGHT)", s, re.I)]
    if slugs and len(no_time) > len(slugs) / 2:
        warns.append(f"{len(no_time)}/{len(slugs)} 条 slugline 无时间标记")

    lines = text.splitlines()
    spoken = []
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s or re.match(SLUG, s, re.I) or s.startswith("《"):
            continue
        if re.match(r"^\S{1,12}(（[^）]*）|\([^)]*\))?[：:]\s*\S", s):
            spoken.append(s)
        elif (1 <= len(s) <= 10 and not re.search(r"[。！？!?…]", s)
              and i + 1 < len(lines) and lines[i + 1].strip()):
            spoken.append(s)  # 角色名单独成行（中文剧本惯例），下一行是对白
    if not spoken:
        fails.append("缺对白（角色名行或 人名：台词）")
    return fails, warns, {"slugline": len(slugs), "对白": len(spoken)}


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    text = load(sys.argv[1])
    movie = "--movie" in sys.argv or bool(re.search(SLUG, text, re.M | re.I))
    mode = "电影线(slugline)" if movie else "火山声明式"
    fails, warns, stats = (check_movie if movie else check_short_drama)(text)

    print(f"[{mode}] " + " ".join(f"{k}={v}" for k, v in stats.items()))
    for w in warns:
        print(f"  WARN  {w}")
    if fails:
        for f in fails:
            print(f"  FAIL  {f}")
        print(f"FAIL: {len(fails)} 项硬性缺失")
        return 1
    print(f"PASS: 必填字段齐全（WARN {len(warns)}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
