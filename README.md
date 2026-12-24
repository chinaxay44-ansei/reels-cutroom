# Reels Cutroom

一款用于批量剪辑真人口播的 Codex Skill。每条视频按原声和内容单独设计镜头、字幕与声音，输出 1080 × 1920 的原语言竖屏 MP4。

## 在 Codex 中使用

打开原片所在的目录，按需要指定制作数量和并发数。

> 用 $reels-cutroom 只剪接下来的 6 条。开 6 个独立会话，使用 GPT-6.3 Astra 高思考。共用依赖和渲染队列，保留原声，逐条独立设计，完成后停下。

也可以只剪一条，或在内存有限的机器上分批制作。

> 用 $reels-cutroom 把剩下的全部剪完，8 个独立会话滚动并发。沿用试片的透明底实物动画，按每条口播穿插相机直出质感的现场画面。

> 用 $reels-cutroom 剪接下来的 6 条，同时只开 2 个会话。每完成一条就补一条。字幕和常驻的 PDF 提示都用口播语言。

## 讲者画中画

默认沿用[第四版构图](references/editorial.md#动态抠像与景别节奏)。实拍感图片或视频铺满背景时，讲者以原片同步抠像持续出镜。说明场景时可让半身占下半幅，展示细节时改用小头像。先修轮廓，按需要加轻描边。

小头像每段至少 3 秒，以 3–5 秒为主。连续演示可以换背景、保持头像稳定，避免频繁切回全屏。批量制作时，`batch.py plan` 为不同视频轮换建议位置 `pip_region`，可通过 `--brief` 或 `--lanes` 指定构图。

## 安装

以下为 Windows PowerShell 首次安装示例。需要 Git、GitHub CLI、Python 和可从终端调用的 FFmpeg、ffprobe。建议使用 Python 3.12 或更新版本。

```powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skill = Join-Path $homeDir 'skills/reels-cutroom'
gh repo clone chinaxay44-ansei/reels-cutroom "$skill"
python -m pip install -r "$skill/requirements.txt"
ffmpeg -version
ffprobe -version
python -c "from PIL import features; print('RAQM', features.check('raqm'))"
```

希伯来语和阿拉伯语排版需要支持对应字形的字体，且上面的 RAQM 检查应返回 `True`。使用可选的 OpenGL 合成工具时另装 `moderngl` 和 `glfw`。

## 只预览选片

在同一 PowerShell 窗口中进入原片目录，运行下面的命令。它只列出候选原片和输出路径，不会创建任务或开始剪辑。

```powershell
$plan = python -B "$skill/scripts/batch.py" plan . --limit 6 --parallel 2 --lang he | ConvertFrom-Json
$plan.jobs | Format-Table source,output
```

| 选项 | 用途 |
| --- | --- |
| `--limit 6` | 总共选 6 条。失败时重试原任务，避免多剪下一条。 |
| `--parallel 2` | 同时在办的任务最多 2 条。长时间渲染仍按顺序执行。 |
| `--lang he` | 希伯来语提示。阿拉伯语用 `ar`，语言待定用 `auto`。 |
| `--cta` | 指定需要从首帧保留到末帧的提示语。 |
| `--lib` | 指向本机已有的共享 Python 依赖目录。 |
| `--commit batch-02` | 写入批次清单。使用同一批次名可恢复已有清单。 |

批中收到新意见时，`batch.py refine <batch.json> --append "反馈内容"` 只给待领取任务追加说明，保留原有创意和已启动的任务。具体用法见[选片与并发](references/dispatch.md)。

## 工作方式

模型直接听音频、看画面，完成原语言听写、分镜设计和成片复核。所用客户端需要支持图像和音频输入。独立会话和模型选择取决于账号与客户端提供的能力。

Python 脚本负责选片、分段、控制渲染负载、合成和验收。每条任务有独立的本地工作目录。成片保留至少 30% 清晰动态的真人画面。交付前核对字幕、口型、音量、色彩和全程常驻提示。工作区保存在原片目录的 `.reels-work` 下。

[Skill 入口](SKILL.md) · [选片与并发](references/dispatch.md) · [听写与创意](references/editorial.md) · [制作与验收](references/production.md)
