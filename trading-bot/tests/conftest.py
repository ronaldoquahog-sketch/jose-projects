import os
import sys
import tempfile
from pathlib import Path

os.environ["TELEGRAM_CHAT_ID"] = "111"
os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["AI_ENABLED"] = "false"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
