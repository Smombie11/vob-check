# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller-Spec fuer VOB-Check.

Baut eine Windows-.exe, die:
- das FastAPI-Backend (inkl. OCR) startet
- das Next.js-Frontend (standalone) startet
- den Browser oeffnet

Die .exe erwartet folgende Struktur im _internal-Ordner:
  _internal/
    frontend/standalone/   <- Next.js standalone build
    node/node.exe          <- Node.js binary
    tesseract/             <- Tesseract OCR
    poppler/               <- Poppler (pdf2image)
"""

from PyInstaller.utils.hooks import collect_all, collect_submodules
from pathlib import Path

block_cipher = None

# ---- Backend-Abhaengigkeiten sammeln ----
datas = []
binaries = []
hiddenimports = []

# FastAPI + Uvicorn + SQLModel
for pkg in ["fastapi", "uvicorn", "sqlmodel", "pydantic",
            "pydantic_settings", "starlette",
            "openai", "httpx", "httpcore", "certifi"]:
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception:
        pass

# OCR-Bibliotheken
for pkg in ["pytesseract", "pdf2image", "fitz", "pymupdf", "openpyxl"]:
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception:
        pass

# App-Modelle explizit importieren
hiddenimports += collect_submodules("app.models")
hiddenimports += collect_submodules("app.services")
hiddenimports += collect_submodules("app.rules")

# KI-Pakete explizit (falls collect_all sie nicht erfasst)
hiddenimports += collect_submodules("openai")
hiddenimports += collect_submodules("httpx")
hiddenimports += collect_submodules("httpcore")

# Backend-Quellcode mit einpacken
datas += [("backend/app", "app")]

# fehlende Watchdog-Module für PyInstaller
hiddenimports += [
    "watchdog",
    "watchdog.events",
    "watchdog.observers",
    "watchdog.observers.polling",
    "watchdog.utils",
    "watchdog.utils.dirsnapshot",
]

# fehlende ReportLab-Module für PyInstaller
hiddenimports += [
    "reportlab",
    "reportlab.lib",
    "reportlab.lib.colors",
    "reportlab.lib.pagesizes",
    "reportlab.lib.styles",
    "reportlab.lib.units",
    "reportlab.pdfgen",
    "reportlab.pdfgen.canvas",
    "reportlab.platypus",
    "reportlab.platypus.tables",
]

# fehlende E-Mail- und SMTP-Module für PyInstaller
hiddenimports += [
    "email",
    "email.mime",
    "email.mime.application",
    "email.mime.multipart",
    "email.mime.text",
    "email.mime.base",
    "email.mime.image",
    "email.mime.audio",
    "email.encoders",
    "email.header",
    "email.utils",
    "smtplib",
    "ssl",
]

# fehlende bcrypt-Module für PyInstaller
hiddenimports += [
    "bcrypt",
    "bcrypt._bcrypt",
]


a = Analysis(
    ["start.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "pandas"],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VOB-Check",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,  # Konsole anzeigen (fuer Debug; spaeter auf False)
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="VOB-Check",
)
