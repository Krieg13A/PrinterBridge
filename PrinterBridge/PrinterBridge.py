#!/usr/bin/env python3
"""
No-Bloat Printer Client for macOS

One window: pick a network printer (found by scanning TCP port 9100),
choose a file, click Print. Raw bytes are streamed over a plain TCP socket.
Fully offline: no accounts, no logins, no external services.

Standard library only (Tkinter ships with Python).
"""

import ipaddress
import os
import queue
import shutil
import socket
import subprocess
import tempfile
import threading
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from tkinter import filedialog, messagebox, ttk

PRINTER_PORT = 9100
SCAN_TIMEOUT = 0.6
CONNECT_TIMEOUT = 5.0
CHUNK_SIZE = 64 * 1024
CONVERTIBLE = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff"}


# ----------------------------------------------------------------------
# Networking logic (no UI code in here)
# ----------------------------------------------------------------------
def get_local_ip():
    """This Mac's LAN IP. A UDP 'connect' sends no packets; it only picks a route."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # private address, nothing is sent
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def port_is_open(ip):
    try:
        with socket.create_connection((ip, PRINTER_PORT), timeout=SCAN_TIMEOUT):
            return True
    except OSError:
        return False


def scan_network():
    """Return a list of IPs on the local /24 with port 9100 open."""
    local_ip = get_local_ip()
    if not local_ip:
        raise OSError("Not connected to a network.")
    network = ipaddress.ip_network(f"{local_ip}/24", strict=False)
    hosts = [str(h) for h in network.hosts() if str(h) != local_ip]
    with ThreadPoolExecutor(max_workers=100) as pool:
        results = list(pool.map(port_is_open, hosts))
    return [ip for ip, ok in zip(hosts, results) if ok]


def convert_with_ghostscript(path):
    """Convert PDF/image to PCL XL using Ghostscript. Returns temp file path."""
    gs = shutil.which("gs")
    if not gs:
        raise RuntimeError(
            "Converting this file needs Ghostscript.\n"
            "Install it with:  brew install ghostscript"
        )
    out = tempfile.NamedTemporaryFile(suffix=".pcl", delete=False)
    out.close()
    cmd = [gs, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER",
           "-sDEVICE=pxlmono", f"-sOutputFile={out.name}", path]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=300)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        os.unlink(out.name)
        raise RuntimeError("Ghostscript could not convert this file.")
    return out.name


def send_file(ip, path, progress=None):
    """Stream a file to the printer in binary mode. Raises OSError-style errors."""
    size = os.path.getsize(path)
    sock = socket.create_connection((ip, PRINTER_PORT), timeout=CONNECT_TIMEOUT)
    try:
        sock.settimeout(30)
        sent = 0
        with open(path, "rb") as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                sock.sendall(chunk)
                sent += len(chunk)
                if progress:
                    progress(sent, size)
        try:
            sock.shutdown(socket.SHUT_WR)
        except OSError:
            pass
    finally:
        sock.close()


def friendly_error(e):
    if isinstance(e, socket.timeout):
        return "The printer didn't respond. Check power and network."
    if isinstance(e, ConnectionRefusedError):
        return "Printer refused the connection (raw printing on port 9100 unsupported?)."
    if isinstance(e, (BrokenPipeError, ConnectionResetError)):
        return "The printer closed the connection unexpectedly."
    if isinstance(e, FileNotFoundError):
        return "That file could not be found."
    if isinstance(e, OSError):
        return f"Could not reach the printer ({e})."
    return str(e)


# ----------------------------------------------------------------------
# User interface
# ----------------------------------------------------------------------
class PrinterApp:
    def __init__(self, root):
        self.root = root
        self.connected_ip = None
        self.busy = False
        self.events = queue.Queue()

        root.title("Printer Bridge")
        root.geometry("420x400")
        root.minsize(380, 360)

        main = ttk.Frame(root, padding=14)
        main.pack(fill="both", expand=True)

        # 1. Printer list
        top = ttk.Frame(main)
        top.pack(fill="x")
        ttk.Label(top, text="Printers", font=("Helvetica", 13, "bold")).pack(side="left")
        self.rescan_btn = ttk.Button(top, text="Rescan", command=self.start_scan)
        self.rescan_btn.pack(side="right")

        self.listbox = tk.Listbox(main, height=6, activestyle="none", exportselection=False)
        self.listbox.pack(fill="both", expand=True, pady=(6, 4))
        self.listbox.bind("<<ListboxSelect>>", lambda e: self.update_buttons())
        self.listbox.bind("<Double-Button-1>", lambda e: self.connect())

        self.connect_btn = ttk.Button(main, text="Connect", command=self.connect)
        self.connect_btn.pack(fill="x")

        # 2. File path
        ttk.Label(main, text="File", font=("Helvetica", 13, "bold")).pack(anchor="w", pady=(12, 0))
        file_row = ttk.Frame(main)
        file_row.pack(fill="x", pady=(4, 0))
        self.file_var = tk.StringVar()
        ttk.Entry(file_row, textvariable=self.file_var, state="readonly").pack(
            side="left", fill="x", expand=True)
        ttk.Button(file_row, text="Browse…", command=self.browse).pack(side="right", padx=(6, 0))

        # 3. Print button
        self.print_btn = ttk.Button(main, text="Print", command=self.print_file)
        self.print_btn.pack(fill="x", pady=(14, 6))

        self.progress = ttk.Progressbar(main, mode="determinate")
        self.progress.pack(fill="x")

        # Status line
        self.status_var = tk.StringVar(value="Searching…")
        ttk.Label(main, textvariable=self.status_var, anchor="center").pack(fill="x", pady=(8, 0))

        self.printers = []
        self.update_buttons()
        self.root.after(100, self.poll_events)
        self.start_scan()

    # ---- helpers -----------------------------------------------------
    def set_status(self, text):
        self.status_var.set(text)

    def update_buttons(self):
        has_selection = bool(self.listbox.curselection())
        idle = not self.busy
        self.connect_btn.state(["!disabled"] if (has_selection and idle) else ["disabled"])
        self.rescan_btn.state(["!disabled"] if idle else ["disabled"])
        can_print = idle and self.connected_ip and self.file_var.get()
        self.print_btn.state(["!disabled"] if can_print else ["disabled"])

    def run_in_thread(self, fn):
        """Run fn in a background thread; it reports back via self.events."""
        threading.Thread(target=fn, daemon=True).start()

    def poll_events(self):
        """Handle messages from worker threads on the UI thread."""
        try:
            while True:
                kind, value = self.events.get_nowait()
                getattr(self, f"on_{kind}")(value)
        except queue.Empty:
            pass
        self.root.after(100, self.poll_events)

    # ---- scanning ----------------------------------------------------
    def start_scan(self):
        self.busy = True
        self.connected_ip = None
        self.listbox.delete(0, "end")
        self.set_status("Searching…")
        self.update_buttons()

        def work():
            try:
                self.events.put(("scan_done", scan_network()))
            except Exception as e:
                self.events.put(("scan_error", friendly_error(e)))

        self.run_in_thread(work)

    def on_scan_done(self, ips):
        self.busy = False
        self.printers = ips
        for ip in ips:
            self.listbox.insert("end", ip)
        if ips:
            self.listbox.selection_set(0)
            self.set_status(f"Found {len(ips)} printer(s). Select one and click Connect.")
        else:
            self.set_status("No printers found. Check power and Wi-Fi, then Rescan.")
        self.update_buttons()

    def on_scan_error(self, msg):
        self.busy = False
        self.set_status(msg)
        self.update_buttons()

    # ---- connecting --------------------------------------------------
    def connect(self):
        sel = self.listbox.curselection()
        if not sel or self.busy:
            return
        ip = self.printers[sel[0]]
        self.busy = True
        self.set_status(f"Connecting to {ip}…")
        self.update_buttons()

        def work():
            if port_is_open(ip):
                self.events.put(("connected", ip))
            else:
                self.events.put(("connect_failed", ip))

        self.run_in_thread(work)

    def on_connected(self, ip):
        self.busy = False
        self.connected_ip = ip
        self.set_status(f"Connected to {ip}")
        self.update_buttons()

    def on_connect_failed(self, ip):
        self.busy = False
        self.connected_ip = None
        self.set_status(f"Could not connect to {ip}. Is it turned on?")
        self.update_buttons()

    # ---- file + printing ---------------------------------------------
    def browse(self):
        path = filedialog.askopenfilename(title="Choose a file to print")
        if path:
            self.file_var.set(path)
            self.update_buttons()

    def print_file(self):
        path = self.file_var.get()
        ip = self.connected_ip
        if not (path and ip) or self.busy:
            return

        ext = os.path.splitext(path)[1].lower()
        convert = False
        if ext in CONVERTIBLE:
            convert = messagebox.askyesno(
                "Convert file?",
                "Most laser printers can't read this file type directly.\n\n"
                "Convert it to PCL first? (needs Ghostscript)\n\n"
                "Choose No to send it as-is.")
        elif ext in (".docx", ".doc", ".pages"):
            if not messagebox.askyesno(
                    "Office document",
                    "Word/Pages files can't be read by the printer. Printing the raw "
                    "file will almost certainly produce garbage or nothing.\n\n"
                    "Tip: export it to PDF first.\n\nSend anyway?"):
                return

        self.busy = True
        self.progress["value"] = 0
        self.set_status("Printing…")
        self.update_buttons()

        def work():
            temp = None
            try:
                target = path
                if convert:
                    self.events.put(("status", "Converting…"))
                    temp = target = convert_with_ghostscript(path)
                self.events.put(("status", "Printing…"))
                send_file(ip, target, lambda s, t: self.events.put(("progress", s / t * 100)))
                self.events.put(("print_done", None))
            except Exception as e:
                self.events.put(("print_error", friendly_error(e)))
            finally:
                if temp and os.path.exists(temp):
                    os.unlink(temp)

        self.run_in_thread(work)

    def on_status(self, text):
        self.set_status(text)

    def on_progress(self, pct):
        self.progress["value"] = pct

    def on_print_done(self, _):
        self.busy = False
        self.progress["value"] = 100
        self.set_status("Success")
        self.update_buttons()

    def on_print_error(self, msg):
        self.busy = False
        self.progress["value"] = 0
        self.set_status(f"Error: {msg}")
        self.update_buttons()


def main():
    root = tk.Tk()
    PrinterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
