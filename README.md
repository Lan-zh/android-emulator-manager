# 安卓模拟器管理器

Windows 桌面软件，管理基于 Google Android Emulator 的安卓模拟器实例。支持新建 / 启动 / 停止 / 删除实例，创建时可选择安卓版本并设置运存与存储。

## 功能特性

- **双版本支持**：Android 17.0（Canary 预览版）与 Android 12（正式稳定版）
- **新建实例**：自定义名称、选择安卓版本、设置运存（2~16 GB）与存储（1~2 GB）
- **一键启动 / 停止**：模拟器以独立进程运行，关闭管理器不影响其存活
- **实例删除**：带二次确认，删除时一并清理虚拟磁盘与配置
- **状态轮询**：每 2 秒自动刷新实例运行状态
- **配置持久化**：实例注册表 JSON 存储，重启软件后实例列表不丢失

## 环境依赖

| 依赖 | 版本要求 | 说明 |
|---|---|---|
| 操作系统 | Windows 10/11（64 位） | 需开启 CPU 虚拟化（BIOS 中的 VT-x / AMD-V） |
| Python | 3.10+（仅源码运行时需要） | 打包后的 exe 无需 Python |
| PySide6 | 6.x | Qt 图形界面框架 |
| Android SDK | 由 `engine/` 目录自带 | 含 emulator、platform-tools、cmdline-tools |
| JRE | 21（Temurin，仅 SDK 管理工具用） | 由 `engine/jre/` 目录自带 |

> **打包后的 exe 用户无需安装任何环境**，双击即可运行。

## 快速开始（使用打包好的 exe）

### 1. 下载

从 GitHub Releases 下载 `安卓模拟器管理器.exe` 和 `engine.zip`（或整个 `dist/` 目录）。

### 2. 解压

将 `安卓模拟器管理器.exe` 与 `engine/` 文件夹放在**同一目录**下：

```
任意目录/
├── 安卓模拟器管理器.exe
└── engine/
    ├── jre/          ← Java 运行时（仅 SDK 工具用）
    └── sdk/
        ├── emulator/         ← 模拟器核心
        ├── platform-tools/   ← adb 工具
        ├── cmdline-tools/   ← avdmanager / sdkmanager
        ├── platforms/       ← 平台包
        └── system-images/   ← 系统镜像（安卓 12 + 17）
```

> `engine/` 目录不可删除、不可移动，软件运行依赖它。

### 3. 运行

双击 `安卓模拟器管理器.exe`，出现主界面：

- 顶部「新建实例」按钮 → 弹出向导
- 实例列表显示：名称、安卓版本、运存、存储、运行状态
- 每行操作按钮：启动 / 停止 / 删除

### 4. 效果验证

1. 点「新建实例」→ 名称填 `test12`，版本选 `Android 12`，运存 `4096 MB`，存储 `2 GB` → 点「创建」
   - 预期：约 2 秒后创建成功，列表出现新行
2. 点该行的「启动」
   - 预期：弹出模拟器窗口，约 20 秒后进入安卓桌面
3. 点「停止」
   - 预期：模拟器窗口关闭，状态变为「未运行」
4. 点「删除」→ 确认
   - 预期：实例从列表消失，磁盘上对应目录被清理

## 从源码运行（开发者）

### 1. 克隆仓库

```bash
git clone https://github.com/<your-username>/android-emulator-manager.git
cd android-emulator-manager
```

### 2. 安装 Python 依赖

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install PySide6
```

### 3. 准备引擎目录

软件运行需要 `engine/` 目录（含 Android SDK、JRE、系统镜像）。有两种方式：

**方式 A：手动下载（推荐离线场景）**

从 Google 官方下载以下组件，放入 `engine/` 目录：

```bash
# 1) 下载 cmdline-tools
#    https://developer.android.com/studio#command-line-tools-only
#    解压后放到 engine/sdk/cmdline-tools/latest/

# 2) 用 sdkmanager 安装其余组件
set JAVA_HOME=engine\jre
engine\sdk\cmdline-tools\latest\bin\sdkmanager.bat --sdk_root=engine\sdk ^
  "platform-tools" "emulator" ^
  "platforms;android-31" "platforms;android-36" ^
  "system-images;android-31;google_apis;x86_64" ^
  "system-images;android-canary-20261104;google_apis_ps16k;x86_64"

