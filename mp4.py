import customtkinter as ctk
import yt_dlp
import threading
import os
import platform
import subprocess
import pyperclip
import re
import uuid
import shutil
import time
from tkinter import filedialog

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

def get_ffmpeg_executable():
    """Tự động tìm kiếm ffmpeg trong PATH hệ thống hoặc đường dẫn cục bộ"""
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg
    
    local_ffmpeg = os.path.join(os.getcwd(), "ffmpeg.exe")
    if os.path.exists(local_ffmpeg):
        return local_ffmpeg
        
    return None

def sanitize_filename(filename):
    """Giữ nguyên tiếng Việt có dấu, chỉ lọc bỏ ký tự cấm của OS"""
    if not filename:
        return "video_youtube"
    cleaned = re.sub(r'[\\/*?:"<>|]', "", filename).strip()
    return cleaned if cleaned else "video_youtube"


class YouTubeApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("PHẦN MỀM TẢI VIDEO YOUTUBE")
        self.geometry("1100x850")

        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.download_path = os.getcwd()
        self.is_multi_mode = False
        self.is_downloading = False
        
        # --- SIDEBAR ---
        self.sidebar_frame = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        
        # --- SIDEBAR HEADER (CARD STYLE) ---
        self.header_card = ctk.CTkFrame(
            self.sidebar_frame, 
            fg_color=("#EAEAEA", "#1E2229"),
            corner_radius=12,
            border_width=1,
            border_color=("#D1D5DB", "#2B303C")
        )
        self.header_card.pack(fill="x", padx=12, pady=(15, 20))

        self.logo_label = ctk.CTkLabel(
            self.header_card, 
            text="⚡ CHỨC NĂNG CHÍNH", 
            font=ctk.CTkFont(family="Arial", size=16, weight="bold"),
            text_color=("#111827", "#F3F4F6")
        )
        # Điều chỉnh pady=(12, 12) để tiêu đề nằm căn chỉnh đẹp ở giữa khung
        self.logo_label.pack(pady=12, padx=15)
    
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

        self.quality_option = ctk.CTkOptionMenu(self.sidebar_frame, values=["Tốt nhất", "4K (2160p)", "2K (1440p)", "1080p", "720p", "480p", "360p"])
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

        self.after(500, self.check_ffmpeg_warning)

    # --- POP-UP THÔNG BÁO TÙY CHỈNH ---
    def show_popup(self, title, message, icon_type="info", confirm_cancel=False, on_confirm=None):
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("420x220")
        dialog.resizable(False, False)
        dialog.grab_set()
        dialog.attributes("-topmost", True)

        x = self.winfo_x() + (self.winfo_width() // 2) - 210
        y = self.winfo_y() + (self.winfo_height() // 2) - 110
        dialog.geometry(f"+{x}+{y}")

        color_map = {
            "info": "#1f538d",
            "success": "#27ae60",
            "warning": "#e67e22",
            "error": "#c0392b"
        }
        theme_color = color_map.get(icon_type, "#1f538d")

        header_frame = ctk.CTkFrame(dialog, fg_color=theme_color, height=40, corner_radius=0)
        header_frame.pack(fill="x")
        
        lbl_header = ctk.CTkLabel(header_frame, text=title.upper(), font=ctk.CTkFont(size=14, weight="bold"), text_color="white")
        lbl_header.pack(pady=8)

        lbl_msg = ctk.CTkLabel(dialog, text=message, font=ctk.CTkFont(size=13), wraplength=380, justify="center")
        lbl_msg.pack(expand=True, padx=20, pady=15)

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(0, 15))

        if confirm_cancel:
            def handle_confirm():
                dialog.destroy()
                if on_confirm:
                    on_confirm()

            btn_ok = ctk.CTkButton(btn_frame, text="Đồng ý", fg_color=theme_color, width=100, command=handle_confirm)
            btn_ok.pack(side="right", padx=15)
            btn_cancel = ctk.CTkButton(btn_frame, text="Hủy", fg_color="#555555", width=100, command=dialog.destroy)
            btn_cancel.pack(side="right", padx=5)
        else:
            btn_ok = ctk.CTkButton(btn_frame, text="Đóng", fg_color=theme_color, width=110, command=dialog.destroy)
            btn_ok.pack(pady=5)

    def check_ffmpeg_warning(self):
        if not get_ffmpeg_executable():
            self.show_popup(
                "Cảnh báo FFmpeg", 
                "Không tìm thấy FFmpeg trong hệ thống!\n\nCác video YouTube độ phân giải cao (1080p, 4K) hoặc xuất file MP3 sẽ bị lỗi.", 
                icon_type="warning"
            )

    def setup_single_ui(self):
        ctk.CTkLabel(self.single_container, text="Dán link YouTube:").pack(anchor="w", padx=30)
        f1 = ctk.CTkFrame(self.single_container, fg_color="transparent")
        f1.pack(fill="x", padx=30, pady=5)
        self.url_entry = ctk.CTkEntry(f1, height=40)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.url_entry.bind("<Control-v>", lambda e: self.after(100, lambda: self.auto_fetch(self.url_entry, self.custom_title_entry)))
        
        ctk.CTkButton(f1, text="Dán", width=60, command=self.paste_and_get_title).pack(side="left", padx=2)
        ctk.CTkButton(f1, text="Xóa", width=60, fg_color="#e74c3c", command=lambda: self.clear_single_field(self.url_entry, "Link YouTube")).pack(side="left", padx=2)

        ctk.CTkLabel(self.single_container, text="Tiêu đề video:").pack(anchor="w", padx=30, pady=(10, 0))
        f2 = ctk.CTkFrame(self.single_container, fg_color="transparent")
        f2.pack(fill="x", padx=30, pady=5)
        self.custom_title_entry = ctk.CTkEntry(f2, height=40)
        self.custom_title_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        ctk.CTkButton(f2, text="Dán", width=60, command=self.paste_title_single).pack(side="left", padx=2)
        ctk.CTkButton(f2, text="Xóa", width=60, fg_color="#e74c3c", command=lambda: self.clear_single_field(self.custom_title_entry, "Tiêu đề")).pack(side="left", padx=2)

        self.btn_clear_all_single = ctk.CTkButton(
            self.single_container, 
            text="XÓA TẤT CẢ DỮ LIỆU", 
            fg_color="#c0392b", 
            command=self.clear_all
        )
        self.btn_clear_all_single.pack(pady=15)

    def setup_multi_ui(self):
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
            ent_url = ctk.CTkEntry(row, placeholder_text="Dán Link YouTube...", height=35)
            ent_url.pack(side="left", fill="x", expand=True, padx=5)
            ent_title = ctk.CTkEntry(row, placeholder_text="Tiêu đề...", height=35, width=200)
            ent_title.pack(side="left", padx=5)
            ent_url.bind("<Control-v>", lambda e, u=ent_url, t=ent_title: self.after(100, lambda: self.auto_fetch(u, t)))
            btn_p = ctk.CTkButton(row, text="Dán", width=50, command=lambda u=ent_url, t=ent_title, idx=i+1: self.multi_paste(u, t, idx))
            btn_p.pack(side="left", padx=2)
            btn_c = ctk.CTkButton(row, text="Xóa", width=40, fg_color="#e74c3c", command=lambda u=ent_url, t=ent_title, idx=i+1: self.multi_clear(u, t, idx))
            btn_c.pack(side="left", padx=2)
            self.multi_entries.append((ent_url, ent_title))

    def fetch_title_only(self, url, title_ent):
        self.show_status("Đang quét thông tin YouTube...", "orange")
        ydl_opts = {
            'quiet': True, 
            'no_warnings': True,
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
            }
        }
        if os.path.exists("cookies.txt"):
            ydl_opts['cookiefile'] = "cookies.txt"
            
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                    raw_title = info.get('title', 'video_youtube')
                    final_title = sanitize_filename(raw_title)
                    
                    self.after(0, lambda: title_ent.delete(0, 'end'))
                    self.after(0, lambda: title_ent.insert(0, final_title))
                    self.show_status("Đã lấy tiêu đề!", "green")
                    return
            except Exception as e:
                print(f"Lỗi lấy tiêu đề lần {attempt + 1}: {e}")
                if attempt < max_retries - 1:
                    time.sleep(1.2)
                else:
                    default_title = f"YouTube_Video_{int(time.time())}"
                    self.after(0, lambda: title_ent.delete(0, 'end'))
                    self.after(0, lambda: title_ent.insert(0, default_title))
                    self.show_status("Đã gán tiêu đề mặc định", "orange")

    def download_logic(self, url, custom_title):
        if not url: return False
        
        ffmpeg_exe = get_ffmpeg_executable()
        fmt_choice = self.format_option.get()
        q_choice = self.quality_option.get()

        if fmt_choice in ["Âm thanh (MP3)", "Video không âm thanh"] and not ffmpeg_exe:
            self.after(0, lambda: self.show_popup("Lỗi FFmpeg", "Tính năng này cần FFmpeg nhưng không tìm thấy!", icon_type="error"))
            return False

        unique_id = uuid.uuid4().hex[:8]
        temp_task_name = f'temp_task_{unique_id}.%(ext)s'

        def hook(d):
            if d['status'] == 'downloading':
                p = (d.get('downloaded_bytes', 0) / (d.get('total_bytes') or d.get('total_bytes_estimate') or 1)) * 0.9
                self.after(0, lambda: self.update_ui(p, f"{int(p*100)}%", d.get('_speed_str', 'N/A')))

        ydl_opts = {
            'outtmpl': os.path.join(self.download_path, temp_task_name),
            'progress_hooks': [hook],
            'quiet': True,
            'force_overwrites': True,
            'no_warnings': True,
            'retries': 10,
            'fragment_retries': 10,
            'retry_sleep_functions': {'http': lambda n: 2 * n},
            'n_threads': 8,
            'concurrent_fragment_downloads': 8,
            'buffersize': 1024*1024,
            'merge_output_format': 'mp4',
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
                'Accept-Language': 'en-US,en;q=0.9,vi;q=0.8',
            }
        }

        if ffmpeg_exe:
            ydl_opts['ffmpeg_location'] = ffmpeg_exe

        if os.path.exists("cookies.txt"):
            ydl_opts['cookiefile'] = "cookies.txt"

        res_map = {
            "4K (2160p)": "2160",
            "2K (1440p)": "1440",
            "1080p": "1080",
            "720p": "720",
            "480p": "480",
            "360p": "360"
        }
        res_num = res_map.get(q_choice, None)

        if fmt_choice == "Âm thanh (MP3)": 
            ydl_opts['format'] = 'bestaudio/best'
        elif fmt_choice == "Video không âm thanh":
            if res_num:
                ydl_opts['format'] = f'bestvideo[height<={res_num}]/bestvideo'
            else:
                ydl_opts['format'] = 'bestvideo'
        else: 
            if res_num:
                ydl_opts['format'] = f'bestvideo[height<={res_num}]+bestaudio/best[height<={res_num}]/best'
            else:
                ydl_opts['format'] = 'bestvideo+bestaudio/best'

        max_retries = 3
        for attempt in range(max_retries):
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    ext = info.get('ext', 'mp4')
                    title = sanitize_filename(custom_title) if custom_title else sanitize_filename(info.get('title', 'video'))

                temp_file = os.path.join(self.download_path, f'temp_task_{unique_id}.{ext}')
                
                if fmt_choice == "Video không âm thanh":
                    out_file = os.path.join(self.download_path, f"{title}_no_audio.mp4")
                    subprocess.run([ffmpeg_exe, '-y', '-i', temp_file, '-an', '-c:v', 'copy', out_file], capture_output=True, check=True)
                elif fmt_choice == "Âm thanh (MP3)":
                    out_file = os.path.join(self.download_path, f"{title}.mp3")
                    subprocess.run([ffmpeg_exe, '-y', '-i', temp_file, '-q:a', '2', '-map', 'a', out_file], capture_output=True, check=True)
                else:
                    out_file = os.path.join(self.download_path, f"{title}.{ext}")
                    if os.path.exists(out_file): 
                        os.remove(out_file)
                    os.rename(temp_file, out_file)
                
                if os.path.exists(temp_file): 
                    os.remove(temp_file)
                return True
                
            except Exception as e:
                print(f"Lần thử {attempt + 1} thất bại: {e}")
                if attempt < max_retries - 1:
                    self.show_status(f"Gặp sự cố, thử lại lần {attempt + 2}...", "orange")
                    time.sleep(1.5)
                else:
                    return False

    def start_download_thread(self):
        if self.is_downloading:
            self.show_popup("Cảnh báo", "Tiến trình tải đang chạy, vui lòng chờ!", icon_type="warning")
            return

        def run():
            self.is_downloading = True
            self.download_button.configure(state="disabled", text="ĐANG XỬ LÝ...", fg_color="#e67e22")
            
            success_count = 0
            
            if not self.is_multi_mode:
                url = self.url_entry.get().strip()
                title = self.custom_title_entry.get().strip()
                if not url:
                    self.after(0, lambda: self.show_popup("Thông báo", "Vui lòng nhập Link YouTube trước khi tải!", icon_type="warning"))
                else:
                    self.show_status("Đang tải video...", "orange")
                    if self.download_logic(url, title):
                        success_count += 1
            else:
                tasks = [(u.get().strip(), t.get().strip()) for u, t in self.multi_entries if u.get().strip()]
                if not tasks:
                    self.after(0, lambda: self.show_popup("Thông báo", "Vui lòng nhập ít nhất 1 link YouTube!", icon_type="warning"))
                else:
                    total_tasks = len(tasks)
                    # Vòng lặp tải LẦN LƯỢT từng video
                    for idx, (url, title) in enumerate(tasks, start=1):
                        self.after(0, lambda: self.update_ui(0, "0%", f"Đang chờ tải video {idx}/{total_tasks}..."))
                        self.show_status(f"Đang tải video [{idx}/{total_tasks}]...", "orange")
                        
                        if self.download_logic(url, title):
                            success_count += 1

            self.after(0, lambda: self.update_ui(1.0, "100%", "Hoàn thành!"))
            self.show_status("TẤT CẢ ĐÃ XONG!", "green")
            
            self.is_downloading = False
            self.download_button.configure(state="normal", text="BẮT ĐẦU TẢI", fg_color=["#3B8ED0", "#1f538d"])
            
            if success_count > 0:
                self.after(0, lambda: self.show_popup(
                    "Thành công", 
                    f"Đã tải hoàn tất {success_count} file!\n\nBạn có muốn mở thư mục lưu không?", 
                    icon_type="success",
                    confirm_cancel=True,
                    on_confirm=self.open_download_folder
                ))
            elif (not self.is_multi_mode and self.url_entry.get().strip()) or (self.is_multi_mode and tasks):
                self.after(0, lambda: self.show_popup("Thất bại", "Không thể tải video. Vui lòng kiểm tra lại đường link!", icon_type="error"))

        threading.Thread(target=run, daemon=True).start()

    def open_download_folder(self):
        try:
            path = os.path.abspath(self.download_path)
            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
        except Exception as e:
            self.show_popup("Lỗi", f"Không thể mở thư mục: {e}", icon_type="error")

    def paste_and_get_title(self):
        text = pyperclip.paste().strip()
        if text:
            self.url_entry.delete(0, 'end')
            self.url_entry.insert(0, text)
            self.auto_fetch(self.url_entry, self.custom_title_entry)
            self.show_popup("Thành công", "Đã dán Link từ Clipboard và đang lấy tiêu đề!", icon_type="success")
        else:
            self.show_popup("Thông báo", "Khay nhớ tạm (Clipboard) đang trống!", icon_type="warning")

    def paste_title_single(self):
        text = pyperclip.paste().strip()
        if text:
            self.custom_title_entry.insert('end', text)
            self.show_popup("Thành công", "Đã dán văn bản vào Tiêu đề!", icon_type="success")
        else:
            self.show_popup("Thông báo", "Khay nhớ tạm (Clipboard) đang trống!", icon_type="warning")

    def clear_single_field(self, entry, field_name):
        def do_clear():
            entry.delete(0, 'end')
            self.show_popup("Đã xóa", f"Đã xóa dữ liệu ô {field_name}!", icon_type="info")
        
        if entry.get():
            self.show_popup("Xác nhận", f"Bạn muốn xóa dữ liệu ô {field_name}?", icon_type="warning", confirm_cancel=True, on_confirm=do_clear)

    def clear_all(self):
        def do_clear_all():
            self.url_entry.delete(0, 'end')
            self.custom_title_entry.delete(0, 'end')
            self.show_popup("Hoàn tất", "Đã xóa toàn bộ dữ liệu ở trình tải đơn!", icon_type="info")

        if self.url_entry.get() or self.custom_title_entry.get():
            self.show_popup("Xác nhận", "Xóa toàn bộ đường dẫn và tiêu đề đã nhập?", icon_type="warning", confirm_cancel=True, on_confirm=do_clear_all)

    def toggle_multi_mode(self):
        if not self.is_multi_mode:
            self.single_container.pack_forget()
            self.multi_container.pack(fill="x", padx=20)
            self.btn_multi_mode.configure(text="Quay lại Tải Đơn", fg_color="#16a085")
            self.is_multi_mode = True
            self.show_popup("Chế độ", "Đã chuyển sang chế độ Tải Hàng Loạt (5 link)!", icon_type="info")
        else:
            self.multi_container.pack_forget()
            self.single_container.pack(fill="x", padx=20)
            self.btn_multi_mode.configure(text="Bật Tải Hàng Loạt (5)", fg_color="#2c3e50")
            self.is_multi_mode = False
            self.show_popup("Chế độ", "Đã chuyển về chế độ Tải Đơn!", icon_type="info")

    def clear_all_multi(self):
        def do_clear():
            for u, t in self.multi_entries:
                u.delete(0, 'end')
                t.delete(0, 'end')
            self.show_popup("Hoàn tất", "Đã xóa sạch 5 dòng dữ liệu!", icon_type="info")

        self.show_popup("Xác nhận", "Xóa toàn bộ thông tin cả 5 dòng?", icon_type="warning", confirm_cancel=True, on_confirm=do_clear)

    def multi_paste(self, u, t, idx):
        text = pyperclip.paste().strip()
        if text:
            u.delete(0, 'end')
            u.insert(0, text)
            self.auto_fetch(u, t)
            self.show_popup("Thành công", f"Đã dán link vào Dòng #{idx}!", icon_type="success")
        else:
            self.show_popup("Thông báo", "Khay nhớ tạm (Clipboard) đang trống!", icon_type="warning")

    def multi_clear(self, u, t, idx):
        def do_clear():
            u.delete(0, 'end')
            t.delete(0, 'end')
            self.show_popup("Đã xóa", f"Đã xóa dữ liệu dòng #{idx}!", icon_type="info")
            
        if u.get() or t.get():
            self.show_popup("Xác nhận", f"Xóa dữ liệu tại dòng #{idx}?", icon_type="warning", confirm_cancel=True, on_confirm=do_clear)

    def choose_folder(self): 
        p = filedialog.askdirectory()
        if p: 
            self.download_path = p
            self.show_status(f"Lưu tại: {os.path.basename(p)}", "#3b8ed0")
            self.show_popup("Thành công", f"Đã đổi thư mục lưu thành:\n{p}", icon_type="success")

    def on_closing(self):
        self.show_popup("Xác nhận thoát", "Bạn có chắc chắn muốn đóng ứng dụng?", icon_type="warning", confirm_cancel=True, on_confirm=self.destroy)

    def auto_fetch(self, url_ent, title_ent):
        url = url_ent.get().strip()
        if url.startswith("http"):
            threading.Thread(target=self.fetch_title_only, args=(url, title_ent), daemon=True).start()

    def toggle_options(self, choice):
        if choice == "Âm thanh (MP3)": 
            self.quality_option.configure(values=["320 kbps", "192 kbps", "128 kbps"])
            self.quality_option.set("320 kbps")
        else: 
            self.quality_option.configure(values=["Tốt nhất", "4K (2160p)", "2K (1440p)", "1080p", "720p", "480p", "360p"])
            self.quality_option.set("Tốt nhất")

    def show_status(self, m, c): 
        self.status_label.configure(text=m, text_color=c)

    def update_ui(self, p, ps, s): 
        self.progress_bar.set(p)
        self.percentage_label.configure(text=ps)
        self.progress_label.configure(text=f"Tốc độ: {s}")

if __name__ == "__main__":
    app = YouTubeApp()
    app.mainloop()