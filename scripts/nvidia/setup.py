#!/usr/bin/python3 -I
"""Unprivileged first-login continuation of Plasma Setup."""
from pathlib import Path
import grp
import os
import re
import subprocess
import sys

from PySide6.QtCore import QProcess, Qt, QLockFile
from PySide6.QtWidgets import (QApplication, QDialog, QLabel, QProgressBar,
                               QPushButton, QVBoxLayout, QHBoxLayout, QCheckBox)

STATE = Path.home() / ".local/state/sysvoid-graphics"
FLAG = Path("/var/lib/sysvoid-graphics/requested")
FALLBACK = Path("/run/sysvoid-nouveau.env")
BOOT = Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def action(auto):
    if "rd.live.image" in Path("/proc/cmdline").read_text():
        return None
    if subprocess.run(["/usr/libexec/sysvoid-graphics-choice", "probe"],
                      stdout=subprocess.DEVNULL).returncode:
        return None
    if Path("/sys/module/nvidia").exists() and not FALLBACK.exists():
        return None if auto else "active"
    if not auto:
        return "offer"
    if grp.getgrnam("wheel").gr_gid not in os.getgroups():
        return None
    last = STATE.read_text().strip() if STATE.exists() else ""
    if last in ("skip", BOOT):
        return None
    if FALLBACK.exists() and Path("/etc/rpm/macros.sysvoid-nvidia").exists():
        return "fallback"
    if FLAG.exists() and not last:
        return "install"
    return None


class Setup(QDialog):
    def __init__(self, mode):
        super().__init__()
        self.setWindowTitle("sysVoid OS · Graphics setup")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(16)
        self.title = QLabel()
        self.body = QLabel()
        self.body.setWordWrap(True)
        self.body.setTextFormat(Qt.PlainText)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.saved = QCheckBox("I have written down the one-time PIN")
        for widget in (self.title, self.body, self.progress, self.saved):
            layout.addWidget(widget)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        buttons.addStretch()
        self.later = QPushButton("Skip")
        self.go = QPushButton()
        buttons.addWidget(self.later)
        buttons.addWidget(self.go)
        self.go.setDefault(True)
        self.go.clicked.connect(self.advance)
        self.later.clicked.connect(self.skip)
        self.saved.toggled.connect(self.go.setEnabled)
        self.job = QProcess(self)
        self.job.finished.connect(self.finished_job)
        self.job.errorOccurred.connect(self.error)
        self.page("NVIDIA graphics detected",
                  "Install NVIDIA’s open kernel modules and proprietary graphics libraries. "
                  "This enables RPM Fusion driver updates. Secure Boot may require a one-time PIN.",
                  "Install driver")
        if mode == "install":
            self.advance()
        elif mode == "fallback":
            self.page("Using Nouveau graphics",
                      "The NVIDIA driver did not start. You can keep using this desktop. "
                      "Retry to check the driver and get a new enrollment PIN if needed.", "Retry")
        elif mode == "active":
            self.page("NVIDIA driver loaded",
                      "Optional downloads from NVIDIA. CUDA installs the runtime for Linux. "
                      "PhysX opens the Windows installer for your Wine profile. "
                      "Review NVIDIA’s terms before installing. DLSS support uses the installed driver "
                      "and DXVK-NVAPI. Choose the quality mode inside supported games.", "")
            self.runtime_buttons = []
            for label, name in (("Install CUDA runtime", "cuda-runtime"), ("Install PhysX for Wine", "physx"),
                                ("Enable DLSS support in Wine", "enable-dlss")):
                btn = QPushButton(label)
                btn.clicked.connect(lambda checked=False, key=name: self.install_runtime(key))
                self.runtime_buttons.append(btn)
                layout.insertWidget(layout.count() - 1, btn)

    def install_runtime(self, name):
        if self.job.state() != QProcess.NotRunning:
            return
        self.runtime_name = {"cuda-runtime": "CUDA", "physx": "PhysX", "enable-dlss": "DLSS"}[name]
        for button in self.runtime_buttons:
            button.setEnabled(False)
        self.page("Installing " + self.runtime_name, "Keep this window open and follow the installer prompts.",
                  "", busy=True)
        path = "/usr/libexec/sysvoid-" + name
        if name == "cuda-runtime":
            self.job.start("/usr/bin/pkexec", [path])
        else:
            self.job.start(path, [])

    def page(self, title, body, button, pin=False, busy=False):
        self.title.setText("<h2>" + title + "</h2>")
        self.body.setText(body)
        self.progress.setVisible(busy)
        self.saved.setVisible(pin)
        self.go.setText(button)
        self.go.setVisible(bool(button))
        self.go.setEnabled(not pin)
        self.later.setEnabled(not busy)
        self.later.setText("Restart later" if button == "Restart" else "Close" if not button else "Skip")
        self.adjustSize()

    def skip(self):
        STATE.write_text(BOOT if self.go.text() == "Restart" else "skip")
        self.accept()

    def reject(self):
        if self.job.state() == QProcess.NotRunning:
            super().reject()

    def advance(self):
        if self.go.text() == "Restart":
            if subprocess.run(["systemctl", "reboot"]).returncode:
                self.body.setText(self.body.text() + "\nUse KDE’s Restart menu after saving your work.")
            return
        self.page("Preparing NVIDIA graphics",
                  "Approve the administrator prompt. Building and checking the driver can take several minutes. "
                  "Keep this computer on.", "", busy=True)
        self.job.start("/usr/bin/pkexec", ["/usr/libexec/sysvoid-nvidia-prepare"])

    def error(self, code):
        if code == QProcess.FailedToStart:
            self.finished_job(1)

    def finished_job(self, code, *args):
        if hasattr(self, "runtime_buttons"):
            for button in self.runtime_buttons:
                button.setEnabled(True)
            self.page("NVIDIA driver loaded", self.runtime_name + (
                " setup did not finish. Check your connection and try again." if code else
                " setup completed."), "")
            return
        result = bytes(self.job.readAllStandardOutput()).decode(errors="replace").strip()
        if code or not re.fullmatch(r"ready|pending|pin [0-9]{8}", result):
            self.page("Setup did not finish",
                      "Check administrator approval and your connection. If you updated the kernel, "
                      "start the latest kernel before retrying. You can reopen sysVoid NVIDIA Setup from the app menu.", "Retry")
            return
        STATE.write_text(BOOT)
        if result == "pending":
            self.page("Enrollment already pending",
                      "A firmware request is already waiting. Complete it with the original PIN, "
                      "then reopen sysVoid NVIDIA Setup. No pending keys were replaced.", "")
        elif result == "ready":
            self.page("Driver prepared", "Save your work and restart to load the driver. "
                      "No new Secure Boot enrollment is required.", "Restart")
        else:
            self.page("Secure Boot PIN · " + result[4:],
                      "Save your work. Keep this PIN handy for the blue screen.\n\n"
                      "1. Restart and immediately press a key at the MOK prompt.\n"
                      "2. Select Enroll MOK → Continue → Yes.\n"
                      "3. Enter the PIN above and press Enter. You won’t see the digits.\n"
                      "4. Select Reboot. Leave Secure Boot on.\n\n"
                      "Missed the prompt? Sign in and reopen sysVoid NVIDIA Setup.", "Restart", pin=True)


if __name__ == "__main__":
    mode = action("--login" in sys.argv)
    if mode:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(STATE) + ".lock")
        if lock.tryLock(0):
            app = QApplication(sys.argv)
            window = Setup(mode)
            window.show()
            app.exec()
