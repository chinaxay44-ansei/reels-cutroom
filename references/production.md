# 制作与交付

## 工作区与时钟

脚本在 job.json 所在目录运行，`$S` 从任务单的 scripts 字段取得。`python -B "$S/gate.py" -- python -u render.py` 会把共享依赖和工具目录放入 PYTHONPATH，临时文件写入本条 tmp。不要在已持锁的程序里再次申请锁。轻量导入、精听与单帧测试可用 `--light --`。长解码、整段音频合成、预览编码、正式渲染、逐帧扫描走同一队列，尽量分开提交各阶段，让其他会话有机会进入。锁只用于计算，等模型回复或做分镜时不要占锁。

`listen/probe.json` 保存原始流信息。核对起始 PTS、旋转、色彩空间、分辨率、帧率、音轨长度。有 1082 宽、1934 高和 44.1 kHz 的实际来片，不能按上一条的尺寸读管道。工具使用 25 fps 工作时钟和 48 kHz，每帧 1920 个音频采样。非 25 fps 源片把时间映射到 25 fps 工作帧后，在 cut.json 写 `edit_rate: 25`。可变帧率、动态范围或起点不一致时按真实 PTS 先处理。音频短一点可在确认结束后补静音，不要丢最后一个字。

```python
from editkit import Edit, write_mix
e = Edit.from_gaps(total, gaps, tail=0)
cues = e.cues(source_lines)
voice = e.voice(fade_ms=7, soften=soften)
write_mix("mix.wav", mix)
e.encode(job["source"], "mix.wav", draw, dest="master.mp4", lang="heb")
```

上面是接口关系。total 是工作时钟总帧，gaps 是经复听确认的原片秒数区间，source_lines 是原片起始秒数与字幕文本对，soften 是成片上要压低的非语音区间 `(起秒,止秒,降低dB)`。显式保留帧时用 `Edit([[a,b],...],tail=0)`，左闭右开。用 `e.time(原片秒)` 映射一次，`e.frames[n]` 反查。尾帧如延长，应安排独立动作与声音收束，不要定格张嘴的讲者。

## 可选合成工具

按内容设计本条的 `draw(n,src_index,rgb)` 和原声混音 mix。回调接收成片帧号、源工作帧号和只读 RGB 数组，返回 1920×1080×3 的 uint8 数组、同尺寸 RGB PIL 图或 RGB 字节。只保留当前帧。若自行实现渲染，同样导出 1080×1920、方形像素、25 fps、H.264 High 4.1、yuv420p、Rec.709、faststart 和 AAC 48 kHz。首版可先用若干单帧检查排版和景深。

- `layers.Stage()` 提供隐藏 OpenGL 画布。每帧 `s.begin(n)`，用 `s.live(rgb)` 重写纹理，`s.cover(tex)` 满幅或 `s.draw(tex,x,y,w=...,r=...,ry=...,rx=...)` 透视摆放。`s.get(key,make_image)` 缓存图片，`s.discard(key)` 释放过场素材。可用 shade、crop、curl、wipe、sh 控制投影、裁切、纸弯曲、擦镜和扫光。单帧切换、镜头运动、材质和特效由你设计。调色完成执行 `s.post()`，再画主字幕和最后一层常驻提示，返回 `s.finish()`。最终在 finally 中 `s.dispose()`。没有 OpenGL 时可直接通过 Pillow 或 OpenCV 生成 RGB。
- 全屏真人镜头保留 `s.begin(n)` 默认的零暗化强度（`s.low[2]` 为 0），不用其他图层压黑下半幅。字幕按背景选字色，需要时只给字形加细描边或轻微贴字阴影。插镜仍可按内容独立用光。
- 素材满幅时先铺背景，再叠加本条口播的实时抠像，最后画字幕和固定提示。按 `e.frames[n]` 对应的源帧取人像和遮罩，剪掉气口后仍与原声同步。逐帧更新或跟踪遮罩，头部转动、手势跨过身体或持麦位置变化时重新贴合。按比例缩放人物和遮罩，边缘轻微羽化，必要时沿遮罩外缘加细描边。背景切换独立于人物图层，避免露出空背景或头像跟着重新弹入。
- 阿拉伯语私信提示默认用 **اكتبوا «PDF» بالخاص ليصلكم الملف**，明确要求观众私信输入 PDF。任务单指定文案时以任务单为准。
- `lettering.line(text,font_path,size,direction="rtl",max_width=880)` 返回透明位图，缺字会报出字符。用 `lettering.ltr("PDF")` 包裹混合文字里的拉丁片段。时间表保存普通文本。1080 宽时 PDF 提示可从 29 px 试排，按语言和字形留足可读性。设 `bg=None`，选全片都清楚的安全角落，预先算好唯一的 `cta_box`。所有帧在调色、转场、缩放和字幕之后按同一坐标合成，避开平台按钮。背景变化时优先调整局部构图或字形对比度。
- `soundkit` 提供 note、hit、snap、hat、noise、fil、peakfilter、room 和 limit。可用 `bed=np.zeros((e.N*1920,2),np.float32)`、`put(bed,t,note(60,.6),-29)` 构建专属节拍，再混入 `voice[:,None]`。原声优先，可针对实际底噪做低切、去齿音与轻压缩。试听剪口、强音和结尾。编码后可从约 −15 LUFS、真峰值不高于 −1 dBTP 起调，按实际内容决定。单独保留对白和音效便于微调。

