<h1 align="center">Deskflow</h1>

<p align="center">
  <b>Do you forget yourself sitting? Here's the fix.</b><br>
  A tiny app for Windows and macOS that moves your standing desk up and down on a schedule,<br>
  so your body keeps moving while your mind stays on the work.
</p>

<p align="center">
  <b>Windows 10 / 11</b> &nbsp;·&nbsp; <b>macOS 15 or newer</b> (Apple silicon) &nbsp;·&nbsp; <b>IKEA IDÅSEN</b> and other LINAK Bluetooth desks
</p>

<p align="center">
  <img src="docs/popup-tip.png" alt="Deskflow popup: Time to stand up, with a tip to balance on one leg for 15 seconds" width="470">
</p>

## Get started

**macOS**

1. Download the `.dmg` from the [latest release](https://github.com/istvan-kadar-dr/deskflow/releases/latest), open it, and drag **Deskflow** to **Applications**.
2. Open Deskflow. macOS blocks it the first time, because it isn't signed by Apple. Click **Done**, go to **System Settings → Privacy & Security**, and click **Open Anyway**.
3. Hold the Bluetooth button on the desk panel until it blinks. Open Deskflow, allow Bluetooth, and choose **Connect** when macOS asks to pair.
4. [Set your heights](#set-your-heights). Done!

**Windows**

1. Download `Deskflow-…-Windows-Setup.exe` from the [latest release](https://github.com/istvan-kadar-dr/deskflow/releases/latest) and run it. No admin rights needed.
2. Windows may warn *"Windows protected your PC"*, because the installer isn't signed. Click **More info**, then **Run anyway**.
3. Hold the Bluetooth button on the desk panel until it blinks, and add the desk in Windows Bluetooth settings.
4. Deskflow starts in the tray (bottom right). [Set your heights](#set-your-heights). Done!

<sub>Close the IKEA / LINAK phone app first. Something not working? See [Troubleshooting](#troubleshooting). Another desk? See [Compatibility](#compatibility).</sub>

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

3. The desk moves to your saved sitting or standing height, with a progress bar to follow along, and the next switch is scheduled.

## Features

- **Two positions, one rhythm:** your sitting and standing heights, switched every 30 or 60 minutes, or on a custom schedule with separate sitting and standing times (for example 45 min sitting and 15 min standing).
- **Clock alignment:** optionally switch only on full or half hours.
- **Automatic or reminder mode:** let the desk move by itself, or just get nudged.
- **Healthy tips:** every switch comes with a friendly, colorful nudge: drink some water, look out the window for 20 seconds, do 5 squats ("nobody is watching, probably"), roll your shoulders, take three deep breaths. There are 35 tips, matched to whether you're standing up or sitting down, and they never repeat back to back. You can turn them off in Settings.
- **Live progress:** while the desk moves, a bar along the bottom of the popup follows its real position and glides smoothly to the end.
- **Smart pauses:**
  - It doesn't move while your computer is locked or idle, because nobody is at the desk.
  - Pause for an hour or until tomorrow from the menu.
  - An optional working-hours window.
- **Follows you:** move the desk by hand with its panel, and Deskflow notices and restarts the timer from there.
- **Away from your desk:** take your laptop to the office and Deskflow notices the desk isn't nearby. You get one notification, the icon turns grey, and it quietly looks for the desk every few minutes. It reconnects by itself when you're back. Meanwhile you're sitting at a normal desk, so on the same rhythm it gives you a short stand-up task: 10 squats, a walk to the window, a glass of water drunk standing (or it stays quiet, your choice).
- **One computer in control:** Settings and the menu show whether this computer is connected to the desk, with a *Connect* / *Disconnect* button. The desk accepts one connection at a time, so whichever computer holds it is the only one that can move the desk.
- **Easy setup:** it finds the desk by itself. Set a height with the desk panel, then click *Use current*. Use the *Sit* and *Stand* test buttons to try both heights before saving.

<p align="center">
  <img src="docs/settings.png" alt="Deskflow settings window" width="460">
</p>

The look follows the light or dark mode of your system.

## Safety first

A desk that moves by itself must never force anything. Deskflow:

- only moves after a **countdown** or **your confirmation**,
- watches the desk's position and speed during every move, and **gives up instead of pushing** if the desk:
  - stops early (for example the desk's own anti-collision kicked in),
  - doesn't start,
  - moves the wrong way (for example you pressed the panel),
  - takes too long,
- **never retries** a failed move. It pauses automatic switching until you choose *Resume* in the menu,
- always sends a **stop** command at the end of a move,
- never goes outside the height range of your type of desk.

These rules are the same for every desk. A [driver](#add-your-desk) can't switch them off.

Pressing the desk panel during a move stops it. Still, keep the space under and above the desk clear, and don't rely on Deskflow near children or pets.

> **Set your own heights before the first switch.** Deskflow starts in automatic mode with 780 mm for sitting and 1100 mm for standing.

## Compatibility

Deskflow currently supports desks with a **LINAK Bluetooth controller**, such as the IKEA IDÅSEN. It needs a computer with Bluetooth LE running Windows 10 or 11, or macOS. The macOS download is for macOS 15 or newer on Apple silicon (M1 or later), and has been used with a desk on macOS 26. On macOS 15, automated builds check that the app starts.

There is no common Bluetooth language for standing desks: nearly every maker has its own. But only one small file in Deskflow knows about LINAK, so **you can [add your own desk](#add-your-desk)**.

| Desk | Works? |
|---|---|
| IKEA IDÅSEN | Yes, tested |
| Other desks with a LINAK DPG1C panel | Probably, not tested |
| Other LINAK panels | Unknown, they may expect a different start |
| Other Bluetooth desks | Not yet, they need a [driver](#add-your-desk) |
| Desks without Bluetooth | No |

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

Intel Macs and older macOS versions haven't been tested, but you can try to [build the app](#build-it-on-macos) there. If you try another desk, please open an issue and share how it went.

> Unofficial app. Not affiliated with, endorsed by or connected to IKEA, LINAK or any other desk maker.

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

## Install on Windows

**1. Pair the desk (once)**

Hold the Bluetooth button on the desk panel until the blue light blinks, then add the device in Windows Bluetooth settings. Windows showing **"Not connected"** afterwards is normal for Bluetooth LE devices. Deskflow connects by itself and shows the real state in its settings.

**2. Install**

Run `Deskflow-…-Windows-Setup.exe` from the [latest release](https://github.com/istvan-kadar-dr/deskflow/releases/latest). It installs for your user only, into `%LOCALAPPDATA%\Programs\Deskflow`, and adds Deskflow to the Start menu and to *Settings → Apps*, where you can uninstall it. Prefer not to install? The `…-Windows-x64.zip` in the same release runs from any folder: unzip it and start `Deskflow.exe`.

The installer isn't code-signed, so Windows SmartScreen may show *"Windows protected your PC"* the first time. Click **More info → Run anyway**.

**Or run it from source** (needs Python 3.12 or newer)

```powershell
git clone https://github.com/istvan-kadar-dr/deskflow.git
cd deskflow
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw run_deskflow.pyw
```

Use `.venv\Scripts\python -m deskflow` instead if you want to see a console. Settings and the log are stored in `%APPDATA%\Deskflow`; if Deskflow ever fails to start, the reason is in `crash.log` there.

*Start with Windows* adds a Task Scheduler task called **Deskflow** that starts it 10 seconds after you sign in. Install into the project's `.venv` as above: packages installed with `pip install --user` from inside a sandboxed app (for example an app-store terminal or an AI coding app) may be invisible to programs started by Windows at sign-in.

Then [set your heights](#set-your-heights).

## Install on macOS

The short version is in [Get started](#get-started). Some details:

- **Download:** the app isn't notarised by Apple, so you have to allow it once under *Privacy & Security*. If you'd rather not, [build it yourself](#build-it-on-macos).
- **Pairing:** you don't have to add the desk in macOS Bluetooth settings, and it may not even show up there. When macOS asks to pair, choose **Connect within 30 seconds**. You only need to do this once.
- **Missed it?** Put the desk in pairing mode again and click **Connect** in Deskflow's settings. If no desk was found, click **Find desk**, then **Save**.

Deskflow lives in the menu bar, without a Dock icon. The icon shows what's going on:

<p align="center">
  <img src="docs/macos-menu-bar-icons.png" alt="Menu bar icons: sitting, standing, paused, needs attention, desk not nearby" width="560">
</p>

Settings and the log are stored in `~/Library/Application Support/Deskflow`.

**Updating:** quit Deskflow from its menu and replace the app with the new one. macOS may ask for Bluetooth access again.

**Uninstalling:** turn off *Open at login* and save, quit Deskflow, then delete the app and `~/Library/Application Support/Deskflow`.

### Build it on macOS

You need Python 3.12 or newer. If your `python3` is older, add `PYTHON=python3.13` before the last command.

```bash
git clone https://github.com/istvan-kadar-dr/deskflow.git
cd deskflow
./packaging/macos/build.sh
```

This puts `Deskflow.app` in the `Applications` folder of your home folder. To update, quit Deskflow, run `git pull`, then the script again.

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
- **Closing the lid is safe:** the moment the computer locks, goes to sleep or turns its screen off, Deskflow lets go of the desk, so a sleeping laptop can't keep it. It connects again only after you've used that computer again, not on a wake-up without anyone there.
- **If no computer can see the desk:** something still holds it, or its controller is stuck. Unplug the desk from the wall for 30 seconds; it shows up again right after.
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
| **Something else** | Look in `deskflow.log` in the settings folder (`%APPDATA%\Deskflow` on Windows, `~/Library/Application Support/Deskflow` on macOS). It records each switch and why one was held back. |

## For developers

Run from source without building the app (on macOS the terminal needs Bluetooth access, and *Open at login* only works in the built app):

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m deskflow
```

Three ways to test:

- `python -m unittest` checks the safety rules and the drivers. It needs no desk.
- `python test_connection.py` finds the desk and reads its height. It doesn't move the desk.
- `python test_move.py` raises the desk by 5 cm and lowers it again, after a 5-second countdown.

Quit Deskflow before the last two, because the desk accepts only one connection.

### How it's built

Deskflow has three layers. Only the bottom one depends on the type of desk.

```mermaid
flowchart TD
    A["<b>App</b><br>app.py, scheduler.py, popup.py, settings_window.py<br>When to move, and everything you see"]
    B["<b>Connection and safety</b><br>desk.py, safe_move.py<br>Connect, hold, pair, move step by step, give up when something is wrong"]
    C["<b>Driver, one per type of desk</b><br>desks/linak.py, desks/your_desk.py<br>Which Bluetooth bytes mean read, go and stop"]
    A --> B --> C
```

| File | What it does | Depends on the desk? |
|---|---|---|
| `deskflow/app.py` | Tray / menu bar app; ties everything together | No |
| `deskflow/scheduler.py` | When to switch, and whether you're at the computer | No |
| `deskflow/popup.py`, `settings_window.py`, `tips.py`, `icons.py` | Everything you see | No |
| `deskflow/desk.py` | Bluetooth connection, Connect / Disconnect, pairing | No |
| `deskflow/safe_move.py` | Moves a desk, with all the safety checks | No |
| `deskflow/desks/base.py` | What a driver has to provide | No |
| `deskflow/desks/__init__.py` | The list of drivers | One line per desk |
| **`deskflow/desks/linak.py`** | **LINAK / IKEA IDÅSEN driver** | **Yes** |
| `deskflow/desks/_template.py` | Starting point for a new driver | – |
| `deskflow/macos.py`, `power_events.py`, `autostart.py` | What differs between Windows and macOS | No |
| `packaging/macos/` | Builds `Deskflow.app` with PyInstaller | No |
| `packaging/windows/` | Builds `Deskflow.exe` with PyInstaller, and the installer with Inno Setup (`build.ps1 -Out out -Installer`) | No |
| `.github/workflows/` | Tests every change on Windows and macOS, and builds a draft release when a version tag is pushed | No |

## Add your desk

You write one file and add one line. The schedule, the popup, the settings, the connection and the safety checks come for free.

**1. Find out how your desk talks**

List what it offers over Bluetooth (read-only, nothing moves):

```bash
python test_connection.py                        # see the names of nearby devices
python test_connection.py --inspect "My Desk"    # list its services and characteristics
```

What the bytes mean is usually the hard part. Search for the brand together with *Bluetooth protocol* or *Home Assistant*: many desks have already been worked out. Check the licence before you copy code, and compare with what the panel shows. You need to know how to **read the height**, **make it go** and **stop it**.

**2. Write the driver**

Copy `deskflow/desks/_template.py` to, say, `deskflow/desks/mydesk.py` and fill in:

| Part | What it's for |
|---|---|
| `id`, `label` | Internal name (never change it later) and the name people see |
| `min_height_mm`, `max_height_mm` | The real range. Deskflow refuses to go outside it |
| `service_uuids`, `matches_name()` | How to recognise the desk while searching. Be specific with names, so other devices don't match |
| `required_characteristics` | Checked after connecting. If one is missing, the device is refused |
| `needs_pairing`, `pairing_hint` | Whether reading needs pairing, and what to tell the user |
| `open()`, `close()` | Optional, for example to subscribe to height notifications |
| `read()` | Current height in mm above the floor, and speed (0 still, + up, − down). Always fresh |
| `prepare_move()` | Optional, for example to wake the desk up |
| `drive()` | Keep going towards the target. Called about 5 times a second |
| `stop()` | Stop right away. Always called at the end |
| `tolerance_mm`, `…_timeout_s` | Adjust only if the desk needs it |

There are two kinds of desk:

- **It accepts a target height** (like LINAK): `drive()` sends the target. See `linak.py`, it's about 50 lines.
- **It only knows up, down and stop:** `drive()` sends up or down, and stops a little before the target, because the desk coasts. The template shows this. Measure how far yours coasts.

**3. Add it to the list** in `deskflow/desks/__init__.py`:

```python
from .mydesk import MyDesk

DRIVERS: list[type[DeskDriver]] = [LinakDesk, MyDesk]
```

**4. Test, in this order**

1. `python -m unittest` checks that the driver is complete.
2. `python test_connection.py`: does the height match a tape measure?
3. Clear the space around the desk, put it at mid-height, keep a hand on the panel, then run `python test_move.py`.
4. During a move, **press the panel**, and in another one **switch off Bluetooth**. The desk must stop both times.
5. Use the app in *Remind me only* mode for a few days before you let it move by itself.

**Rules for a driver**

- **Never hide a lost desk.** If `read()` gets no answer it must fail, not repeat the last height. The safety checks rely on it.
- **Prefer a command that runs out.** The desk should stop by itself when `drive()` isn't repeated, in case the computer crashes. If yours keeps going until it's told to stop, don't use it for automatic moves.
- **Don't move in `open()` or `read()`.** They also run when nobody expects a move.
- **Don't loosen the limits to make an error go away.** Find out why the desk does that first.

Works? Please open a pull request with the desk, the panel and what you tested. Only desks tried on real hardware go on the list.

## License

GPL-3.0. See [LICENSE](LICENSE).

Built with [Bleak](https://github.com/hbldh/bleak) (Bluetooth LE), [PySide6](https://doc.qt.io/qtforpython/) and [PySide6-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets). Tip icons are [Microsoft Fluent Emoji](https://github.com/microsoft/fluentui-emoji) (MIT, see `deskflow/assets/tips/LICENSE-fluentui-emoji.txt`).
