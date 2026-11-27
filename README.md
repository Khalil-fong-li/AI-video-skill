# video-clip-cut · 讲座/录屏视频精剪切片

把长讲座、课程录屏、分享会录像剪成 1–3 分钟的高吸引力切片：片头钩子、章节小签、字幕、进度条、片尾卡，交付前做机器验证。

这是一个 **Agent Skill**（开放 SKILL.md 规范），主流智能体都能加载同一份内容，不需要为每家改一版。

---

## 一、安装

直接从 GitHub 拉取：

```bash
git clone https://github.com/Khalil-fong-li/AI-video-skill.git video-clip-cut
cd video-clip-cut
python install.py            # 自动装到本机所有检测到的智能体
```

也可以下载仓库 ZIP 解压后，任选一种：

```bash
python install.py            # 自动装到本机所有检测到的智能体
python install.py --list     # 只探测，看看会装到哪
python install.py --project .   # 额外装进当前仓库的 .agents/skills（团队共享）
```

不想用命令行：Windows 双击 `install.bat`，macOS/Linux 执行 `bash install.sh`（两者内部也是调 `install.py`；没有 Python 时回退到共享目录）。

**装到哪些位置**（只会装进本机已存在的目录，一个都没有时用共享目录）：

| 智能体 | 目录 |
|---|---|
| WorkBuddy | `~/.workbuddy/skills` |
| Codex | `~/.codex/skills` |
| Claude Code | `~/.claude/skills` |
| CodeBuddy | `~/.codebuddy/skills` |
| Cursor | `~/.cursor/skills` |
| Gemini CLI / Antigravity | `~/.gemini/skills`、`~/.gemini/config/skills` |
| OpenCode | `~/.config/opencode/skills` |
| GitHub Copilot | `~/.copilot/skills` |
| Trae / Kiro / Qoder / 灵码 / Kimi / Qwen / Warp / Amp / Goose / Crush / Droid / Cline / Vibe | 各自 `~/.<name>/skills` |
| 共享（Codex、OpenCode、Gemini、Zed、Copilot 共读） | `~/.agents/skills` |

手动装也行：把整个 `video-clip-cut` 文件夹放进上表任一目录，目录名保持 `video-clip-cut`、文件名保持 `SKILL.md`（大小写敏感）。

装完 **重启会话**，技能在启动时加载一次。

**如果对方用的是网页版对话智能体**（ChatGPT / 豆包 / Kimi 网页等，不支持 Skill）：把 `PROMPT.md` 的全文贴进去，等价于手工加载本技能。

---

## 二、怎么触发

自然语言即可：

- 「这段讲座剪个一两分钟的切片」
- 「剪得吸引人一点，加片头片尾」
- 「人像中途没了，修一下」
- 「画质调高一点，按这个高清源剪」

也可显式调用：`/video-clip-cut`（WorkBuddy、Claude Code）、`@video-clip-cut`（Codex）。

---

## 三、依赖与自检

| 依赖 | 用途 | 必需 |
|---|---|---|
| ffmpeg | 探针、切段、混音、抽帧 | 必需 |
| Node.js 18+ | Remotion 渲染 | 必需 |
| Python 3.9+ | 分析/转写/混音脚本（标准库 + numpy） | 必需 |
| Chrome / Edge | Remotion 渲染浏览器 | 必需（脚本自动探测 Win/mac/Linux 常见路径） |
| faster-whisper | 无内置转写时生成字幕时间轴 | 可选 |

装完先跑：

```bash
python scripts/env_check.py
```

一次报出哪些齐了、哪些缺、怎么补，并直接给出本机可用的渲染命令（含浏览器路径）。

---

## 四、脚本

| 脚本 | 作用 |
|---|---|
| `scripts/env_check.py` | 依赖自检 + 生成渲染命令 |
| `scripts/transcribe.py` | 语音转写，输出句级时间戳与 SRT（支持 `--offset` 校正切片偏移） |
| `scripts/analyze_source.py` | 流信息 / 帧差跳变（1 帧精度）/ 静音停顿 |
| `scripts/portrait_scan.py` | 肤色人像在位扫描（验证缺口、补丁、借入段） |
| `scripts/mix_audio.py` | 垫静音 + loudnorm + aac + faststart 混音 |
| `scripts/_env.py` | 跨平台 ffmpeg / 浏览器探测（公共模块） |

---

## 五、已知限制

1. **字幕时间轴**：技能不含内置语音识别。宿主有转写能力就直接用；没有就跑 `transcribe.py`（需 `pip install faster-whisper`）。完全没有 ASR 时，只能靠 `silencedetect` 停顿表人工断句，精度会差一档。
2. **审美判断**：脚本只能给量化结论（亮度、肤色占比、帧间差、时长、解码错误）。"版式好不好看、字幕有没有溢出"需要宿主有看图能力，否则请人工过关键帧——`SKILL.md` 第 5 步列了无看图能力时的替代量化检查。
3. **长渲染**：个别素材在长时批量渲染时会卡在固定帧（拉取本地视频失败）。改用分块渲染（`--frames=0-699` 之类）再 `-c copy` 拼接，命令见 `SKILL.md` 第 4 步。
4. **平台**：ffmpeg 与浏览器路径自动探测覆盖 Windows / macOS / Linux；也可以用环境变量 `FFMPEG_BIN`、`REMOTION_BROWSER` 指定。

---

## 六、目录结构

```
video-clip-cut/
├── SKILL.md                      五步工作流（体检规划 → 切点+预处理 → 工程 → 渲染混音 → 验证交付）
├── PROMPT.md                     单文件版，给不支持 Skill 的对话式智能体
├── README.md                     本文件
├── install.py / .bat / .sh       多智能体一键安装
├── scripts/                      五个脚本 + 公共模块
├── assets/remotion-template/     Remotion 4.0.538 最小工程
└── references/methodology.md     10 条真实踩坑清单
```
