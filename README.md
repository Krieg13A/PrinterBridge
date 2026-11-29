# Printer Bridge (Desktop App for macOS)

A tiny one-window app that sends a file straight to a network printer. No manufacturer
software, no login, no registration, and no internet connection needed.

## How to run

1. **Check Python.** Open Terminal (`Cmd + Space`, type `Terminal`) and run:
   ```
   python3 --version
   ```
   If macOS offers to install developer tools, click **Install** and try again.
   For the most reliable window, install Python from https://www.python.org/downloads/macos/
   (Apple's built-in Python can show a blank or glitchy Tk window on some macOS versions).
2. **Start the app.** Type `python3 ` (with a space), drag `printer_app.py` into the
   Terminal window, and press Enter.
3. **Use it:**
   - The app searches your network automatically ("Searching…").
   - Select your printer in the list and click **Connect** ("Connected to 192.168.1.X").
   - Click **Browse…** and choose your file.
   - Click **Print**. You'll see "Printing…" and then "Success".

If no printer appears, make sure it's on and on the same Wi-Fi/network as your Mac,
then click **Rescan**.

## Important: what the printer can understand

The app sends the file's raw bytes to the printer (TCP port 9100). The printer must
understand that data format, otherwise nothing prints or you get pages of symbols.

| File type | What to do |
|---|---|
| Plain text, PCL, PostScript | Sent as-is. Works on most laser printers. |
| PDF / images | Answer **Yes** to "Convert file?". Needs Ghostscript (below). |
| Word (.docx), Pages | Not printable raw. Export to PDF first, then convert. |

**Brother HL-1210 warning:** the HL-1210 family (e.g. HL-1210W) is a host-based
("GDI") printer. It has no built-in PCL, PostScript or PDF support and depends on a
driver on the computer to prepare pages. Sending raw files to it will most likely
not work with this app or any similar tool. For that model, add it in **System
Settings > Printers & Scanners** using Brother's macOS driver (the driver package
only, not the extra utilities). This app is best suited to printers that support
PCL or PostScript.

### Ghostscript (optional, one time)

Needed only for converting PDFs/images:
```
brew install ghostscript
```
(Install Homebrew first from https://brew.sh if needed.)

## Troubleshooting

| Message | Meaning |
|---|---|
| "No printers found" | Printer off, different network, or port 9100 disabled in its settings. |
| "Printer refused the connection" | The printer doesn't offer raw printing. |
| "The printer didn't respond" | Check power and network, then Rescan. |
| Garbage pages | The printer doesn't understand the file type (see table above). |

## Privacy

Everything stays on your local network. The app makes no internet connections and
has no accounts. It only talks to the printer you select. It uses only Python's
standard library (nothing to `pip install`).
