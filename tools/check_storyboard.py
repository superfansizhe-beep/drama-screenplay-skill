#!/usr/bin/env python3
"""分镜 JSON 必填字段校验（Structural 层）
用法: python3 check_storyboard.py <storyboard.json>
检查: shots 数组存在且非空；每镜 shot_id/purpose/type 必填且 duration_seconds>0
退出码: 0 = PASS（可含 WARN）  1 = FAIL  2 = 无参
"""
import json
import sys

REQUIRED = ("shot_id", "purpose", "type")


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as e:
        print(f"FAIL: JSON 解析失败: {e}")
        return 1

    fails = []
    shots = data.get("shots") if isinstance(data, dict) else None
    if not isinstance(shots, list) or not shots:
        fails.append("缺 shots 数组或为空")
        shots = []

    for i, s in enumerate(shots, 1):
        if not isinstance(s, dict):
            fails.append(f"镜头 {i} 非对象")
            continue
        for k in REQUIRED:
            if not s.get(k):
                fails.append(f"镜头 {i} 缺字段 {k}")
        d = s.get("duration_seconds")
        if not isinstance(d, (int, float)) or isinstance(d, bool) or d <= 0:
            fails.append(f"镜头 {i} duration_seconds 非法: {d}")

    print(f"镜行={len(shots)}")
    if fails:
        for f in fails:
            print(f"  FAIL  {f}")
        print(f"FAIL: {len(fails)} 项")
        return 1
    print(f"PASS: 分镜必填字段齐全（WARN 0）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
