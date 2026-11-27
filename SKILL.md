---
name: video-clip-cut
description: 讲座/录屏/课程长视频精剪切片技能。当用户要求从长视频剪出 1–3 分钟切片、精剪成片、加片头钩子/片尾卡/字幕/进度条、提升画质、修复人像缺失或画面瑕疵、混音交付时使用。基于 Remotion 帧级剪辑 + ffmpeg 分析验证的五步工作流。触发词：剪切片、切片、精剪、剪辑视频、剪个一两分钟、剪得吸引人、video clip、cut。
agent_created: true
---

# 讲座/录屏视频精剪切片

本技能把长讲座/录屏视频剪成 1–3 分钟的高吸引力切片，核心原则：**切点帧级确认、画面修复用连续真实画面、交付前机器验证**。

## 何时使用

- "从这段讲座里剪个一两分钟的切片"
- "剪得有吸引力一点"、"加片头片尾"、"加字幕"
- "画质调高一点"、"按照这个画质剪"
- "中间人像没了/画面违和，能不能修复"
- 需要混音、对齐音轨、覆盖交付成片

## 兼容性

技能遵循开放的 SKILL.md 规范，WorkBuddy / Codex / Claude Code / Cursor / Gemini CLI / OpenCode / CodeBuddy / Copilot 等都能直接加载。安装：`python install.py`（自动装到本机所有检测到的智能体目录；`--list` 只探测，`--project .` 装进团队仓库）。不支持 Skill 的对话式智能体，改贴 `PROMPT.md` 全文。

## 五步工作流

完整方法论（含真实踩过的 10 条坑）在 `references/methodology.md`，动手前必读。

### 第 1 步：环境自检 + 素材体检与内容规划

1. `python scripts/env_check.py` —— 一次确认 ffmpeg / node / 浏览器 / numpy / 转写后端是否齐备，并直接吐出可粘贴的渲染命令。**换机器或换智能体时先跑这条**，避免渲染到一半才发现缺东西。
2. `python scripts/analyze_source.py --src <素材>` 获取时长/分辨率/帧率。
3. 转写拿句级时间戳：宿主有内置转写就直接用；没有则 `python scripts/transcribe.py --src <素材> --out asr.json`（需 `pip install faster-whisper`）。
   ⚠️ 转写切片段时务必带 `--offset <该片段在源片中的起点秒>`，否则整体错位（方法论坑 1）。
4. 按转写稿规划叙事：片头钩子（痛点一句话）→ 主体选段 → 片尾卡。

### 第 2 步：切点帧级确认 + 素材预处理

1. 所有切点用帧级扫描确认，**禁止秒级估算**：
   - 镜头跳变：`analyze_source.py --jumps FROM TO`
   - 停顿：`analyze_source.py --silence`
   - 人像在位边界：`portrait_scan.py --from X --to Y --step 0.25`，边界处再逐帧扫描。
2. 源画质差且有高清源时：裁切 → lanczos 下采样 → unsharp 0.3 → crf10–12 中间素材
   （宽高必须偶数；不拿高清源重处理时才考虑放大低清源）。

### 第 3 步：Remotion 精剪工程

1. 复制 `assets/remotion-template/` 为工作工程，`npm i`，素材放 `public/`。
2. 在 `src/core.ts` 填 SEGMENTS（切点帧号来自第 2 步）；相邻段硬切对齐、不重叠、接缝 fadeIn 3 帧。
3. 缺口/瑕疵段修复优先级：**整段借入连续真实画面 > 画中画补丁 > 静帧定格**（详见方法论）。
4. 视觉规范：Noto Sans SC 700/800/900 黑体（禁宋体）、字幕 30px 关键词红、页边注释只放空白区不挡讲解区、底部进度条。
5. 叠加层（字幕/章节签/进度条）若放在 `<Sequence from={INTRO}>` 内部，`useCurrentFrame()` 已是相对帧，**不要再减 INTRO**，否则整体晚 N 秒。

### 第 4 步：渲染与混音

1. 用 `env_check.py` 输出的 `render_cmd`（自动带本机浏览器路径）：
   ```
   npx remotion render Clip out/clip_vX.mp4 --browser-executable="<自动探测>" --gl=angle --concurrency=6 --crf=12 --codec=h264
   ```
   长渲染放后台；完成后先解码校验（`ffmpeg -v error -i out/xxx.mp4 -f null -` 输出为空才算无损）。
2. **长渲染若在固定某一帧反复失败**（典型报错 `Failed to fetch .../xxx.mp4?time=`）：素材本身没坏，是长时批量渲染的资源问题。改用分块渲染再无损拼接：
   ```
   npx remotion render Clip out/p0.mp4 --frames=0-699   （依次 700 帧一块）
   ffmpeg -f concat -safe 0 -i list.txt -c copy all.mp4
   ```
3. 混音交付：`python scripts/mix_audio.py --video out/clip_vX.mp4 --audio vo.wav --out 成片.mp4 --pad-before 3.0 --pad-after 2.4`
   （视频 copy、aac 192k、-shortest、+faststart；loudnorm 可选。）
4. Remotion 合成里的视频默认 muted，渲染结果通常没有音轨——声音要么来自素材自封，要么后期用上面这步混进去。

### 第 5 步：验证与交付

1. 用户要求"确认没问题"才结束，验证三件套：
   - 全片解码零错误；
   - 修复段 `portrait_scan.py` 每 0.5 秒抽帧确认人像/画面全程在位；
   - 片头、接缝、片尾三处抽查音画对齐。
2. 有看图能力时：抽关键帧核对版式（字幕是否溢出、卡片是否居中、注释是否遮挡）。
   没有看图能力时，用可量化的替代：
   - 字幕带：裁底部 90px，统计暗像素行范围，确认文字纵向居中未被切；
   - 画面亮度：抽帧算灰度均值，与源片对比判断有无色偏；
   - 接缝：连抽 4 帧算帧间差，确认无黑帧、无重复帧；
   - 音画对齐：从成片音轨截 3 秒窗口回译，比对同刻字幕（误差 ≤0.3s）。
3. 覆盖桌面固定文件名交付（如 `主题-90秒.mp4`），**不产生备份副本**。

## 资源清单

| 资源 | 用途 |
|---|---|
| `scripts/env_check.py` | 依赖自检，输出可直接粘贴的渲染命令 |
| `scripts/transcribe.py` | 语音转写（faster-whisper / whisper），句级时间戳 + SRT |
| `scripts/analyze_source.py` | 流信息、帧差跳变扫描、静音检测 |
| `scripts/portrait_scan.py` | 人像在位扫描（缺口/补丁/借入段验证） |
| `scripts/mix_audio.py` | 音轨垫片 + 混音封装交付 |
| `scripts/_env.py` | 跨平台 ffmpeg / 浏览器探测（被其他脚本复用） |
| `assets/remotion-template/` | Remotion 4.0.538 工程模板（Hook/EndCard/Subs/Progress/借入段） |
| `references/methodology.md` | 五步工作流详解 + 10 条坑清单（动手前必读） |
| `PROMPT.md` | 单文件版，给不支持 Skill 的对话式智能体 |
| `install.py` | 多智能体一键安装 |

## 交付底线

- 切点帧级确认过；修复段机器验证过；解码零错误；音画对齐抽查过。
- 用户偏好：不产生备份副本、输出 720p（用户明确要求更高时可调）、成片覆盖桌面同名文件。
