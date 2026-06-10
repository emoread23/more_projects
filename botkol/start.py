#!/usr/bin/env python3
"""
Скрипт запуска бота
Автоматически активирует venv если он существует
"""
import sys
import os
from pathlib import Path

# Добавляем путь к venv в sys.path если он существует
venv_path = Path(__file__).parent / "venv"
if venv_path.exists():
    site_packages = venv_path / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
    if site_packages.exists():
        sys.path.insert(0, str(site_packages))

# Импортируем и запускаем бота
if __name__ == "__main__":
    from bot import main
    import asyncio
    asyncio.run(main())

