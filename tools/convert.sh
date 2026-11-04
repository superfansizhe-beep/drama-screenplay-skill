#!/usr/bin/env bash
# 转换交付（阶段 5/6 · 工具件）：Fountain 源 → PDF
# 用法: bash tools/convert.sh <input.fountain> <output.pdf> [--font <ttf>]
# 判据（CLI 恒 exit 0 且只认 "Generating PDF"/"Done!"，因此双重校验）:
#   1) stdout 含 "Generating PDF"
#   2) stdout 含 "Done!"
#   3) 输出文件存在且以 %PDF 开头
usage() { echo "用法: bash tools/convert.sh <input.fountain> <output.pdf> [--font <ttf>]"; exit 2; }

if [ $# -eq 2 ]; then
  IN=$1; OUT=$2; FONTFLAG=""
elif [ $# -eq 4 ] && [ "$3" = "--font" ]; then
  IN=$1; OUT=$2; FONTFLAG=$4
else
  usage
fi

if [ ! -f "$IN" ]; then echo "FAIL: 输入不存在: $IN"; exit 1; fi

if [ -n "$FONTFLAG" ]; then
  if [ ! -f "$FONTFLAG" ]; then echo "FAIL: 字体文件不存在: $FONTFLAG"; exit 1; fi
  FONTJS="/private/var/folders/vx/9wtw9x0j0c31kfzrfppdqq400000gn/T/opencode/stage5/arial-fonts.js"
  npx -y -p afterwriting afterwriting-fonts -r "$FONTFLAG" -o "$FONTJS" >/dev/null 2>&1
  FARGS="--fonts $FONTJS"
fi

LOG=$(npx -y afterwriting --source "$IN" --pdf "$OUT" --overwrite $FARGS 2>&1)
echo "$LOG" | grep -q "Generating PDF" || { echo "FAIL: 转换未生成PDF"; echo "$LOG"; rm -f "$OUT"; exit 1; }
echo "$LOG" | grep -q "Done!" || { echo "FAIL: 转换未完成"; echo "$LOG"; rm -f "$OUT"; exit 1; }
if [ ! -f "$OUT" ]; then echo "FAIL: 输出 PDF 不存在"; exit 1; fi
if ! head -c 5 "$OUT" | grep -q "%PDF"; then echo "FAIL: 输出不是有效 PDF"; rm -f "$OUT"; exit 1; fi

echo "PASS: 转换完成 -> $OUT"
exit 0
