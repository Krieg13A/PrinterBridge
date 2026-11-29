# Printer Bridge

A tiny Mac app that sends a file straight to a network printer. No manufacturer
software, no login, no registration, and no internet connection needed.

It finds printers on your Wi-Fi/network automatically, you pick one, choose a file,
and click **Print**.

---

## Before you start: will it work with your printer?

Printer Bridge sends your file directly to the printer (raw printing on TCP port 9100).
That only works if the printer understands the data it receives.

| Printer type | Works? |
|---|---|
| Laser printers that support **PCL** or **PostScript** (most office lasers) | Yes |
| Printers that accept **PDF** directly | Yes |
| **Host-based / GDI printers**, such as the **Brother HL-1210 / HL-1210W** | **Usually no.** They have no built-in page language and rely on a driver on the computer. |

If your printer is a Brother HL-1210 (or similar "driver-only" model), use Brother's
macOS driver instead: **System Settings > Printers & Scanners > Add Printer**.

Not sure? Try printing a plain `.txt` file first. If readable text comes out, you're good.

---

## Install

1. **Download** the zip that matches your Mac:
   - **`Printer-Bridge-apple-silicon`** for Macs from late 2020 onward (M1, M2, M3, ...)
   - **`Printer-Bridge-intel`** for older Macs

   *Not sure which you have?* Click the Apple menu > **About This Mac**. If it says
   **Chip**, choose Apple Silicon. If it says **Processor**, choose Intel.
2. **Unzip it.** If you got it from GitHub, you may need to unzip twice (GitHub
   adds an extra zip around the file). You should end up with **Printer Bridge** (the app).
3. **Drag Printer Bridge into your Applications folder** (optional but tidy).

### Opening it the first time

The app isn't signed by Apple (that costs $99/year), so macOS shows a warning the
first time. This is expected. To open it:

1. **Double-click** Printer Bridge. macOS will say it can't verify the app. Click **Done** (or OK).
2. Open **System Settings > Privacy & Security**.
3. Scroll down to the message about "Printer Bridge" being blocked and click **Open Anyway**.
4. Enter your Mac password if asked, then click **Open**.

On older macOS versions (Monterey and earlier), you can instead **right-click** the
app, choose **Open**, then click **Open**.

You only need to do this once. After that it opens normally.

### Allow local network access

When the app starts scanning, macOS may ask whether "Printer Bridge" can find devices
on your local network. Click **Allow**. Without this, it can't see your printer.
(If you clicked Don't Allow by mistake: **System Settings > Privacy & Security >
Local Network** and switch Printer Bridge on.)

---

## How to use

1. **Open Printer Bridge.** It starts searching your network ("Searching...").
2. **Select your printer** in the list (shown by its IP address, like `192.168.1.50`)
   and click **Connect**. You'll see "Connected to 192.168.1.50".
3. Click **Browse...** and choose the file you want to print.
4. Click **Print**. You'll see "Printing..." and then "Success".

If no printer appears, make sure it's turned on and connected to the **same Wi-Fi/network
as your Mac**, then click **Rescan**.

### About file types

| File | What happens |
|---|---|
| Text, PCL, PostScript | Sent as-is. |
| PDF and images | The app asks whether to convert them first. Choose **Yes** for most laser printers. This needs **Ghostscript** (see below). Choose **No** only if your printer accepts PDF directly. |
| Word (.docx), Pages | Can't be printed directly. Export or "Save as PDF" first. |

### Installing Ghostscript (only for PDF/image conversion)

1. Install Homebrew from https://brew.sh (one time).
2. In Terminal, run: `brew install ghostscript`

---

## Troubleshooting

| Problem | What to try |
|---|---|
| The app won't open ("can't be verified") | Follow **Opening it the first time** above. |
| "No printers found" | Check the printer is on and on the same network. Make sure Local Network access is allowed. Some printers have port 9100 / raw printing turned off in their settings. |
| "Printer refused the connection" | The printer doesn't support raw printing. |
| "The printer didn't respond" | Check power and network, then click Rescan. |
| Pages of strange symbols, or nothing prints | The printer doesn't understand that file type. See **Before you start**. |
| "Converting this file needs Ghostscript" | Install Ghostscript (above), or choose No at the conversion prompt. |
| "This app can't run on this Mac" | You downloaded the wrong build. Get the other one (Apple Silicon vs Intel). |

---

## Privacy

Everything stays on your local network. The app makes **no internet connections**,
has no accounts, and collects nothing. It only talks to the printer you select.

---

## For developers

- The whole app is one file: `PrinterBridge.py` (Python + Tkinter, standard library only).
- Run from source with: `python3 PrinterBridge.py`
- The Mac app is built on GitHub's cloud Macs. Open **Actions > Build Mac app >
  Run workflow**, then download the zip(s) from **Artifacts**.
- The build uses [PyInstaller](https://pyinstaller.org). No signing or secrets are involved.
