<h1 align="center">Deskflow</h1>

<p align="center">
  <b>Do you forget yourself sitting? Here's the fix.</b><br>
  A tiny Windows tray app that moves your standing desk up and down on a schedule,<br>
  so your body keeps moving while your mind stays on the work.
</p>

<p align="center">
  <img src="docs/popup-countdown.png" alt="Deskflow countdown popup: Time to stand up. Desk moves to standing position in 10 s" width="450">
</p>

---

## Why

You bought a standing desk to stand more. Then you got into the flow, and three hours later you notice you never stood up. Most standing desks spend their lives at sitting height.

The aim is not to stand all day. It's to **change position often**. Sitting for hours on end is hard on the back, the neck and circulation, and standing still all day isn't great either. What helps is moving between the two regularly, without having to think about it.

That's what Deskflow does. Every 30 or 60 minutes (or whatever you choose) a small popup tells you it's time to switch and counts down. If you don't stop it, the desk moves by itself. You don't need willpower or a timer, and you can't simply forget.

## How it works

1. Deskflow sits quietly in the system tray, next to Slack and Dropbox, and starts with Windows.
2. When it's time to switch, a popup appears in the bottom-right corner:

   | Automatic mode | Reminder mode |
   |---|---|
   | <img src="docs/popup-countdown.png" alt="Countdown popup" width="360"> | <img src="docs/popup-reminder.png" alt="Reminder popup" width="360"> |
   | Counts down, then moves the desk. *Go now*, *+5 min* or *Cancel*. | Only asks. The desk moves when you click. |

3. The desk moves to your saved sitting or standing height, and the next switch is scheduled.

## Features

- **Two positions, one rhythm:** your sitting and standing heights, switched every 30 or 60 minutes, or on a custom schedule with separate sitting and standing times (for example 45 min sitting and 15 min standing).
- **Clock alignment:** optionally switch only on full or half hours.
- **Automatic or reminder mode:** let the desk move by itself, or just get nudged.
- **Smart pauses:**
  - It doesn't move while your PC is locked or idle, because nobody is at the desk.
  - Pause for an hour or until tomorrow from the tray menu.
  - An optional working-hours window.
- **Follows you:** move the desk by hand with its panel, and Deskflow notices and restarts the timer from there.
- **Easy setup:** it finds the desk by itself. Set a height with the desk panel, then click *Use current*. Use the *Sit* and *Stand* test buttons to try both heights before saving.

<p align="center">
  <img src="docs/settings.png" alt="Deskflow settings window" width="460">
</p>

## Safety first

A desk that moves by itself must never force anything. Deskflow:

- only moves after a **countdown** or **your confirmation**,
- watches the desk's position and speed during every move, and **gives up instead of pushing** if the desk:
  - stops early (for example the desk's own anti-collision kicked in),
  - doesn't start,
  - moves the wrong way (for example you pressed the panel),
  - takes too long,
- **never retries** a failed move. It pauses automatic switching until you choose *Resume* in the tray menu,
- always sends a **stop** command at the end of a move.

Pressing the desk panel during a move stops it. Still, keep the space under and above the desk clear, and don't rely on Deskflow near children or pets.

## Compatibility

Deskflow works with the **IKEA IDÅSEN** and other desks with a **LINAK Bluetooth controller** (DPG1C panel). It needs Windows 10 or 11 with Bluetooth LE.

> Unofficial app. Not affiliated with, endorsed by or connected to IKEA or LINAK.

## Getting started

**1. Pair the desk with Windows (once)**

Hold the Bluetooth button on the desk panel until the blue light blinks, then add the device in Windows Bluetooth settings. Windows showing **"Not connected"** afterwards is normal for Bluetooth LE devices. Deskflow connects only while it reads or moves the desk.

Close the IKEA / LINAK phone app first, because the desk accepts only one connection at a time.

**2. Install and run** (Python 3.12+)

```powershell
git clone https://github.com/istvan-kadar-dr/deskflow.git
cd deskflow
pip install -r requirements.txt
pythonw run_deskflow.pyw
```

Use `python -m deskflow` instead if you want to see a console.

**3. Set your heights**

Click the tray icon to open **Settings**. Move the desk with its panel to your sitting height, click **Use current** next to *Sitting height*, and do the same for standing. Try both with the **Sit** and **Stand** test buttons, then **Save**.

That's it. Now get back to work, and Deskflow will tell you when to move.

Settings and the log are stored in `%APPDATA%\Deskflow`.

## Test scripts

For checking the Bluetooth connection without the app:

- `test_connection.py` finds the desk and reads its height. It doesn't move the desk.
- `test_move.py` raises the desk by 5 cm and lowers it again, after a 5-second countdown.

## License

GPL-3.0. See [LICENSE](LICENSE).

Built with [Bleak](https://github.com/hbldh/bleak) (Bluetooth LE), [PySide6](https://doc.qt.io/qtforpython/) and [PySide6-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets).
