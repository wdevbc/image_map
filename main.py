import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import os

class ImageMapApp:
    def __init__(self, root):
        self.root = root
        self.root.title("이미지맵 좌표 추출기 BC")

        self.canvas_frame = tk.Frame(root)
        self.canvas_frame.pack(fill="both", expand=True)

        self.h_scroll = tk.Scrollbar(self.canvas_frame, orient="horizontal")
        self.h_scroll.pack(side="bottom", fill="x")
        self.v_scroll = tk.Scrollbar(self.canvas_frame, orient="vertical")
        self.v_scroll.pack(side="right", fill="y")

        self.canvas = tk.Canvas(
            self.canvas_frame, cursor="cross",
            xscrollcommand=self.h_scroll.set,
            yscrollcommand=self.v_scroll.set,
            bg="white"
        )
        self.canvas.pack(side="left", fill="both", expand=True)
        self.h_scroll.config(command=self.canvas.xview)
        self.v_scroll.config(command=self.canvas.yview)

        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)

        # 마우스 휠 스크롤 이벤트
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)
        self.canvas.bind("<Button-4>", self.on_mouse_wheel)    # Linux up
        self.canvas.bind("<Button-5>", self.on_mouse_wheel)    # Linux down
        self.canvas.bind("<Shift-MouseWheel>", self.on_shift_mouse_wheel)

        self.root.bind("<Control-z>", lambda event: self.undo())
        self.root.bind("<Control-Z>", lambda event: self.undo())

        self.btn_frame = tk.Frame(root)
        self.btn_frame.pack(fill="x")
        tk.Button(self.btn_frame, text="이미지 열기", command=self.load_image).pack(side="left")
        tk.Button(self.btn_frame, text="복사", command=self.copy_coords).pack(side="left")
        tk.Button(self.btn_frame, text="리셋", command=self.reset_selection).pack(side="left")
        tk.Button(self.btn_frame, text="뒤로가기(Undo)", command=self.undo).pack(side="left")
        tk.Button(self.btn_frame, text="HTML 저장", command=self.save_html).pack(side="left")

        self.text_box = tk.Text(root, height=6)
        self.text_box.pack(fill="x")

        self.start_x = self.start_y = 0
        self.rect = None
        self.tk_img = None
        self.image_path = ""
        self.img_width = self.img_height = 0

        self.areas = []
        self.rect_ids = []

    def load_image(self):
        path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.gif")])
        if not path:
            return
        self.image_path = path
        img = Image.open(path)
        self.tk_img = ImageTk.PhotoImage(img)
        self.img_width, self.img_height = img.width, img.height
        self.canvas.config(scrollregion=(0, 0, img.width, img.height))
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_img, tags="img")
        self.reset_selection()

    def reset_selection(self):
        for rid in self.rect_ids:
            self.canvas.delete(rid)
        self.rect_ids = []
        self.areas = []
        self.text_box.delete("1.0", tk.END)

    def on_mouse_down(self, event):
        self.start_x = self.clamp(self.canvas.canvasx(event.x), 0, self.img_width)
        self.start_y = self.clamp(self.canvas.canvasy(event.y), 0, self.img_height)
        self.rect = self.canvas.create_rectangle(
            self.start_x, self.start_y, self.start_x, self.start_y,
            outline="red", width=2
        )

    def on_mouse_drag(self, event):
        if self.rect:
            cur_x = self.clamp(self.canvas.canvasx(event.x), 0, self.img_width)
            cur_y = self.clamp(self.canvas.canvasy(event.y), 0, self.img_height)
            self.canvas.coords(self.rect, self.start_x, self.start_y, cur_x, cur_y)

    def on_mouse_up(self, event):
        if self.rect:
            print("캔버스가 그리는 사각형 좌표:", self.canvas.coords(self.rect))
            # 표시된 이미지 크기 (캔버스에 보이는 크기)
            canvas_img = self.canvas.bbox("img")  # (x1, y1, x2, y2)
            canvas_w = canvas_img[2] - canvas_img[0]
            canvas_h = canvas_img[3] - canvas_img[1]

            # 비율 구하기
            scale_x = self.img_width / canvas_w
            scale_y = self.img_height / canvas_h

            # 드래그된 좌표
            end_x = self.clamp(self.canvas.canvasx(event.x), 0, canvas_w)
            end_y = self.clamp(self.canvas.canvasy(event.y), 0, canvas_h)
            x1, y1 = min(self.start_x, end_x), min(self.start_y, end_y)
            x2, y2 = max(self.start_x, end_x), max(self.start_y, end_y)

            # 실제 이미지맵 좌표로 변환
            img_x1 = int(x1 * scale_x)
            img_y1 = int(y1 * scale_y)
            img_x2 = int(x2 * scale_x)
            img_y2 = int(y2 * scale_y)

            area_tag = f'<area shape="rect" coords="{img_x1},{img_y1},{img_x2},{img_y2}" href="#">'
            self.areas.append(area_tag)
            self.rect_ids.append(self.rect)
            self.update_text_box()
            self.rect = None

    # 마우스 휠 (상하/좌우 스크롤)
    def on_mouse_wheel(self, event):
        if hasattr(event, "delta"):
            if event.state & 0x0001:  # shift key: 좌우
                self.canvas.xview_scroll(-1 * int(event.delta / 120), "units")
            else:
                self.canvas.yview_scroll(-1 * int(event.delta / 120), "units")
        elif event.num == 4:
            self.canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.canvas.yview_scroll(1, "units")

    def on_shift_mouse_wheel(self, event):
        if hasattr(event, "delta"):
            self.canvas.xview_scroll(-1 * int(event.delta / 120), "units")

    def clamp(self, value, minv, maxv):
        return max(minv, min(value, maxv))

    def undo(self):
        if self.areas and self.rect_ids:
            self.areas.pop()
            self.canvas.delete(self.rect_ids.pop())
            self.update_text_box()
        else:
            messagebox.showinfo("안내", "되돌릴 영역이 없습니다.")

    def update_text_box(self):
        self.text_box.delete("1.0", tk.END)
        for tag in self.areas:
            self.text_box.insert(tk.END, tag + "\n")

    def copy_coords(self):
        coords_text = "\n".join(self.areas)
        if coords_text:
            self.root.clipboard_clear()
            self.root.clipboard_append(coords_text)
            messagebox.showinfo("복사 완료", "모든 <area> 태그가 클립보드에 복사되었습니다.")

    def save_html(self):
        if not self.image_path or not self.areas:
            messagebox.showerror("오류", "이미지와 영역을 모두 지정해주세요.")
            return
        image_filename = os.path.basename(self.image_path)
        area_tags = "\n    ".join(self.areas)
        html_content = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><title>Image Map</title></head>
<body>
<img src="{image_filename}" usemap="#imgMap1">
<map name="imgMap1">
    {area_tags}
</map>
</body>
</html>
"""
        save_path = filedialog.asksaveasfilename(defaultextension=".html", filetypes=[("HTML files", "*.html")])
        if save_path:
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            messagebox.showinfo("저장 완료", f"HTML 파일이 저장되었습니다:\n{save_path}")

root = tk.Tk()
app = ImageMapApp(root)
root.mainloop()