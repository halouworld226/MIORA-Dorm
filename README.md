# MIORA Dorm · 3D 虚拟室友

华南理工大学《元宇宙导论与实践》课程项目 · Windows x64 · v2.0.0

> **源码新增：[奶娃 V3 和摄像头互动安装指南](naiwa/README.md)**。此扩展基于 v2.0.0 的 voice-updated 压缩包，使用独立端口 4174。下文是未安装扩展时的原版说明。

在根据宿舍照片搭建的四人间里，玩家可以沿过道走动，靠近进门左手边的室友灭霸，与他进行文字或语音交流。场景将玩家与角色的距离用于控制语音通话，并保留 MIORA 的聊天、设置和原角色入口。

## 第一次运行

1. 从 [GitHub Releases](https://github.com/halouworld226/MIORA-Dorm/releases/tag/v2.0.0) 下载 **MIORA-Dorm-v2-Windows-x64.zip**。如果拿到的是上传包，直接使用其中的同名压缩包。GitHub 自动生成的 Source code 只含开发文件。
2. 在 Windows 10 或 11 x64 上完整解压，关闭其他 MIORA 实例。双击解压目录里的 **MIORA/Start-MIORA.cmd**，运行期间保留终端窗口。
3. 在 Edge 或 Chrome 打开 [宿舍](http://127.0.0.1:4173/)。若浏览器拦截自动播放，点击「问候」即可听到「你好，我是你的室友灭霸。」
4. 在「设置」中分别配置对话模型、语音识别和语音合成。使用自己的服务商账号和 API Key。场景浏览和本地问候无需云端密钥。云端服务可能计费。
5. 要结束程序，在启动窗口按 Ctrl+C。下次仍从同一个启动脚本进入。

> 自动互动默认开启。靠近室友时应用会尝试发起语音通话，浏览器可能请求麦克风权限。启用云端语音后，语音和文本可能发送给所选服务商。只体验场景时，可先关闭「自动互动」。

## 体验路径

| 操作 | 效果 |
| --- | --- |
| 点击场景，按 WASD 或滚动滚轮 | 移动。聊天框获得焦点时，先点击场景 |
| 按住鼠标拖动 | 环视床位、书桌、储物柜和过道 |
| 数字 1–5 | 依次切换过道、书桌、回望、俯瞰、室友视角 |
| 回望 / 关灯 | 查看后墙的华工吉祥物，切换室内照明 |
| 收起聊天 / 展开聊天 | 切换漫游与对话布局 |
| [原角色模式](http://127.0.0.1:4173/?classic) | 回到原有的角色界面 |

室友保持坐姿，随玩家位置转向。距离小于 1.24 米时尝试开启通话，大于 1.85 米时结束本次自动通话。两个距离阈值可以减少在边界来回走动造成的反复接通。手动拨打的通话由用户结束。

空闲两分钟后触发第一条本地提醒，此后每隔至少五分钟再提醒一次，每次页面加载最多三次。开场白和提醒使用本地录音，在线回答使用所配置的语音服务，两者音色可能不同。

## 代码和资源

这个仓库维护 3D 宿舍与 MIORA 的集成代码。组员提供的 MIORA Windows 构建程序随 Release 提供，其上游完整源码未包含在这里。

| 文件 | 用途 |
| --- | --- |
| MIORA-Dorm.html / MIORA-Dorm.glb | 可单独打开的基础宿舍场景和通用 3D 导出模型 |
| readmodel.py、bake.py、blink.py | 读取 Blender 角色，生成坐姿、贴图和眨眼数据 |
| actor.txt、make_room.py、merge.py | 角色渲染、宿舍场景生成和 MIORA 集成 |
| bridge.js | 将 3D 画面嵌入应用，连接聊天界面和音频信号 |
| roommate.js | 问候、距离检测、通话状态、闲时提醒和角色设定 |
| phrases.ps1 | 使用本机 Windows 中文语音生成四条语音素材 |
| verify.cjs | 使用模拟时钟和通话对象验证交互逻辑 |

### 本地开发

只修改交互时，编辑 bridge.js 或 roommate.js，复制到解压后的 MIORA/web/assets/dorm3d/，重启程序并强制刷新页面。建议在副本上改动。当前代码依赖该版本的前端模块名称和页面结构，升级 MIORA 后需要重新检查。

在源码目录使用 Node.js 运行模拟测试，无需安装 npm 依赖。

```sh
node verify.cjs
```

完整重建角色需自行取得 realcgi12 的 [角色模型](https://www.cgtrader.com/items/5412831)，将 ThanosIW_Rig_V_T.blend 放到当前用户的 Downloads 目录。在独立的 Python 3.11 环境中，从源码目录依次运行以下命令。

```powershell
python -m pip install bpy==4.3.0 numpy==1.26.4 Pillow
python bake.py
python blink.py
python make_room.py
```

将本目录的 WebP 墙贴以及完整包 MIORA/web/assets/dorm3d/ 下的 line0.wav 至 line3.wav 复制到上一级的 room-local 文件夹。使用与项目配套的 MIORA 构建副本，明确传入其 web 路径，例如：

```powershell
python merge.py "D:\MIORA\web"
```

## 验证范围与排错

- 已检查场景加载、转向、墙贴、问候播放及互动开关。距离通话、手动通话保护和闲时提醒通过模拟测试。真实麦克风、云端语音和嘴型联动仍需在目标设备实测。手势与场景的联动尚未合入。
- 页面显示旧角色时，确认地址中没有 ?classic，然后按 Ctrl+F5。仍无变化时检查端口 4173 是否由旧版程序占用。
- 能听到问候却无法对话时，先测试文字模型，再检查麦克风权限、语音识别和合成配置。本地问候不经过云端。

## 素材与协作

角色源自 realcgi12 的 Thanos from Avengers Infinity War（CGTrader 5412831），墙贴由小组提供。AIRI、Live2D、FFmpeg 等声明见 Windows 包的 licenses 目录。仓库用于小组内部协作，分享前请核对第三方素材的授权范围。请勿提交 data 目录、密钥、个人配置或聊天记录。

Windows 压缩包 SHA-256

```text
35d11c59bd27b9534190d2874630f184f874d9ff5c814c610d55d35e98c7f900
```
