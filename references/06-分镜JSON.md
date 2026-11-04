# 06 分镜 JSON（阶段 6/6 · 参考件）

## 定位

剧本（02/03 已定）→ **分镜 JSON**（本件产出，AI 漫剧 function calling 的结构化产物）→ 图片/视频提示词（源：$short-drama-image-prompts / $short-drama-video-prompts；本件不代写）。

源生态对应：`zenstory-ai/drama-skills` 的 `$short-drama-storyboard` + `docs/short-drama-storyboard-script-template.md` + `docs/character-consistency-across-shots.md`。

## Schema 设计（对源的降简）

- 顶层：`{"shots": [ ... ]}`。
- 每镜必填（本 skill 的 Structural 层可验）：
  - `shot_id`：镜头编号（源：SHOT-001 起，续集 EP 前缀如 SHOT-EP001-01）。
  - `purpose`：一句话职责（源：只写"开场"两字无从查起 → 必填）。
  - `type`：镜头类型（景别/视角，如 close-up / medium / long / over-shoulder）。
  - `duration_seconds`：时长 > 0（源：无统一秒数；有录音用发声区间，无录音标"文本估计"）。
- 可选：source（来源场景/台词块）、dialogue（[{speaker, text, placement: in/out/vo}]）、sfx（音效数组）、camera_plan、framing、state_transition。

## 与源的关键差异（操作化吸收）

- 源：每镜写「来源→职责→画面→起点→动作→终点→声音→估时」；本 skill 降简为必填四字段（shot_id/purpose/type/duration_seconds）+ 可选 source/dialogue/sfx，职责与时长两核心字段保留。
- 源：三层一致性（视觉设定/连续性锁、提示词挂图、冻结关键帧）；本 skill 一层：JSON 必填字段 + 后续提示词引用。

## 验收（本件判据）

- 命令：`python3 tools/check_storyboard.py templates/storyboard.json` → 0
  bad：`python3 tools/check_storyboard.py tools/fixtures/bad-storyboard.json` → 1
- 层级 Structural（必填字段计数）· 门禁 Advisory · 证据：stdout 的 PASS/FAIL 与逐项计数
- 未降级部分：提示词生成（图片/视频）属 Semantic/创作，留源后续 skill。

## 与阶段 5 的衔接

check_script PASS（stage3）→ beats（stage4）→ 分镜 JSON（本件）→ 提示词（未交付）。阶段 6 是六阶段交付闭环的最后验收件。
