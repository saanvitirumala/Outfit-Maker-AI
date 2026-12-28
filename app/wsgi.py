"""WSGI entry point for PythonAnywhere and other production hosts."""

import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from web import app as application  # noqa: E402, F401

application.config["DEBUG"] = False
