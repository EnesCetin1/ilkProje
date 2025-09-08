import platform
import subprocess
import threading
import time
import tkinter as tk
from datetime import datetime
from tkinter import ttk

class MultiPingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Çoklu Otomatik Ping Programı | EnesCetin")
        self.running = False
        self.cleared = False  # İlk tıklamada temizleme kontrolü

        # IP giriş alanı (çok satırlı)
        tk.Label(root, text="Hedef IP / Domainleri alt alta yazın:").pack(pady=5)
        self.target_text = tk.Text(root, width=50, height=6)
        self.target_text.pack(pady=5)
        self.target_text.insert("1.0", "8.8.8.8\n1.1.1.1\ngoogle.com")
        self.target_text.bind("<FocusIn>", self.clear_text_on_click)

        # Aralık
        tk.Label(root, text="Ping Aralığı (saniye):").pack(pady=5)
        self.interval_entry = tk.Entry(root, width=10)
        self.interval_entry.pack(pady=2)
        self.interval_entry.insert(0, "2")

        # Butonlar
        self.start_button = tk.Button(root, text="Başlat", command=self.start_ping)
        self.start_button.pack(pady=5)

        self.stop_button = tk.Button(root, text="Durdur", command=self.stop_ping, state=tk.DISABLED)
        self.stop_button.pack(pady=5)

        # Tablo (IP sütunu eklendi)
        self.tree = ttk.Treeview(root, columns=("IP", "Durum", "Süre", "Zaman"), show="headings", height=12)
        self.tree.heading("IP", text="IP / Domain")
        self.tree.heading("Durum", text="Durum")
        self.tree.heading("Süre", text="Ping (ms)")
        self.tree.heading("Zaman", text="Son Kontrol")
        self.tree.column("IP", width=150)
        self.tree.column("Durum", width=120)
        self.tree.column("Süre", width=100)
        self.tree.column("Zaman", width=150)
        self.tree.pack(pady=10, fill="x")

        # Renk stilleri
        self.tree.tag_configure("reachable", background="#d0f0c0")   # Açık yeşil
        self.tree.tag_configure("unreachable", background="#f4cccc") # Açık kırmızı

    def clear_text_on_click(self, event):
        if not self.cleared:
            self.target_text.delete("1.0", tk.END)
            self.cleared = True

    def ping_once(self, target):
        system = platform.system().lower()
        param = "-n" if system == "windows" else "-c"
        try:
            result = subprocess.run(
                ["ping", param, "1", target],
                capture_output=True, text=True, timeout=5
            )
            output = result.stdout.lower()
            if "ttl=" in output:
                time_ms = None
                if system == "windows":
                    for line in result.stdout.splitlines():
                        if "ms" in line.lower() and "zaman" in line.lower():
                            try:
                                time_ms = line.split("zaman=")[1].split("ms")[0].strip()
                            except:
                                pass
                else:
                    for line in result.stdout.splitlines():
                        if "time=" in line:
                            try:
                                time_ms = line.split("time=")[1].split(" ")[0]
                            except:
                                pass
                return True, time_ms
            else:
                return False, None
        except Exception:
            return False, None

    def ping_loop(self, targets, interval):
        while self.running:
            for target in targets:
                reachable, time_ms = self.ping_once(target)
                status = "Ulaştı ✅" if reachable else "Ulaşamadı ❌"
                now = datetime.now().strftime("%H:%M:%S")
                ping_time = f"{time_ms} ms" if time_ms else "-"
                tag = "reachable" if reachable else "unreachable"

                # Tabloya güncelleme (IP sütunu ile)
                if target in self.tree.get_children():
                    self.tree.item(target, values=(target, status, ping_time, now), tags=(tag,))
                else:
                    self.tree.insert("", "end", iid=target, values=(target, status, ping_time, now), tags=(tag,))

            time.sleep(interval)

    def start_ping(self):
        targets = [t.strip() for t in self.target_text.get("1.0", tk.END).splitlines() if t.strip()]
        try:
            interval = int(self.interval_entry.get())
        except ValueError:
            return

        self.running = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)

        # Tabloyu temizle
        for item in self.tree.get_children():
            self.tree.delete(item)

        # IP’leri tabloya ekle
        for target in targets:
            self.tree.insert("", "end", iid=target, values=(target, "Bekleniyor...", "-", "-"))

        threading.Thread(target=self.ping_loop, args=(targets, interval), daemon=True).start()

    def stop_ping(self):
        self.running = False
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)

if __name__ == "__main__":
    root = tk.Tk()
    app = MultiPingApp(root)
    root.mainloop()