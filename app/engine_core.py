# -*- coding: utf-8 -*-
"""安卓模拟器实例管理核心引擎

职责：
- 实例注册表的读写（JSON 持久化）
- 通过 avdmanager 新建 / 删除 AVD 实例
- 设置运存（hw.ramSize）与存储（sdcard.img 容量）
- 启动 / 停止模拟器进程
"""
import json
import os
import shutil
import subprocess
import ctypes
import datetime

from config import (SDK_DIR, JRE_DIR, EMULATOR, AVDMANAGER,
                    ANDROID_VERSIONS, DATA_DIR, REGISTRY_FILE, AVD_HOME,
                    RAM_MIN_MB, RAM_MAX_MB, STORAGE_MIN_GB, STORAGE_MAX_GB)


class EngineError(Exception):
    """引擎操作异常"""


# ---------------------------------------------------------------- 环境

def _build_env():
    env = os.environ.copy()
    env['JAVA_HOME'] = JRE_DIR
    env['ANDROID_SDK_ROOT'] = SDK_DIR
    env['ANDROID_HOME'] = SDK_DIR
    env['ANDROID_AVD_HOME'] = AVD_HOME
    return env


def _run(cmd_args, timeout=600):
    """运行命令，返回 (returncode, 合并输出文本)"""
    proc = subprocess.run(cmd_args, capture_output=True, text=True,
                          encoding='utf-8', errors='replace',
                          env=_build_env(), timeout=timeout)
    out = ((proc.stdout or '') + (proc.stderr or '')).strip()
    return proc.returncode, out


def _run_bat(bat_path, args, timeout=600):
    """运行 .bat 脚本（Windows 下需经 cmd /c）"""
    cmd = [os.environ.get('ComSpec', 'cmd.exe'), '/c', bat_path] + args
    return _run(cmd, timeout=timeout)


# ---------------------------------------------------------------- 注册表

