<h1 align="center">Deskflow</h1>

<p align="center">
  <b>Don't sit all day.</b><br>
  Deskflow reminds you to get up and move, on a rhythm you choose.<br>
  Got a standing desk? Then it moves the desk for you too.
</p>

<p align="center">
  <b>Windows 10 / 11</b> &nbsp;·&nbsp; <b>macOS 15 or newer</b> (Apple silicon) &nbsp;·&nbsp; works <b>with or without</b> a standing desk
</p>

<table align="center">
  <tr>
    <td align="center"><img src="docs/popup-break.png" alt="Movement break: Time to stand up. You've been sitting for 30 min. Stand up and do 10 squats." width="380"></td>
    <td align="center"><img src="docs/popup-tip.png" alt="Standing desk: Time to stand up. Desk moves to standing position in 10 s, with a tip to balance on one leg." width="380"></td>
  </tr>
  <tr>
    <td align="center"><sub><b>No standing desk:</b> a movement break</sub></td>
    <td align="center"><sub><b>Standing desk:</b> the desk goes up by itself</sub></td>
  </tr>
</table>

**Use:** [Why](#why) · [Two ways to use it](#two-ways-to-use-it) · [Get started](#get-started) · [Settings](#what-you-can-set) · [Safety](#safety-first)<br>
**Details:** [Compatibility](#compatibility) · [Windows](#install-on-windows) · [macOS](#install-on-macos) · [Heights](#set-your-heights) · [Several computers](#switching-between-computers) · [Troubleshooting](#troubleshooting)<br>
**Develop:** [Run and test](#for-developers) · [How it's built](#how-its-built) · [Add your desk](#add-your-desk) · [License](#license)

## Why

Sitting for hours on end is bad for you: for your back, your neck, your circulation, and your energy in the afternoon. The fix isn't heroic: **get up and change position regularly**, every half hour or hour, even if just for a minute.

The hard part is remembering. You get into the flow, and three hours later you notice you haven't moved. Deskflow takes that off your mind: it sits quietly in the tray (Windows) or the menu bar (macOS), and when it's time, it tells you, with a small, concrete thing to do.

## Two ways to use it

| | **Without a standing desk** | **With a standing desk** |
|---|---|---|
| What happens | A **movement break**: a popup asks you to stand up, with a short task | Your **desk switches** between sitting and standing height |
| Example | *"Stand up and do 10 squats. Your chair will still be there."* | *"Desk moves to standing position in 10 s"*, with a tip like *"Balance on one leg for 15 seconds"* |
| You do | Do the task, click **Done** (or **+5 min**, **Skip**) | Nothing: the desk moves after a countdown. Or choose *Remind me only* and click to move it |
| Setup | None. Install and go | Pair the desk once and set your two heights |

**Picks the mode by itself:**
- Desk in reach (e.g. at home): the **desk moves**.
- No desk in reach (e.g. a laptop at the office): **movement breaks**.
- Switches back automatically when the desk is in reach again.

### Without a standing desk: movement breaks

- **On your rhythm:** every 30 or 60 minutes, or whatever you set.
- **A concrete task each time**, one of 34:
  - **Move:** 10 squats, calf raises, knee raises, march in place, one flight of stairs, walk over to a colleague
  - **Stretch:** reach for the ceiling, roll your shoulders, twist and bend gently, open your chest
  - **Eyes and water:** stare out of the window for a minute, refill your water and drink it standing
- **Done / +5 min / Skip:** answer when it suits you.
- **Walk away freely:** the popup waits while the computer is locked, so you can click *Done* when you're back.
- **Keeps the rhythm:** with breaks on the clock, a 14:30 break done at 14:41 is still followed by 15:00.

### With a standing desk: the desk moves

- **Sitting and standing height** switched on your rhythm.
- **Countdown first:** *Go now*, *+5 min* or *Cancel*, then the desk moves.
- **Or just a reminder:** with *Remind me only*, the desk moves when you click.
- **Live progress bar** that follows the desk's real position.
- **A friendly tip** with every switch: drink some water, unclench your jaw, do 5 squats ("nobody is watching, probably").
- **Careful:** moves only after a countdown or your click, and **stops instead of pushing** as soon as anything is off. See [Safety first](#safety-first).
- **Supported desks:** IKEA IDÅSEN and other desks with a LINAK Bluetooth controller.

### Another standing desk?

- **Only one small file** in Deskflow knows about LINAK.
- **Everything else works for any desk:** schedule, popups, settings, connection, safety checks.
- **Feel free to add yours:** [Add your desk](#add-your-desk) shows how, usually in about 50 lines. Pull requests are very welcome.

## Get started

**Windows**

1. Download `Deskflow-…-Windows-Setup.exe` from the [latest release](https://github.com/istvan-kadar-dr/deskflow/releases/latest) and run it. No admin rights needed.
2. Windows may warn *"Windows protected your PC"*, because the installer isn't signed. Click **More info**, then **Run anyway**.
3. Deskflow starts in the tray (bottom right) and starts with Windows from now on. **No standing desk? You're done.** The first movement break comes in an hour; click the tray icon to change the rhythm.
4. **Standing desk:** hold the Bluetooth button on the desk panel until it blinks and add the desk in Windows Bluetooth settings. Deskflow finds it; then [set your heights](#set-your-heights).

**macOS**

1. Download the `.dmg` from the [latest release](https://github.com/istvan-kadar-dr/deskflow/releases/latest), open it, and drag **Deskflow** to **Applications**.
2. Open Deskflow. macOS blocks it the first time, because it isn't signed by Apple. Click **Done**, go to **System Settings → Privacy & Security**, and click **Open Anyway**.
3. Allow Bluetooth when asked (Deskflow uses it to look for a desk). **No standing desk? You're done.**
4. **Standing desk:** hold the Bluetooth button on the desk panel until it blinks, and choose **Connect** when macOS asks to pair. Then [set your heights](#set-your-heights).

<sub>Close the IKEA / LINAK phone app first: the desk accepts one connection at a time. Something not working? See [Troubleshooting](#troubleshooting).</sub>

## What you can set

<p align="center">
  <img src="docs/settings.png" alt="Deskflow settings window" width="460">
</p>

- **Rhythm:** every 30 or 60 minutes, or custom, with separate sitting and standing times (for example 45 minutes sitting, 15 standing).
- **On the clock:** optionally only on full or half hours. It's offered when your times fit the clock.
- **Automatic or reminder** (standing desk): move after a countdown, or only ask.
- **Healthy tips** with every desk switch, on or off.
- **Movement breaks** when there's no desk nearby: *Remind me to move* or *Stay quiet*.
- **Smart pauses:**
  - Nothing happens while your computer is locked or you're away (no keyboard or mouse for a few minutes).
  - Pause for an hour or until tomorrow from the menu.
  - An optional working-hours window.
- **Start with Windows / Open at login**, on by default.

Moved the desk by hand with its panel? Deskflow notices and counts from there. The look follows your system's light or dark mode.

## Safety first

This is about the standing desk mode. A desk that moves by itself must never force anything. Deskflow:

- only moves after a **countdown** or **your confirmation**,
- watches the desk's position and speed during every move, and **gives up instead of pushing** if the desk:
  - stops early (for example the desk's own anti-collision kicked in),
  - doesn't start,
  - moves the wrong way (for example you pressed the panel),
  - takes too long,
- **never retries** a failed move. It pauses automatic switching until you choose *Resume* in the menu,
- always sends a **stop** command at the end of a move,
- never goes outside the height range of your type of desk,
- doesn't start a move while your computer is locked or you're away (with *Skip when I'm away*, on by default), and lets go of the desk when the computer locks or sleeps.

These rules are the same for every desk. A [driver](#add-your-desk) can't switch them off.

Pressing the desk panel during a move stops it. Still, keep the space under and above the desk clear, and don't rely on Deskflow near children or pets.

> **Set your own heights before the first switch.** Deskflow starts in automatic mode with 780 mm for sitting and 1100 mm for standing.

## Compatibility

Deskflow runs on Windows 10 or 11, and on macOS 15 or newer on Apple silicon (M1 or later). Movement breaks work on any such computer. For the standing desk mode, the computer needs Bluetooth LE, and the desk needs a **LINAK Bluetooth controller**, such as the IKEA IDÅSEN.

There is no common Bluetooth language for standing desks: nearly every maker has its own. But only one small file in Deskflow knows about LINAK, so **you can [add your own desk](#add-your-desk)**.

| Desk | Works? |
|---|---|
| No standing desk | Yes: movement breaks |
| IKEA IDÅSEN | Yes, tested |
| Other desks with a LINAK DPG1C panel | Probably, not tested |
| Other LINAK panels | Unknown, they may expect a different start |
| Other Bluetooth desks | Not yet, they need a [driver](#add-your-desk) |
| Desks without Bluetooth | Use movement breaks, and move the desk with its panel |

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

## Install on Windows

The short version is in [Get started](#get-started). Some details:

- **Installer:** `Deskflow-…-Windows-Setup.exe` installs for your user only, into `%LOCALAPPDATA%\Programs\Deskflow`, and adds Deskflow to the Start menu and to *Settings → Apps*, where you can uninstall it. Uninstalling keeps your settings.
- **No install:** the `…-Windows-x64.zip` in the same release runs from any folder: unzip it and start `Deskflow.exe`.
- **SmartScreen:** the installer isn't code-signed, so Windows may show *"Windows protected your PC"* the first time. Click **More info → Run anyway**.
- **Pairing the desk:** hold the Bluetooth button on the desk panel until the blue light blinks, then add the device in Windows Bluetooth settings. Windows showing **"Not connected"** afterwards is normal for Bluetooth LE devices. Deskflow connects by itself and shows the real state in its settings.
- **Start with Windows** adds a Task Scheduler task called **Deskflow** that starts it 10 seconds after you sign in.

Settings and the log are stored in `%APPDATA%\Deskflow`. If Deskflow ever fails to start, the reason is in `crash.log` there.

**Run it from source** (needs Python 3.12 or newer)

```powershell
git clone https://github.com/istvan-kadar-dr/deskflow.git
cd deskflow
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\pythonw run_deskflow.pyw
```

Use `.venv\Scripts\python -m deskflow` instead if you want to see a console. Install into the project's `.venv` as above: packages installed with `pip install --user` from inside a sandboxed app (for example an app-store terminal or an AI coding app) may be invisible to programs started by Windows at sign-in.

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

Only for the standing desk mode.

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
- Use the same Deskflow version on all computers.

## Troubleshooting

| Problem | What to do |
|---|---|
| **No desk found, or "Desk not visible"** | Close the phone app and choose *Disconnect* in Deskflow on other computers. If the desk isn't paired yet, then hold the Bluetooth button on the panel until the light blinks and search again. |
| **No computer can see the desk** | Unplug the desk from the wall for 30 seconds. |
| **Deskflow doesn't start when I sign in** | Check *Start with Windows* / *Open at login* in Settings. On Windows, look at `crash.log` in `%APPDATA%\Deskflow`. |
| **macOS: the desk isn't in Bluetooth settings** | That's fine. Pair through Deskflow, as described [above](#install-on-macos). |
| **macOS: "The desk isn't paired with this Mac"** | Put the desk in pairing mode, click **Connect** in Deskflow, then **Connect** in the macOS dialog within 30 seconds. |
| **macOS: Bluetooth access was denied** | Turn on Deskflow under *System Settings → Privacy & Security → Bluetooth*, then reopen it. |
| **macOS: no icon in the menu bar** | With many icons, the notch can hide it. Quit a few other menu bar apps. |
| **"Desk stopped", switching is paused** | Check that nothing is in the way, then choose *Resume* in the menu. |
| **Something else** | Look in `deskflow.log` in the settings folder (`%APPDATA%\Deskflow` on Windows, `~/Library/Application Support/Deskflow` on macOS). It records each switch and break, and why one was held back. |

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
| `deskflow/popup.py`, `settings_window.py`, `tips.py`, `icons.py` | Everything you see, and the tips and stand-up tasks | No |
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
