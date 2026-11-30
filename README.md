<h1 align="center">Deskflow</h1>

<p align="center">
  <b>Do you forget yourself sitting? Here's the fix.</b><br>
  A tiny Windows tray app that moves your standing desk up and down on a schedule,<br>
  so your body keeps moving while your mind stays on the work.
</p>

<p align="center">
  <img src="docs/popup-tip.png" alt="Deskflow popup: Time to stand up, with a tip to balance on one leg for 15 seconds" width="470">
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
- **Healthy tips:** every switch comes with a friendly, colorful nudge: drink some water, look out the window for 20 seconds, do 5 squats ("nobody is watching, probably"), roll your shoulders, take three deep breaths. There are 35 tips, matched to whether you're standing up or sitting down, and they never repeat back to back. You can turn them off in Settings.
- **Smart pauses:**
  - It doesn't move while your PC is locked or idle, because nobody is at the desk.
  - Pause for an hour or until tomorrow from the tray menu.
  - An optional working-hours window.
- **Follows you:** move the desk by hand with its panel, and Deskflow notices and restarts the timer from there.
- **Away from your desk:** take your laptop to the office and Deskflow notices the desk isn't nearby. You get one notification, the tray icon turns grey, and it quietly looks for the desk every few minutes. It reconnects by itself when you're back. Meanwhile it can still remind you to get up for a minute, with a healthy tip, on the same rhythm (or stay quiet, your choice).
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

Deskflow is built for desks with a **LINAK Bluetooth controller** and needs Windows 10 or 11 with Bluetooth LE.

### Tested with

Deskflow has been tested with a real **IKEA IDÅSEN** sit/stand desk.

| | |
|---|---|
| Desk | IKEA IDÅSEN sit/stand desk |
| Control panel | LINAK DPG1C with Bluetooth (label: item DPG11002-00, designed in Denmark) |
| Bluetooth name | `Desk ####` (a four-digit number) |
| Height range | 620–1270 mm (the desk reports height as an offset from 620 mm, in 0.1 mm steps) |
| Accuracy | Moved to 50 mm above and back again, it stopped exactly on target both times (778.7 → 828.7 → 778.7 mm) |
| Speed | About 50 mm per second at full speed, with smooth acceleration and braking handled by the desk |
| PC | Windows 11, built-in Bluetooth LE, Python 3.12, Bleak 3.1, PySide6 6.12 |

Other LINAK DPG1C desks will most likely work too, but haven't been tested yet. If you try one, please open an issue and share how it went.

> Unofficial app. Not affiliated with, endorsed by or connected to IKEA or LINAK.

<details>
<summary>Bluetooth details for the curious</summary>

What the IDÅSEN exposes over Bluetooth LE, as read from the tested desk:

| Service | UUID | Used for |
|---|---|---|
| Control | `99fa0001-…` | `99fa0002`: commands (wake up `FE 00`, stop `FF 00`) |
| DPG | `99fa0010-…` | panel communication (not used by Deskflow) |
| Reference output | `99fa0020-…` | `99fa0021`: current height and speed (little-endian `uint16` height in 0.1 mm above 620 mm, `int16` speed) |
| Reference input | `99fa0030-…` | `99fa0031`: target height; the desk drives there by itself while it keeps receiving it |

All UUIDs end in `-338a-1024-8a49-009c0215f78a`. The desk has no standard Device Information service, so model and firmware can't be read over Bluetooth.

The desk doesn't always include the LINAK service in its advertisement, so Deskflow also recognises it by its `Desk ####` name.

</details>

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

Built with [Bleak](https://github.com/hbldh/bleak) (Bluetooth LE), [PySide6](https://doc.qt.io/qtforpython/) and [PySide6-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets). Tip icons are [Microsoft Fluent Emoji](https://github.com/microsoft/fluentui-emoji) (MIT, see `deskflow/assets/tips/LICENSE-fluentui-emoji.txt`).
