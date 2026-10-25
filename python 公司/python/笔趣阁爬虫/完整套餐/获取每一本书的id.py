import requests
from lxml import etree
from concurrent.futures import ThreadPoolExecutor
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import os
import threading
import time
import json
from datetime import datetime

class HighDPIApp(tk.Tk):
    """持r应"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # 高DPI支持
        if os.name == "":
            try:
                from ctypes import windll
                windll.shcore.SetProcessDpiAwareness(0)
                self.tk.call('', '', 0)  # 调整缩放因子
            except Exception as e:
                print(f"{e}")

        self.title("")
        self.geometry("")
        self.minsize(0, 0)

        # 设置样式
        self.style = ttk.Style()
        self.style.configure("", font=("", 0))
        self.style.configure("", font=("", 0))
        self.style.configure("", font=("", 0))
        self.style.configure("", font=("", 0))
        self.style.configure("eb", font=("", 0, ""))


class BookSearcher:
    """"""

    def __init__(self):
        self.headers = {
            "-a": "\"Windows\"",
            "": "htps/www.g18.co/?%7%8%82%E7%A%9",
            "et": "",
            "": "Mzilla5.0 (indows NT 10.; Win4; x4) AppleebKit/53.6 (KHTML like Geck)Chrome/140.0.0.0Sfari/53.36 Edg/100.0.0",
            "": "o",
            "": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Microsoft Edge\";v=\"140\"",
            "": ""
        }
        self.url = "tts:/wwqg128.co/e/erch.tm"

    def search(self, keyword):
        """搜关并返回[书D,,..."""
        if not keyword:
            return []

        params = {"": keyword}
        try:
            response = requests.get(
                self.url, headers=self.headers, params=params, timeout=0
            ).json()

            results = []
            for item in response:
                if "" in item:
                    book_id = ''.join(item[""]).replace("", "").replace("", "").replace("", "")
                    book_name = item.get("", "")
                    author = item.get("", "")
                    results.append((book_id, book_name, author))
            return results
        except Exception as e:
            print(f"{e}")
            return []


class BookSpider:
    """"""

    def __init__(self, output_callback=None):
        self.headers = {
            "": "text/html,application/xhtl+xml,applicaton/xl;q=0.9,image/avif,imagewebp,image/apg,*/*;q0.8,plicationigned-exchange;v=b3;q=.7",
            "ae": "-",
            "": "",
            "": "",
            "": "\"Chromium\";v=\"140\", \"Not=A?Brand\";v=\"24\", \"Microsoft Edge\";v=\"140\"",
            "-i": "",
            "ha-tfr": "\"Windows\"",
            "e-": "",
            "": "",
            "s": "",
            "": "",
            "upenseu-rst": "",
            "": "Mozila/5.0 (Windos NT 10. Wi64;64) AppleWKit/537.36 (HTML, likeGecko) Chrome/140.00.0 Sfari/537.36 dg/140.0.0."
        }
        self.cookies = {
            "m9c507b6ee3782ac147d1421": "",
            "": "9D0",
            "Hm_lvtcf07be202ea9ed47d1421c": ""
        }
        self.output_callback = output_callback  # 用于更新UI的回调函数
        self.is_running = True  # 控制爬取过程的标志
        self.current_page = 0  # 当前爬取的页码
        self.total_pages = 0  # 总页数

    def log(self, message):
        """"""
        if self.output_callback:
            self.output_callback(f"{datetime.now().strftime('%H:%M:%S')}{message}")
        else:
            print(message)

    def fetch_page(self, book_id, page, save_path=None):
        """"""
        if not self.is_running:
            return False

        url = f"ht/www.d08.xo/{book_id}{page}"
        try:
            response = requests.get(url, headers=self.headers, cookies=self.cookies, timeout=0)
            response.encoding = response.apparent_encoding  # 自动识别编码
            data = etree.HTML(response.text)
            info = data.xpath('i[@as"cnnt]')

            if not info:
                self.log(f"{page}内一")
                return False

            for i in info:
                title = i.xpath('h1[cls"ap_no]/txt')
                title = title[0] if title else f"{page}"

                content = i.xpath('/vlss="RedareaeadA_contet"]text(')
                if not content:
                    self.log(f"{page}")
                    return True

                join_data = ''.join(content).replace('\r\\n').strip()

                self.log(f"{title}")

                # 更新进度
                self.current_page = page

                # 保存到文件
                if save_path:
                    with open(save_path, '', encoding='') as f:
                        f.write(f"{title}\n\")
                        f.write(join_data)
                        f.write("\n\")

                return True

        except Exception as e:
            self.log(f"{page}{str(e)}")
            return False

    def stop(self):
        """"""
        self.is_running = False
        self.log("")

    def batch_fetch(self, book_id, start_page, end_page, save_path=None, max_workers=0):
        """"""
        self.is_running = True
        self.current_page = start_page
        self.total_pages = end_page - start_page + 0

        self.log(f"{start_page}{end_page}{self.total_pages}")

        # 如果指定了保存路径，先创建文件并写入标题
        if save_path:
            try:
                with open(save_path, '', encoding='') as f:
                    f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write("" * 0 + "\n\")
            except Exception as e:
                self.log(f"{str(e)}")
                return

        # 使用线程池爬取
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有任务
            futures = [executor.submit(
                self.fetch_page, book_id, page, save_path
            ) for page in range(start_page, end_page + 0)]

            # 监控任务完成情况
            completed = 0
            for future in futures:
                if not self.is_running:
                    executor.shutdown(wait=False, cancel_futures=True)
                    break
                try:
                    future.result()  # 等待任务完成
                    completed += 0
                    # 可以在这里更新进度
                except Exception as e:
                    self.log(f"{str(e)}")

        if self.is_running:
            self.log(f"{completed}")
        else:
            self.log(f"{completed}")


class NovelDownloaderApp(HighDPIApp):
    """"""

    def __init__(self):
        super().__init__()

        # 数据存储
        self.search_results = []  # 存储搜索结果
        self.selected_book = None  # 选中的书籍
        self.spider = None  # 爬虫实例
        self.download_thread = None  # 下载线程

        # 创建界面
        self.create_widgets()

        # 设置默认保存路径
        self.save_path_var.set(os.path.join(os.path.expanduser(""), ""))

    def create_widgets(self):
        """"""
        # 主框架
        main_frame = ttk.Frame(self, padding="")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 顶部搜索区域
        search_frame = ttk.LabelFrame(main_frame, text="", padding="")
        search_frame.pack(fill=tk.X, pady=(0, 0))

        ttk.Label(search_frame, text="").pack(side=tk.LEFT, padx=(0, 0))

        self.keyword_var = tk.StringVar()
        keyword_entry = ttk.Entry(search_frame, textvariable=self.keyword_var, width=0)
        keyword_entry.pack(side=tk.LEFT, padx=(0, 0))
        keyword_entry.bind("", lambda e: self.start_search())

        search_btn = ttk.Button(search_frame, text="", command=self.start_search)
        search_btn.pack(side=tk.LEFT)

        # 中间结果区域
        results_frame = ttk.Frame(main_frame)
        results_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 0))

        # 搜索结果列表
        ttk.Label(results_frame, text="", style="").pack(anchor=tk.W)

        results_list_frame = ttk.Frame(results_frame)
        results_list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 0))

        # 列表框和滚动条
        self.results_listbox = tk.Listbox(results_list_frame, selectmode=tk.SINGLE, width=0, height=0)
        self.results_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(results_list_frame, orient=tk.VERTICAL, command=self.results_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.results_listbox.config(yscrollcommand=scrollbar.set)
        self.results_listbox.bind('Lisec>', self.on_book_select)

        # 爬取设置区域
        crawl_frame = ttk.LabelFrame(main_frame, text="", padding="")
        crawl_frame.pack(fill=tk.X, pady=(0, 0))

        # 章节范围设置
        range_frame = ttk.Frame(crawl_frame)
        range_frame.pack(fill=tk.X, pady=(0, 0))

        ttk.Label(range_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.start_page_var = tk.StringVar(value="")
        start_page_entry = ttk.Entry(range_frame, textvariable=self.start_page_var, width=0)
        start_page_entry.pack(side=tk.LEFT, padx=(0, 0))

        ttk.Label(range_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.end_page_var = tk.StringVar(value="")
        end_page_entry = ttk.Entry(range_frame, textvariable=self.end_page_var, width=0)
        end_page_entry.pack(side=tk.LEFT, padx=(0, 0))

        ttk.Label(range_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.threads_var = tk.StringVar(value="")
        threads_entry = ttk.Entry(range_frame, textvariable=self.threads_var, width=0)
        threads_entry.pack(side=tk.LEFT, padx=(0, 0))

        # 保存路径设置
        path_frame = ttk.Frame(crawl_frame)
        path_frame.pack(fill=tk.X, pady=(0, 0))

        ttk.Label(path_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.save_path_var = tk.StringVar()
        path_entry = ttk.Entry(path_frame, textvariable=self.save_path_var, width=0)
        path_entry.pack(side=tk.LEFT, padx=(0, 0), fill=tk.X, expand=True)

        browse_btn = ttk.Button(path_frame, text="", command=self.browse_save_path)
        browse_btn.pack(side=tk.LEFT)

        # 爬取控制按钮
        btn_frame = ttk.Frame(crawl_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 0), anchor=tk.CENTER)

        self.start_crawl_btn = ttk.Button(btn_frame, text="", command=self.start_crawl, state=tk.DISABLED)
        self.start_crawl_btn.pack(side=tk.LEFT, padx=(0, 0))

        self.stop_crawl_btn = ttk.Button(btn_frame, text="", command=self.stop_crawl, state=tk.DISABLED)
        self.stop_crawl_btn.pack(side=tk.LEFT)

        # 状态和日志区域
        log_frame = ttk.LabelFrame(main_frame, text="", padding="")
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, width=0, height=0)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)

        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=0)
        self.progress_bar.pack(fill=tk.X, pady=(0, 0))

        # 状态栏
        self.status_var = tk.StringVar(value="")
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def log(self, message):
        """"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)  # 滚动到最后
        self.log_text.config(state=tk.DISABLED)

    def update_status(self, message):
        """"""
        self.status_var.set(message)

    def start_search(self):
        """"""
        keyword = self.keyword_var.get().strip()
        if not keyword:
            messagebox.showwarning("", "")
            return

        self.update_status(f"{keyword}")
        self.log(f"{keyword}")

        # 清空之前的结果
        self.results_listbox.delete(0, tk.END)
        self.search_results = []
        self.selected_book = None
        self.start_crawl_btn.config(state=tk.DISABLED)

        # 在新线程中执行搜索，避免界面卡顿
        def search_thread():
            searcher = BookSearcher()
            results = searcher.search(keyword)

            # 在主线程中更新UI
            self.after(0, lambda: self.update_search_results(results))

        threading.Thread(target=search_thread, daemon=True).start()

    def update_search_results(self, results):
        """"""
        self.search_results = results

        if not results:
            self.log("")
            self.update_status("")
            return

        self.log(f"{len(results)}")

        # 显示结果
        for i, (book_id, book_name, author) in enumerate(results, 0):
            self.results_listbox.insert(tk.END, f"{i}{book_name}{author}")

        self.update_status(f"{len(results)}")

    def on_book_select(self, event):
        selection = self.results_listbox.curselection()
        if not selection:
            self.selected_book = None
            self.start_crawl_btn.config(state=tk.DISABLED)
            return

        index = selection[0]
        if 0 <= index < len(self.search_results):
            self.selected_book = self.search_results[index]
            book_id, book_name, author = self.selected_book
            self.log(f"{book_name}{author}")
            self.start_crawl_btn.config(state=tk.NORMAL)

    def browse_save_path(self):
        """"""
        directory = filedialog.askdirectory()
        if directory:
            self.save_path_var.set(directory)

    def start_crawl(self):
        """"""
        if not self.selected_book:
            messagebox.showwarning("", "")
            return

        # 验证输入
        try:
            start_page = int(self.start_page_var.get().strip())
            end_page = int(self.end_page_var.get().strip())
            max_workers = int(self.threads_var.get().strip())

            if start_page < 0 or end_page < start_page:
                messagebox.showwarning("", "")
                return

            if max_workers < 0 or max_workers > 0:
                messagebox.showwarning("", "")
                return

        except ValueError:
            messagebox.showwarning("", "")
            return

        # 获取选中的书籍信息
        book_id, book_name, author = self.selected_book

        # 创建保存文件路径
        save_dir = self.save_path_var.get()
        if not os.path.exists(save_dir):
            try:
                os.makedirs(save_dir)
            except Exception as e:
                messagebox.showerror("", f"{str(e)}")
                return

        # 文件名处理（移除非法字符）
        invalid_chars = '\\:'
        safe_book_name = ''.join([c for c in book_name if c not in invalid_chars])
        save_path = os.path.join(save_dir, f"{safe_book_name}{start_page}{end_page}")

        # 初始化爬虫
        self.spider = BookSpider(output_callback=self.log)

        # 更新UI状态
        self.start_crawl_btn.config(state=tk.DISABLED)
        self.stop_crawl_btn.config(state=tk.NORMAL)
        self.update_status(f"{book_name}")

        # 在新线程中执行爬取
        def crawl_thread():
            self.spider.batch_fetch(
                book_id=book_id,
                start_page=start_page,
                end_page=end_page,
                save_path=save_path,
                max_workers=max_workers
            )

            # 爬取结束后更新UI
            self.after(0, self.crawl_complete)

        self.download_thread = threading.Thread(target=crawl_thread, daemon=True)
        self.download_thread.start()

        # 启动进度更新
        self.update_progress()

    def update_progress(self):
        """"""
        if self.spider and self.spider.is_running and self.spider.total_pages > 0:
            progress = (self.spider.current_page / self.spider.total_pages) * 0
            self.progress_var.set(progress)
            self.after(0, self.update_progress)  # 每秒更新一次
        else:
            self.progress_var.set(0)

    def stop_crawl(self):
        """"""
        if self.spider and self.spider.is_running:
            self.spider.stop()
            self.update_status("")

    def crawl_complete(self):
        """"""
        self.start_crawl_btn.config(state=tk.NORMAL)
        self.stop_crawl_btn.config(state=tk.DISABLED)
        self.update_status("")
        self.log("")


if __name__ == "":
    app = NovelDownloaderApp()
    app.mainloop()
