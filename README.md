# Deskflow

A small Windows tray app that switches your standing desk between sitting and standing on a schedule, so you actually get up.

Works with the **IKEA IDÅSEN** and other desks that use a **LINAK Bluetooth controller** (DPG1C panel).

> Unofficial app. Not affiliated with, endorsed by or connected to IKEA or LINAK.

## Features

- Lives in the system tray, starts with Windows (can be turned off)
- Switches between your sitting and standing heights every 30 or 60 minutes, or on a custom schedule with separate sitting and standing times
- Optionally aligns switches to full or half hours
- Two modes:
  - **Automatic**: a popup counts down (10 s by default) and then moves the desk. *Go now*, *+5 min* or *Cancel*.
  - **Reminder**: the popup only asks; the desk moves when you confirm.
- Skips switching while your PC is locked or idle, so the desk never moves when nobody is there
- Optional working-hours window
- Notices when you move the desk by hand and restarts the timer from there
- Test buttons in Settings to try both heights before saving

## Safety

The desk only moves after a countdown or your confirmation. During a move Deskflow watches the desk's position and speed, and it **gives up instead of forcing** when:

- the desk stops before reaching the target (for example the desk's own anti-collision kicked in),
- the desk doesn't start, or moves the wrong way (for example you pressed the panel),
- the move takes too long.

After such a stop it pauses automatic switching until you choose **Resume** in the tray menu. A stop command is always sent at the end of every move.

Still: keep the space under and above the desk clear, and don't rely on this near children or pets.

## Requirements

- Windows 10/11 with Bluetooth LE
- Python 3.12+

## Setup

1. Pair the desk once in Windows Bluetooth settings: hold the Bluetooth button on the desk panel until the blue light blinks, then add the device. Windows showing **"Not connected"** afterwards is normal for Bluetooth LE devices.
2. Close the IKEA / LINAK phone app (the desk accepts only one connection at a time).
3. Install and run:

   ```powershell
   pip install -r requirements.txt
   python -m deskflow
   ```

   or without a console window:

   ```powershell
   pythonw run_deskflow.pyw
   ```

On first start Deskflow finds the desk by itself. Click the tray icon to open **Settings**, set your sitting and standing heights (move the desk with its panel, then use **Use current**), and save.

Settings and the log are stored in `%APPDATA%\Deskflow`.

## Test scripts

- `test_connection.py` finds the desk and reads its height (does not move it).
- `test_move.py` raises the desk by 5 cm and lowers it again, after a 5 s countdown.

## License

GPL-3.0. See [LICENSE](LICENSE). Deskflow uses [PySide6-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets) (GPL-3.0), [PySide6](https://doc.qt.io/qtforpython/) (LGPL-3.0) and [Bleak](https://github.com/hbldh/bleak) (MIT).
