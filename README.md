# AudioCatcher 🎵

**AudioCatcher** 是一个基于 Windows Core Audio API (WASAPI) 开发的高级音频捕获工具。它通过系统底层混音引擎环回 (Loopback) 截取音频，实现了真正的“数学级无损”音频数字归档。

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Python](https://img.shields.io/badge/Python-3.10+-yellow.svg)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)

## ✨ 核心特性 (Features)

*   **🎧 数学级 0 损失抓取**: 
    不同于传统的麦克风内录录音软件，AudioCatcher 深入 Windows 音频引擎，截取未被数模转换器 (DAC) 渲染前的纯净 32-bit Float 数字字流。当选择导出为 WAV 时，它完美保留 32 位浮点精度，不产生任何一代编码失真。
*   **🟡 智能待机与全自动捕获**: 
    支持“哨兵模式”。设定录制时长并进入待机后，程序在后台静默监听系统音频通道。一旦侦测到极微弱的声音信号，立刻以毫秒级响应自动开启无损录制。
*   **✏️ 自动前置静音**: 
    可自定义（如 1.0 秒）在导出的音频起始处插入精准空白静音，方便后期对齐和防吞音。
*   **🛠️ 落盘即用重命名**: 
    录制结束后文件瞬间无损落盘，并弹出快捷重命名窗口。
*   **🎨 现代黑金极客 UI**: 
    基于 PyQt6 构建，搭载实时高帧率动态波形渲染和 VU 音量电平表。

## ⚠️ 免责声明 (Disclaimer)

**本项目仅供编程学习、技术研究以及个人的数字归档使用。** 
利用“数字漏洞 (Digital Hole)”截取加密数字音频虽在技术上可行，但使用者有义务遵守当地法律及相关平台的数字版权管理 (DRM) 条款。**严禁将此工具用于任何商业盗版、未授权分发或侵犯版权的行为。** 若由此产生任何法律纠纷，均由使用者本人承担，项目作者及贡献者概不负责。

## 🚀 安装与运行 (Installation)

### 环境要求
- Windows 10 / Windows 11
- Python 3.10 或更高版本

### 1. 克隆代码库
```bash
git clone https://github.com/your-username/AudioCatcher.git
cd AudioCatcher
```

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 直接运行
```bash
python main.py
```

### 4. 编译独立的可执行文件 (.exe)
项目内置了 PyInstaller 打包脚本，运行以下命令即可生成免 Python 环境的独立运行包：
```bash
python build_exe.py
```
构建完成后，程序将存放在 `dist/AudioCatcher/AudioCatcher.exe`。

## ⚙️ 进阶使用建议 (Tips)

如果你追求“原汁原味”的数字克隆，请确保 Windows 的混音器设置与你的音源一致或接近：
1. 按 `Win + R` 键，输入 `mmsys.cpl`。
2. 双击默认播放设备 -> `高级` 选项卡。
3. 如果你想抓取 CD 级无损音乐，建议将默认格式设为 `24位, 44100 Hz`；如果抓取高清视频音频，建议设为 `24位, 48000 Hz`。这可以避免 Windows 引擎进行额外的强制重采样 (SRC)。
4. 导出时务必选择 **WAV** 格式，以保留 32-bit Float 精度。

## 📄 开源协议 (License)

本项目采用 [MIT License](LICENSE) 开源协议。欢迎 Fork 和 PR！
