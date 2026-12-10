# -*- coding: utf-8 -*-
"""一键安装模拟器引擎依赖

用法：python setup_engine.py
自动下载 cmdline-tools、JRE，并用 sdkmanager 安装 emulator、
platform-tools、系统镜像等组件（约 4 GB，需联网）。
"""
import os
import subprocess
import sys
import urllib.request
import zipfile
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_DIR = os.path.join(BASE_DIR, 'engine')
SDK_DIR = os.path.join(ENGINE_DIR, 'sdk')
JRE_DIR = os.path.join(ENGINE_DIR, 'jre')
CMDLINE_DIR = os.path.join(SDK_DIR, 'cmdline-tools', 'latest')

CMDTOOLS_URL = 'https://dl.google.com/android/repository/commandlinetools-win-11076708_latest.zip'
JRE_URL = 'https://mirrors.tuna.tsinghua.edu.cn/Adoptium/21/jre/x64/windows/OpenJDK21U-jre_x64_windows_hotspot_21.0.13.1_2.zip'

PACKAGES = [
    'platform-tools',
    'emulator',
    'platforms;android-31',
    'platforms;android-36',
    'system-images;android-31;google_apis;x86_64',
    'system-images;android-canary-20261104;google_apis_ps16k;x86_64',
]


def download(url, dest):
    print('下载: %s' % url)
    urllib.request.urlretrieve(url, dest)
    print('  -> %s (%d MB)' % (dest, os.path.getsize(dest) // 1048576))


def extract(zip_path, dest_dir):
    print('解压: %s' % zip_path)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(dest_dir)


def run_sdkmanager(packages):
    env = os.environ.copy()
    env['JAVA_HOME'] = JRE_DIR
    env['ANDROID_SDK_ROOT'] = SDK_DIR
    bat = os.path.join(CMDLINE_DIR, 'bin', 'sdkmanager.bat')
    # 先接受许可
    subprocess.run([os.environ.get('ComSpec', 'cmd.exe'), '/c', bat,
                    '--sdk_root=' + SDK_DIR, '--licenses'],
                   input='y\n' * 20, capture_output=True, text=True, env=env)
    # 安装包
    result = subprocess.run(
        [os.environ.get('ComSpec', 'cmd.exe'), '/c', bat,
         '--sdk_root=' + SDK_DIR] + packages,
        input='y\n', capture_output=True, text=True, env=env)
    if result.returncode != 0:
        print('安装失败:\n%s' % result.stderr[-500:])
        sys.exit(1)
    print('SDK 组件安装完成')


def main():
    os.makedirs(ENGINE_DIR, exist_ok=True)

    # 1) cmdline-tools
    if not os.path.exists(os.path.join(CMDLINE_DIR, 'bin', 'sdkmanager.bat')):
        zip_path = os.path.join(BASE_DIR, '.temp', 'cmdline-tools.zip')
        os.makedirs(os.path.dirname(zip_path), exist_ok=True)
        download(CMDTOOLS_URL, zip_path)
        extract(zip_path, os.path.join(BASE_DIR, '.temp', '_extract'))
        os.makedirs(os.path.dirname(CMDLINE_DIR), exist_ok=True)
        shutil.move(os.path.join(BASE_DIR, '.temp', '_extract', 'cmdline-tools'),
                    CMDLINE_DIR)
        shutil.rmtree(os.path.join(BASE_DIR, '.temp', '_extract'), ignore_errors=True)
        os.remove(zip_path)
        print('cmdline-tools 安装完成')
    else:
        print('cmdline-tools 已存在，跳过')

    # 2) JRE
    if not os.path.exists(os.path.join(JRE_DIR, 'bin', 'java.exe')):
        zip_path = os.path.join(BASE_DIR, '.temp', 'jre.zip')
        os.makedirs(os.path.dirname(zip_path), exist_ok=True)
        download(JRE_URL, zip_path)
        extract(zip_path, os.path.join(BASE_DIR, '.temp', '_jre'))
        # 找到解压出的 jre 目录并重命名为 jre
        for item in os.listdir(os.path.join(BASE_DIR, '.temp', '_jre')):
            full = os.path.join(BASE_DIR, '.temp', '_jre', item)
            if os.path.isdir(full) and 'jre' in item.lower():
                shutil.move(full, JRE_DIR)
                break
        shutil.rmtree(os.path.join(BASE_DIR, '.temp', '_jre'), ignore_errors=True)
        os.remove(zip_path)
        print('JRE 安装完成')
    else:
        print('JRE 已存在，跳过')

    # 3) SDK 组件
    run_sdkmanager(PACKAGES)

    print('\n引擎安装完成！现在可以运行：')
    print('  cd app && python main.py')


if __name__ == '__main__':
    main()
