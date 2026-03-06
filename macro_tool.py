import pyautogui
import time
import threading
from pynput import keyboard

class MacroEngine:
    def __init__(self):
        self.running = False
        self.listener = None
        self.is_paused = False

    def smart_wait(self, duration):
        """
        الانتظار الذكي: ينتظر الوقت المحدد، ولكنه يراقب حركة الماوس.
        إذا حرك المستخدم الماوس، يدخل في وضع الإيقاف المؤقت.
        """
        remaining = duration
        # حفظ مكان الماوس قبل بدء الانتظار
        last_pos = pyautogui.position()

        while remaining > 0:
            if not self.running: 
                break
            
            # ننتظر أجزاء صغيرة من الثانية لنتمكن من المراقبة
            step = 0.1
            time.sleep(step)
            remaining -= step
            
            current_pos = pyautogui.position()
            # إذا تحرك الماوس أكثر من 10 بيكسل (لتجاهل اهتزاز اليد البسيط)
            if abs(current_pos.x - last_pos.x) > 10 or abs(current_pos.y - last_pos.y) > 10:
                print("تدخل من المستخدم! إيقاف مؤقت للعمليات...")
                self.pause_and_wait_for_idle()
                # بعد استئناف العمل، نحدث مكان الماوس الجديد لنكمل المراقبة
                last_pos = pyautogui.position()

    def pause_and_wait_for_idle(self):
        """
        دالة الإيقاف: توقف البرنامج وتنتظر حتى يثبت الماوس لـ 5 ثواني
        """
        self.is_paused = True
        stable_start = time.time()
        last_pos = pyautogui.position()
        
        while self.running and self.is_paused:
            time.sleep(0.2)
            current_pos = pyautogui.position()
            
            if abs(current_pos.x - last_pos.x) > 10 or abs(current_pos.y - last_pos.y) > 10:
                # المستخدم لا يزال يحرك الماوس، نقوم بتصفير عداد الـ 5 ثواني
                stable_start = time.time()
                last_pos = current_pos
            else:
                # الماوس ثابت لم يتحرك
                if time.time() - stable_start >= 5.0:
                    print("الماوس ثابت لـ 5 ثواني. جاري استئناف المهام...")
                    self.is_paused = False
                    break

    def start_macro(self, tasks, loop_count, capture_callback=None):
        self.running = True
        self.is_paused = False
        self.listener = keyboard.Listener(on_press=self.on_press)
        self.listener.start()
        
        def run_tasks():
            for i in range(loop_count):
                if not self.running: break
                
                for task in tasks:
                    if not self.running: break
                    
                    task_loops = task.get('loops', 1)
                    
                    for _ in range(task_loops):
                        if not self.running: break
                        
                        # نستخدم الانتظار الذكي بدلاً من time.sleep العادي
                        self.smart_wait(task['delay'])
                        
                        if not self.running: break 
                        
                        # تنفيذ الإجراءات
                        if task['action'] == 'left_click':
                            pyautogui.click(task['x'], task['y'])
                        elif task['action'] == 'right_click':
                            pyautogui.click(task['x'], task['y'], button='right')
                        elif task['action'] == 'double_click':
                            pyautogui.click(task['x'], task['y'], clicks=2)
                        elif task['action'] == 'keyboard_key':
                            pyautogui.press(task['key'])
                        elif task['action'] == 'capture' and capture_callback:
                            capture_callback()
                        elif task['action'] == 'wait':
                            pass
                            
                        # انتظار صغير جداً بعد كل إجراء لضمان استقرار الويندوز
                        self.smart_wait(0.1)
                        
            self.running = False
            if self.listener: self.listener.stop()

        threading.Thread(target=run_tasks, daemon=True).start()

    def on_press(self, key):
        # زر الطوارئ يوقف البرنامج تماماً ولا يعيده
        if key == keyboard.Key.esc:
            self.running = False
            self.is_paused = False
            print("تم إيقاف المهام اضطرارياً بواسطة زر Esc!")
            return False