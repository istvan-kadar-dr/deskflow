<h1 align="center">Deskflow</h1>

<p align="center">
  <b>Do you forget yourself sitting? Here's the fix.</b><br>
  A tiny app for Windows and macOS that moves your standing desk up and down on a schedule,<br>
  so your body keeps moving while your mind stays on the work.
</p>

<p align="center">
  <a href="#install-on-windows">Windows</a> ·
  <a href="#install-on-macos">macOS</a> ·
  <a href="#set-your-heights">First setup</a> ·
  <a href="#safety-first">Safety</a> ·
  <a href="#troubleshooting">Troubleshooting</a>
</p>

<p align="center">
  <img src="docs/popup-tip.png" alt="Deskflow popup on Windows: Time to stand up, with a tip to balance on one leg for 15 seconds" width="400">
  <img src="docs/macos-popup.png" alt="The same Deskflow popup on macOS, in dark mode" width="380">
</p>

---

## Why

You bought a standing desk to stand more. Then you got into the flow, and three hours later you notice you never stood up. Most standing desks spend their lives at sitting height.

The aim is not to stand all day. It's to **change position often**. Sitting for hours on end is hard on the back, the neck and circulation, and standing still all day isn't great either. What helps is moving between the two regularly, without having to think about it.

That's what Deskflow does. Every 30 or 60 minutes (or whatever you choose) a small popup tells you it's time to switch and counts down. If you don't stop it, the desk moves by itself. You don't need willpower or a timer, and you can't simply forget.

## How it works

1. Deskflow sits quietly in the system tray (Windows) or the menu bar (macOS), and starts when you log in.
2. When it's time to switch, a popup appears in the bottom-right corner on Windows, or the top-right corner on macOS:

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
  - It doesn't move while your computer is locked or idle, because nobody is at the desk.
  - Pause for an hour or until tomorrow from the menu.
  - An optional working-hours window.
- **Follows you:** move the desk by hand with its panel, and Deskflow notices and restarts the timer from there.
- **Away from your desk:** take your laptop to the office and Deskflow notices the desk isn't nearby. You get one notification, the icon turns grey, and it quietly looks for the desk every few minutes. It reconnects by itself when you're back. Meanwhile it can still remind you to get up for a minute, with a healthy tip, on the same rhythm (or stay quiet, your choice).
- **One computer in control:** Settings and the menu show whether this computer is connected to the desk, with a *Connect* / *Disconnect* button. The desk accepts one connection at a time, so whichever computer holds it is the only one that can move the desk.
- **Easy setup:** it finds the desk by itself. Set a height with the desk panel, then click *Use current*. Use the *Sit* and *Stand* test buttons to try both heights before saving.

| Settings on Windows | Settings on macOS |
|---|---|
| <img src="docs/settings.png" alt="Deskflow settings window on Windows" width="380"> | <img src="docs/macos-settings.png" alt="Deskflow settings window on macOS, in dark mode" width="380"> |

The look follows the light or dark mode of your system.

### Windows and macOS side by side

The schedule, the settings and the safety rules are the same on both. The rest follows each system:

| | Windows | macOS |
|---|---|---|
| Icon | System tray | Menu bar, no Dock icon |
| Open Settings | Click the icon, or use its menu | Click the icon, then *Settings* |
| Popup | Bottom-right | Top-right, on every Space |
| Starts at login with | *Start with Windows* (registry Run key) | *Open at login* (LaunchAgent) |
| Runs from | Python | `Deskflow.app`, built on your Mac |
| Pairing | In Windows Bluetooth settings | macOS asks when Deskflow connects |
| Settings and log | `%APPDATA%\Deskflow` | `~/Library/Application Support/Deskflow` |

On macOS the icon is monochrome, like the others in the menu bar:

<p align="center">
  <img src="docs/macos-menu-bar-icons.png" alt="Menu bar icons: sitting, standing, paused, needs attention, desk not nearby" width="560">
</p>

## Safety first

A desk that moves by itself must never force anything. Deskflow:

