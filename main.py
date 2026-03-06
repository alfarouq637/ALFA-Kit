import customtkinter as ctk
import capture_tool
import macro_tool
import ocr_tool
import time
import os
import glob
import threading
import pyautogui
import datetime
from pynput import keyboard
from tkinter import filedialog, messagebox

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

# إعداد مسار حفظ الإعدادات ليتذكر البرنامج المسار الذي اخترته دائماً
USER_DOCS = os.path.join(os.path.expanduser('~'), 'Documents')
ALFA_DIR = os.path.join(USER_DOCS, 'ALFA_Kit_Data')
CONFIG_FILE = os.path.join(ALFA_DIR, 'config.txt')

os.makedirs(ALFA_DIR, exist_ok=True)

class AlfaKitApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("ALFA Kit")
        self.geometry("1000x800")
        self.configure(fg_color="#2b2b2b")
        
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.macro_engine = macro_tool.MacroEngine()
        self.capture_coords = None
        self.playlists = [{"name": "القائمة الأساسية", "tasks": []}]
        self.active_pl_idx = 0
        self.cancel_schedule = False
        self.image_files = [] # قائمة الصور المحددة

        self.logo_label = ctk.CTkLabel(self, text="ALFA Kit ✹", font=ctk.CTkFont(family="Georgia", size=36, weight="bold"), text_color="#d68c6b")
        self.logo_label.grid(row=0, column=0, pady=(10, 5))

        # --- نظام تذكر المسار الدائم ---
        default_dir = os.path.join(os.path.expanduser("~"), "Desktop", "ALFA_Kit_Data")
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    saved_path = f.read().strip()
                    if saved_path and os.path.exists(os.path.dirname(saved_path)):
                        default_dir = saved_path
            except Exception:
                pass
                
        self.save_dir_var = ctk.StringVar(value=default_dir)
        self.update_directories()
        # --------------------------------

        path_frame = ctk.CTkFrame(self, fg_color="transparent")
        path_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=5)
        
        ctk.CTkLabel(path_frame, text="مجلد الحفظ الدائم:").pack(side="right", padx=5)
        self.entry_path = ctk.CTkEntry(path_frame, textvariable=self.save_dir_var, width=500, state="readonly")
        self.entry_path.pack(side="right", padx=5)
        self.btn_browse = ctk.CTkButton(path_frame, text="تغيير المسار 📁", command=self.choose_directory, fg_color="#5c5c5c", width=100)
        self.btn_browse.pack(side="right", padx=10)

        self.tabview = ctk.CTkTabview(self, fg_color="#363636", segmented_button_selected_color="#d68c6b")
        self.tabview.grid(row=2, column=0, padx=20, pady=5, sticky="nsew")

        self.tab_capture = self.tabview.add("إدارة القوائم والمهام")
        self.tab_ocr = self.tabview.add("استخراج وتصدير (OCR)")

        self.setup_capture_tab()
        self.setup_ocr_tab()

        self.copyright_label = ctk.CTkLabel(self, text="All rights reserved © Alfarouq Kit Service | إيقاف الماكرو: زر Esc", font=ctk.CTkFont(size=12), text_color="#7a7a7a")
        self.copyright_label.grid(row=3, column=0, pady=5)

    def update_directories(self):
        base_dir = self.save_dir_var.get()
        self.captures_dir = os.path.join(base_dir, 'Captures')
        self.pdf_dir = os.path.join(base_dir, 'PDF_Exports')
        self.word_dir = os.path.join(base_dir, 'Word_Exports')
        for folder in [self.captures_dir, self.pdf_dir, self.word_dir]:
            os.makedirs(folder, exist_ok=True)

    def choose_directory(self):
        dir_selected = filedialog.askdirectory(title="اختر مجلد الحفظ")
        if dir_selected:
            full_path = os.path.join(dir_selected, "ALFA_Kit_Data")
            self.save_dir_var.set(full_path)
            self.update_directories()
            # حفظ المسار الجديد في الملف السري ليتذكره البرنامج
            try:
                with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                    f.write(full_path)
            except Exception as e:
                print(f"Failed to save config: {e}")
            messagebox.showinfo("تم", f"تم تغيير المسار وحفظه للمرات القادمة:\n{full_path}")

    def setup_capture_tab(self):
        self.scroll_container = ctk.CTkScrollableFrame(self.tab_capture, fg_color="transparent")
        self.scroll_container.pack(fill="both", expand=True)

        pl_top_frame = ctk.CTkFrame(self.scroll_container, fg_color="transparent")
        pl_top_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(pl_top_frame, text="إدارة القوائم:", font=ctk.CTkFont(weight="bold")).pack(side="right", padx=5)
        self.entry_new_pl = ctk.CTkEntry(pl_top_frame, placeholder_text="اسم القائمة", width=150)
        self.entry_new_pl.pack(side="right", padx=5)
        self.btn_add_pl = ctk.CTkButton(pl_top_frame, text="إضافة قائمة +", command=self.add_playlist, width=100)
        self.btn_add_pl.pack(side="right")

        self.playlist_scroll = ctk.CTkScrollableFrame(self.scroll_container, height=100, fg_color="#2b2b2b")
        self.playlist_scroll.pack(fill="x", padx=10, pady=5)
        self.redraw_playlists()

        task_input_frame = ctk.CTkFrame(self.scroll_container, fg_color="#4a4a4a")
        task_input_frame.pack(fill="x", padx=10, pady=10)

        row1 = ctk.CTkFrame(task_input_frame, fg_color="transparent")
        row1.pack(fill="x", pady=5, padx=5)
        
        ctk.CTkLabel(row1, text="X:").pack(side="right", padx=5)
        self.entry_x = ctk.CTkEntry(row1, width=60)
        self.entry_x.pack(side="right", padx=5)
        ctk.CTkLabel(row1, text="Y:").pack(side="right", padx=5)
        self.entry_y = ctk.CTkEntry(row1, width=60)
        self.entry_y.pack(side="right", padx=5)
        self.btn_auto_coords = ctk.CTkButton(row1, text="📍 التقط الماوس (Enter)", command=self.get_mouse_position, fg_color="#d68c6b", hover_color="#b57052")
        self.btn_auto_coords.pack(side="right", padx=15)
        self.btn_capture = ctk.CTkButton(row1, text="تحديد منطقة تصوير إضافية", command=self.select_area, fg_color="#5c5c5c")
        self.btn_capture.pack(side="left", padx=10)

        row2 = ctk.CTkFrame(task_input_frame, fg_color="transparent")
        row2.pack(fill="x", pady=5, padx=5)
        
        ctk.CTkLabel(row2, text="الإجراء:").pack(side="right", padx=5)
        self.action_var = ctk.StringVar(value="كليك يسار")
        # تمت إضافة خيار (تصوير الشاشة) للقائمة هنا
        self.combo_action = ctk.CTkComboBox(row2, values=["كليك يسار", "كليك يمين", "كليك مزدوج", "زر كيبورد", "تصوير الشاشة"], variable=self.action_var, width=120)
        self.combo_action.pack(side="right", padx=5)
        self.entry_key = ctk.CTkEntry(row2, width=80, placeholder_text="اسم الزر")
        self.entry_key.pack(side="right", padx=5)
        self.btn_record_key = ctk.CTkButton(row2, text="تسجيل الزر ⌨️", command=self.record_keyboard_key, fg_color="#5c5c5c", width=90)
        self.btn_record_key.pack(side="right", padx=5)

        row3 = ctk.CTkFrame(task_input_frame, fg_color="transparent")
        row3.pack(fill="x", pady=5, padx=5)
        
        ctk.CTkLabel(row3, text="تأخير قبل المهمة:").pack(side="right", padx=5)
        self.entry_delay = ctk.CTkEntry(row3, width=50)
        self.entry_delay.insert(0, "1.0")
        self.entry_delay.pack(side="right", padx=5)
        
        ctk.CTkLabel(row3, text="مرات تكرار المهمة:").pack(side="right", padx=5)
        self.entry_task_loops = ctk.CTkEntry(row3, width=50)
        self.entry_task_loops.insert(0, "1")
        self.entry_task_loops.pack(side="right", padx=5)

        self.btn_add_task = ctk.CTkButton(row3, text="+ إضافة المهمة", command=self.add_task)
        self.btn_add_task.pack(side="left", padx=10)

        ctk.CTkLabel(self.scroll_container, text="المهام (السحب للترتيب):", text_color="gray").pack(anchor="e", padx=20)
        self.task_scroll = ctk.CTkScrollableFrame(self.scroll_container, height=150, fg_color="#2b2b2b")
        self.task_scroll.pack(fill="x", padx=10, pady=5)
        self.redraw_tasks()

        sched_frame = ctk.CTkFrame(self.scroll_container, fg_color="#363636")
        sched_frame.pack(fill="x", padx=10, pady=10)
        
        row_sched = ctk.CTkFrame(sched_frame, fg_color="transparent")
        row_sched.pack(fill="x", pady=5, padx=5)
        
        ctk.CTkLabel(row_sched, text="الجدولة الزمنية:", font=ctk.CTkFont(weight="bold")).pack(side="right", padx=5)
        self.use_schedule = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(row_sched, text="تفعيل", variable=self.use_schedule).pack(side="right", padx=5)
        
        now = datetime.datetime.now()
        ctk.CTkLabel(row_sched, text="التاريخ:").pack(side="right", padx=5)
        self.entry_date = ctk.CTkEntry(row_sched, width=100)
        self.entry_date.insert(0, now.strftime("%Y-%m-%d"))
        self.entry_date.pack(side="right", padx=5)
        
        ctk.CTkLabel(row_sched, text="الوقت:").pack(side="right", padx=5)
        self.entry_time = ctk.CTkEntry(row_sched, width=70)
        self.entry_time.insert(0, now.strftime("%H:%M"))
        self.entry_time.pack(side="right", padx=5)

        run_frame = ctk.CTkFrame(self.scroll_container, fg_color="transparent")
        run_frame.pack(fill="x", pady=5, padx=10)
        
        ctk.CTkLabel(run_frame, text="التكرار الكلي:").pack(side="right", padx=5)
        self.entry_loops = ctk.CTkEntry(run_frame, width=40)
        self.entry_loops.insert(0, "1")
        self.entry_loops.pack(side="right", padx=5)

        ctk.CTkLabel(run_frame, text="فاصل القوائم (ثواني):").pack(side="right", padx=5)
        self.entry_pl_delay = ctk.CTkEntry(run_frame, width=40)
        self.entry_pl_delay.insert(0, "0.0")
        self.entry_pl_delay.pack(side="right", padx=5)

        self.btn_start_macro = ctk.CTkButton(run_frame, text="▶ بدء التنفيذ", font=ctk.CTkFont(weight="bold"), fg_color="#d68c6b", hover_color="#b57052", command=self.prepare_automation)
        self.btn_start_macro.pack(side="left", padx=10)

    def setup_ocr_tab(self):
        # تم تعديل الأزرار لتدعم تحديد صور معينة
        btn_frame = ctk.CTkFrame(self.tab_ocr, fg_color="transparent")
        btn_frame.pack(pady=10, fill="x", padx=20)
        
        self.btn_load_imgs = ctk.CTkButton(btn_frame, text="تحميل كل الصور", command=self.load_all_images, fg_color="#4a4a4a")
        self.btn_load_imgs.pack(side="right", padx=5)
        
        self.btn_select_imgs = ctk.CTkButton(btn_frame, text="تحديد صور معينة 🖼️", command=self.select_specific_images, fg_color="#5c5c5c", hover_color="#404040")
        self.btn_select_imgs.pack(side="left", padx=5)

        self.lbl_img_count = ctk.CTkLabel(self.tab_ocr, text="الصور المحددة: 0", text_color="gray")
        self.lbl_img_count.pack()
        
        self.btn_extract = ctk.CTkButton(self.tab_ocr, text="استخراج النص (OCR)", command=self.run_ocr, fg_color="#4a4a4a", hover_color="#d68c6b")
        self.btn_extract.pack(pady=10)
        
        self.ocr_textbox = ctk.CTkTextbox(self.tab_ocr, height=150)
        self.ocr_textbox.pack(pady=10, fill="both", expand=True, padx=20)
        
        export_frame = ctk.CTkFrame(self.tab_ocr, fg_color="transparent")
        export_frame.pack(pady=10)
        self.btn_pdf = ctk.CTkButton(export_frame, text="تصدير كـ PDF", command=self.export_pdf, fg_color="#8b0000")
        self.btn_pdf.pack(side="left", padx=10)
        self.btn_word = ctk.CTkButton(export_frame, text="تصدير كـ Word", command=self.export_word, fg_color="#00008b")
        self.btn_word.pack(side="left", padx=10)

    # --- دوال إدارة القوائم ---
    def add_playlist(self):
        name = self.entry_new_pl.get().strip()
        if not name: return
        self.playlists.append({"name": name, "tasks": []})
        self.entry_new_pl.delete(0, "end")
        self.active_pl_idx = len(self.playlists) - 1
        self.redraw_playlists()
        self.redraw_tasks()

    def delete_playlist(self, idx):
        self.playlists.pop(idx)
        if self.active_pl_idx >= len(self.playlists):
            self.active_pl_idx = len(self.playlists) - 1
        self.redraw_playlists()
        self.redraw_tasks()

    def select_playlist(self, idx):
        self.active_pl_idx = idx
        self.redraw_playlists()
        self.redraw_tasks()

    def redraw_playlists(self):
        for w in self.playlist_scroll.winfo_children(): w.destroy()
        for i, pl in enumerate(self.playlists):
            bg = "#d68c6b" if i == self.active_pl_idx else "#4a4a4a"
            f = ctk.CTkFrame(self.playlist_scroll, fg_color=bg)
            f.pack(fill="x", pady=2)
            btn_sel = ctk.CTkButton(f, text=pl['name'], fg_color="transparent", hover_color="#b57052", anchor="e", command=lambda idx=i: self.select_playlist(idx))
            btn_sel.pack(side="right", fill="x", expand=True, padx=10)
            lbl_drag = ctk.CTkLabel(f, text="☰ اسحب", cursor="hand2", text_color="white")
            lbl_drag.pack(side="left", padx=10)
            lbl_drag.bind("<ButtonRelease-1>", lambda e, idx=i: self.drag_pl_stop(e, idx))
            if len(self.playlists) > 1:
                btn_del = ctk.CTkButton(f, text="X", width=25, fg_color="#8b0000", hover_color="#ff0000", command=lambda idx=i: self.delete_playlist(idx))
                btn_del.pack(side="left", padx=5)

    def drag_pl_stop(self, event, idx):
        y = event.y_root
        frames = self.playlist_scroll.winfo_children()
        new_idx = idx
        for i, frame in enumerate(frames):
            if y < frame.winfo_rooty() + (frame.winfo_height()/2):
                new_idx = i
                break
        else: new_idx = len(frames) - 1
        if new_idx != idx:
            item = self.playlists.pop(idx)
            self.playlists.insert(new_idx, item)
            if self.active_pl_idx == idx: self.active_pl_idx = new_idx
            elif idx < self.active_pl_idx <= new_idx: self.active_pl_idx -= 1
            elif new_idx <= self.active_pl_idx < idx: self.active_pl_idx += 1
            self.redraw_playlists()

    # --- دوال إدارة المهام ---
    def redraw_tasks(self):
        for w in self.task_scroll.winfo_children(): w.destroy()
        tasks = self.playlists[self.active_pl_idx]['tasks']
        for i, task in enumerate(tasks):
            f = ctk.CTkFrame(self.task_scroll, fg_color="#363636")
            f.pack(fill="x", pady=2)
            lbl_num = ctk.CTkLabel(f, text=f"{i+1}.", width=25, text_color="#d68c6b", font=ctk.CTkFont(weight="bold"))
            lbl_num.pack(side="right", padx=5)
            lbl_desc = ctk.CTkLabel(f, text=task['desc'], anchor="e")
            lbl_desc.pack(side="right", fill="x", expand=True, padx=10)
            lbl_drag = ctk.CTkLabel(f, text="☰ اسحب", cursor="hand2", text_color="#a0a0a0")
            lbl_drag.pack(side="left", padx=10)
            lbl_drag.bind("<ButtonRelease-1>", lambda e, idx=i: self.drag_task_stop(e, idx))
            btn_del = ctk.CTkButton(f, text="حذف", width=40, fg_color="#8b0000", hover_color="#ff0000", command=lambda idx=i: self.delete_task(idx))
            btn_del.pack(side="left", padx=5)

    def drag_task_stop(self, event, idx):
        y = event.y_root
        frames = self.task_scroll.winfo_children()
        new_idx = idx
        for i, frame in enumerate(frames):
            if y < frame.winfo_rooty() + (frame.winfo_height()/2):
                new_idx = i
                break
        else: new_idx = len(frames) - 1
        if new_idx != idx:
            tasks = self.playlists[self.active_pl_idx]['tasks']
            item = tasks.pop(idx)
            tasks.insert(new_idx, item)
            self.redraw_tasks()

    def delete_task(self, idx):
        self.playlists[self.active_pl_idx]['tasks'].pop(idx)
        self.redraw_tasks()

    def add_task(self):
        action_text = self.action_var.get()
        delay_val = float(self.entry_delay.get()) if self.entry_delay.get() else 0.0
        loops_val = int(self.entry_task_loops.get()) if self.entry_task_loops.get() else 1
        
        task_data = {'delay': delay_val, 'loops': loops_val}
        
        if action_text == "زر كيبورد":
            key_val = self.entry_key.get()
            if not key_val:
                messagebox.showerror("خطأ", "الرجاء تسجيل الزر أولاً")
                return
            task_data['action'] = 'keyboard_key'
            task_data['key'] = key_val
            task_data['desc'] = f"ضغط '{key_val}' (تأخير {delay_val}ث) [تكرار {loops_val}]"
            
        elif action_text == "تصوير الشاشة": # منطق التصوير كمهمة
            if not self.capture_coords:
                messagebox.showwarning("تنبيه", "يجب تحديد منطقة تصوير إضافية من الزر المخصص قبل إضافة هذه المهمة.")
                return
            task_data['action'] = 'capture'
            task_data['desc'] = f"تصوير الشاشة (تأخير {delay_val}ث) [تكرار {loops_val}]"
            
        else:
            try: x, y = int(self.entry_x.get()), int(self.entry_y.get())
            except ValueError:
                messagebox.showerror("خطأ", "الرجاء إدخال الإحداثيات")
                return
            task_data['x'], task_data['y'] = x, y
            actions = {"كليك يسار": 'left_click', "كليك يمين": 'right_click', "كليك مزدوج": 'double_click'}
            task_data['action'] = actions[action_text]
            task_data['desc'] = f"{action_text} ({x},{y}) (تأخير {delay_val}ث) [تكرار {loops_val}]"

        self.playlists[self.active_pl_idx]['tasks'].append(task_data)
        self.redraw_tasks()

    # --- الالتقاط والتشغيل والجدولة ---
    def select_area(self):
        self.iconify()
        time.sleep(0.5)
        selector = capture_tool.ScreenSelector()
        self.capture_coords = selector.get_coords()
        if self.capture_coords:
            messagebox.showinfo("تم", "تم تسجيل منطقة التصوير. يمكنك الآن اختيار (تصوير الشاشة) من الإجراءات وإضافته كمهمة.")
        self.deiconify()

    def get_mouse_position(self):
        messagebox.showinfo("تنبيه", "اضغط OK، سيختفي البرنامج. حرك الماوس للمكان المطلوب واضغط Enter للتسجيل.")
        self.iconify()
        self.update()
        time.sleep(0.3)
        def on_press(key):
            if key == keyboard.Key.enter:
                x, y = pyautogui.position()
                self.entry_x.delete(0, "end")
                self.entry_x.insert(0, str(x))
                self.entry_y.delete(0, "end")
                self.entry_y.insert(0, str(y))
                self.deiconify()
                return False 
        listener = keyboard.Listener(on_press=on_press)
        listener.start()

    def record_keyboard_key(self):
        self.btn_record_key.configure(text="اضغط الزر", fg_color="red")
        self.update()
        def on_press(key):
            try: key_name = key.char
            except AttributeError: key_name = key.name
            self.entry_key.delete(0, "end")
            self.entry_key.insert(0, key_name)
            self.btn_record_key.configure(text="تسجيل الزر ⌨️", fg_color="#5c5c5c")
            return False 
        listener = keyboard.Listener(on_press=on_press)
        listener.start()

    def prepare_automation(self):
        try: loops = int(self.entry_loops.get())
        except ValueError: loops = 1
            
        try: pl_delay = float(self.entry_pl_delay.get())
        except ValueError: pl_delay = 0.0

        all_tasks = []
        for i, pl in enumerate(self.playlists):
            if not pl['tasks']: continue
            all_tasks.extend(pl['tasks'])
            if i < len(self.playlists) - 1 and pl_delay > 0:
                all_tasks.append({'action': 'wait', 'delay': pl_delay, 'loops': 1, 'desc': f'انتظار {pl_delay} ثانية'})

        if not all_tasks:
            messagebox.showwarning("تنبيه", "لا يوجد مهام للتنفيذ.")
            return

        if self.use_schedule.get():
            target_str = f"{self.entry_date.get()} {self.entry_time.get()}"
            try:
                target_time = datetime.datetime.strptime(target_str, "%Y-%m-%d %H:%M")
            except ValueError:
                messagebox.showerror("خطأ", "صيغة التاريخ أو الوقت خاطئة.")
                return
            
            now = datetime.datetime.now()
            wait_sec = (target_time - now).total_seconds()
            
            if wait_sec <= 0:
                messagebox.showerror("خطأ", "الوقت المحدد قد مضى!")
                return
                
            self.cancel_schedule = False
            messagebox.showinfo("مجدول", f"تمت الجدولة! سيختفي البرنامج وسيبدأ العمل تلقائياً بعد حوالي {int(wait_sec)} ثانية.")
            self.iconify()
            threading.Thread(target=self.wait_and_run, args=(wait_sec, all_tasks, loops), daemon=True).start()
        else:
            self.execute_macro(all_tasks, loops)

    def wait_and_run(self, wait_sec, all_tasks, loops):
        while wait_sec > 0 and not self.cancel_schedule:
            time.sleep(1)
            wait_sec -= 1
            
        if not self.cancel_schedule:
            self.execute_macro(all_tasks, loops)

    def execute_macro(self, all_tasks, loops):
        if not self.use_schedule.get():
            messagebox.showinfo("تنبيه", "سيبدأ التنفيذ. للإيقاف اضغط Esc.")
            self.iconify()
        self.update()
        time.sleep(1.5) 
        
        # دالة التصوير التي سيتم استدعاؤها في وقتها المناسب من قائمة المهام
        def do_capture():
            if self.capture_coords:
                filepath = os.path.join(self.captures_dir, f"shot_{int(time.time()*100)}.png")
                capture_tool.capture_area(self.capture_coords, filepath)

        self.macro_engine.start_macro(all_tasks, loops, do_capture)
        
        def watch_macro():
            while self.macro_engine.running: time.sleep(0.5)
            self.deiconify()
            
        threading.Thread(target=watch_macro, daemon=True).start()

    # --- دوال الاستخراج (تم تحديثها للاختيار اليدوي) ---
    def load_all_images(self):
        self.image_files = glob.glob(os.path.join(self.captures_dir, "*.png"))
        self.lbl_img_count.configure(text=f"الصور المحددة (الكل): {len(self.image_files)}")

    def select_specific_images(self):
        files = filedialog.askopenfilenames(title="اختر الصور التي تريد تحويلها", initialdir=self.captures_dir, filetypes=[("PNG Images", "*.png")])
        if files:
            self.image_files = list(files)
            self.lbl_img_count.configure(text=f"الصور المحددة يدوياً: {len(self.image_files)}")

    def run_ocr(self):
        if not self.image_files:
            messagebox.showwarning("تنبيه", "الرجاء تحديد الصور أولاً")
            return
        self.ocr_textbox.insert("end", "جاري الاستخراج...\n")
        self.update()
        text = ocr_tool.extract_text(self.image_files)
        self.ocr_textbox.delete("1.0", "end")
        self.ocr_textbox.insert("end", text)

    def export_pdf(self):
        if not self.image_files:
            messagebox.showwarning("تنبيه", "الرجاء تحديد الصور أولاً")
            return
        output = os.path.join(self.pdf_dir, f"ALFA_{int(time.time())}.pdf")
        if ocr_tool.export_to_pdf(self.image_files, output):
            messagebox.showinfo("نجاح", f"تم الحفظ في:\n{output}")

    def export_word(self):
        # الوورد يعتمد على النص المستخرج وليس الصور مباشرة
        text = self.ocr_textbox.get("1.0", "end-1c")
        if not text.strip():
            messagebox.showwarning("تنبيه", "لا يوجد نص مستخرج لتصديره!")
            return
        output = os.path.join(self.word_dir, f"ALFA_{int(time.time())}.docx")
        if ocr_tool.export_to_word(text, output):
            messagebox.showinfo("نجاح", f"تم الحفظ في:\n{output}")

if __name__ == "__main__":
    app = AlfaKitApp()
    app.mainloop()