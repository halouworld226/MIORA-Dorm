# 宿舍视觉互动 · 本机演示

安装后双击本目录的 `start.cmd`，可将它的快捷方式放到桌面。地址 http://127.0.0.1:4174/ ，默认显示奶娃 V3，不必再导入。第一次可选择「稍后设置 / Set up later」。保留启动窗口，Ctrl+C 退出。重复双击会打开已运行的实例。不要同时用 Release 的 Start-MIORA.cmd 启动这一份。

本版沿用 Release 的独立设置目录 Dorm-v2/MIORA/data，浏览器记录也按新端口隔离。旧版 4173、原有模型及配置不变，未复制密钥。不公开分发角色资产、数据或录音。

## 演示顺序

1. 先点「问候」确认音频，按 5 回到室友视角。WASD 移动，拖动环视。「切换到灭霸」会重新载入页面，请先结束通话。另有「原角色」入口。
2. 点「视觉互动 → 开启摄像头」。这是独立的本地模式，只申请视频，不发图、不存储人脸。等显示识别中，再试微笑、抬眉张嘴、皱眉、点赞、比 V（手指分开并保持约半秒）。挥手时请正对镜头，手指展开，在约一秒内左右来回，举掌不算。画面中的动作不代表心理状态或任何授权。
3. 奶娃用眼睛和嘴部表情回应，原室友用短文字反馈。勾选「挥手时播放本地问候」可试语音和口型，间隔至少 12 秒，不必打开自动通话。关闭面板、切到后台或切换为视频通话时停止本地采集。识别有误差，先检查光线、遮挡及手是否完整入镜。
4. 「自动互动」与摄像头独立，初始关闭。打开后会问候、闲时提醒，靠近时可能申请麦克风并自动通话；远离仅挂断自动拨打的电话。现场无密钥时建议保持关闭。
5. 自由描述物品或连续动作：在设置中配置并启用视觉模型，选择本次会话的视觉和聊天服务；语音通话另需语音识别及合成。点击「视频通话」，展开「视觉观察」。通话画面可能发送到所选服务商并产生费用，不等同于本地模式。默认不主动打断；通话内的「主动互动」另需手动开启，会把动作摘要及近期对话交给聊天模型判断是否回应。
6. 排查时打开「视觉测试 → 开启日志 → 立即观察」，查看触发原因、单帧或四帧、模型、耗时、原始文字及互动结果。手动观察会增加一次模型请求，不直接触发主动回应。内存仅保留最近 50 条文字，关闭日志或结束通话清空；导出的 JSON 需要自行保管。

## 从源码安装（Windows x64）

需要 Python 3.10+、Node.js 22.12+、npm 和 Windows 中文语音 Huihui。无需旧版 MIORA 或本机账户数据。

1. 下载 [v2.0.0](https://github.com/halouworld226/MIORA-Dorm/releases/tag/v2.0.0) 中的 **MIORA-Dorm-v2.0.0-voice-updated.zip**（不是另一个 Windows 包），存放到仓库的上一级，保留 ZIP。完整解压到同级的新目录 `Dorm-v2`，确认有 `Dorm-v2/MIORA/MIORA.exe`。已有安装请先备份，勿覆盖个人数据。
2. 模型不随仓库分发。将获准使用的 `Naiwa-V3.vrm` 放到仓库的 `naiwa/model/`。兼容旧布局：仓库上一级若有 `Naiwa/Naiwa-V3.vrm` 则优先使用它。若需要重建模型，请在有权使用[原始素材](https://github.com/yandnan933-tech/-)的前提下，把匹配的 `naiwa_douyin_three_actions.glb` 放到 `naiwa/model/source/`，在独立环境安装 numpy、scipy、scikit-image 和 fast-simplification，然后运行 `python naiwa/model/waterdrop.py`。脚本会检查源文件哈希。
3. 退出此安装目录的程序，从仓库根目录运行：

```powershell
npm install --prefix naiwa --no-save --no-package-lock --ignore-scripts @mediapipe/tasks-vision@1.0.1
python naiwa/install.py
node naiwa/check.cjs
```

安装器校验 ZIP 与 MediaPipe 运行库，从原始包重建指定的网页文件，不改动旧版应用或 data 目录。缺少的四条本地语音由 Windows 生成，也可事先放入 `Dorm-v2/MIORA/web/assets/dorm3d/naiwa0.wav` 到 `naiwa3.wav`。修改扩展源码后重新运行安装器；不要直接编辑生成文件。

`node naiwa/check.cjs` 测合成关键点及迁移后的视觉会话、主动回应。`node naiwa/verify.cjs` 需 Playwright 和 Chromium，使用模拟设备、隔离存储、禁外网，不调用真实服务。本机全局安装时可先在 PowerShell 设置 $env:NODE_PATH="$env:APPDATA/npm/node_modules"。浏览器测试会拦截外部字体并使用系统字体。