def load_registry():
    if not os.path.exists(REGISTRY_FILE):
        return []
    try:
        with open(REGISTRY_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_registry(instances):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(REGISTRY_FILE, 'w', encoding='utf-8') as f:
        json.dump(instances, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- 工具

def pid_alive(pid):
    if not pid:
        return False
    try:
        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if h:
            kernel32.CloseHandle(h)
            return True
        return False
    except Exception:
        return False


def _validate_name(name):
    name = (name or '').strip()
    if not name:
        raise EngineError('实例名称不能为空')
    bad = set('\\/:*?"<>|')
    if any(c in bad for c in name):
        raise EngineError('实例名称不能包含 \\ / : * ? " < > | 等字符')
    if len(name) > 40:
        raise EngineError('实例名称过长（最多 40 字符）')
    return name


def _avd_dir(name):
    return os.path.join(AVD_HOME, name + '.avd')


def _avd_ini(name):
    return os.path.join(AVD_HOME, name + '.ini')


def _patch_config_ini(avd_dir, ram_mb, sdcard_path=None):
    """改写 AVD 的 config.ini：运存；可选清理 sdcard 配置"""
    cfg = os.path.join(avd_dir, 'config.ini')
    if not os.path.exists(cfg):
        raise EngineError('未找到实例配置文件：' + cfg)
    lines = []
    seen = set()
    with open(cfg, 'r', encoding='utf-8') as f:
        for line in f:
            key = line.split('=', 1)[0].strip() if '=' in line else ''
            if key == 'hw.ramSize':
                lines.append('hw.ramSize=%d' % ram_mb)
                seen.add('hw.ramSize')
            elif key == 'hw.sdCard':
                # 不再使用预生成的 sdcard 镜像
                continue
            else:
                lines.append(line.rstrip('\n'))
    if 'hw.ramSize' not in seen:
        lines.append('hw.ramSize=%d' % ram_mb)
    with open(cfg, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


# ---------------------------------------------------------------- 实例操作

def create_instance(name, version, ram_mb, storage_gb):
    """新建实例：选安卓版本、设运存、设存储"""
    name = _validate_name(name)
    if version not in ANDROID_VERSIONS:
        raise EngineError('不支持的安卓版本：%s' % version)
    if not (RAM_MIN_MB <= ram_mb <= RAM_MAX_MB):
        raise EngineError('运存需在 %d~%d MB 之间' % (RAM_MIN_MB, RAM_MAX_MB))
    if not (STORAGE_MIN_GB <= storage_gb <= STORAGE_MAX_GB):
        raise EngineError('存储需在 %d~%d GB 之间' % (STORAGE_MIN_GB, STORAGE_MAX_GB))

    image = ANDROID_VERSIONS[version]['image']

    # 已存在同名实例则拒绝（避免误覆盖）
    for inst in load_registry():
        if inst['name'] == name:
            raise EngineError('实例 %s 已存在' % name)
    if os.path.exists(_avd_dir(name)):
        raise EngineError('磁盘上存在同名实例目录，请先删除')

    os.makedirs(AVD_HOME, exist_ok=True)

    # 1) 创建 AVD（设备型号按可用性依次尝试）
    code, out = 0, ''
    for device in ('pixel_6', 'pixel_5'):
        code, out = _run_bat(AVDMANAGER,
                             ['create', 'avd', '-f', '-n', name,
                              '-k', image, '-d', device])
        if code == 0:
            break
    if code != 0:
        raise EngineError('创建 AVD 失败：%s' % out[-500:])

    # 2) 按用户设置改写运存；存储由模拟器 data 分区承载（稀疏、按需增长，
    #    启动时通过 -partition-size 指定上限，避免预写整个镜像文件）
    avd_dir = _avd_dir(name)
    _patch_config_ini(avd_dir, ram_mb, None)

    # 3) 写入注册表
    instances = load_registry()
    instances.append({
        'name': name,
        'version': version,
        'ram_mb': ram_mb,
        'storage_gb': storage_gb,
        'pid': None,
        'created': datetime.datetime.now().isoformat(timespec='seconds'),
    })
    save_registry(instances)
    return instances[-1]


def delete_instance(name):
    """删除实例（含其虚拟磁盘与配置）"""
    name = _validate_name(name)
    instances = load_registry()
    target = None
    for inst in instances:
        if inst['name'] == name:
            target = inst
            break
    if target is None:
        raise EngineError('实例 %s 不存在' % name)

    # 若在运行先停止
    if target.get('pid') and pid_alive(target['pid']):
        stop_instance(name)

    # 删除 AVD（ini + avd 目录）
    _run_bat(AVDMANAGER, ['delete', 'avd', '-n', name])
    for path in (_avd_dir(name), _avd_ini(name)):
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        elif os.path.exists(path):
            os.remove(path)

    instances = [i for i in instances if i['name'] != name]
    save_registry(instances)


def start_instance(name):
    """启动模拟器（独立进程，软件退出不影响其运行）"""
    name = _validate_name(name)
    instances = load_registry()
    target = None
    for inst in instances:
        if inst['name'] == name:
            target = inst
            break
    if target is None:
        raise EngineError('实例 %s 不存在' % name)
    if target.get('pid') and pid_alive(target['pid']):
        raise EngineError('实例 %s 已在运行' % name)

    if not os.path.exists(EMULATOR):
        raise EngineError('未找到模拟器引擎：%s' % EMULATOR)

    CREATE_NEW_PROCESS_GROUP = 0x00000200
    # -partition-size 上限 2047 MB，控制 /data 分区大小
    partition_mb = min(target['storage_gb'] * 1024, 2047)
    proc = subprocess.Popen(
        [EMULATOR, '-avd', name, '-partition-size', str(partition_mb)],
        env=_build_env(),
        creationflags=CREATE_NEW_PROCESS_GROUP,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)
    target['pid'] = proc.pid
    save_registry(instances)
    return proc.pid


def stop_instance(name):
    """停止模拟器（连同子进程树）"""
    name = _validate_name(name)
    instances = load_registry()
    target = None
    for inst in instances:
        if inst['name'] == name:
            target = inst
            break
    if target is None:
        raise EngineError('实例 %s 不存在' % name)
    pid = target.get('pid')
    if not pid or not pid_alive(pid):
        target['pid'] = None
        save_registry(instances)
        return
    subprocess.run(['taskkill', '/F', '/T', '/PID', str(pid)],
                   capture_output=True)
    target['pid'] = None
    save_registry(instances)


def get_status(name, inst):
    """返回实例运行状态"""
    pid = inst.get('pid')
    if pid and pid_alive(pid):
        return 'running'
    if inst.get('pid'):
        # 进程已死但注册表未同步（异常退出），同步一下
        inst['pid'] = None
        instances = load_registry()
        for i in instances:
            if i['name'] == name:
                i['pid'] = None
        save_registry(instances)
    return 'stopped'
