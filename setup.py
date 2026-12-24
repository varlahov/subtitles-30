#!/usr/bin/env python3
"""Ставит всё нужное в папку .venv рядом со скиллом, систему не трогает. render.py запускает это сам при первом ролике."""
import os, shutil, subprocess, sys, venv
HERE = os.path.dirname(os.path.abspath(__file__)); WIN = os.name == "nt"
ENV = os.path.join(HERE, ".venv"); BIN = os.path.join(ENV, "Scripts" if WIN else "bin")
PY = os.path.join(BIN, "python.exe" if WIN else "python"); DONE = os.path.join(ENV, "ready")


def install():
    if sys.version_info < (3, 9): sys.exit("Нужен Python 3.9 или новее: python.org")
    print("Первый запуск: ставлю всё нужное, это несколько минут", flush=True)
    venv.create(ENV, with_pip=True, clear=True)
    subprocess.run([PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", os.path.join(HERE, "requirements.txt")], check=True)
    src = subprocess.check_output([PY, "-X", "utf8", "-c", "import imageio_ffmpeg as i; print(i.get_ffmpeg_exe())"]).decode("utf-8").strip()
    dst = os.path.join(BIN, "ffmpeg.exe" if WIN else "ffmpeg"); shutil.copy(src, dst); os.chmod(dst, 0o755)
    open(DONE, "w").close(); print("Готово", flush=True)


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8", errors="replace")
    install()
