import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import threading
import time
import json
import os
import schedule
from api_client import fetch_data
from excel_generator import generate_excel
from json_generator import generate_json
from drive_uploader import upload_file_to_drive

CONFIG_FILE = "config.json"

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("API to Drive Sync System")
        self.root.geometry("600x500")

        self.running = False
        self.thread = None
        self.stop_event = threading.Event()

        self.create_widgets()
        self.load_config()

    def create_widgets(self):
        # API URL
        tk.Label(self.root, text="API URL:").pack(pady=5)
        self.api_url_entry = tk.Entry(self.root, width=70)
        self.api_url_entry.pack(pady=5)

        # API Key (X-API-KEY)
        tk.Label(self.root, text="API Key (X-API-KEY):").pack(pady=5)
        self.api_key_entry = tk.Entry(self.root, width=70)
        self.api_key_entry.pack(pady=5)

        # Credentials File
        tk.Label(self.root, text="Google Drive Credentials Path (credentials.json):").pack(pady=5)
        frame_creds = tk.Frame(self.root)
        frame_creds.pack(pady=5)
        self.creds_entry = tk.Entry(frame_creds, width=55)
        self.creds_entry.pack(side=tk.LEFT, padx=5)
        tk.Button(frame_creds, text="Browse", command=self.browse_creds).pack(side=tk.LEFT)

        # Folder ID (Optional)
        tk.Label(self.root, text="Drive Folder ID (Optional):").pack(pady=5)
        self.folder_id_entry = tk.Entry(self.root, width=70)
        self.folder_id_entry.pack(pady=5)

        # Update Interval
        tk.Label(self.root, text="Update Interval (minutes):").pack(pady=5)
        self.interval_entry = tk.Entry(self.root, width=20)
        self.interval_entry.pack(pady=5)

        # Buttons
        frame_btns = tk.Frame(self.root)
        frame_btns.pack(pady=20)
        self.start_btn = tk.Button(frame_btns, text="Start System", command=self.start_system, bg="green", fg="white", width=15)
        self.start_btn.pack(side=tk.LEFT, padx=10)
        self.stop_btn = tk.Button(frame_btns, text="Stop System", command=self.stop_system, bg="red", fg="white", width=15, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=10)

        # Logs
        tk.Label(self.root, text="Logs:").pack(pady=5)
        self.log_area = scrolledtext.ScrolledText(self.root, width=70, height=10, state='disabled')
        self.log_area.pack(pady=5)

    def browse_creds(self):
        filename = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if filename:
            self.creds_entry.delete(0, tk.END)
            self.creds_entry.insert(0, filename)

    def log(self, message):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, f"{time.strftime('%H:%M:%S')} - {message}\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')

    def save_config(self):
        config = {
            "api_url": self.api_url_entry.get(),
            "api_key": self.api_key_entry.get(),
            "creds_path": self.creds_entry.get(),
            "folder_id": self.folder_id_entry.get(),
            "interval": self.interval_entry.get()
        }
        try:
            with open(CONFIG_FILE, "w") as f:
                json.dump(config, f)
        except Exception as e:
            self.log(f"Failed to save config: {e}")

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    config = json.load(f)
                    self.api_url_entry.insert(0, config.get("api_url", ""))
                    self.creds_entry.insert(0, config.get("creds_path", ""))
                    self.folder_id_entry.insert(0, config.get("folder_id", ""))
                    self.interval_entry.insert(0, config.get("interval", "60"))
            except Exception as e:
                self.log(f"Failed to load config: {e}")

    def run_task(self):
        api_url = self.api_url_entry.get()
        api_key = self.api_key_entry.get()
        creds_path = self.creds_entry.get()
        folder_id = self.folder_id_entry.get() or None

        self.log("Starting update cycle...")
        
        # 1. Fetch Data
        try:
            data = fetch_data(api_url, api_key)
        except Exception as e:
            self.log(f"API Failure: {str(e)}")
            return
            
        if not data:
            self.log("API returned no data (Empty).")
            return

        # 2. Generate Excel
        try:
            file_path = generate_excel(data, "report.xlsx")
        except Exception as e:
            self.log(f"Excel Generation Failure: {str(e)}")
            file_path = None # Ensure it's None if failed
        
        # 2.1 Generate JSON
        try:
            json_path = generate_json(data, "data.json")
        except Exception as e:
            self.log(f"JSON Generation Failure: {str(e)}")
            json_path = None

        if not file_path and not json_path:
            self.log("Failed to generate both Excel and JSON.")
            return

        # 3. Upload to Drive
        
        # Upload Excel (Convert to Sheet)
        if file_path:
            try:
                success = upload_file_to_drive(file_path, folder_id, creds_path, convert_to_sheet=True)
                if success:
                    self.log("Successfully uploaded Google Sheet.")
                else:
                    self.log("Failed to upload Google Sheet.")
            except Exception as e:
                self.log(f"Sheet Upload Error: {str(e)}")

        # Upload JSON (Keep ID)
        if json_path:
            try:
                success_json = upload_file_to_drive(json_path, folder_id, creds_path, convert_to_sheet=False)
                if success_json:
                    self.log("Successfully uploaded JSON (Fixed ID).")
                else:
                    self.log("Failed to upload JSON.")
            except Exception as e:
                self.log(f"JSON Upload Error: {str(e)}")


    def worker(self):
        interval_mins = int(self.interval_entry.get())
        self.run_task() # Run immediately once
        
        while not self.stop_event.is_set():
            # Wait for interval or stop event
            # We check every second to allow immediate stop
            for _ in range(interval_mins * 60):
                if self.stop_event.is_set():
                    break
                time.sleep(1)
            
            if not self.stop_event.is_set():
                self.run_task()

    def start_system(self):
        if not self.api_url_entry.get() or not self.creds_entry.get() or not self.interval_entry.get():
            messagebox.showerror("Error", "Please fill in all required fields.")
            return

        try:
            int(self.interval_entry.get())
        except ValueError:
            messagebox.showerror("Error", "Interval must be a number (minutes).")
            return

        self.save_config()
        self.running = True
        self.stop_event.clear()
        
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.disable_inputs(True)

        self.thread = threading.Thread(target=self.worker, daemon=True)
        self.thread.start()
        self.log("System Started.")

    def stop_system(self):
        self.log("Stopping system...")
        self.stop_event.set()
        self.running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.disable_inputs(False)
        self.log("System Stopped.")

    def disable_inputs(self, disabled):
        state = tk.DISABLED if disabled else tk.NORMAL
        self.api_url_entry.config(state=state)
        self.api_key_entry.config(state=state)
        self.creds_entry.config(state=state)
        self.folder_id_entry.config(state=state)
        self.interval_entry.config(state=state)

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
