"""Launcher without a console window (used by 'Start with Windows').

Without a console, errors would vanish: anything that stops Deskflow from starting is
written to crash.log next to the normal log.
"""
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _add_user_site() -> None:
    """Packages installed with 'pip install --user' live in the user site. Started as a logon task,
    Python sometimes leaves it out of sys.path, so Deskflow couldn't find PySide6 and quit."""
    import site
    user_site = site.getusersitepackages()
    if user_site not in sys.path and os.path.isdir(user_site):
        site.addsitedir(user_site)


_add_user_site()

try:
    from deskflow.app import main

    sys.exit(main())
except SystemExit:
    raise
except BaseException:  # noqa: BLE001
    folder = Path(os.environ.get("APPDATA", Path.home())) / "Deskflow"
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "crash.log", "a", encoding="utf-8") as f:
        import site
        f.write(f"--- {datetime.now():%Y-%m-%d %H:%M:%S}  python {sys.executable}  cwd {os.getcwd()}\n")
        us = site.getusersitepackages()
        f.write(f"user site: {us} exists={os.path.isdir(us)} enabled={site.ENABLE_USER_SITE} "
                f"no_user_site_flag={sys.flags.no_user_site} APPDATA={os.environ.get('APPDATA')}\n")
        f.write(f"sys.path: {sys.path}\n")
        f.write(traceback.format_exc())
    sys.exit(1)
