"""Packaged data files and writable runtime locations."""

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
DATA_DIR = PACKAGE_DIR / "data"
CAPTCHA_MODEL = DATA_DIR / "captcha_model.onnx"
BUNDLED_ANSWER = DATA_DIR / "answer.json"

# Session, logs, and user-updated answer bank live in the working directory.
RUNTIME_DIR = Path.cwd()
SESSION_PATH = RUNTIME_DIR / ".session.json"
PROFILE_DIR = RUNTIME_DIR / ".chrome-profile"
LOG_PATH = RUNTIME_DIR / "运行日志.txt"
LOGS_DIR = RUNTIME_DIR / "logs"

# Compatibility names used by the study/exam client.
answer_dir = RUNTIME_DIR / "data"
answer_path = answer_dir / "answer.json"
root_answer_path = RUNTIME_DIR / "answer.json"
bundle_answer_path = BUNDLED_ANSWER
