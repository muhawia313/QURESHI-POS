# views/login_view.py - Professional Dynamic Login Screen

import os
from datetime import datetime
import models.user as user_model

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFrame, QComboBox
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont, QPixmap


class LoginDialog(QDialog):
    login_success = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("QureshiSoft POS - Login")
        self.setModal(True)
        self.setMinimumWidth(520)
        self.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        self.logged_in_user = None
        self._users = []
        self._current_user = None
        self._build_ui()
        self._load_users()
        self._start_clock()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        # ── HEADER ──────────────────────────────────────────────────────
        header = QFrame()
        header.setStyleSheet("""
            background: qlineargradient(
                x1:0, y1:0, x2:0, y2:1,
                stop:0 #0a1060, stop:1 #1a237e
            );
        """)
        header.setMinimumHeight(240)
        hl = QVBoxLayout(header)
        hl.setContentsMargins(40, 28, 40, 24)
        hl.setSpacing(8)

        # Logo
        logo_lbl = QLabel()
        logo_lbl.setAlignment(Qt.AlignCenter)
        logo_path = os.path.join("assets", "images", "qureshi logo 2.png")
        if os.path.exists(logo_path):
            pix = QPixmap(logo_path)
            logo_lbl.setPixmap(
                pix.scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        else:
            logo_lbl.setText("🏪")
            logo_lbl.setFont(QFont("Segoe UI", 44))
            logo_lbl.setStyleSheet("color: white;")
        hl.addWidget(logo_lbl)

        app_name = QLabel("QureshiSoft POS")
        app_name.setFont(QFont("Segoe UI", 24, QFont.Bold))
        app_name.setAlignment(Qt.AlignCenter)
        app_name.setStyleSheet("color: #ffffff; letter-spacing: 2px;")
        hl.addWidget(app_name)

        tagline = QLabel("پوائنٹ آف سیل سسٹم  |  Point of Sale System")
        tagline.setFont(QFont("Segoe UI", 10))
        tagline.setAlignment(Qt.AlignCenter)
        tagline.setStyleSheet("color: #90caf9;")
        hl.addWidget(tagline)

        self.datetime_lbl = QLabel()
        self.datetime_lbl.setFont(QFont("Segoe UI", 10))
        self.datetime_lbl.setAlignment(Qt.AlignCenter)
        self.datetime_lbl.setStyleSheet("color: #e3f2fd; margin-top: 4px;")
        hl.addWidget(self.datetime_lbl)

        root.addWidget(header)

        # ── FORM ──────────────────────────────────────────────────────
        form = QFrame()
        form.setStyleSheet("background: #ffffff;")
        fl = QVBoxLayout(form)
        fl.setContentsMargins(55, 32, 55, 28)
        fl.setSpacing(18)

        welcome = QLabel("خوش آمدید! لاگ ان کریں  |  Welcome! Please Login")
        welcome.setFont(QFont("Segoe UI", 11))
        welcome.setAlignment(Qt.AlignCenter)
        welcome.setStyleSheet("color: #333333; margin-bottom: 2px;")
        fl.addWidget(welcome)

        div = QFrame()
        div.setFrameShape(QFrame.HLine)
        div.setStyleSheet("background: #e0e0e0; max-height: 1px;")
        fl.addWidget(div)

        # User label
        user_lbl = QLabel("👤  صارف منتخب کریں  /  Select User")
        user_lbl.setFont(QFont("Segoe UI", 10, QFont.Bold))
        user_lbl.setStyleSheet("color: #222222;")
        fl.addWidget(user_lbl)

        self.user_combo = QComboBox()
        self.user_combo.setFont(QFont("Segoe UI", 12))
        self.user_combo.setMinimumHeight(44)
        self.user_combo.setStyleSheet("""
            QComboBox {
                border: 2px solid #c5cae9;
                border-radius: 8px;
                padding: 4px 14px;
                background: #f8f9ff;
                color: #111111;
            }
            QComboBox:focus { border-color: #1a237e; background: white; }
            QComboBox::drop-down { border: none; width: 32px; }
            QComboBox QAbstractItemView {
                font-size: 12px;
                color: #111111;
                background: white;
                selection-background-color: #e8eaf6;
                selection-color: #1a237e;
            }
        """)
        fl.addWidget(self.user_combo)

        # Status badge
        self.status_badge = QLabel("🔒  Password Protected")
        self.status_badge.setFont(QFont("Segoe UI", 9, QFont.Bold))
        self.status_badge.setAlignment(Qt.AlignCenter)
        self.status_badge.setFixedHeight(30)
        self.status_badge.setStyleSheet("""
            background: #fce4ec;
            color: #880e4f;
            border-radius: 12px;
            padding: 2px 14px;
        """)
        fl.addWidget(self.status_badge)

        # Password container
        self.pwd_container = QFrame()
        pwd_inner = QVBoxLayout(self.pwd_container)
        pwd_inner.setContentsMargins(0, 0, 0, 0)
        pwd_inner.setSpacing(6)

        pwd_lbl = QLabel("🔑  Password / پاس ورڈ")
        pwd_lbl.setFont(QFont("Segoe UI", 10, QFont.Bold))
        pwd_lbl.setStyleSheet("color: #222222;")
        pwd_inner.addWidget(pwd_lbl)

        pwd_row = QHBoxLayout()
        pwd_row.setSpacing(8)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("پاس ورڈ درج کریں  /  Enter password")
        self.password_input.setFont(QFont("Segoe UI", 12))
        self.password_input.setMinimumHeight(44)
        self.password_input.setStyleSheet("""
            QLineEdit {
                border: 2px solid #c5cae9;
                border-radius: 8px;
                padding: 4px 14px;
                background: #f8f9ff;
                color: #111111;
            }
            QLineEdit:focus { border-color: #1a237e; background: white; }
        """)
        pwd_row.addWidget(self.password_input)

        # Eye button - hold to show, release to hide
        self.eye_btn = QPushButton("👁️")
        self.eye_btn.setFixedSize(44, 44)
        self.eye_btn.setToolTip("دبائیں رکھیں تو پاس ورڈ نظر آئے / Hold to show")
        self.eye_btn.setStyleSheet("""
            QPushButton {
                border: 2px solid #c5cae9;
                border-radius: 8px;
                background: #f8f9ff;
                font-size: 18px;
            }
            QPushButton:hover  { background: #e8eaf6; border-color: #1a237e; }
            QPushButton:pressed { background: #c5cae9; }
        """)
        self.eye_btn.pressed.connect(self._show_pwd)
        self.eye_btn.released.connect(self._hide_pwd)
        pwd_row.addWidget(self.eye_btn)
        pwd_inner.addLayout(pwd_row)
        fl.addWidget(self.pwd_container)

        # Error label
        self.error_label = QLabel("")
        self.error_label.setFont(QFont("Segoe UI", 10))
        self.error_label.setAlignment(Qt.AlignCenter)
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("""
            color: #b71c1c;
            background: #ffebee;
            border: 1px solid #ef9a9a;
            border-radius: 8px;
            padding: 8px 12px;
        """)
        self.error_label.hide()
        fl.addWidget(self.error_label)

        # Login button
        self.login_btn = QPushButton("🔓   Login / لاگ ان")
        self.login_btn.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.login_btn.setMinimumHeight(50)
        self.login_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0a1060, stop:1 #1a237e
                );
                color: #ffffff;
                border-radius: 10px;
                letter-spacing: 1px;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1a237e, stop:1 #3949ab
                );
            }
            QPushButton:pressed { background: #070d40; }
        """)
        fl.addWidget(self.login_btn)
        root.addWidget(form)

        # ── FOOTER ──────────────────────────────────────────────────────
        footer = QFrame()
        footer.setStyleSheet("background: #e8eaf6;")
        footer.setFixedHeight(38)
        ffl = QHBoxLayout(footer)
        ffl.setContentsMargins(20, 0, 20, 0)
        fl2 = QLabel("© 2025 QureshiSoft  |  All Rights Reserved  |  Version 1.0")
        fl2.setFont(QFont("Segoe UI", 8))
        fl2.setStyleSheet("color: #444444;")
        fl2.setAlignment(Qt.AlignCenter)
        ffl.addWidget(fl2)
        root.addWidget(footer)

        # Connections
        self.user_combo.currentIndexChanged.connect(self._on_user_changed)
        self.login_btn.clicked.connect(self._on_login)
        self.password_input.returnPressed.connect(self._on_login)

    # ------------------------------------------------------------------
    # Clock
    # ------------------------------------------------------------------
    def _start_clock(self):
        self._update_clock()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_clock)
        self._timer.start(1000)

    def _update_clock(self):
        now = datetime.now()
        days_ur = ["پیر", "منگل", "بدھ", "جمعرات", "جمعہ", "ہفتہ", "اتوار"]
        self.datetime_lbl.setText(
            f"{days_ur[now.weekday()]}  {now.strftime('%d / %m / %Y')}  │  {now.strftime('%I:%M:%S %p')}"
        )

    # ------------------------------------------------------------------
    # Load Users
    # ------------------------------------------------------------------
    def _load_users(self):
        try:
            self._users = user_model.get_all_users()
        except Exception:
            self._users = []
        self.user_combo.blockSignals(True)
        self.user_combo.clear()
        if not self._users:
            self.user_combo.addItem("صارف نہیں ملا / No users found", None)
        else:
            for u in self._users:
                name = u.get('full_name') or u.get('username', '')
                role = u.get('role', '')
                self.user_combo.addItem(f"  {name}  ({role})", u)
        self.user_combo.blockSignals(False)
        self._on_user_changed(0)

    # ------------------------------------------------------------------
    # User Changed
    # ------------------------------------------------------------------
    def _on_user_changed(self, index):
        self.error_label.hide()
        self.password_input.clear()
        user = self.user_combo.itemData(index)
        self._current_user = user
        if user is None:
            self._set_no_pwd_mode()
            return
        if self._has_password(user):
            self._set_pwd_mode()
        else:
            self._set_no_pwd_mode()

    def _has_password(self, user: dict) -> bool:
        try:
            full = user_model.get_user_by_id(user["id"])
            if full:
                ph = (full.get("password_hash") or "").strip()
                return ph != ""
        except Exception:
            pass
        return False

    # ------------------------------------------------------------------
    # Mode Switch
    # ------------------------------------------------------------------
    def _set_pwd_mode(self):
        self.pwd_container.show()
        self.status_badge.setText("🔒  Password Protected / پاس ورڈ ضروری ہے")
        self.status_badge.setStyleSheet("""
            background: #fce4ec; color: #880e4f;
            border-radius: 12px; padding: 2px 14px;
        """)
        self.login_btn.setText("🔓   Login / لاگ ان")
        self.password_input.setFocus()
        self.adjustSize()

    def _set_no_pwd_mode(self):
        self.pwd_container.hide()
        self.status_badge.setText("🔓  No Password Required / پاس ورڈ ضروری نہیں")
        self.status_badge.setStyleSheet("""
            background: #e8f5e9; color: #2e7d32;
            border-radius: 12px; padding: 2px 14px;
        """)
        self.login_btn.setText("▶   Enter / داخل ہوں")
        self.adjustSize()

    # ------------------------------------------------------------------
    # Eye - hold to show, release to hide
    # ------------------------------------------------------------------
    def _show_pwd(self):
        self.password_input.setEchoMode(QLineEdit.Normal)

    def _hide_pwd(self):
        self.password_input.setEchoMode(QLineEdit.Password)

    # ------------------------------------------------------------------
    # Login
    # ------------------------------------------------------------------
    def _on_login(self):
        self.error_label.hide()
        user = self._current_user
        if user is None:
            self._show_error("کوئی صارف منتخب نہیں / No user selected")
            return

        if self._has_password(user):
            pwd = self.password_input.text()
            if not pwd:
                self._show_error("پاس ورڈ درج کریں / Please enter your password")
                return
            result = user_model.authenticate(user["username"], pwd)
            if result:
                self._do_login(result)
            else:
                self._show_error(
                    "غلط پاس ورڈ۔ دوبارہ کوشش کریں۔\n"
                    "Incorrect Password. Please try again."
                )
                self.password_input.clear()
                self.password_input.setFocus()
        else:
            try:
                with user_model._conn() as conn:
                    conn.execute(
                        "UPDATE users SET last_login=datetime('now','localtime') WHERE id=?",
                        (user["id"],)
                    )
                    conn.commit()
                fresh = user_model.get_user_by_id(user["id"])
                self._do_login(fresh or user)
            except Exception:
                self._do_login(user)

    def _do_login(self, user: dict):
        self.logged_in_user = user
        self.login_success.emit(user)
        self.accept()

    def _show_error(self, msg: str):
        self.error_label.setText(msg)
        self.error_label.show()
        self.adjustSize()
