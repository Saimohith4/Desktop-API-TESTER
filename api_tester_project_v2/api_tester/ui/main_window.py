import os
import json
import time
import threading
from pathlib import Path
import requests
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import filedialog, END, BOTH, X, Y


ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = (ROOT_DIR / ".." / "data").resolve()
HISTORY_FILE = DATA_DIR / "history.json"
HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
if not HISTORY_FILE.exists():
    HISTORY_FILE.write_text("[]", encoding="utf-8")

METHODS = ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"]


def pretty_json(text: str):
    try:
        return json.dumps(json.loads(text), indent=2, ensure_ascii=False)
    except Exception:
        return text



def read_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def write_history(hist):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(hist, f, indent=2, ensure_ascii=False)
    except Exception as e:
        tb.show_error(f"Failed to write history: {e}")



class APITesterApp(tb.Window):
    def __init__(self):
      
        super().__init__(title=" DESKTOP API TESTER", themename="darkly", size=(1100, 700))

    
        self._dark_theme = "darkly"
        self._light_theme = "litera"
        self.current_theme = "dark"

        top = tb.Frame(self)
        top.pack(fill=X, padx=12, pady=(10, 6))

        
        self.theme_var = tb.BooleanVar(value=True)
        self.theme_switch = tb.Checkbutton(
            top,
            text="Theme",
            bootstyle="switch",
            variable=self.theme_var,
            command=self.toggle_theme,
        )
        self.theme_switch.pack(side="left", padx=(0, 12))

        
        self.url_var = tb.StringVar()
        self.url_entry = tb.Entry(top, textvariable=self.url_var, width=70)
        self.url_entry.pack(side="left", padx=(0, 8), expand=True, fill=X)
        self.url_entry.insert(0, "https://api.example.com/endpoint")

       
        self.method_var = tb.StringVar(value="GET")
        self.method_menu = tb.OptionMenu(top, self.method_var, *METHODS, bootstyle="primary-outline")
        self.method_menu.pack(side="left", padx=(0, 8))

        
        self.send_btn = tb.Button(top, text="Send", bootstyle="primary", command=self.on_send_click)
        self.send_btn.pack(side="left", padx=6)
        self.save_btn = tb.Button(top, text="Save", bootstyle="success", command=self.save_current_to_history)
        self.save_btn.pack(side="left", padx=6)
        self.clear_btn = tb.Button(top, text="Clear", bootstyle="secondary", command=self.clear_all)
        self.clear_btn.pack(side="left", padx=6)

        
        main = tb.Frame(self)
        main.pack(fill=BOTH, expand=True, padx=12, pady=(6, 12))

       
        left = tb.Frame(main)
        left.pack(side="left", fill=BOTH, expand=True, padx=(0, 8))

       
        tb.Label(left, text="Headers (JSON)").pack(anchor="w", pady=(2, 4))
        self.headers_text = tb.Text(left, height=8, wrap="none")
        self.headers_text.pack(fill="x", expand=False)
        self._add_scrollbars(self.headers_text)

        
        tb.Label(left, text="Body (JSON or text)").pack(anchor="w", pady=(8, 4))
        self.body_text = tb.Text(left, height=10, wrap="none")
        self.body_text.pack(fill=BOTH, expand=True)
        self._add_scrollbars(self.body_text)

        
        bottom_out = tb.Frame(left)
        bottom_out.pack(fill=BOTH, expand=True, pady=(8, 0))

        tb.Label(bottom_out, text="Output").pack(anchor="w", pady=(2, 4))
        out_ctrl = tb.Frame(bottom_out)
        out_ctrl.pack(fill=X, pady=(0, 6))
        self.export_btn = tb.Button(out_ctrl, text="Export", bootstyle="info", command=self.export_output)
        self.export_btn.pack(side="right")

        self.output_text = tb.Text(bottom_out, height=12, wrap="none")
        self.output_text.pack(fill=BOTH, expand=True)
        self._add_scrollbars(self.output_text)

        
        right = tb.Frame(main, width=300)
        right.pack(side="right", fill=Y, expand=False)

        tb.Label(right, text="History").pack(anchor="center", pady=(2, 6))

        cols = ("time", "method", "url", "status")
        self.tree = tb.Treeview(right, columns=cols, show="headings", height=24)
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, anchor="w", width=70 if c != "url" else 200)
        self.tree.pack(fill=BOTH, expand=True, padx=6)

        hbtn_frame = tb.Frame(right)
        hbtn_frame.pack(fill=X, pady=(6, 0), padx=6)
        tb.Button(hbtn_frame, text="Load last", bootstyle="secondary", command=self.load_last).pack(fill=X, pady=4)
        tb.Button(hbtn_frame, text="Run last", bootstyle="primary", command=self.run_last).pack(fill=X, pady=4)
        tb.Button(hbtn_frame, text="Clear history", bootstyle="danger", command=self.clear_history).pack(fill=X, pady=4)

        self.status = tb.StringVar(value="Ready")
        statusbar = tb.Frame(self)
        statusbar.pack(fill=X, side="bottom")
        tb.Label(statusbar, textvariable=self.status, anchor="w").pack(side="left", padx=12, pady=6)

       
        self.last_response_obj = None
        self._refresh_history_tree()

   
    def _add_scrollbars(self, widget):
        master = widget.master
        vscroll = tb.Scrollbar(master, orient=VERTICAL, command=widget.yview)
        widget.configure(yscrollcommand=vscroll.set)
        vscroll.pack(side="right", fill=Y)
        hscroll = tb.Scrollbar(master, orient=HORIZONTAL, command=widget.xview)
        widget.configure(xscrollcommand=hscroll.set)
        hscroll.pack(side="bottom", fill=X)

    
    def toggle_theme(self):
        is_dark = self.theme_var.get()
        try:
            style = tb.Style()  
            if is_dark:
                style.theme_use(self._dark_theme)
                self.current_theme = "dark"
            else:
                style.theme_use(self._light_theme)
                self.current_theme = "light"
        except Exception as e:
            tb.show_error(f"Failed to change theme: {e}")

    
    def _refresh_history_tree(self):
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        hist = read_history()
        for idx, item in enumerate(hist):
            ts = item.get("timestamp", "")
            method = item.get("request", {}).get("method", "")
            url = item.get("request", {}).get("url", "")
            status = item.get("response", {}).get("status_code", "")
            self.tree.insert("", "end", iid=str(idx), values=(ts, method, url, status))

    def load_last(self):
        hist = read_history()
        if not hist:
            tb.show_info("No history available.")
            return
        self._load_request_into_ui(hist[0])

    def run_last(self):
        hist = read_history()
        if not hist:
            tb.show_info("No history available.")
            return
        req = hist[0].get("request", {})
        self.url_var.set(req.get("url", ""))
        self.method_var.set(req.get("method", "GET"))
        headers = req.get("headers", {})
        try:
            self.headers_text.delete("1.0", END)
            self.headers_text.insert("1.0", json.dumps(headers, indent=2))
        except Exception:
            pass
        body = req.get("body", "")
        self.body_text.delete("1.0", END)
        self.body_text.insert("1.0", body)
        # send
        self.on_send_click()

    def clear_history(self):
        if tb.askyesno("Confirm", "Clear entire history?"):
            write_history([])
            self._refresh_history_tree()

    def _load_request_into_ui(self, item):
        req = item.get("request", {})
        self.url_var.set(req.get("url", ""))
        self.method_var.set(req.get("method", "GET"))
        headers = req.get("headers", {})
        try:
            self.headers_text.delete("1.0", END)
            self.headers_text.insert("1.0", json.dumps(headers, indent=2))
        except Exception:
            pass
        self.body_text.delete("1.0", END)
        self.body_text.insert("1.0", req.get("body", ""))

    def export_output(self):
        if not self.last_response_obj:
            tb.show_info("No response to export.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.last_response_obj, f, indent=2, ensure_ascii=False)
            tb.show_info(f"Exported to {path}")
        except Exception as e:
            tb.show_error(f"Failed to export: {e}")

  
    def _parse_headers_text(self):
        raw = self.headers_text.get("1.0", END).strip()
        if not raw:
            return {}
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return {str(k): str(v) for k, v in parsed.items()}
        except Exception:
            hdrs = {}
            for line in raw.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    hdrs[k.strip()] = v.strip()
            return hdrs
        return {}

    
    def on_send_click(self):
        threading.Thread(target=self.send_request, daemon=True).start()

    def send_request(self):
        url = self.url_var.get().strip()
        method = self.method_var.get().upper().strip()
        headers = self._parse_headers_text()
        body_raw = self.body_text.get("1.0", END).strip()
        if not url:
            tb.show_warning("Please enter a URL.")
            return

        self.status.set("Sending...")
        self.send_btn.configure(state="disabled")
        start = time.perf_counter()
        try:
            kwargs = {"headers": headers, "timeout": 60}
            if method in ("POST", "PUT", "PATCH"):
                try:
                    json_body = json.loads(body_raw) if body_raw else None
                    if json_body is not None:
                        kwargs["json"] = json_body
                    else:
                        kwargs["data"] = body_raw.encode("utf-8")
                except Exception:
                    kwargs["data"] = body_raw.encode("utf-8")
            resp = requests.request(method, url, **kwargs)
            elapsed = int((time.perf_counter() - start) * 1000)
        except requests.exceptions.RequestException as e:
            self.output_text.delete("1.0", END)
            self.output_text.insert("1.0", f"Request error: {e}")
            self.status.set("Request error")
            self.send_btn.configure(state="normal")
            return

        
        body_text = pretty_json(resp.text)
        self.output_text.delete("1.0", END)
        self.output_text.insert("1.0", body_text)

        self.last_response_obj = {
            "status_code": resp.status_code,
            "headers": dict(resp.headers),
            "elapsed_ms": elapsed,
            "body_text": resp.text,
        }

        self.status.set(f"Status: {resp.status_code} | Time: {elapsed} ms")
        self.send_btn.configure(state="normal")

        
        self._save_history_auto(url, method, headers, body_raw, self.last_response_obj)
        self._refresh_history_tree()

    def _save_history_auto(self, url, method, headers, body_raw, response_obj):
        hist = read_history()
        hist.insert(0, {
            "request": {
                "url": url,
                "method": method,
                "headers": headers,
                "params": {},
                "body": body_raw,
            },
            "response": response_obj,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        })
        hist = hist[:500]
        write_history(hist)

    
    def save_current_to_history(self):
        url = self.url_var.get().strip()
        if not url:
            tb.show_warning("Please enter a URL before saving.")
            return
        headers = self._parse_headers_text()
        body_raw = self.body_text.get("1.0", END).strip()
        hist = read_history()
        hist.insert(0, {
            "request": {
                "url": url,
                "method": self.method_var.get(),
                "headers": headers,
                "params": {},
                "body": body_raw,
            },
            "response": {},
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        })
        hist = hist[:500]
        write_history(hist)
        self._refresh_history_tree()
        tb.show_info("Saved to history.")

   
    def clear_all(self):
        self.url_var.set("")
        self.method_var.set("GET")
        self.headers_text.delete("1.0", END)
        self.body_text.delete("1.0", END)
        self.output_text.delete("1.0", END)
        self.status.set("Cleared")


# ---------- run ----------
def run():
    app = APITesterApp()
    app.mainloop()


if __name__ == "__main__":
    run()