# 3) 下载 JRE（Temurin 21）
#    https://adoptium.net/ → 下载 JRE 21 zip → 解压到 engine/jre/
```

**方式 B：运行安装脚本**

```bash
python setup_engine.py
```

脚本会自动下载 cmdline-tools、JRE，并用 sdkmanager 安装所有组件（约 4 GB，需联网）。

### 4. 启动软件

```bash
cd app
python main.py
```

## 打包为 exe

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "安卓模拟器管理器" app/main.py
# 将 engine/ 复制到 dist/ 目录
```

## 项目结构

```
安卓模拟器管理器/
├── app/                      ← 应用源码
│   ├── config.py             ← 路径与常量配置
│   ├── engine_core.py        ← 核心引擎（实例 CRUD、进程管理）
│   ├── gui.py                ← PySide6 图形界面
│   └── main.py               ← 入口
├── engine/                   ← 模拟器引擎（打包时随 exe 分发）
│   ├── jre/                  ← Java 运行时
│   └── sdk/
│       ├── emulator/         ← 模拟器核心
│       ├── platform-tools/   ← adb
│       ├── cmdline-tools/   ← avdmanager / sdkmanager
│       ├── platforms/       ← 平台包
│       └── system-images/   ← 系统镜像
├── avd/                      ← AVD 实例目录（运行时生成）
├── data/                     ← 实例注册表（运行时生成）
├── dist/                     ← 打包输出
└── .gitignore
```

## 架构说明

```
┌──────────────────────────────────┐
│         gui.py (PySide6)         │
│  实例列表 / 新建向导 / 操作按钮   │
├──────────────────────────────────┤
│      engine_core.py (核心)       │
│  注册表读写 / 实例 CRUD / 进程管理 │
├──────────────────────────────────┤
│    Android Emulator (引擎层)     │
│  emulator.exe / avdmanager /    │
│  adb / system-images            │
└──────────────────────────────────┘
```

- **gui.py** 负责界面展示与用户交互，调用 engine_core 的方法
- **engine_core.py** 封装所有模拟器操作：创建 AVD、改写 config.ini、启停进程
- **config.py** 集中管理路径常量与版本映射，打包后自动适配 exe 所在目录

### 实例创建流程

1. 校验参数（名称合法性、版本支持、运存/存储范围）
2. 调用 `avdmanager create avd` 创建虚拟设备
3. 改写 `config.ini` 中的 `hw.ramSize` 为用户指定值
4. 写入注册表 `data/instances.json`

### 实例启动流程

1. 检查引擎路径与进程状态
2. 以独立子进程启动 `emulator.exe -avd <name> -partition-size <N>`
3. 记录 PID 到注册表，2 秒轮询检测进程存活

## 已知限制

| 限制 | 原因 | 影响 |
|---|---|---|
| Android 17.0 为 Canary 预览版 | 官方尚未发布 Android 17 正式版 | 功能可能不稳定，仅供测试 |
| 存储上限 2 GB | 模拟器 `-partition-size` 参数硬限制 2047 MB | /data 分区最大 2 GB |
| 仅支持 x86_64 架构 | 系统镜像为 Intel x86_64 | ARM 应用需额外配置 |
| Windows 专属 | 引擎为 Windows 版 emulator | 暂不支持 macOS / Linux |

## 常见问题

### 创建实例失败：AVD not created

**原因**：`platforms` 平台包缺失，avdmanager 找不到平台文件。

**解决**：确保 `engine/sdk/platforms/android-31/` 和 `android-36/` 目录存在且含 `android.jar`。

### 模拟器启动后黑屏 / 卡住

**原因**：CPU 虚拟化未开启。

**解决**：进入 BIOS，开启 Intel VT-x 或 AMD-V。

### 启动报错：partition-size must be between 10MB and 2047MB

**原因**：存储设置超过 2047 MB 上限。

**解决**：软件已自动限制为 2047 MB，若仍报错请检查 config 中 `STORAGE_MAX_GB` 是否被改为超过 2。

## 许可证

本项目使用 Google Android Emulator 引擎，受其许可证约束。应用代码可自由使用。