- only moves after a **countdown** or **your confirmation**,
- watches the desk's position and speed during every move, and **gives up instead of pushing** if the desk:
  - stops early (for example the desk's own anti-collision kicked in),
  - doesn't start,
  - moves the wrong way (for example you pressed the panel),
  - takes too long,
- **never retries** a failed move. It pauses automatic switching until you choose *Resume* in the menu,
- always sends a **stop** command at the end of a move.

Pressing the desk panel during a move stops it. Still, keep the space under and above the desk clear, and don't rely on Deskflow near children or pets.

> **Set your own heights before the first switch.** Deskflow starts in automatic mode with 780 mm for sitting and 1100 mm for standing.

## Compatibility

Deskflow is built for desks with a **LINAK Bluetooth controller**. It needs a computer with Bluetooth LE running Windows 10 or 11, or macOS.

### Tested with

Deskflow has been tested with a real **IKEA IDÅSEN** sit/stand desk.

| | |
|---|---|
| Desk | IKEA IDÅSEN sit/stand desk |
| Control panel | LINAK DPG1C with Bluetooth (label: item DPG11002-00, designed in Denmark) |
| Bluetooth name | `Desk ####` (a four-digit number) |
| Height range | 620–1270 mm (the desk reports height as an offset from 620 mm, in 0.1 mm steps) |
| Accuracy | Windows: 50 mm up and back again, exactly on target both times (778.7 → 828.7 → 778.7 mm). macOS: lowered to 780 mm, stopped at 780.0 mm |
| Speed | About 50 mm per second at full speed, with smooth acceleration and braking handled by the desk |
| Windows | Windows 11, built-in Bluetooth LE, Python 3.12, Bleak 3.1, PySide6 6.12 |
| macOS | macOS 26.3 on a MacBook Air (M1), Python 3.14, Bleak 3.1, PySide6 6.12 |

Intel Macs and older macOS versions haven't been tested. Other LINAK DPG1C desks will most likely work too, but haven't been tested yet either. If you try one, please open an issue and share how it went.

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

Reading the height needs a paired (encrypted) connection. macOS has no API to start pairing, so the first read is what makes the system ask. macOS also hides Bluetooth addresses: the desk gets an identifier that is only valid on that Mac, so `config.json` can't be copied between computers as it is.

</details>

## Before you install

- **Close the IKEA / LINAK phone app.** The desk accepts only one connection at a time.
- **More than one computer?** Use the same Deskflow version on all of them. See [Switching between computers](#switching-between-computers).
- You need **Python 3.12 or newer**.

## Install on Windows

**1. Pair the desk (once)**

Hold the Bluetooth button on the desk panel until the blue light blinks, then add the device in Windows Bluetooth settings. Windows showing **"Not connected"** afterwards is normal for Bluetooth LE devices. Deskflow connects by itself and shows the real state in its settings.

**2. Install and run**

```powershell
git clone https://github.com/istvan-kadar-dr/deskflow.git
cd deskflow
pip install -r requirements.txt
pythonw run_deskflow.pyw
```

Use `python -m deskflow` instead if you want to see a console.

Then [set your heights](#set-your-heights).

## Install on macOS

**1. Build and install the app**

```bash
git clone https://github.com/istvan-kadar-dr/deskflow.git
cd deskflow
./packaging/macos/build.sh
```

This builds `Deskflow.app` and puts it in the `Applications` folder of your home folder. If your `python3` is older than 3.12, point the script to a newer one, for example `PYTHON=python3.13 ./packaging/macos/build.sh`.

**2. Put the desk in pairing mode**

Hold the Bluetooth button on the desk panel until the light blinks. You don't have to add the desk in macOS Bluetooth settings, and it may not even show up there.

**3. Open the app and pair**

```bash
open ~/Applications/Deskflow.app
```

Allow Bluetooth when macOS asks. Deskflow then looks for the desk and connects to it. When macOS asks to pair, choose **Connect within 30 seconds**. You only need to do this once.

If you missed it, put the desk in pairing mode again and click **Read** in Deskflow's settings. If no desk was found, click **Find desk**, then **Save**.

Then [set your heights](#set-your-heights).

**Updating:** quit Deskflow from its menu, run `git pull`, then run `./packaging/macos/build.sh` again. macOS may ask for Bluetooth access again, because the app is only signed locally.

**Uninstalling:** turn off *Open at login* and save, quit Deskflow, then delete `~/Applications/Deskflow.app`, `~/Library/Application Support/Deskflow` and the build files in `~/Library/Caches/deskflow-build`.

## Set your heights

1. Open **Settings** from the Deskflow icon.
2. Move the desk with its panel to your sitting height, click **Read**, and when the new height appears, click **Use current** next to *Sitting height*.
3. Do the same for standing.
4. Try both with the **Sit** and **Stand** test buttons. The desk moves right away.
5. Click **Save**.

That's it. Now get back to work, and Deskflow will tell you when to move.

## Switching between computers

Deskflow keeps the desk connected while you're at the computer. Meanwhile other devices can't see the desk, so only this computer controls it.

- **To hand the desk over,** choose **Disconnect** on the first computer and **Connect** on the second. A disconnected computer leaves the desk alone, also after a restart, until you choose *Connect* there.
- **It also happens by itself:** with *Skip when I'm away* on, Deskflow lets go of the desk when the computer is locked or idle. A computer you haven't disconnected connects when you're back at it and the desk is free.
- **A connected computer can't be pushed off from another one.** Bluetooth has no such command, and the desk doesn't say who is connected to it. Disconnect or lock the first computer.
- The phone app can't connect either while Deskflow holds the desk. Choose *Disconnect* first.

## Troubleshooting

| Problem | What to do |
|---|---|
| **No desk found, or "Desk not visible"** | Close the phone app and choose *Disconnect* in Deskflow on other computers. If the desk isn't paired yet, then hold the Bluetooth button on the panel until the light blinks and search again. |
| **macOS: the desk isn't in Bluetooth settings** | That's fine. Pair through Deskflow, as described [above](#install-on-macos). |
| **macOS: "The desk isn't paired with this Mac"** | Put the desk in pairing mode, click **Connect** in Deskflow, then **Connect** in the macOS dialog within 30 seconds. |
| **macOS: Bluetooth access was denied** | Turn on Deskflow under *System Settings → Privacy & Security → Bluetooth*, then reopen it. |
| **macOS: no icon in the menu bar** | With many icons, the notch can hide it. Quit a few other menu bar apps. |
| **"Desk stopped", switching is paused** | Check that nothing is in the way, then choose *Resume* in the menu. |
| **Something else** | Look in `deskflow.log` in the [settings folder](#windows-and-macos-side-by-side). It records each switch and why one was held back. |

## For developers

Run from source without building the app (on macOS the terminal needs Bluetooth access, and *Open at login* only works in the built app):

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m deskflow
```

Two scripts check the Bluetooth connection without the app:

- `test_connection.py` finds the desk and reads its height. It doesn't move the desk.
- `test_move.py` raises the desk by 5 cm and lowers it again, after a 5-second countdown.

| File | What it does |
|---|---|
| `deskflow/app.py` | Tray / menu bar app; ties everything together |
| `deskflow/desk.py` | Bluetooth control and the safety checks during a move |
| `deskflow/scheduler.py` | When to switch, and whether you're at the computer |
| `deskflow/popup.py`, `deskflow/settings_window.py` | The popup and the settings window |
| `deskflow/macos.py` | macOS only: idle time, screen lock, menu bar app behaviour |
| `deskflow/autostart.py` | Start at login on both systems |
| `packaging/macos/` | Builds `Deskflow.app` with PyInstaller |

## License

GPL-3.0. See [LICENSE](LICENSE).

Built with [Bleak](https://github.com/hbldh/bleak) (Bluetooth LE), [PySide6](https://doc.qt.io/qtforpython/) and [PySide6-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets). Tip icons are [Microsoft Fluent Emoji](https://github.com/microsoft/fluentui-emoji) (MIT, see `deskflow/assets/tips/LICENSE-fluentui-emoji.txt`).
