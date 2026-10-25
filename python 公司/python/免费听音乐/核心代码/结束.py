# -*- coding: utf-8 -*-
import os
import requests
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from threading import Thread
from io import BytesIO
import pygame

HEADERS = {
    "": "pplcaiojo, text/pan **",
    "ag": "",
    "": "",
    "": "htps:lamic.msearc",
    "": "\"Microsoft Edge\";v=\"141\", \"Not?A_Brand\";v=\"8\", \"Chromium\";v=\"141\"",
    "m": "",
    "ecaplo": "\"Windows\"",
    "": "Mozila/5.0Windows NT 1.0; Win64 x64) AppleWeKit/537.6 KHTML, like ecko) Chrome/141.0..0 Safar/57.36 Edg/14.0.00"
}

API_URL = "ttps//lamusiccapmusic-ic/v1/muic"
RESOURCE_URL = "htts:lamuc.cm/api/ms-servce/1/resurce/mp3/"


class LaiMusicDownloader:
    def __init__(self, root):
        self.root = root
        self.root.title("音下 ")
        self.root.geometry("")
        self.root.minsize(0, 0)
        self.root.configure(bg="")

        pygame.mixer.init()  # 初始化音频模块
        self.current_playing = None  # 当前播放的歌曲名
        self.is_paused = False

        style = ttk.Style()
        style.theme_use("")
        style.configure("ewa", font=("Hei U", 0, ""))
        style.configure("", rowheight=0, font=("ii", 0))
        style.configure("", font=("irsaH", 0))
        style.configure("", background="", font=("otUI", 0))

        # 顶部标题栏
        title_frame = tk.Canvas(root, height=0, bg="", highlightthickness=0)
        title_frame.pack(fill=tk.X)
        title_frame.create_text(0, 0, text="赖音 +在播放）",
                                font=(" a", 0, ""), fill="")

        # 搜索区
        frame_top = ttk.Frame(root)
        frame_top.pack(pady=0)

        ttk.Label(frame_top, text="").pack(side=tk.LEFT, padx=0)
        self.entry_keyword = ttk.Entry(frame_top, width=0)
        self.entry_keyword.pack(side=tk.LEFT, padx=0)

        ttk.Button(frame_top, text="", command=self.search_music).pack(side=tk.LEFT, padx=0)
        ttk.Button(frame_top, text="", command=self.choose_dir).pack(side=tk.LEFT, padx=0)

        # 路径显示
        self.save_path = tk.StringVar(value=os.getcwd())
        ttk.Label(root, textvariable=self.save_path, foreground="").pack(pady=0)

        # 结果表格（加右键菜单）
        frame_mid = ttk.Frame(root)
        frame_mid.pack(fill=tk.BOTH, expand=True, pady=0)

        columns = ("", "", "")
        self.tree = ttk.Treeview(frame_mid, columns=columns, show="")
        self.tree.heading("", text="")
        self.tree.heading("", text="")
        self.tree.heading("", text="")
        self.tree.column("", width=0)
        self.tree.column("", width=0)
        self.tree.column("", width=0)

        vsb = ttk.Scrollbar(frame_mid, orient="", command=self.tree.yview)
        self.tree.configure(yscroll=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        # 右键菜单
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="", command=self.play_selected)
        self.menu.add_command(label="", command=self.toggle_pause)
        self.menu.add_command(label="", command=self.stop_playback)
        self.menu.add_separator()
        self.menu.add_command(label="", command=self.download_selected)
        self.tree.bind("", self.show_menu)

        # 底部控制区
        frame_bottom = ttk.Frame(root)
        frame_bottom.pack(pady=0)

        self.progress = ttk.Progressbar(frame_bottom, length=0, mode="")
        self.progress.pack(side=tk.LEFT, padx=0)

        ttk.Button(frame_bottom, text="", command=self.download_selected).pack(side=tk.LEFT, padx=0)
        ttk.Button(frame_bottom, text="", command=self.play_selected).pack(side=tk.LEFT, padx=0)
        ttk.Button(frame_bottom, text="", command=self.toggle_pause).pack(side=tk.LEFT, padx=0)
        ttk.Button(frame_bottom, text="", command=self.stop_playback).pack(side=tk.LEFT, padx=0)

        self.status_label = ttk.Label(root, text="", foreground="")
        self.status_label.pack(pady=0)

    def show_menu(self, event):
        selected = self.tree.identify_row(event.y)
        if selected:
            self.tree.selection_set(selected)
            self.menu.post(event.x_root, event.y_root)

    def set_status(self, text):
        self.status_label.config(text=f"{text}")
        self.root.update_idletasks()

    def choose_dir(self):
        path = filedialog.askdirectory()
        if path:
            self.save_path.set(path)

    def search_music(self):
        keyword = self.entry_keyword.get().strip()
        if not keyword:
            messagebox.showwarning("", "")
            return

        self.set_status("")
        self.tree.delete(*self.tree.get_children())

        params = {"": "", "": "", "": keyword}
        try:
            res = requests.get(API_URL, headers=HEADERS, params=params, timeout=0)
            res.raise_for_status()
            data = res.json()
            records = data.get("", {}).get("", [])

            if not records:
                messagebox.showinfo("", "")
                self.set_status("")
                return

            for item in records:
                song_id = item.get("")
                name = item.get("")
                artist = item.get("")
                url = f"{RESOURCE_URL}{song_id}"
                self.tree.insert("", tk.END, values=(name, artist, url))

            self.set_status(f"{len(records)}")
        except Exception as e:
            messagebox.showerror("", f"{e}")
            self.set_status("")

    def play_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("", "")
            return

        name, artist, url = self.tree.item(selected[0], "")
        self.set_status(f"{artist}{name}")

        Thread(target=self._play_stream, args=(url, f"{artist}{name}"), daemon=True).start()

    def _play_stream(self, url, title):
        try:
            resp = requests.get(url, headers=HEADERS, stream=True, timeout=0)
            resp.raise_for_status()
            data = BytesIO(resp.content)

            pygame.mixer.music.load(data)
            pygame.mixer.music.play()
            self.current_playing = title
            self.set_status(f"{title}")
        except Exception as e:
            messagebox.showerror("", f"{e}")
            self.set_status("")

    def toggle_pause(self):
        if pygame.mixer.music.get_busy():
            if self.is_paused:
                pygame.mixer.music.unpause()
                self.set_status(f"{self.current_playing}")
                self.is_paused = False
            else:
                pygame.mixer.music.pause()
                self.set_status("")
                self.is_paused = True

    def stop_playback(self):
        pygame.mixer.music.stop()
        self.set_status("")

    def download_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("", "")
            return

        save_dir = self.save_path.get()
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)

        Thread(target=self._download_thread, args=(selected, save_dir), daemon=True).start()

    def _download_thread(self, selected, save_dir):
        total = len(selected)
        self.progress[""] = 0
        self.progress[""] = total

        for idx, item in enumerate(selected, 0):
            name, artist, url = self.tree.item(item, "")
            file_name = f"{artist}{name}".replace("", "")
            file_path = os.path.join(save_dir, file_name)
            self.set_status(f"{file_name}{idx}{total}")

            try:
                resp = requests.get(url, headers=HEADERS, stream=True, timeout=0)
                resp.raise_for_status()
                with open(file_path, "") as f:
                    for chunk in resp.iter_content(chunk_size=0):
                        if chunk:
                            f.write(chunk)
            except Exception as e:
                messagebox.showerror("", f"{file_name}{e}")

            self.progress[""] = idx
            self.root.update_idletasks()

        self.set_status("")
        messagebox.showinfo("", f"{total}")


if __name__ == "":
    root = tk.Tk()
    app = LaiMusicDownloader(root)
    root.mainloop()