## 验收

在工作目录保存带时间的字幕表和 `cut.json`。下例只展示字段关系，文件路径和秒数换成本条数据。

```json
{
  "source": "D:/项目/原片.mp4",
  "output": "master.mp4",
  "topic_zh": "转仓前核查",
  "style_zh": "两个账户之间动态转移证券",
  "transcript": "cues.json",
  "keep_src_frames": [[5,95],[104,194]],
  "edit_rate": 25,
  "face_intervals": [[0,7.2]],
  "small_pip_intervals": [[2.0,6.0]],
  "small_pip_positions": [[720,510]],
  "cta": "שלחו לי PDF בפרטי וקבלו את הקובץ",
  "cta_box": [70,1510,555,1564],
  "ref_sec": 0.52,
  "patch_sec": 0.72,
  "patch_box": [318,408,772,814],
  "checks_s": [0.56,1.44,2.5,3.83,5.42,6.93],
  "notes": "记录影响听感或含义的重要处理"
}
```

- output 是该目录内的待检 MP4，source 与任务单一致。face_intervals 是成片上真人可见的秒数区间，重叠只计一次。cta_box 框住稳定的整句提示，patch_box 可选，取 patch_sec 上眼睛和鼻梁的真实细节。两个框均为原输出像素 `[左,上,右,下]`。checks_s 放全部字幕中点及过场附近的时间。程序会补首尾。
- 从实际合成时间轴记录小头像，排除全屏和下半幅大抠像。`small_pip_intervals` 按成片顺序填写左闭右开的秒数区间，连续换背景合为一段。`small_pip_positions` 逐段填写实际中心点 `[x,y]`，单位为成片像素，以左上角为原点。没有小头像时两项均填 `[]`。
- `check_export.py` 合并首尾相接的区间，按记录计算连续时长。25 fps 时每段至少 75 帧，通常 75–125 帧。短于 3 秒、区间异常或提供的坐标越界、数量不符会进入 `review`。超过 5 秒仅列入 `picture.small_pip.over_5s`，方便判断是否需要收短。旧任务可缺少位置或两项均缺。此检查只核对时间轴和坐标，无法判断抠像质量与遮挡。
- 核对字幕连续、数字与句意。逐帧字形比对能提示缺失和遮盖，无法判断字义。小字遇到复杂背景可能误报，可记录每帧实际绘制框，验证所有坐标相同，再对原尺寸字形边缘逐帧比对。脸部小块匹配只适合同一景别，角落头像另按可辨识的动态区间核算。
- 通常抽查开头、字幕最挤处、气口前后的动作和结尾，复听压缩后的音轨。用户免回看时跳过人工回放，用时间轴、坐标记录和自动检查验收。疑点须有证据才能标为已解决，不写未实际执行的复查。
- `check_export.py` 验证画幅、色彩、容器、逐帧解码、亮度、提示、时长、保留片段人声互相关和响度。review 中有问题先修正并重查。仅确认属于合理变化时才在 publish 加 `--review-note` 记录实际复查。已按有限范围 BT.709 转码的 H.264 仅缺标签时，可用 `tag709.py master.mp4 tagged.mp4` 无损重封并验证数据一致，改 cut.json 指向新文件再验收。不可借此代替真正的色彩转换。
- 交付前确定本条所有会话内检查完成，按下列命令执行。publish 只落到本地指定路径，文件摘要和源片不一致时先排查。已交付文件复核时用 done.json 和另一个 `--out` 目录，避免覆盖原始验收记录。

```powershell
python -B "$S/gate.py" -- python "$S/check_export.py" cut.json --strict
python -B "$S/batch.py" publish job.json
```
