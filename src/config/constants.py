"""Centralized constants for the entire project."""

import re

# ── Application ──────────────────────────────────────────────────────────────

APP_TITLE = "Данное приложение не предназначено для лиц младше 18 лет"
APP_GEOMETRY = "1100x700"

# ── File Processing ──────────────────────────────────────────────────────────

PROCESSED_PREFIXES_FILE = "processed_prefixes.txt"
BACKUP_DIR_NAME = "QBS_Backups"

# ── Windows Paths ────────────────────────────────────────────────────────────

DEFAULT_SUBFOLDER = r"Documents\Мои запросы"
REMOTE_SCRIPTS_DIR = r"C:\Scripts"
INSTALL_DEFAULT_DIR = r"C:\install"
INSTALL_DEFAULT_ENTRYPOINT = "1.bat"

# ── User Profile Filtering ───────────────────────────────────────────────────

SKIP_USER_DIRS = frozenset({
    "public",
    "default",
    "default user",
    "all users",
    "desktop.ini",
})

PROFILE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{3}$")

# ── Deploy Destinations ──────────────────────────────────────────────────────

DEPLOY_DESTINATIONS = [
    "Рабочий стол (все пользователи)",
    "Диск C:\\",
    "Пользовательский путь",
]

# ── GUI Tab Names ────────────────────────────────────────────────────────────

TAB_NAMES_LOCKED = [
    "[●] Обработка",
    "[●] Редактор",
    "[●] Развертывание",
    "[●] Выполнение",
]

TAB_NAMES_UNLOCKED = [
    "[√] Обработка",
    "[√] Редактор",
    "[√] Развертывание",
    "[√] Выполнение",
]

# ── PsExec ───────────────────────────────────────────────────────────────────

PSEXEC_ENCODING = "cp866"

PSEXEC_SUCCESS_MARKERS = [
    "started", "starting", "process id", "procces id",
    "pid", "запущ", "успеш", "success",
]

PSEXEC_ERROR_MARKERS = [
    "error", "failed", "ошиб", "не удалось", "denied", "отказ",
]

# ── Remote Presets ───────────────────────────────────────────────────────────
# Format: (command, args, admin, detach, interactive)  —  None = separator

REMOTE_PRESETS = {
    "--- ПРИЛОЖЕНИЯ ---": None,
    "Открыть Проводник": ("explorer.exe", "", False, True, True),

    "--- ИНФОРМАЦИЯ ---": None,
    "Показать пользователя (whoami)": ("whoami.exe", "", False, False, False),
    "Показать имя ПК (hostname)": ("hostname.exe", "", False, False, False),
    "Список процессов (tasklist)": ("tasklist.exe", "", False, False, False),
    "Службы (sc query)": ("sc.exe", "query", True, False, False),
    "Сетевые настройки (ipconfig /all)": ("ipconfig.exe", "/all", False, False, False),

    "--- ПИТАНИЕ И БЛОКИРОВКА ---": None,
    "Заблокировать ПК": ("tsdiscon.exe", "", False, True, True),
    "Перезагрузить ПК": ("shutdown.exe", "/r /t 0", True, True, False),
    "Выключить ПК": ("shutdown.exe", "/s /t 0", True, True, False),

    "--- ОБСЛУЖИВАНИЕ ---": None,
    "Очистить temp": (
        "cmd.exe", r"/nologo /c del /q /f /s C:\Windows\Temp\*.*",
        True, False, False,
    ),
    "Очистить scripts": (
        "cmd.exe", r"/nologo /c del /q /f /s C:\Scripts\*.*",
        True, False, False,
    ),
    "Перезапустить проводник": (
        "cmd.exe",
        "/nologo /c taskkill /f /im explorer.exe & start explorer.exe",
        True, False, False,
    ),
}
