#!/usr/bin/env python3
"""逐集钩子/爆点/付费点/合规覆盖校验（Structural 层）
用法: python3 tools/check_beats.py <beats.md>
检查: 每集字段齐全（完整稿末集可无结尾钩）+ 结尾钩型∈5种 + 分∈[1,5] + 合规非空
      + 付费点间隔≥5集 + 前10集付费点≤2 + 密度区间(行数=计划数时)
      + 危机钩连续即报 + 同型钩连3集提示
退出码: 0 = PASS（可含 WARN）  1 = FAIL
"""
import re
import sys

HOOKS = {"悬念钩", "反转钩", "情绪钩", "信息钩", "危机钩"}
KEYS = ("开场钩", "爆点", "结尾钩型", "结尾钩", "付费点", "分", "合规")  # 长键在前防前缀吞
REQUIRED = KEYS  # 末集（完整稿）的 结尾钩型/结尾钩 可空
OPTIONAL_LAST = ("结尾钩型", "结尾钩")
DENSITY = [(50, 60, 5, 7), (60, 80, 7, 10), (80, 100, 10, 13)]


def parse(text: str):
    plan = None
    m = re.search(r"计划集数[:：]\s*(\d+)", text)
    if m:
        plan = int(m.group(1))
    rows = []
    for ln in text.splitlines():
        mm = re.match(r"^\s*第\s*(\d+)\s*集\s*\|(.*)$", ln)
        if not mm:
            continue
        fields = {}
        for seg in mm.group(2).split("|"):
            seg = seg.strip()
            for k in KEYS:
                if seg.startswith(k + ":") or seg.startswith(k + "："):
                    fields[k] = seg.split(":", 1)[-1].split("：", 1)[-1].strip()
                    break
        rows.append((int(mm.group(1)), fields))
    return plan, rows  # 保持文件顺序，供「集序非升序」检查


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    plan, rows = parse(open(sys.argv[1], encoding="utf-8").read())
    fails, warns = [], []
    complete = bool(plan) and len(rows) == plan
    last_ep = plan if complete else None

    if not rows:
        fails.append("无集行（格式：第 N 集 | 字段 | …）")
    for ep, f in rows:
        for k in REQUIRED:
            if f.get(k):
                continue
            if complete and ep == last_ep and k in OPTIONAL_LAST:
                continue  # 源：末集收束无钩
            fails.append(f"第 {ep} 集缺字段 {k}")
        t = f.get("结尾钩型")
        if t and t not in HOOKS:
            fails.append(f"第 {ep} 集结尾钩型非法：{t}（只允许 {'/'.join(sorted(HOOKS))}）")
        if f.get("分") and not re.fullmatch(r"[1-5]", f["分"]):
            fails.append(f"第 {ep} 集分值越界：{f['分']}（1-5）")
        if f.get("付费点") and f["付费点"].upper() not in ("Y", "N"):
            fails.append(f"第 {ep} 集付费点取值应为 Y/N：{f['付费点']}")

    eps = [e for e, _ in rows]
    if eps != sorted(eps):
        fails.append(f"集序非升序：{eps}")
    if len(set(eps)) != len(eps):
        dup = sorted({e for e in eps if eps.count(e) > 1})
        fails.append(f"集号重复：{dup}")
    elif eps and sorted(eps) != list(range(1, len(eps) + 1)):
        warns.append(f"集号不连续（缺号或越界）：{sorted(eps)}")

    # 钩型连用：危机钩连续 = FAIL；同型连 3 集 = WARN（源：设计要点/爽点判废）
    types = [(e, f.get("结尾钩型")) for e, f in rows if f.get("结尾钩型")]
    run = []
    for ep, t in types:
        if run and run[-1][1] == t:
            run.append((ep, t))
        else:
            if len(run) >= 3:
                warns.append(f"{run[0][1]} 连续 {len(run)} 集（第 {run[0][0]}–{run[-1][0]}）")
            run = [(ep, t)]
    if len(run) >= 3:
        warns.append(f"{run[0][1]} 连续 {len(run)} 集（第 {run[0][0]}–{run[-1][0]}）")
    for (a, ta), (b, tb) in zip(types, types[1:]):
        if ta == tb == "危机钩":
            fails.append(f"危机钩连续使用（第 {a}→第 {b}）")

    pay = sorted(e for e, f in rows if f.get("付费点", "").upper() == "Y")
    for a, b in zip(pay, pay[1:]):
        if b - a < 5:
            fails.append(f"付费点间隔不足：第 {a}→第 {b}（{b - a} 集，要求 ≥5）")
    early = [e for e in pay if e <= 10]
    if len(early) > 2:
        fails.append(f"前 10 集付费点 {len(early)} 个（要求 ≤2）")

    if plan:
        if not complete:
            warns.append(f"密度检查跳过（行数 {len(rows)} ≠ 计划 {plan}，样例或未完成）")
        else:
            hit = next((d for d in DENSITY if d[0] <= plan <= d[1]), None)
            if hit:
                if not hit[2] <= len(pay) <= hit[3]:
                    fails.append(f"付费点总数 {len(pay)}（计划 {plan} 集要求 {hit[2]}-{hit[3]}）")
            else:
                warns.append(f"密度规则缺失：源密度表只覆盖 50–100 集，计划 {plan} 集无对应区间")

    print(f"集行={len(rows)} 付费点={pay if pay else '无'} 计划={plan or '未声明'} 完整稿={'是' if complete else '否'}")
    for w in warns:
        print(f"  WARN  {w}")
    if fails:
        for f_ in fails:
            print(f"  FAIL  {f_}")
        print(f"FAIL: {len(fails)} 项")
        return 1
    print(f"PASS: 覆盖与硬数达标（WARN {len(warns)}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
