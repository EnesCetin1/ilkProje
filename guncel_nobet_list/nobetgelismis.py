import calendar, datetime, sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import pandas as pd

TR_DAYS = ["Pzt","Sal","Çar","Per","Cum","Cmt","Paz"]
TR_MONTHS = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos",
             "Eylül","Ekim","Kasım","Aralık"]

SHIFTS = ["08:00-16:00", "16:00-24:00", "00:00-08:00"]
DB_FILE = "nobet.db"

# --- Veritabanı ---
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS calisan(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    isim TEXT UNIQUE,
                    birim TEXT
                )""")
    c.execute("""CREATE TABLE IF NOT EXISTS history(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tarih TEXT,
                    shift TEXT,
                    calisan TEXT
                )""")
    conn.commit()
    conn.close()

def add_employee_db(name, birim):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO calisan (isim, birim) VALUES (?, ?)", (name, birim))
    except sqlite3.IntegrityError:
        pass
    conn.commit()
    conn.close()

def get_all_employees():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT isim FROM calisan ORDER BY isim")
    result = [row[0] for row in c.fetchall()]
    conn.close()
    return result

def get_employees_by_unit(birim):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT isim FROM calisan WHERE birim=?", (birim,))
    result = [row[0] for row in c.fetchall()]
    conn.close()
    return result

def save_shift_history(tarih, shift, calisan):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO history (tarih, shift, calisan) VALUES (?,?,?)",
              (tarih, shift, calisan))
    conn.commit()
    conn.close()

def get_shift_history():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT tarih, shift, calisan FROM history ORDER BY tarih")
    result = c.fetchall()
    conn.close()
    return result

# --- Uygulama ---
class NobetApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Nöbet Listesi")
        self.geometry("1350x650")
        self.option_add("*Font", "SegoeUI 10")
        self.employees = []
        self.comboboxes = {}
        init_db()
        self.load_employees()
        self.build_ui()

    def load_employees(self):
        self.employees = get_all_employees()

    def build_ui(self):
        style = ttk.Style()
        style.theme_use('default')
        style.configure("Treeview.Heading", font=('SegoeUI', 10, 'bold'), background="#444", foreground="white")
        style.configure("Treeview", font=('SegoeUI', 10), rowheight=25, background="#f9f9f9", fieldbackground="#f9f9f9")
        style.map('Treeview', background=[('selected', '#3399ff')], foreground=[('selected', 'white')])

        # --- Kontrol Paneli ---
        ctrl = ttk.Frame(self, padding=5)
        ctrl.pack(side=tk.TOP, fill=tk.X)
        ttk.Label(ctrl,text="Yıl:").pack(side=tk.LEFT)
        self.year_var = tk.IntVar(value=datetime.datetime.now().year)
        self.year_spin = tk.Spinbox(ctrl, from_=2000, to=2100, width=6, textvariable=self.year_var)
        self.year_spin.pack(side=tk.LEFT)
        ttk.Label(ctrl,text="Ay:").pack(side=tk.LEFT)
        self.month_var = tk.IntVar(value=datetime.datetime.now().month)
        self.month_combo = ttk.Combobox(ctrl, values=list(range(1,13)), width=4, textvariable=self.month_var)
        self.month_combo.pack(side=tk.LEFT)
        ttk.Button(ctrl,text="Oluştur",command=self.create_table, width=12).pack(side=tk.LEFT, padx=4)
        ttk.Button(ctrl,text="Kaydet",command=self.save_to_excel, width=12).pack(side=tk.LEFT, padx=4)
        ttk.Button(ctrl,text="Geçmiş Nöbetler",command=self.show_history, width=15).pack(side=tk.LEFT, padx=4)

        # --- Çalışan Paneli ---
        emp_frame = ttk.Frame(self, padding=5)
        emp_frame.pack(side=tk.LEFT, fill=tk.Y)
        ttk.Label(emp_frame,text="Çalışanlar").pack()
        self.emp_listbox = tk.Listbox(emp_frame,height=20)
        self.emp_listbox.pack(pady=4)
        ttk.Button(emp_frame,text="Ekle",command=self.add_employee, width=15).pack(fill=tk.X,pady=2)
        ttk.Button(emp_frame,text="Sil",command=self.delete_selected_employee, width=15).pack(fill=tk.X,pady=2)
        ttk.Button(emp_frame,text="Yenile",command=self.refresh_employee_list, width=15).pack(fill=tk.X,pady=2)

        # --- Nöbet Tablosu ---
        container = ttk.Frame(self, padding=5)
        container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(container)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        h_scroll = ttk.Scrollbar(container, orient=tk.HORIZONTAL, command=self.canvas.xview)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.configure(xscrollcommand=h_scroll.set)
        self.grid_frame = ttk.Frame(self.canvas)
        self.canvas.create_window((0,0), window=self.grid_frame, anchor='nw')
        self.grid_frame.bind("<Configure>", lambda e:self.canvas.configure(scrollregion=self.canvas.bbox("all")))

    # --- Çalışan Ekleme ---
    def add_employee(self):
        name = simpledialog.askstring("Çalışan Ekle","Adı:",parent=self)
        if not name or not name.strip():
            return

        birim_window = tk.Toplevel(self)
        birim_window.title("Birim Seç")
        birim_window.resizable(False, False)
        birim_var = tk.StringVar(value="Yazılımcı")
        ttk.Label(birim_window, text="Birim Seç:").pack(pady=5)
        birim_combo = ttk.Combobox(birim_window, values=["Yazılımcı","Donanımcı"], state="readonly", textvariable=birim_var)
        birim_combo.pack(pady=5)

        def on_ok():
            birim = birim_var.get()
            if name.strip() not in self.employees:
                self.employees.append(name.strip())
                add_employee_db(name.strip(), birim)
                self.refresh_employee_list()
                self.update_comboboxes()
            birim_window.destroy()

        ttk.Button(birim_window, text="Tamam", command=on_ok).pack(pady=5)
        birim_window.update_idletasks()
        w = birim_window.winfo_width()
        h = birim_window.winfo_height()
        ws = birim_window.winfo_screenwidth()
        hs = birim_window.winfo_screenheight()
        x = (ws // 2) - (w // 2)
        y = (hs // 2) - (h // 2)
        birim_window.geometry(f'+{x}+{y}')
        birim_window.transient(self)
        birim_window.grab_set()
        self.wait_window(birim_window)

    def delete_selected_employee(self):
        sel = self.emp_listbox.curselection()
        if not sel: return
        idx = sel[0]
        name = self.emp_listbox.get(idx)
        if messagebox.askyesno("Sil",f"{name} silinsin mi?"):
            self.emp_listbox.delete(idx)
            self.employees.remove(name)
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("DELETE FROM calisan WHERE isim=?", (name,))
            conn.commit()
            conn.close()
            self.update_comboboxes()

    def refresh_employee_list(self):
        self.emp_listbox.delete(0, tk.END)
        for emp in sorted(self.employees):
            self.emp_listbox.insert(tk.END, emp)

    # --- Nöbet Tablosu Oluştur ---
    def create_table(self):
        for w in self.grid_frame.winfo_children():
            w.destroy()
        self.comboboxes.clear()
        year, month = self.year_var.get(), self.month_var.get()
        days_in_month = calendar.monthrange(year, month)[1]

        ttk.Label(self.grid_frame,text="Gün / Vardiya",borderwidth=1,relief="solid",
                  padding=4, background="#666", foreground="white").grid(row=0,column=0,sticky='nsew')
        for c_idx, shift in enumerate(SHIFTS,start=1):
            color = "#4CAF50" if shift=="08:00-16:00" else "#FF9800" if shift=="16:00-24:00" else "#9E9E9E"
            ttk.Label(self.grid_frame,text=shift,borderwidth=1,relief="solid",padding=4,
                      background=color, foreground="white").grid(row=0,column=c_idx,sticky='nsew')

        yazilimcilar = get_employees_by_unit("Yazılımcı")
        donanimcilar = get_employees_by_unit("Donanımcı")

        for r_idx in range(1, days_in_month+1):
            weekday = calendar.weekday(year, month, r_idx)
            day_label = f"{r_idx:02d}.{month:02d}.{year} {TR_DAYS[weekday]}"
            bg = "#f2f2f2" if r_idx%2==0 else "#ffffff"
            ttk.Label(self.grid_frame,text=day_label,borderwidth=1,relief="solid",
                      padding=4, background=bg).grid(row=r_idx,column=0,sticky='nsew')

            for c_idx, shift in enumerate(SHIFTS,start=1):
                if shift=="16:00-24:00" and weekday < 5:
                    # 16-24 vardiyası ve hafta içi: frame içinde 2 combobox
                    cb_frame = ttk.Frame(self.grid_frame)
                    cb_frame.grid(row=r_idx, column=c_idx, sticky='nsew', padx=1, pady=1)
                    cb1 = ttk.Combobox(cb_frame, values=yazilimcilar if yazilimcilar else yazilimcilar+donanimcilar, width=15)
                    cb2 = ttk.Combobox(cb_frame, values=donanimcilar if donanimcilar else yazilimcilar+donanimcilar, width=15)
                    cb1.pack(side=tk.LEFT, padx=(0,5))
                    cb2.pack(side=tk.LEFT)
                    self.comboboxes[(r_idx,c_idx)] = (cb1, cb2)
                else:
                    cb = ttk.Combobox(self.grid_frame, values=yazilimcilar)
                    cb.grid(row=r_idx,column=c_idx,sticky='nsew',padx=1,pady=1)
                    self.comboboxes[(r_idx,c_idx)] = cb

    def update_comboboxes(self):
        for cb in self.comboboxes.values():
            if isinstance(cb, tuple):
                for sub_cb in cb:
                    current = sub_cb.get()
                    sub_cb['values'] = self.employees
                    if current in self.employees:
                        sub_cb.set(current)
                    else:
                        sub_cb.set("")
            else:
                current = cb.get()
                cb['values'] = self.employees
                if current in self.employees:
                    cb.set(current)
                else:
                    cb.set("")

    # --- Excel Kaydetme ---
    def save_to_excel(self):
        year, month = self.year_var.get(), self.month_var.get()
        days_in_month = calendar.monthrange(year, month)[1]

        data = {shift: [] for shift in SHIFTS}
        for r_idx in range(1, days_in_month+1):
            for c_idx, shift in enumerate(SHIFTS,start=1):
                cb = self.comboboxes.get((r_idx,c_idx))
                if shift=="16:00-24:00" and isinstance(cb, tuple):
                    val = ",".join([sub_cb.get() for sub_cb in cb if sub_cb.get()]).strip(",")
                    data[shift].append(val)
                    for sub_cb in cb:
                        if sub_cb.get():
                            tarih = f"{r_idx:02d}.{month:02d}.{year}"
                            save_shift_history(tarih, shift, sub_cb.get())
                elif cb:
                    data[shift].append(cb.get())
                    if cb.get():
                        tarih = f"{r_idx:02d}.{month:02d}.{year}"
                        save_shift_history(tarih, shift, cb.get())
                else:
                    data[shift].append("")

        df = pd.DataFrame(data)
        df.index = [f"{d:02d}.{month:02d}.{year} {TR_DAYS[calendar.weekday(year, month, d)]}" for d in range(1, days_in_month+1)]
        df.index.name = "Gün"

        fname = filedialog.asksaveasfilename(defaultextension='.xlsx',filetypes=[('Excel','*.xlsx')])
        if fname:
            with pd.ExcelWriter(fname, engine='openpyxl') as writer:
                df.to_excel(writer, startrow=1)
                ws = writer.sheets['Sheet1']
                ay_adi_tr = TR_MONTHS[month-1].upper()
                ws.cell(row=1, column=1, value=f"{ay_adi_tr} AYI Nöbet Listesi")
            messagebox.showinfo("Kaydedildi",f"{fname} kaydedildi")

    # --- Geçmiş Nöbetleri Göster ---
    def show_history(self):
        history_window = tk.Toplevel(self)
        history_window.title("Geçmiş Nöbetler")
        history_window.geometry("750x450")

        filter_frame = ttk.Frame(history_window, padding=5)
        filter_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)

        ttk.Label(filter_frame, text="Başlangıç Tarihi (GG.AA.YYYY):").pack(side=tk.LEFT)
        start_var = tk.StringVar()
        start_entry = ttk.Entry(filter_frame, textvariable=start_var, width=12)
        start_entry.pack(side=tk.LEFT, padx=2)

        ttk.Label(filter_frame, text="Bitiş Tarihi (GG.AA.YYYY):").pack(side=tk.LEFT, padx=(10,0))
        end_var = tk.StringVar()
        end_entry = ttk.Entry(filter_frame, textvariable=end_var, width=12)
        end_entry.pack(side=tk.LEFT, padx=2)

        cols = ("Tarih","Vardiya","Çalışan")
        tree = ttk.Treeview(history_window, columns=cols, show='headings')
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=220)
        tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        def populate_tree():
            tree.delete(*tree.get_children())
            tarih_baslangic = start_var.get().strip()
            tarih_bitis = end_var.get().strip()

            for tarih, shift, calisan in get_shift_history():
                if tarih_baslangic and tarih < tarih_baslangic:
                    continue
                if tarih_bitis and tarih > tarih_bitis:
                    continue
                tree.insert("", tk.END, values=(tarih, shift, calisan))

        ttk.Button(filter_frame, text="Filtrele", command=populate_tree).pack(side=tk.LEFT, padx=(10,0))
        populate_tree()

if __name__=='__main__':
    NobetApp().mainloop()
