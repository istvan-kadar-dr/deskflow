"""Launcher without a console window (used by 'Start with Windows')."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from deskflow.app import main  # noqa: E402

sys.exit(main())
