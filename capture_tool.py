import tkinter as tk
import mss
import mss.tools
import os

class ScreenSelector:
    def __init__(self):
        self.root = tk.Tk()
        self.root.attributes('-alpha', 0.3)
        self.root.attributes('-fullscreen', True)
        self.root.attributes('-topmost', True)
        self.root.config(cursor="cross")

        self.canvas = tk.Canvas(self.root, cursor="cross", bg="gray11")
        self.canvas.pack(fill="both", expand=True)

        self.start_x = None
        self.start_y = None
        self.rect = None
        self.coords = None

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

    def on_press(self, event):
        self.start_x, self.start_y = event.x, event.y
        # تم إصلاح الجليتش وتغيير اللون ليكون أوضح بكثير (أخضر فسفوري)
        self.rect = self.canvas.create_rectangle(self.start_x, self.start_y, self.start_x, self.start_y, outline='#00ff00', width=3)

    def on_drag(self, event):
        self.canvas.coords(self.rect, self.start_x, self.start_y, event.x, event.y)

    def on_release(self, event):
        x1, y1 = min(self.start_x, event.x), min(self.start_y, event.y)
        x2, y2 = max(self.start_x, event.x), max(self.start_y, event.y)
        
        self.coords = {"top": y1, "left": x1, "width": x2 - x1, "height": y2 - y1}
        self.root.quit()
        self.root.destroy()

    def get_coords(self):
        self.root.mainloop()
        return self.coords

def capture_area(coords, output_filepath):
    if not coords or coords['width'] <= 0 or coords['height'] <= 0:
        return None
    with mss.mss() as sct:
        output = sct.grab(coords)
        mss.tools.to_png(output.rgb, output.size, output=output_filepath)
        return output_filepath