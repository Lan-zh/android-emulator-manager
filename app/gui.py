# -*- coding: utf-8 -*-
"""图形界面：实例列表 + 新建向导 + 删除确认"""
import os

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QTableWidget, QTableWidgetItem,
                               QHeaderView, QDialog, QFormLayout, QLineEdit,
                               QComboBox, QSpinBox, QLabel, QMessageBox,
                               QProgressDialog, QPlainTextEdit, QSplitter)

import engine_core as core
from config import (ANDROID_VERSIONS, RAM_MIN_MB, RAM_MAX_MB, RAM_DEFAULT_MB,
                    STORAGE_MIN_GB, STORAGE_MAX_GB, STORAGE_DEFAULT_GB)


class NewInstanceDialog(QDialog):
    """新建实例向导：名称 / 安卓版本 / 运存 / 存储"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('新建实例')
        self.setMinimumWidth(420)

        form = QFormLayout()

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText('例如：测试17 / 旧项目12')
        form.addRow('实例名称：', self.name_edit)

        self.version_combo = QComboBox()
        for key, ver in ANDROID_VERSIONS.items():
            self.version_combo.addItem(ver['display'], key)
        form.addRow('安卓版本：', self.version_combo)

        self.ram_spin = QSpinBox()
        self.ram_spin.setRange(RAM_MIN_MB, RAM_MAX_MB)
        self.ram_spin.setSingleStep(1024)
        self.ram_spin.setValue(RAM_DEFAULT_MB)
        self.ram_spin.setSuffix(' MB')
        form.addRow('运存(RAM)：', self.ram_spin)

        self.storage_spin = QSpinBox()
        self.storage_spin.setRange(STORAGE_MIN_GB, STORAGE_MAX_GB)
        self.storage_spin.setSingleStep(1)
        self.storage_spin.setValue(STORAGE_DEFAULT_GB)
        self.storage_spin.setSuffix(' GB')
        form.addRow('存储(硬盘)：', self.storage_spin)

        hint = QLabel('说明：Android 17.0 为官方 Canary 预览版镜像；'
                     'Android 12 为正式稳定版。运存范围 %d~%d MB，'
                     '存储(/data分区)范围 %d~%d GB。' %
                     (RAM_MIN_MB, RAM_MAX_MB, STORAGE_MIN_GB, STORAGE_MAX_GB))
        hint.setWordWrap(True)
        hint.setStyleSheet('color:#666;')
        form.addRow(hint)

        btns = QHBoxLayout()
        self.ok_btn = QPushButton('创建')
        self.cancel_btn = QPushButton('取消')
        self.ok_btn.clicked.connect(self.accept)
        self.cancel_btn.clicked.connect(self.reject)
        btns.addStretch(1)
        btns.addWidget(self.cancel_btn)
        btns.addWidget(self.ok_btn)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(btns)

    def get_values(self):
        return {
            'name': self.name_edit.text().strip(),
            'version': self.version_combo.currentData(),
            'ram_mb': self.ram_spin.value(),
            'storage_gb': self.storage_spin.value(),
        }


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('安卓模拟器管理器')
        self.resize(880, 560)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ['实例名称', '安卓版本', '运存', '存储', '状态', '操作'])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(500)
        self.log.setStyleSheet('color:#333;')

        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.table)
        splitter.addWidget(self.log)
        splitter.setSizes([380, 160])

        self.new_btn = QPushButton('新建实例')
        self.refresh_btn = QPushButton('刷新')
        self.new_btn.clicked.connect(self.on_new)
        self.refresh_btn.clicked.connect(self.refresh)

        top = QHBoxLayout()
        top.addWidget(self.new_btn)
        top.addWidget(self.refresh_btn)
        top.addStretch(1)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.addLayout(top)
        layout.addWidget(splitter)
        self.setCentralWidget(central)

        # 2 秒轮询一次运行状态
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_status)
        self.timer.start(2000)

        self.refresh()

    # ---------------- 界面操作 ----------------

    def on_new(self):
        dlg = NewInstanceDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        values = dlg.get_values()
        try:
            self.log.appendPlainText('正在创建实例「%s」…' % values['name'])
            progress = QProgressDialog('正在创建实例，请稍候…', None, 0, 0, self)
            progress.setWindowModality(Qt.WindowModality.ApplicationModal)
            progress.setCancelButton(None)
            progress.setAutoClose(False)
            progress.setAutoReset(False)
            progress.setValue(0)
            core.create_instance(values['name'], values['version'],
                                 values['ram_mb'], values['storage_gb'])
            progress.setValue(1)
            progress.close()
            self.log.appendPlainText('创建成功：%s（%s，运存 %d MB，存储 %d GB）' % (
                values['name'], ANDROID_VERSIONS[values['version']]['display'],
                values['ram_mb'], values['storage_gb']))
            self.refresh()
        except core.EngineError as e:
            progress and progress.close()
            QMessageBox.warning(self, '创建失败', str(e))
            self.log.appendPlainText('创建失败：%s' % e)

    def on_start(self, name):
        try:
            pid = core.start_instance(name)
            self.log.appendPlainText('已启动「%s」（PID %d）' % (name, pid))
            self.refresh()
        except core.EngineError as e:
            QMessageBox.warning(self, '启动失败', str(e))

    def on_stop(self, name):
        try:
            core.stop_instance(name)
            self.log.appendPlainText('已停止「%s」' % name)
            self.refresh()
        except core.EngineError as e:
            QMessageBox.warning(self, '停止失败', str(e))

    def on_delete(self, name):
        confirm = QMessageBox.question(
            self, '删除确认',
            '确定删除实例「%s」吗？\n其虚拟磁盘与配置将一并删除，不可恢复。' % name,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if confirm != QMessageBox.StandardButton.Yes:
            return
        try:
            core.delete_instance(name)
            self.log.appendPlainText('已删除实例「%s」' % name)
            self.refresh()
        except core.EngineError as e:
            QMessageBox.warning(self, '删除失败', str(e))

    # ---------------- 列表与状态 ----------------

    def refresh(self):
        self.table.setRowCount(0)
        for inst in core.load_registry():
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(inst['name']))
            self.table.setItem(row, 1,
                              QTableWidgetItem(ANDROID_VERSIONS[inst['version']]['display']))
            self.table.setItem(row, 2, QTableWidgetItem('%d MB' % inst['ram_mb']))
            self.table.setItem(row, 3, QTableWidgetItem('%d GB' % inst['storage_gb']))

            status = core.get_status(inst['name'], dict(inst))
            item = QTableWidgetItem('运行中' if status == 'running' else '未运行')
            item.setForeground(Qt.GlobalColor.darkGreen if status == 'running'
                               else Qt.GlobalColor.gray)
            self.table.setItem(row, 4, item)

            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(2, 2, 2, 2)
            start_btn = QPushButton('启动')
            stop_btn = QPushButton('停止')
            del_btn = QPushButton('删除')
            start_btn.clicked.connect(lambda _, n=inst['name']: self.on_start(n))
            stop_btn.clicked.connect(lambda _, n=inst['name']: self.on_stop(n))
            del_btn.clicked.connect(lambda _, n=inst['name']: self.on_delete(n))
            if status == 'running':
                start_btn.setEnabled(False)
            else:
                stop_btn.setEnabled(False)
            btn_layout.addWidget(start_btn)
            btn_layout.addWidget(stop_btn)
            btn_layout.addWidget(del_btn)
            self.table.setCellWidget(row, 5, btn_widget)

    def refresh_status(self):
        # 仅刷新状态列，避免重建按钮导致点击丢失
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 0)
            if name_item is None:
                continue
            name = name_item.text()
            inst = None
            for i in core.load_registry():
                if i['name'] == name:
                    inst = i
                    break
            if inst is None:
                continue
            status = core.get_status(name, inst)
            cell = self.table.item(row, 4)
            if cell is not None:
                cell.setText('运行中' if status == 'running' else '未运行')
                cell.setForeground(Qt.GlobalColor.darkGreen if status == 'running'
                                   else Qt.GlobalColor.gray)
