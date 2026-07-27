import customtkinter as ctk
import yt_dlp
import threading
import os
import platform
import subprocess
import pyperclip
from tkinter import messagebox, filedialog

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class TikTokApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Video Downloader Pro (YouTube)")
        self.geometry("1100x850")

        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.download_path = os.getcwd()
        self.is_multi_mode = False
        
        # --- SIDEBAR ---
        self.sidebar_frame = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="YouTube DL", font=ctk.CTkFont(size=22, weight="bold"))
        self.logo_label.pack(pady=20, padx=20)

        self.btn_folder = ctk.CTkButton(self.sidebar_frame, text="Thư mục lưu", command=self.choose_folder)
        self.btn_folder.pack(fill="x", padx=15, pady=10)

        self.btn_multi_mode = ctk.CTkButton(
            self.sidebar_frame, text="Bật Tải Hàng Loạt (5)", 
            fg_color="#2c3e50", hover_color="#34495e", command=self.toggle_multi_mode
        )
        self.btn_multi_mode.pack(fill="x", padx=15, pady=10)

        self.sidebar_label1 = ctk.CTkLabel(self.sidebar_frame, text="Loại tệp tin:", font=ctk.CTkFont(size=12))
        self.sidebar_label1.pack(padx=15, anchor="w", pady=(20, 0))
        
        self.format_option = ctk.CTkOptionMenu(self.sidebar_frame, values=["Video (MP4)", "Âm thanh (MP3)", "Video không âm thanh"], command=self.toggle_options)
        self.format_option.set("Video (MP4)")
        self.format_option.pack(fill="x", padx=15, pady=5)

        self.quality_option = ctk.CTkOptionMenu(self.sidebar_frame, values=["Tốt nhất", "1080p", "720p", "480p"])
        self.quality_option.set("Tốt nhất")
        self.quality_option.pack(fill="x", padx=15, pady=15)

        self.btn_exit = ctk.CTkButton(self.sidebar_frame, text="Thoát", fg_color="#444444", command=self.on_closing)
        self.btn_exit.pack(side="bottom", fill="x", padx=15, pady=20)

        # --- MAIN CONTENT ---
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, padx=30, pady=20, sticky="nsew")

        self.status_label = ctk.CTkLabel(self.main_frame, text="Sẵn sàng", text_color="#3b8ed0", font=ctk.CTkFont(size=14, weight="bold"))
        self.status_label.pack(pady=10)

        # --- SINGLE MODE UI ---
        self.single_container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.single_container.pack(fill="x", padx=20)
        self.setup_single_ui()

        # --- MULTI MODE UI ---
        self.multi_container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.multi_entries = [] 
        self.setup_multi_ui()

        # --- PROGRESS AREA ---
        self.progress_label = ctk.CTkLabel(self.main_frame, text="Chưa có tiến trình", font=ctk.CTkFont(size=13))
        self.progress_label.pack(pady=(30, 5))
        
        self.progress_bar = ctk.CTkProgressBar(self.main_frame, width=500)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=5)

        self.percentage_label = ctk.CTkLabel(self.main_frame, text="0%", font=ctk.CTkFont(size=12, weight="bold"))
        self.percentage_label.pack(pady=5)

        self.download_button = ctk.CTkButton(
            self.main_frame, text="BẮT ĐẦU TẢI", command=self.start_download_thread,
            height=60, width=300, font=ctk.CTkFont(size=18, weight="bold")
        )
        self.download_button.pack(pady=30)

    def setup_single_ui(self):
        ctk.CTkLabel(self.single_container, text="Dán link YouTube:").pack(anchor="w", padx=30)
        f1 = ctk.CTkFrame(self.single_container, fg_color="transparent")
        f1.pack(fill="x", padx=30, pady=5)
        self.url_entry = ctk.CTkEntry(f1, height=40)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.url_entry.bind("<Control-v>", lambda e: self.after(100, lambda: self.auto_fetch(self.url_entry, self.custom_title_entry)))
        
        ctk.CTkButton(f1, text="Dán", width=60, command=self.paste_and_get_title).pack(side="left", padx=2)
        ctk.CTkButton(f1, text="Xóa", width=60, fg_color="#e74c3c", command=self.clear_all).pack(side="left", padx=2)

        ctk.CTkLabel(self.single_container, text="Tiêu đề video:").pack(anchor="w", padx=30, pady=(10, 0))
        f2 = ctk.CTkFrame(self.single_container, fg_color="transparent")
        f2.pack(fill="x", padx=30, pady=5)
        self.custom_title_entry = ctk.CTkEntry(f2, height=40)
        self.custom_title_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        ctk.CTkButton(f2, text="Dán", width=60, command=self.paste_title_single).pack(side="left", padx=2)
        ctk.CTkButton(f2, text="Xóa", width=60, fg_color="#e74c3c", command=self.clear_title_single).pack(side="left", padx=2)

        self.btn_clear_all_single = ctk.CTkButton(
            self.single_container, 
            text="XÓA TẤT CẢ DỮ LIỆU", 
            fg_color="#c0392b", 
            command=self.clear_all # Hàm này bạn đã có sẵn ở dưới rồi
        )
        self.btn_clear_all_single.pack(pady=15)

    # Tạo thêm 1 hàm phụ này để xử lý xóa nhanh 5 dòng
    def clear_all_multi(self):
        if messagebox.askyesno("Xác nhận", "Xóa sạch tất cả 5 dòng?"):
            for u, t in self.multi_entries:
                u.delete(0, 'end')
                t.delete(0, 'end')

    def setup_multi_ui(self):
        # THÊM NÚT NÀY VÀO ĐẦU HÀM setup_multi_ui:
        ctk.CTkButton(
            self.multi_container, 
            text="XÓA TẤT CẢ 5 DÒNG", 
            fg_color="#c0392b", 
            command=self.clear_all_multi
        ).pack(pady=(0, 10))

        for i in range(5):
            row = ctk.CTkFrame(self.multi_container, fg_color="transparent")
            row.pack(fill="x", pady=5)
            lbl = ctk.CTkLabel(row, text=f"#{i+1}", width=30)
            lbl.pack(side="left")
            ent_url = ctk.CTkEntry(row, placeholder_text="Dán Link...", height=35)
            ent_url.pack(side="left", fill="x", expand=True, padx=5)
            ent_title = ctk.CTkEntry(row, placeholder_text="Tiêu đề...", height=35, width=200)
            ent_title.pack(side="left", padx=5)
            ent_url.bind("<Control-v>", lambda e, u=ent_url, t=ent_title: self.after(100, lambda: self.auto_fetch(u, t)))
            btn_p = ctk.CTkButton(row, text="Dán", width=50, command=lambda u=ent_url, t=ent_title: self.multi_paste(u, t))
            btn_p.pack(side="left", padx=2)
            btn_c = ctk.CTkButton(row, text="Xóa", width=40, fg_color="#e74c3c", command=lambda u=ent_url, t=ent_title: self.multi_clear(u, t))
            btn_c.pack(side="left", padx=2)
            self.multi_entries.append((ent_url, ent_title))

    def open_download_folder(self):
        """Mở thư mục lưu trữ (không bôi đen file)"""
        try:
            path = os.path.abspath(self.download_path)
            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể mở thư mục: {e}")

    def download_logic(self, url, custom_title):
        if not url: return False
        fmt_choice = self.format_option.get()
        q_choice = self.quality_option.get()
        # ffmpeg_exe = r'D:\Setups\New folder\ffmpeg-2026-04-09-git-d3d0b7a5ee-essentials_build\ffmpeg-2026-04-09-git-d3d0b7a5ee-essentials_build\bin\ffmpeg.exe'
        ffmpeg_exe = 'ffmpeg'

        def hook(d):
            if d['status'] == 'downloading':
                p = (d.get('downloaded_bytes', 0) / (d.get('total_bytes') or 1)) * 0.9
                self.after(0, lambda: self.update_ui(p, f"{int(p*100)}%", d.get('_speed_str', 'N/A')))

        # Định nghĩa lại đường dẫn chính xác đến file ffmpeg.exe của bạn
        ffmpeg_exe = r'D:\Setups\New folder\ffmpeg-2026-04-09-git-d3d0b7a5ee-essentials_build\ffmpeg-2026-04-09-git-d3d0b7a5ee-essentials_build\bin\ffmpeg.exe'

        ydl_opts = {
            'outtmpl': os.path.join(self.download_path, 'temp_task.%(ext)s'),
            'progress_hooks': [hook],
            'quiet': True,
            'ffmpeg_location': ffmpeg_exe,  # QUAN TRỌNG: Thêm dòng này ở đây
            'force_overwrites': True,
            'no_warnings': True,
            'n_threads': 10,
            'concurrent_fragment_downloads': 10,
            'format': 'bestvideo+bestaudio/best', 
            'merge_output_format': 'mp4',
        }

        res = q_choice.replace("p", "")
        if fmt_choice == "Âm thanh (MP3)": ydl_opts['format'] = 'bestaudio/best'
        else: ydl_opts['format'] = f'bestvideo[height<={res}]+bestaudio/best/best' if res != "Tốt nhất" else 'bestvideo+bestaudio/best'

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                ext = info.get('ext', 'mp4')
                title = "".join([c for c in custom_title if c.isalnum() or c in (' ', '_', '-')]).strip() if custom_title else "video"
                
            temp_file = os.path.join(self.download_path, f"temp_task.{ext}")
            
            if fmt_choice == "Video không âm thanh":
                out_file = os.path.join(self.download_path, f"{title}_no_audio.mp4")
                subprocess.run([ffmpeg_exe, '-y', '-i', temp_file, '-an', '-c:v', 'copy', out_file], capture_output=True)
            elif fmt_choice == "Âm thanh (MP3)":
                out_file = os.path.join(self.download_path, f"{title}.mp3")
                subprocess.run([ffmpeg_exe, '-y', '-i', temp_file, '-q:a', '2', '-map', 'a', out_file], capture_output=True)
            else:
                out_file = os.path.join(self.download_path, f"{title}.{ext}")
                if os.path.exists(out_file): os.remove(out_file)
                os.rename(temp_file, out_file)
            
            if os.path.exists(temp_file): os.remove(temp_file)
            return True
        except: return False

    # --- HÀNH ĐỘNG NÚT & THÔNG BÁO ---
    def paste_title_single(self):
        self.custom_title_entry.insert('end', pyperclip.paste().strip())
        messagebox.showinfo("Thông báo", "Đã dán văn bản vào tiêu đề!")

    def clear_title_single(self):
        if messagebox.askyesno("Xác nhận", "Bạn muốn xóa tiêu đề đang nhập?"):
            self.custom_title_entry.delete(0, 'end')

    def toggle_multi_mode(self):
        messagebox.showinfo("Chế độ", "Đã thay đổi giao diện tải!")
        if not self.is_multi_mode:
            self.single_container.pack_forget()
            self.multi_container.pack(fill="x", padx=20)
            self.btn_multi_mode.configure(text="Quay lại Tải Đơn", fg_color="#16a085")
            self.is_multi_mode = True
        else:
            self.multi_container.pack_forget()
            self.single_container.pack(fill="x", padx=20)
            self.btn_multi_mode.configure(text="Bật Tải Hàng Loạt (5)", fg_color="#2c3e50")
            self.is_multi_mode = False

    def multi_paste(self, u, t):
        u.delete(0, 'end')
        u.insert(0, pyperclip.paste().strip())
        self.auto_fetch(u, t)
        messagebox.showinfo("Thông báo", "Đã dán link thành công!")

    def multi_clear(self, u, t):
        if messagebox.askyesno("Xác nhận", "Xóa dữ liệu dòng này?"):
            u.delete(0, 'end')
            t.delete(0, 'end')

    def choose_folder(self): 
        p = filedialog.askdirectory()
        if p: 
            self.download_path = p
            self.show_status(f"Lưu tại: {os.path.basename(p)}", "#3b8ed0")
            messagebox.showinfo("Thành công", f"Thư mục lưu mới: {p}")

    def clear_all(self): 
        if messagebox.askyesno("Xác nhận", "Xóa toàn bộ dữ liệu ở trình tải đơn?"):
            self.url_entry.delete(0, 'end')
            self.custom_title_entry.delete(0, 'end')

    def on_closing(self):
        if messagebox.askokcancel("Thoát", "Bạn có chắc chắn muốn đóng ứng dụng?"):
            self.destroy()

    def paste_and_get_title(self):
        self.url_entry.delete(0, 'end')
        self.url_entry.insert(0, pyperclip.paste().strip())
        self.auto_fetch(self.url_entry, self.custom_title_entry)
        messagebox.showinfo("Thông báo", "Đã dán link! Đang tự động quét tiêu đề...")

    def start_download_thread(self):
        def run():
            # 1. PHẢN HỒI KHI NHẤN: Đổi chữ và màu nút để người dùng biết đã kích hoạt
            self.download_button.configure(
                state="disabled", 
                text="ĐANG XỬ LÝ...", 
                fg_color="#e67e22" # Đổi sang màu cam để gây chú ý
            )
            
            success_count = 0
            if not self.is_multi_mode:
                # Chế độ đơn
                if self.download_logic(self.url_entry.get().strip(), self.custom_title_entry.get().strip()):
                    success_count += 1
            else:
                # Chế độ hàng loạt
                for url_ent, title_ent in self.multi_entries:
                    u = url_ent.get().strip()
                    t = title_ent.get().strip()
                    if u:
                        if self.download_logic(u, t): 
                            success_count += 1
            
            # 2. KHI HOÀN THÀNH: Khôi phục lại trạng thái ban đầu
            self.after(0, lambda: self.update_ui(1.0, "100%", "Hoàn thành!"))
            self.show_status("TẤT CẢ ĐÃ XONG!", "green")
            
            # Trả nút về trạng thái bình thường
            self.download_button.configure(
                state="normal", 
                text="BẮT ĐẦU TẢI", 
                fg_color=["#3B8ED0", "#1f538d"] # Màu mặc định của theme blue
            )
            
            # Logic thông báo và mở Folder
            if success_count > 0:
                if messagebox.askyesno("Hoàn tất", f"Đã tải xong {success_count} file! Bạn có muốn mở thư mục không?"):
                    self.open_download_folder()
            else:
                messagebox.showwarning("Thất bại", "Không có file nào được tải thành công.")

        threading.Thread(target=run, daemon=True).start()

    # --- CÁC HÀM BỔ TRỢ KHÁC ---
    def auto_fetch(self, url_ent, title_ent):
        url = url_ent.get().strip()
        if url.startswith("http"):
            threading.Thread(target=self.fetch_title_only, args=(url, title_ent), daemon=True).start()

    def fetch_title_only(self, url, title_ent):
        self.show_status("Đang quét thông tin...", "orange")
        ydl_opts = {'quiet': True, 'no_warnings': True}
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                raw_title = info.get('title', 'video_youtube')
                final_title = "".join([c for c in raw_title if c.isalnum() or c in (' ', '_', '-')]).strip()
                self.after(0, lambda: title_ent.delete(0, 'end'))
                self.after(0, lambda: title_ent.insert(0, final_title))
                self.show_status("Đã lấy tiêu đề!", "green")
        except: self.show_status("Lỗi lấy tiêu đề", "red")

    def toggle_options(self, choice):
        if choice == "Âm thanh (MP3)": self.quality_option.configure(values=["320 kbps", "192 kbps", "128 kbps"]); self.quality_option.set("320 kbps")
        else: self.quality_option.configure(values=["Tốt nhất", "1080p", "720p", "480p"]); self.quality_option.set("Tốt nhất")

    def show_status(self, m, c): self.status_label.configure(text=m, text_color=c)
    def update_ui(self, p, ps, s): self.progress_bar.set(p); self.percentage_label.configure(text=ps); self.progress_label.configure(text=f"Tốc độ: {s}")

if __name__ == "__main__":
    app = TikTokApp()
    app.mainloop()