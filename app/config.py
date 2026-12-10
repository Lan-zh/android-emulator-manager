# -*- coding: utf-8 -*-
"""路径与常量配置"""
import os
import sys


def get_base_dir():
    """软件根目录：打包后为 exe 所在目录，开发时为项目根目录"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


BASE_DIR = get_base_dir()

# 模拟器引擎目录（与 exe 同级的 engine 文件夹）
ENGINE_DIR = os.path.join(BASE_DIR, 'engine')
SDK_DIR = os.path.join(ENGINE_DIR, 'sdk')
JRE_DIR = os.path.join(ENGINE_DIR, 'jre')

# 引擎可执行文件
EMULATOR = os.path.join(SDK_DIR, 'emulator', 'emulator.exe')
ADB = os.path.join(SDK_DIR, 'platform-tools', 'adb.exe')
AVDMANAGER = os.path.join(SDK_DIR, 'cmdline-tools', 'latest', 'bin', 'avdmanager.bat')
MKSDCARD = os.path.join(SDK_DIR, 'emulator', 'mksdcard.exe')

# AVD 实例存放目录（全部收在软件自己的目录内，删除软件即清理干净）
AVD_HOME = os.path.join(BASE_DIR, 'avd')

# 数据目录（实例注册表）
DATA_DIR = os.path.join(BASE_DIR, 'data')
REGISTRY_FILE = os.path.join(DATA_DIR, 'instances.json')

# 安卓版本 -> 系统镜像映射
ANDROID_VERSIONS = {
    '17.0': {
        'display': 'Android 17.0（Canary 预览）',
        'image': 'system-images;android-canary-20261104;google_apis_ps16k;x86_64',
    },
    '12': {
        'display': 'Android 12',
        'image': 'system-images;android-31;google_apis;x86_64',
    },
}

# 新建实例的参数范围
RAM_MIN_MB = 2048
RAM_MAX_MB = 16384
RAM_DEFAULT_MB = 4096
STORAGE_MIN_GB = 1
STORAGE_MAX_GB = 2
STORAGE_DEFAULT_GB = 2
