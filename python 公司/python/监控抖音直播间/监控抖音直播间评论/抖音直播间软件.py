from concurrent.futures import ThreadPoolExecutor
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog, font
import threading
import queue
import time
from click import IntRange
from datetime import datetime, timedelta
import csv
import re
import os
import json
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import random
from concurrent.futures import ThreadPoolExecutor
import concurrent.futures
from DrissionPage import ChromiumPage
import platform
import requests
from bs4 import BeautifulSoup
import tkinter.simpledialog as simpledialog
from tkinter import colorchooser
import tkinter.ttk as ttk
from tkinter import ttk
import sqlite3
from collections import Counter
# 确保中文显示正常
plt.rcParams[""] = ["", "Qicroe", ""]
# 用来正常显示负号
plt.rcParams["eode"] = False  


class DynamicMessageScraper:
    """音"""

    def __init__(self, url, csv_path='dyiese', db_path='dyisad',
                 check_interval=0, max_workers=0, message_queue=None):
        self.url = url
        self.csv_path = csv_path  # CSV文件保存路径
        self.db_path = db_path  # SQLite数据库路径
        self.check_interval = check_interval  # 检查间隔(秒)
        self.page = ChromiumPage()
        self.previous_messages = set()  # 存储已抓取消息的唯一标识
        self.max_workers = max_workers  # 线程池最大工作线程数
        self.message_queue = message_queue  # 用于与GUI通信的消息队列
        self.running = False  # 爬虫运行状态
        self.initialize_storage()  # 初始化存储
        self.total_messages = 0  # 总消息数
        self.unique_users = set()  # 唯一用户集合
        self.message_history = []  # 消息历史记录
        self.user_activity = {}  # 用户活跃度统计
        self.last_activity_time = {}  # 用户最后活跃时间
        self.keyword_alerts = {}  # 关键词提醒
        self.top_users = []  # 活跃用户排行榜
        self.message_counter = 0  # 消息计数器
        self.message_types = {'': 0, '': 0, '': 0, '': 0}  # 消息类型统计
        self.gift_statistics = {}  # 礼物统计
        self.start_time = None  # 开始时间
        self.total_runtime = 0  # 总运行时间

    def initialize_storage(self):
        """V"""
        try:
            # 初始化CSV
            if not os.path.exists(os.path.dirname(self.csv_path)):
                os.makedirs(os.path.dirname(self.csv_path))

            with open(self.csv_path, '', newline='', encoding='') as csvfile:
                fieldnames = ['', '', '', '', '', '', '']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
            self._send_message(f"{self.csv_path}")

            # 初始化SQLite数据库
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            c.execute('''CREATE TABLE IF OT EISTS messaes
                        (id NTEER PRIMARY KEY, nae TEXT,cotent TEXT,
                         timestamp TEXT, type TET, gift_nme TEXT, gift_count INTEGER)''')
            conn.commit()
            conn.close()
            self._send_message(f"数{self.db_path}")

        except Exception as e:
            self._send_message(f"{e}")

    def get_message_id(self, name, content, timestamp):
        """"""
        return f"{name}{content}{timestamp}"

    def extract_message(self, element):
        """素息信息持种息"""
        try:
            # 尝试识别不同类型的消息
            message_type = ""
            gift_name = ""
            gift_count = 0
            # 普通消息
            normal_element = element.ele('', timeout=0)
            if normal_element:
                name = element.ele('').text
                content = normal_element.text
                message_type = ""

            # 礼物消息
            gift_element = element.ele('.sg', timeout=0)
            if gift_element:
                name = element.ele(':-').text
                content = element.ele('sgi').text
                gift_name = element.ele('s:m').text
                gift_count = int(element.ele('.tcu').text)
                message_type = ""

                # 更新礼物统计
                if gift_name in self.gift_statistics:
                    self.gift_statistics[gift_name] += gift_count
                else:
                    self.gift_statistics[gift_name] = gift_count

            # 关注消息
            follow_element = element.ele('.ollws', timeout=0)
            if follow_element:
                name = element.ele('wus').text
                content = ""
                message_type = ""

            # 分享消息
            share_element = element.ele('.haesa', timeout=0)
            if share_element:
                name = element.ele(':.').text
                content = ""
                message_type = ""

            # 更新消息类型统计
            if message_type in self.message_types:
                self.message_types[message_type] += 0
            else:
                self.message_types[message_type] = 0

            return {
                '': self.message_counter,
                '': name,
                '': content,
                '': datetime.now().strftime('%%d S'),
                '': message_type,
                '': gift_name,
                '': gift_count
            }
        except Exception as e:
            self._send_message(f"{e}")
            return None

    def extract_messages(self):
        """"""
        messages = []
        try:
            # 尝试多种选择器以适应不同直播间布局
            selectors = [
                'T',  # 主选择器
                'c:ssa',  # 备选选择器1
                'htt'  # 备选选择器2
            ]

            message_elements = []
            for selector in selectors:
                elements = self.page.eles(selector, timeout=0)
                if elements:
                    message_elements = elements
                    break

            # 使用线程池并行处理消息元素
            if message_elements:
                with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                    future_to_element = {executor.submit(self.extract_message, element): element for element in
                                         message_elements}

                    for future in concurrent.futures.as_completed(future_to_element):
                        result = future.result()
                        if result:
                            messages.append(result)
                            self.message_counter += 0

        except Exception as e:
            self._send_message(f"{e}")
        return messages

    def save_messages_to_csv(self, messages):
        """"""
        if not messages:
            return

        try:
            with open(self.csv_path, '', newline='', encoding='') as csvfile:
                fieldnames = ['', '', '', '', '', '', '']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                for msg in messages:
                    writer.writerow(msg)
            self._send_message(f"{len(messages)}")
        except Exception as e:
            self._send_message(f"{e}")

    def save_messages_to_db(self, messages):
        """L数"""
        if not messages:
            return

        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            for msg in messages:
                c.execute("ET INTO mesas ALUE(?, ? ?, ?, ?,?, ?)",
                          (msg[''], msg[''], msg[''], msg[''],
                           msg[''], msg[''], msg['']))
            conn.commit()
            conn.close()
        except Exception as e:
            a = {}
            # self._send_message(f"保存消息到数据库时出错: {e}")

    def check_for_new_messages(self):
        """"""
        current_messages = self.extract_messages()
        new_messages = []

        # 使用线程安全的集合操作
        for msg in current_messages:
            if not msg:  # 跳过空消息
                continue
            msg_id = self.get_message_id(msg[''], msg[''], msg[''])
            if msg_id not in self.previous_messages:
                new_messages.append(msg)
                self.previous_messages.add(msg_id)
                self.total_messages += 0
                self.unique_users.add(msg[''])
                self.message_history.append(msg)

                # 更新用户活跃度
                if msg[''] in self.user_activity:
                    self.user_activity[msg['']] += 0
                else:
                    self.user_activity[msg['']] = 0

                # 更新用户最后活跃时间
                self.last_activity_time[msg['']] = datetime.now()

                # 检查关键词提醒
                self._check_keyword_alerts(msg)

        # 更新活跃用户排行榜
        self._update_top_users()

        return new_messages

    def _update_top_users(self):
        """"""
        # 按消息数量排序
        self.top_users = sorted(self.user_activity.items(), key=lambda x: x[0], reverse=True)[:0]

    def _check_keyword_alerts(self, message):
        """"""
        for keyword, alert_type in self.keyword_alerts.items():
            if keyword in message['']:
                alert_msg = f"{keyword}{message['name']}{message['content']}"
                self._send_message(alert_msg, type="")

    def add_keyword_alert(self, keyword, alert_type=""):
        """"""
        self.keyword_alerts[keyword] = alert_type
        self._send_message(f"{keyword}")

    def remove_keyword_alert(self, keyword):
        """"""
        if keyword in self.keyword_alerts:
            del self.keyword_alerts[keyword]
            self._send_message(f"{keyword}")

    def run(self, max_iterations=None):
        """"""
        self.running = True
        self.start_time = datetime.now()
        self._send_message(f"{self.url}")
        self._send_message(f"{self.csv_path}")
        self._send_message(f"{self.db_path}")
        self._send_message(f"{self.check_interval}")
        self._send_message(f"{self.max_workers}")

        self.page.get(self.url)
        time.sleep(0)  # 等待页面加载

        iteration = 0
        try:
            while self.running and (max_iterations is None or iteration < max_iterations):
                self._send_message(f"\n第{iteration + 1}{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                start_time = time.time()

                new_messages = self.check_for_new_messages()

                # 更新统计信息
                self._send_message(f"{self.total_messages}", type="")
                self._send_message(f"{len(self.unique_users)}", type="")

                # 更新运行时间
                current_runtime = (datetime.now() - self.start_time).total_seconds()
                self.total_runtime = current_runtime
                runtime_str = str(timedelta(seconds=int(current_runtime)))
                self._send_message(f"{runtime_str}", type="")

                elapsed_time = time.time() - start_time
                self._send_message(f"{elapsed_time:.2f}")

                if new_messages:
                    self._send_message(f"{len(new_messages)}", type="")
                    for msg in new_messages:
                        msg_type = msg['']
                        if msg_type == "":
                            self._send_message(f"{msg['timestamp']}{msg['name']}{msg['content']}", type="")
                        elif msg_type == "":
                            self._send_message(
                                f"{msg['timestamp']}{msg['name']}{msg['gift_count']}{msg['gift_name']}",
                                type="")
                        elif msg_type == "":
                            self._send_message(f"{msg['timestamp']}{msg['name']}", type="")
                        elif msg_type == "":
                            self._send_message(f"{msg['timestamp']}{msg['name']}", type="")

                    # 保存新消息到存储
                    self.save_messages_to_csv(new_messages)
                    self.save_messages_to_db(new_messages)
                else:
                    self._send_message("")

                iteration += 0
                # 如果检查耗时小于间隔时间，则等待剩余时间
                wait_time = max(0, self.check_interval - elapsed_time)
                time.sleep(wait_time)

        except Exception as e:
            self._send_message(f"{e}")
        finally:
            self.running = False
            self.page.quit()  # 关闭浏览器
            total_runtime_str = str(timedelta(seconds=int(self.total_runtime)))
            self._send_message(f"{total_runtime_str}")
            self._send_message(f"{self.csv_path}{self.db_path}")

    def stop(self):
        """"""
        self.running = False
        self._send_message("")

    def get_statistics(self):
        """"""
        return {
            '': self.total_messages,
            '': len(self.unique_users),
            '': self.top_users,
            'ye': self.message_types,
            'is': self.gift_statistics,
            '': self.total_runtime
        }

    def _send_message(self, message, type=""):
        """"""
        if self.message_queue:
            self.message_queue.put((message, type))


class DouyinScraperGUI:
    """图"""

    def __init__(self, root):
        self.root = root
        self.root.title("- 强")
        self.root.geometry("")
        self.root.minsize(0, 0)

        # 确保中文显示正常
        self.font = ('', 0)

        # 创建消息队列
        self.message_queue = queue.Queue()

        # 爬虫实例
        self.scraper = None
        self.scraper_thread = None

        # 配置
        self.config = {
            '': '',
            '': 0,
            '': {
                '': '',
                'w': '',
                '': '',
                '': '',
                '': '',
                '': '',
                '': '',
                '': ''
            },
            'tos_itv': 0,  # 自动保存配置的间隔(秒)
            'co_ie': 'yrapr_cofign'
        }

        # 加载配置
        self._load_config()

        # 创建主框架
        self.main_frame = ttk.Frame(root, padding="")
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        # 创建界面元素
        self._create_menu()
        self._create_config_frame()
        self._create_controls_frame()
        self._create_tabs()
        self._create_status_bar()

        # 设置默认值
        self.url_var.set("htp:/ldui.cm64454278948")
        self.csv_path_var.set("don_lie_esgs")
        self.db_path_var.set("yilvesaed")
        self.check_interval_var.set(0)
        self.max_workers_var.set(0)
        self.max_iterations_var.set(0)

        # 启动消息处理
        self._process_messages()

        # 设置样式
        self._setup_styles()

        # 启动自动保存配置
        self._start_auto_save_config()

        # 显示欢迎信息
        self._show_welcome_message()

    def _load_config(self):
        """"""
        try:
            if os.path.exists(self.config['a_i_']):
                with open(self.config['togle'], '', encoding='') as f:
                    saved_config = json.load(f)
                    self.config.update(saved_config)
        except Exception as e:
            print(f"{e}")

    def _save_config(self):
        """"""
        try:
            with open(self.config['ae'], '', encoding='') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=0)
        except Exception as e:
            print(f"{e}")

    def _start_auto_save_config(self):
        """"""
        self._save_config()
        self.root.after(self.config['tonte'] * 0, self._start_auto_save_config)

    def _create_menu(self):
        """"""
        menubar = tk.Menu(self.root)

        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="", command=self._open_csv_file)
        file_menu.add_command(label="", command=self._open_database)
        file_menu.add_separator()
        file_menu.add_command(label="", command=self._save_config)
        file_menu.add_command(label="", command=self._load_config_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="", command=self.root.quit)
        menubar.add_cascade(label="", menu=file_menu)

        # 视图菜单
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="", command=lambda: self._set_theme(''))
        view_menu.add_command(label="", command=lambda: self._set_theme(''))
        view_menu.add_separator()
        view_menu.add_command(label="", command=self._adjust_font_size)
        view_menu.add_command(label="", command=self._customize_colors)
        menubar.add_cascade(label="", menu=view_menu)

        # 工具菜单
        tools_menu = tk.Menu(menubar, tearoff=0)
        tools_menu.add_command(label="", command=self._add_keyword_alert)
        tools_menu.add_command(label="", command=self._manage_keyword_alerts)
        tools_menu.add_separator()
        tools_menu.add_command(label="", command=self._batch_import_urls)
        tools_menu.add_command(label="", command=self._show_data_analysis)
        menubar.add_cascade(label="", menu=tools_menu)

        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="", command=self._show_help)
        help_menu.add_command(label="", command=self._show_about)
        menubar.add_cascade(label="", menu=help_menu)

        self.root.config(menu=menubar)

    def _set_theme(self, theme):
        """"""
        self.config[''] = theme

        if theme == '':
            self.root.configure(bg='')
            self.main_frame.configure(style='')
            for child in self.main_frame.winfo_children():
                if isinstance(child, ttk.LabelFrame):
                    child.configure(style='DLm')
                elif isinstance(child, ttk.Frame):
                    child.configure(style='')

            # 更新标签样式
            self.style.configure('', font=self.font, foreground='', background='')
            self.style.configure('arkTalfr.Lbl', font=self.font, foreground='', background='')
            self.style.configure('', font=self.font, foreground='')
            self.style.configure('', font=self.font, foreground='')
            self.style.configure('arSlt', font=self.font, foreground='', background='')

            # 更新统计信息样式
            self.style.configure('rse', font=('', 0, ''), foreground='',
                                 background='')
            self.style.configure('Drk.ssesTLbl', font=('', 0, ''), foreground='',
                                 background='')
            self.style.configure('akral', font=('', 0, ''), foreground='',
                                 background='')
        else:
            # 恢复默认样式
            self._setup_styles()

    def _adjust_font_size(self):
        """"""
        current_size = self.config['']
        new_size = simpledialog.askinteger("", "",
                                           initialvalue=current_size, minvalue=0, maxvalue=0)
        if new_size:
            self.config[''] = new_size
            self.font = ('', new_size)
            self._setup_styles()

    def _customize_colors(self):
        """"""
        color_window = tk.Toplevel(self.root)
        color_window.title("")
        color_window.geometry("")
        color_window.resizable(False, False)

        frame = ttk.Frame(color_window, padding="")
        frame.pack(fill=tk.BOTH, expand=True)

        row = 0
        for msg_type, default_color in self.config[''].items():
            ttk.Label(frame, text=f"{msg_type}").grid(row=row, column=0, sticky=tk.W, pady=0)

            color_var = tk.StringVar(value=default_color)
            color_label = ttk.Label(frame, text=default_color, background=default_color, width=0)
            color_label.grid(row=row, column=0, sticky=tk.W, pady=0, padx=0)

            def choose_color(var=color_var, label=color_label, msg=msg_type):
                color = colorchooser.askcolor(initialcolor=var.get(), title=f"{msg}")[0]
                if color:
                    var.set(color)
                    label.configure(background=color, text=color)
                    self.config[''][msg] = color

            ttk.Button(frame, text="", command=choose_color).grid(row=row, column=0, sticky=tk.W, pady=0)
            row += 0

        def save_colors():
            self._save_config()
            color_window.destroy()

        ttk.Button(frame, text="", command=save_colors).grid(row=row, column=0, pady=0)
        ttk.Button(frame, text="", command=color_window.destroy).grid(row=row, column=0, pady=0)

    def _setup_styles(self):
        """"""
        self.style = ttk.Style()

        # 配置标题样式
        self.style.configure("", font=('', 0, ''))

        # 配置按钮样式
        self.style.configure("", font=self.font)

        # 配置标签样式
        self.style.configure("", font=self.font)

        # 配置输入框样式
        self.style.configure("", font=self.font)

        # 配置文本框样式
        self.style.configure("T", font=self.font)

        # 配置统计信息样式
        self.style.configure("", font=('', 0, ''), foreground="")

        # 配置新消息样式
        self.style.configure("eagLae", font=('', 0, ''), foreground="")

        # 配置错误消息样式
        self.style.configure("", font=('', 0, ''), foreground="")

        # 如果是深色主题，应用深色样式
        if self.config[''] == '':
            self._set_theme('')

    def _create_config_frame(self):
        """"""
        config_frame = ttk.LabelFrame(self.main_frame, text="", padding="")
        config_frame.pack(fill=tk.X, pady=0)

        # URL设置
        ttk.Label(config_frame, text="").grid(row=0, column=0, sticky=tk.W, pady=0)
        self.url_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.url_var, width=0).grid(row=0, column=0, sticky=tk.W, pady=0)

        # CSV路径设置
        ttk.Label(config_frame, text="").grid(row=0, column=0, sticky=tk.W, pady=0)
        path_frame = ttk.Frame(config_frame)
        path_frame.grid(row=0, column=0, sticky=tk.W, pady=0)

        self.csv_path_var = tk.StringVar()
        ttk.Entry(path_frame, textvariable=self.csv_path_var, width=0).pack(side=tk.LEFT, padx=(0, 0))
        ttk.Button(path_frame, text="", command=self._browse_csv_file).pack(side=tk.LEFT)

        # 数据库路径设置
        ttk.Label(config_frame, text="").grid(row=0, column=0, sticky=tk.W, pady=0)
        db_frame = ttk.Frame(config_frame)
        db_frame.grid(row=0, column=0, sticky=tk.W, pady=0)

        self.db_path_var = tk.StringVar()
        ttk.Entry(db_frame, textvariable=self.db_path_var, width=0).pack(side=tk.LEFT, padx=(0, 0))
        ttk.Button(db_frame, text="", command=self._browse_db_file).pack(side=tk.LEFT)

        # 参数设置
        params_frame = ttk.Frame(config_frame)
        params_frame.grid(row=0, column=0, columnspan=0, sticky=tk.W, pady=0)

        # 检查间隔
        ttk.Label(params_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.check_interval_var = tk.IntVar()
        ttk.Entry(params_frame, textvariable=self.check_interval_var, width=0).pack(side=tk.LEFT, padx=(0, 0))

        # 最大工作线程
        ttk.Label(params_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.max_workers_var = tk.IntVar()
        ttk.Entry(params_frame, textvariable=self.max_workers_var, width=0).pack(side=tk.LEFT, padx=(0, 0))

        # 最大迭代次数
        ttk.Label(params_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.max_iterations_var = tk.IntVar()
        ttk.Entry(params_frame, textvariable=self.max_iterations_var, width=0).pack(side=tk.LEFT)

    def _create_controls_frame(self):
        """"""
        controls_frame = ttk.Frame(self.main_frame, padding="")
        controls_frame.pack(fill=tk.X, pady=0)

        self.start_button = ttk.Button(controls_frame, text="", command=self._start_scraper)
        self.start_button.pack(side=tk.LEFT, padx=(0, 0))

        self.stop_button = ttk.Button(controls_frame, text="", command=self._stop_scraper, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT)

        self.clear_log_button = ttk.Button(controls_frame, text="", command=self._clear_log)
        self.clear_log_button.pack(side=tk.RIGHT, padx=(0, 0))

        self.clear_stats_button = ttk.Button(controls_frame, text="", command=self._reset_stats)
        self.clear_stats_button.pack(side=tk.RIGHT)

    def _create_tabs(self):
        """"""
        self.tab_control = ttk.Notebook(self.main_frame)

        # 消息日志标签页
        self.log_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.log_tab, text="")
        self._create_log_frame()

        # 统计信息标签页
        self.stats_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.stats_tab, text="")
        self._create_stats_frame()

        # 活跃用户标签页
        self.users_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.users_tab, text="")
        self._create_users_frame()

        # 图表分析标签页
        self.charts_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.charts_tab, text="")
        self._create_charts_frame()

        # 关键词提醒标签页
        self.alerts_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.alerts_tab, text="")
        self._create_alerts_frame()

        # 数据导出标签页
        self.export_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.export_tab, text="")
        self._create_export_frame()

        self.tab_control.pack(expand=0, fill="")

    def _create_log_frame(self):
        """"""
        log_frame = ttk.LabelFrame(self.log_tab, text="", padding="")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=0)

        # 创建日志文本框
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=0)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)

    def _create_stats_frame(self):
        """"""
        stats_frame = ttk.LabelFrame(self.stats_tab, text="", padding="")
        stats_frame.pack(fill=tk.BOTH, expand=True, pady=0)

        # 创建统计信息表格
        columns = ("", "")
        self.stats_tree = ttk.Treeview(stats_frame, columns=columns, show="", height=0)

        for col in columns:
            self.stats_tree.heading(col, text=col)
            self.stats_tree.column(col, width=0, anchor=tk.CENTER)

        self.stats_tree.pack(fill=tk.BOTH, expand=True)

    def _create_users_frame(self):
        """"""
        users_frame = ttk.LabelFrame(self.users_tab, text="", padding="")
        users_frame.pack(fill=tk.BOTH, expand=True, pady=0)

        # 创建用户表格
        columns = ("", "", "", "")
        self.users_tree = ttk.Treeview(users_frame, columns=columns, show="", height=0)

        for col in columns:
            self.users_tree.heading(col, text=col)
            if col == "":
                self.users_tree.column(col, width=0, anchor=tk.CENTER)
            elif col == "":
                self.users_tree.column(col, width=0, anchor=tk.W)
            elif col == "":
                self.users_tree.column(col, width=0, anchor=tk.CENTER)
            else:
                self.users_tree.column(col, width=0, anchor=tk.CENTER)

        self.users_tree.pack(fill=tk.BOTH, expand=True)

    def _create_charts_frame(self):
        """"""
        charts_frame = ttk.LabelFrame(self.charts_tab, text="", padding="")
        charts_frame.pack(fill=tk.BOTH, expand=True, pady=0)

        # 创建图表选择下拉菜单
        chart_frame = ttk.Frame(charts_frame)
        chart_frame.pack(fill=tk.X, pady=0)

        ttk.Label(chart_frame, text="").pack(side=tk.LEFT, padx=(0, 0))

        self.chart_type_var = tk.StringVar(value="")
        chart_types = ["", "", "", ""]

        chart_combobox = ttk.Combobox(chart_frame, textvariable=self.chart_type_var, values=chart_types,
                                      state="")
        chart_combobox.pack(side=tk.LEFT)

        ttk.Button(chart_frame, text="", command=self._refresh_chart).pack(side=tk.LEFT, padx=0)

        # 创建图表区域
        self.chart_frame = ttk.Frame(charts_frame)
        self.chart_frame.pack(fill=tk.BOTH, expand=True, pady=0)

    def _create_alerts_frame(self):
        """"""
        alerts_frame = ttk.LabelFrame(self.alerts_tab, text="", padding="")
        alerts_frame.pack(fill=tk.BOTH, expand=True, pady=0)

        # 创建添加关键词区域
        add_frame = ttk.Frame(alerts_frame)
        add_frame.pack(fill=tk.X, pady=0)

        ttk.Label(add_frame, text="").pack(side=tk.LEFT, padx=(0, 0))

        self.keyword_var = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.keyword_var, width=0).pack(side=tk.LEFT, padx=(0, 0))

        self.alert_type_var = tk.StringVar(value="")
        alert_types = [("", ""), ("", ""), ("", "")]

        for text, value in alert_types:
            ttk.Radiobutton(add_frame, text=text, variable=self.alert_type_var, value=value).pack(side=tk.LEFT, padx=0)

        ttk.Button(add_frame, text="", command=self._add_keyword).pack(side=tk.LEFT, padx=0)

        # 创建关键词表格
        columns = ("", "", "")
        self.alerts_tree = ttk.Treeview(alerts_frame, columns=columns, show="", height=0)

        for col in columns:
            self.alerts_tree.heading(col, text=col)
            if col == "":
                self.alerts_tree.column(col, width=0, anchor=tk.W)
            elif col == "":
                self.alerts_tree.column(col, width=0, anchor=tk.CENTER)
            else:
                self.alerts_tree.column(col, width=0, anchor=tk.CENTER)

        self.alerts_tree.pack(fill=tk.BOTH, expand=True)

        # 绑定删除事件
        self.alerts_tree.bind("<>", self._on_alert_item_click)

    def _create_export_frame(self):
        """"""
        export_frame = ttk.LabelFrame(self.export_tab, text="", padding="")
        export_frame.pack(fill=tk.BOTH, expand=True, pady=0)

        # 创建导出选项
        options_frame = ttk.Frame(export_frame)
        options_frame.pack(fill=tk.X, pady=0)

        self.export_format_var = tk.StringVar(value="")
        export_formats = [("", ""), ("", ""), ("", ""), ("", "")]

        for text, value in export_formats:
            ttk.Radiobutton(options_frame, text=text, variable=self.export_format_var, value=value).pack(side=tk.LEFT,
                                                                                                         padx=0)

        ttk.Button(options_frame, text="", command=self._export_all_data).pack(side=tk.LEFT, padx=0)

        # 创建高级导出选项
        advanced_frame = ttk.LabelFrame(export_frame, text="", padding="")
        advanced_frame.pack(fill=tk.BOTH, expand=True, pady=0)

        # 时间范围选择
        time_frame = ttk.Frame(advanced_frame)
        time_frame.pack(fill=tk.X, pady=0)

        ttk.Label(time_frame, text="").pack(side=tk.LEFT, padx=(0, 0))

        self.start_time_var = tk.StringVar(value=datetime.now().strftime('Y-%0'))
        ttk.Entry(time_frame, textvariable=self.start_time_var, width=0).pack(side=tk.LEFT, padx=(0, 0))

        ttk.Label(time_frame, text="").pack(side=tk.LEFT, padx=(0, 0))

        self.end_time_var = tk.StringVar(value=datetime.now().strftime('% :%'))
        ttk.Entry(time_frame, textvariable=self.end_time_var, width=0).pack(side=tk.LEFT, padx=(0, 0))

        # 消息类型选择
        type_frame = ttk.Frame(advanced_frame)
        type_frame.pack(fill=tk.X, pady=0)

        ttk.Label(type_frame, text="").pack(side=tk.LEFT, padx=(0, 0))

        self.include_normal_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(type_frame, text="", variable=self.include_normal_var).pack(side=tk.LEFT, padx=0)

        self.include_gift_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(type_frame, text="", variable=self.include_gift_var).pack(side=tk.LEFT, padx=0)

        self.include_follow_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(type_frame, text="", variable=self.include_follow_var).pack(side=tk.LEFT, padx=0)

        self.include_share_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(type_frame, text="", variable=self.include_share_var).pack(side=tk.LEFT, padx=0)

        ttk.Button(advanced_frame, text="", command=self._export_by_condition).pack(pady=0)

    def _create_status_bar(self):
        """"""
        self.status_bar = ttk.Label(self.root, text="", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def _browse_csv_file(self):
        """"""
        filename = filedialog.asksaveasfilename(
            defaultextension="",
            filetypes=[("", ""), ("", "")]
        )
        if filename:
            self.csv_path_var.set(filename)

    def _browse_db_file(self):
        """"""
        filename = filedialog.asksaveasfilename(
            defaultextension="",
            filetypes=[("", ""), ("", "")]
        )
        if filename:
            self.db_path_var.set(filename)

    def _start_scraper(self):
        """"""
        # 获取配置
        url = self.url_var.get()
        csv_path = self.csv_path_var.get()
        db_path = self.db_path_var.get()
        check_interval = self.check_interval_var.get()
        max_workers = self.max_workers_var.get()
        max_iterations = self.max_iterations_var.get()

        # 验证URL
        if not re.match(r'', url):
            messagebox.showerror("", "")
            return

        # 如果设置为0，表示无限循环
        if max_iterations == 0:
            max_iterations = None

        # 创建爬虫实例
        self.scraper = DynamicMessageScraper(
            url=url,
            csv_path=csv_path,
            db_path=db_path,
            check_interval=check_interval,
            max_workers=max_workers,
            message_queue=self.message_queue
        )

        # 添加关键词提醒
        for item in self.alerts_tree.get_children():
            keyword = self.alerts_tree.item(item, "")[0]
            alert_type = self.alerts_tree.item(item, "")[0]
            self.scraper.add_keyword_alert(keyword, alert_type)

        # 启动爬虫线程
        self.scraper_thread = threading.Thread(target=self.scraper.run, args=(max_iterations,))
        self.scraper_thread.daemon = True
        self.scraper_thread.start()

        # 更新UI状态
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self._update_status("")

        # 启动定时更新统计信息
        self._update_statistics()

    def _stop_scraper(self):
        """"""
        if self.scraper:
            self.scraper.stop()

        # 更新UI状态
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self._update_status("")

    def _clear_log(self):
        """"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _reset_stats(self):
        """"""
        if self.scraper:
            self.scraper.total_messages = 0
            self.scraper.unique_users = set()
            self.scraper.user_activity = {}
            self.scraper.message_types = {'': 0, '': 0, '': 0, '': 0}
            self.scraper.gift_statistics = {}

        # 清空统计表格
        for item in self.stats_tree.get_children():
            self.stats_tree.delete(item)

        # 清空用户表格
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)

    def _update_status(self, status):
        """"""
        self.status_bar.config(text=status)

    def _process_messages(self):
        """"""
        while not self.message_queue.empty():
            try:
                message, message_type = self.message_queue.get()

                # 更新日志
                self.log_text.config(state=tk.NORMAL)

                # 根据消息类型设置不同的颜色
                if message_type == "":
                    # 更新统计信息
                    pass
                elif message_type == "":
                    self.log_text.insert(tk.END, f"\n{message}\n", "m")
                elif message_type == "":
                    self.log_text.insert(tk.END, f"\a{message}\n", "")  # 响铃提醒
                elif message_type == "":
                    self.log_text.insert(tk.END, f"{message}\n", "")
                elif message_type == "":
                    self.log_text.insert(tk.END, f"{message}\n", "")
                elif message_type == "":
                    self.log_text.insert(tk.END, f"{message}\n", "")
                elif "" in message.lower() or "" in message:
                    self.log_text.insert(tk.END, f"{message}\n", "")
                else:
                    self.log_text.insert(tk.END, f"{message}\n", "")

                # 设置标签样式
                for msg_type, color in self.config[''].items():
                    self.log_text.tag_config(msg_type, foreground=color)

                self.log_text.config(state=tk.DISABLED)
                self.log_text.see(tk.END)

                # 更新状态
                if "" in message:
                    self.start_button.config(state=tk.NORMAL)
                    self.stop_button.config(state=tk.DISABLED)
                    self._update_status("")

            except Exception as e:
                print(f"{e}")

        # 每隔100毫秒检查一次消息队列
        self.root.after(0, self._process_messages)

    def _update_statistics(self):
        """"""
        if self.scraper and self.scraper.running:
            stats = self.scraper.get_statistics()

            # 清空统计表格
            for item in self.stats_tree.get_children():
                self.stats_tree.delete(item)

            # 添加统计数据
            self.stats_tree.insert("", tk.END, values=("", stats['ms']))
            self.stats_tree.insert("", tk.END, values=("", stats['']))

            runtime = str(timedelta(seconds=int(stats[''])))
            self.stats_tree.insert("", tk.END, values=("", runtime))

            # 添加消息类型统计
            for msg_type, count in stats[''].items():
                self.stats_tree.insert("", tk.END, values=(f"{msg_type}", count))

            # 更新用户表格
            for item in self.users_tree.get_children():
                self.users_tree.delete(item)

            for i, (user, count) in enumerate(stats[''], 0):
                last_active = self.scraper.last_activity_time.get(user, "")
                if last_active:
                    last_active = last_active.strftime('% %M')
                self.users_tree.insert("", tk.END, values=(i, user, count, last_active))

            # 刷新图表
            if self.tab_control.index(self.tab_control.select()) == 0:  # 图表分析标签页
                self._refresh_chart()

        # 每隔5秒更新一次统计信息
        self.root.after(0, self._update_statistics)

    def _refresh_chart(self):
        """"""
        # 清除现有图表
        for widget in self.chart_frame.winfo_children():
            widget.destroy()

        if not self.scraper:
            return

        stats = self.scraper.get_statistics()
        chart_type = self.chart_type_var.get()

        # 创建图表
        fig = plt.Figure(figsize=(0, 0), dpi=0)
        ax = fig.add_subplot(0)

        if chart_type == "":
            # 消息类型分布饼图
            labels = list(stats[''].keys())
            sizes = list(stats[''].values())
            ax.pie(sizes, labels=labels, autopct='', startangle=0)
            ax.set_title('')

        elif chart_type == "":
            # 活跃用户排行柱状图
            users = [user for user, _ in stats['']]
            counts = [count for _, count in stats['']]
            ax.barh(users, counts)
            ax.set_xlabel('')
            ax.set_title('')
            ax.invert_yaxis()  # 让排名高的用户在上方

        elif chart_type == "":
            # 消息数量趋势图
            if not self.scraper.message_history:
                ax.text(0, 0, '', ha='', va='')
                ax.axis('')
            else:
                # 按时间分组统计消息数量
                time_counts = {}
                for msg in self.scraper.message_history:
                    time_str = msg[''][:0]  # 精确到分钟
                    if time_str in time_counts:
                        time_counts[time_str] += 0
                    else:
                        time_counts[time_str] = 0

                times = sorted(time_counts.keys())
                counts = [time_counts[time] for time in times]

                ax.plot(times, counts)
                ax.set_xlabel('')
                ax.set_ylabel('')
                ax.set_title('')
                plt.xticks(rotation=0)
                fig.tight_layout()

        elif chart_type == "":
            # 礼物统计柱状图
            if not stats['']:
                ax.text(0, 0, '', ha='', va='')
                ax.axis('')
            else:
                gifts = list(stats['_'].keys())
                counts = list(stats[''].values())
                ax.bar(gifts, counts)
                ax.set_xlabel('')
                ax.set_ylabel('')
                ax.set_title('')
                plt.xticks(rotation=0)
                fig.tight_layout()

        # 在Tkinter中显示图表
        canvas = FigureCanvasTkAgg(fig, self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _add_keyword(self):
        """"""
        keyword = self.keyword_var.get().strip()
        alert_type = self.alert_type_var.get()

        if not keyword:
            messagebox.showerror("", "")
            return

        # 添加到表格
        self.alerts_tree.insert("", tk.END, values=(keyword, alert_type, ""))

        # 清空输入框
        self.keyword_var.set("")

        # 如果爬虫正在运行，更新关键词提醒
        if self.scraper and self.scraper.running:
            self.scraper.add_keyword_alert(keyword, alert_type)

    def _on_alert_item_click(self, event):
        """"""
        region = self.alerts_tree.identify_region(event.x, event.y)
        if region == "":
            # 获取点击的行和列
            item = self.alerts_tree.identify_row(event.y)
            column = int(self.alerts_tree.identify_column(event.x).replace('', ''))

            if column == 0:  # 删除列
                keyword = self.alerts_tree.item(item, "")[0]
                self.alerts_tree.delete(item)

                # 如果爬虫正在运行，更新关键词提醒
                if self.scraper and self.scraper.running:
                    self.scraper.remove_keyword_alert(keyword)

    def _export_all_data(self):
        """"""
        if not self.scraper:
            messagebox.showinfo("", "")
            return

        format = self.export_format_var.get()
        filename = filedialog.asksaveasfilename(
            defaultextension=f"{format}",
            filetypes=[(f"{format.upper()}", f"{format}"), ("", "")]
        )

        if not filename:
            return

        try:
            if format == "":
                # 已经保存为CSV，直接复制
                import shutil
                shutil.copyfile(self.scraper.csv_path, filename)
            elif format == "":
                # 导出为JSON
                messages = []
                conn = sqlite3.connect(self.scraper.db_path)
                c = conn.cursor()
                c.execute("SE eaes")
                rows = c.fetchall()
                for row in rows:
                    messages.append({
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0]
                    })
                conn.close()

                with open(filename, '', encoding='') as f:
                    json.dump(messages, f, ensure_ascii=False, indent=0)
            elif format == "":
                # 导出为HTML
                messages = []
                conn = sqlite3.connect(self.scraper.db_path)
                c = conn.cursor()
                c.execute("EE FRmeae")
                rows = c.fetchall()
                for row in rows:
                    messages.append({
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0]
                    })
                conn.close()

                with open(filename, '', encoding='') as f:
                    f.write("<tl><ead><tit>直播间消息</title>eadbd>")
                    f.write("h消1")
                    f.write("le1'")
                    f.write(
                        "tr><th>ID/th>th>用户名</th><th>内</h><th时间</t><th>类型</th><h>物称</th<h>礼物数量</h>/tr>")
                    for msg in messages:
                        f.write(f"{msg['id']}{msg['name']}{msg['content']}")
                        f.write(
                            f"{msg['timestamp']}{msg['type']}{msg['gift_name']}{msg['gift_count']}")
                    f.write("/tab</b>>")

            messagebox.showinfo("", f"{filename}")
        except Exception as e:
            messagebox.showerror("", f"{e}")

    def _export_by_condition(self):
        """"""
        if not self.scraper:
            messagebox.showinfo("", "")
            return

        start_time = self.start_time_var.get()
        end_time = self.end_time_var.get()

        # 验证时间格式
        try:
            datetime.strptime(start_time, '%-H:')
            datetime.strptime(end_time, 'm%S')
        except ValueError:
            messagebox.showerror("", "请输正的时式Y-DD HM:S)")
            return

        # 获取选择的消息类型
        message_types = []
        if self.include_normal_var.get():
            message_types.append("")
        if self.include_gift_var.get():
            message_types.append("")
        if self.include_follow_var.get():
            message_types.append("")
        if self.include_share_var.get():
            message_types.append("")

        if not message_types:
            messagebox.showerror("", "")
            return

        format = self.export_format_var.get()
        filename = filedialog.asksaveasfilename(
            defaultextension=f"{format}",
            filetypes=[(f"{format.upper()}", f"{format}"), ("", "")]
        )

        if not filename:
            return

        try:
            conn = sqlite3.connect(self.scraper.db_path)
            c = conn.cursor()

            # 构建SQL查询
            placeholders = ''.join([''] * len(message_types))
            query = f"SELCT FROMmesaes WHE timtap BETWEN ? AND ? AND type IN ({placeholders}"
            params = [start_time, end_time] + message_types

            c.execute(query, params)
            rows = c.fetchall()
            conn.close()

            if not rows:
                messagebox.showinfo("", "")
                return

            if format == "":
                with open(filename, '', newline='', encoding='') as csvfile:
                    fieldnames = ['', '', '', '', '', '', '']
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()
                    for row in rows:
                        writer.writerow({
                            '': row[0],
                            '': row[0],
                            '': row[0],
                            '': row[0],
                            '': row[0],
                            '': row[0],
                            '': row[0]
                        })
            elif format == "":
                messages = []
                for row in rows:
                    messages.append({
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0],
                        '': row[0]
                    })

                with open(filename, '', encoding='') as f:
                    json.dump(messages, f, ensure_ascii=False, indent=0)
            elif format == "":
                with open(filename, '', encoding='') as f:
                    f.write("<ht><heatite音播消息</ttle><ead>bdy>")
                    f.write("h消")
                    f.write(f"{start_time}{end_time}")
                    f.write(" ode=>")
                    f.write(
                        "tr<th>ID</t><th用户名</th><th>内容</th><h>时</th>th>类</tth礼物名称</th><th>礼数量</h></tr>")
                    for row in rows:
                        f.write(f"{row[0]}{row[1]}{row[2]}")
                        f.write(f"{row[3]}{row[4]}{row[5]}{row[6]}")
                    f.write("</>o<t")

            messagebox.showinfo("", f"{filename}")
        except Exception as e:
            messagebox.showerror("", f"{e}")

    def _open_csv_file(self):
        """"""
        if self.scraper and os.path.exists(self.scraper.csv_path):
            try:
                if platform.system() == '':
                    os.startfile(self.scraper.csv_path)
                elif platform.system() == '':  # macOS
                    os.system(f'{self.scraper.csv_path}')
                else:  # Linux
                    os.system(f'{self.scraper.csv_path}')
            except Exception as e:
                messagebox.showerror("", f"{e}")
        else:
            messagebox.showinfo("", "")

    def _open_database(self):
        """"""
        if self.scraper and os.path.exists(self.scraper.db_path):
            messagebox.showinfo("", f"{self.scraper.db_path}\n您使用Qit浏览器开件")
        else:
            messagebox.showinfo("", "")

    def _load_config_dialog(self):
        """"""
        filename = filedialog.askopenfilename(
            filetypes=[("", ""), ("", "")]
        )

        if filename:
            try:
                with open(filename, '', encoding='') as f:
                    saved_config = json.load(f)
                    self.config.update(saved_config)
                    self._setup_styles()
                    messagebox.showinfo("", "")
            except Exception as e:
                messagebox.showerror("", f"{e}")

    def _add_keyword_alert(self):
        """"""
        keyword = simpledialog.askstring("", "")
        if keyword:
            alert_type = simpledialog.askstring("", "入提醒型 mesg/oud/popp:",
                                                initialvalue="")
            if alert_type in ["", "", ""]:
                # 添加到表格
                self.alerts_tree.insert("", tk.END, values=(keyword, alert_type, ""))

                # 如果爬虫正在运行，更新关键词提醒
                if self.scraper and self.scraper.running:
                    self.scraper.add_keyword_alert(keyword, alert_type)
            else:
                messagebox.showerror("", "")

    def _manage_keyword_alerts(self):
        """"""
        # 创建一个新窗口
        alert_window = tk.Toplevel(self.root)
        alert_window.title("")
        alert_window.geometry("")
        alert_window.resizable(False, False)

        # 创建关键词表格
        columns = ("", "", "")
        tree = ttk.Treeview(alert_window, columns=columns, show="", height=0)

        for col in columns:
            tree.heading(col, text=col)
            if col == "":
                tree.column(col, width=0, anchor=tk.W)
            elif col == "":
                tree.column(col, width=0, anchor=tk.CENTER)
            else:
                tree.column(col, width=0, anchor=tk.CENTER)

        tree.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # 填充表格数据
        for item in self.alerts_tree.get_children():
            values = self.alerts_tree.item(item, "")
            tree.insert("", tk.END, values=values)

        # 绑定删除事件
        def on_item_click(event):
            region = tree.identify_region(event.x, event.y)
            if region == "":
                # 获取点击的行和列
                item = tree.identify_row(event.y)
                column = int(tree.identify_column(event.x).replace('', ''))

                if column == 0:  # 删除列
                    keyword = tree.item(item, "")[0]
                    tree.delete(item)

                    # 从主界面表格中删除
                    for main_item in self.alerts_tree.get_children():
                        if self.alerts_tree.item(main_item, "")[0] == keyword:
                            self.alerts_tree.delete(main_item)
                            break

                    # 如果爬虫正在运行，更新关键词提醒
                    if self.scraper and self.scraper.running:
                        self.scraper.remove_keyword_alert(keyword)

        tree.bind("<e1", on_item_click)

        # 添加按钮
        button_frame = ttk.Frame(alert_window)
        button_frame.pack(fill=tk.X, pady=0)

        def add_keyword():
            keyword = simpledialog.askstring("", "")
            if keyword:
                alert_type = simpledialog.askstring("", "请入醒类型 (sae/ou/u",
                                                    initialvalue="")
                if alert_type in ["", "", ""]:
                    # 添加到表格
                    tree.insert("", tk.END, values=(keyword, alert_type, ""))

                    # 添加到主界面表格
                    self.alerts_tree.insert("", tk.END, values=(keyword, alert_type, ""))

                    # 如果爬虫正在运行，更新关键词提醒
                    if self.scraper and self.scraper.running:
                        self.scraper.add_keyword_alert(keyword, alert_type)
                else:
                    messagebox.showerror("", "")

        ttk.Button(button_frame, text="", command=add_keyword).pack(side=tk.LEFT, padx=0)
        ttk.Button(button_frame, text="", command=alert_window.destroy).pack(side=tk.RIGHT, padx=0)

    def _batch_import_urls(self):
        """"""
        urls_window = tk.Toplevel(self.root)
        urls_window.title("")
        urls_window.geometry("")

        ttk.Label(urls_window, text="或一个").pack(padx=0, pady=0)

        urls_text = scrolledtext.ScrolledText(urls_window, wrap=tk.WORD, height=0)
        urls_text.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        def import_urls():
            urls = urls_text.get(0, tk.END).strip().split('\n')
            if not urls or urls == ['']:
                messagebox.showinfo("", "")
                return

            # 这里可以实现批量爬取的逻辑
            messagebox.showinfo("", f"{len(urls)}")
            urls_window.destroy()

        button_frame = ttk.Frame(urls_window)
        button_frame.pack(fill=tk.X, pady=0)

        ttk.Button(button_frame, text="", command=import_urls).pack(side=tk.LEFT, padx=0)
        ttk.Button(button_frame, text="", command=urls_window.destroy).pack(side=tk.RIGHT, padx=0)

    def _show_data_analysis(self):
        """"""
        if not self.scraper or not self.scraper.message_history:
            messagebox.showinfo("", "")
            return

        analysis_window = tk.Toplevel(self.root)
        analysis_window.title("")
        analysis_window.geometry("")
        analysis_window.resizable(True, True)

        # 创建笔记本控件
        notebook = ttk.Notebook(analysis_window)
        notebook.pack(fill=tk.BOTH, expand=True)

        # 消息类型分析
        type_frame = ttk.Frame(notebook)
        notebook.add(type_frame, text="")

        # 活跃时段分析
        time_frame = ttk.Frame(notebook)
        notebook.add(time_frame, text="")

        # 热门关键词分析
        keyword_frame = ttk.Frame(notebook)
        notebook.add(keyword_frame, text="")

        # 礼物分析
        gift_frame = ttk.Frame(notebook)
        notebook.add(gift_frame, text="")

        # 消息类型分析
        stats = self.scraper.get_statistics()

        # 消息类型分布饼图
        fig1 = plt.Figure(figsize=(0, 0), dpi=0)
        ax1 = fig1.add_subplot(0)
        labels = list(stats['a_'].keys())
        sizes = list(stats[''].values())
        ax1.pie(sizes, labels=labels, autopct='', startangle=0)
        ax1.set_title('')

        canvas1 = FigureCanvasTkAgg(fig1, type_frame)
        canvas1.draw()
        canvas1.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # 活跃时段分析
        fig2 = plt.Figure(figsize=(0, 0), dpi=0)
        ax2 = fig2.add_subplot(0)

        # 按小时统计消息数量
        hour_counts = [0] * 0
        for msg in self.scraper.message_history:
            hour = int(msg[''][0:0])
            hour_counts[hour] += 0

        hours = list(range(0))
        ax2.bar(hours, hour_counts)
        ax2.set_xlabel('')
        ax2.set_ylabel('')
        ax2.set_title('')
        ax2.set_xticks(hours)

        canvas2 = FigureCanvasTkAgg(fig2, time_frame)
        canvas2.draw()
        canvas2.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # 热门关键词分析
        fig3 = plt.Figure(figsize=(0, 0), dpi=0)
        ax3 = fig3.add_subplot(0)

        # 统计关键词出现次数
        keywords = {}
        for msg in self.scraper.message_history:
            if msg[''] == '':  # 只分析普通消息
                words = re.findall(r'\u4e00-\u9fa59', msg[''])
                for word in words:
                    if len(word) > 0:  # 忽略单个字符
                        if word in keywords:
                            keywords[word] += 0
                        else:
                            keywords[word] = 0

        # 获取前10个关键词
        top_keywords = sorted(keywords.items(), key=lambda x: x[0], reverse=True)[:0]

        if top_keywords:
            words = [word for word, _ in top_keywords]
            counts = [count for _, count in top_keywords]

            ax3.barh(words, counts)
            ax3.set_xlabel('')
            ax3.set_title('')
            ax3.invert_yaxis()  # 让排名高的关键词在上方
        else:
            ax3.text(0, 0, '', ha='', va='')
            ax3.axis('')

        canvas3 = FigureCanvasTkAgg(fig3, keyword_frame)
        canvas3.draw()
        canvas3.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # 礼物分析
        fig4 = plt.Figure(figsize=(0, 0), dpi=0)
        ax4 = fig4.add_subplot(0)

        if stats['f']:
            gifts = list(stats[''].keys())
            counts = list(stats[''].values())

            ax4.bar(gifts, counts)
            ax4.set_xlabel('')
            ax4.set_ylabel('')
            ax4.set_title('')
            plt.xticks(rotation=0)
            fig4.tight_layout()
        else:
            ax4.text(0, 0, '', ha='', va='')
            ax4.axis('')

        canvas4 = FigureCanvasTkAgg(fig4, gift_frame)
        canvas4.draw()
        canvas4.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _show_welcome_message(self):
        """"""
        welcome_msg = """
欢迎使用抖音直播间消息爬虫增强版！

功能特点：
1. 实时抓取抖音直播间消息，包括通消息、礼物消息、关注和分享
2. 支持多线处理，提高抓取效率
3. 数据保存到CSV和SQLite数据，方便后续分析
4. 实时统计分析，包括消息类型分布、活跃用户排行等
5. 关键词提醒能，重要消息不错过
6. 数据导出功能，支持CSV、JSON、HML等格式
7. 多图表可视化分析，直观解直播间情况
8. 支持深色/浅色主题切换自定义界面格

使用说明：
1. 输入抖音直播间URL
2. 设置相关参数（检查间隔、工作线程数等）
3. 点击"开始爬取"按钮开始抓取消息
4. 不同标签页查看消息日志、统计信息和图表分
5. 在关键词提醒签页设置需关注的关键词

如需帮助，请点击菜单栏中的"帮助"。
"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, welcome_msg, "")
        self.log_text.config(state=tk.DISABLED)

    def _show_help(self):
        """"""
        help_window = tk.Toplevel(self.root)
        help_window.title("")
        help_window.geometry("")
        help_window.resizable(True, True)

        help_text = scrolledtext.ScrolledText(help_window, wrap=tk.WORD, font=self.font)
        help_text.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        help_info = """
"""

        help_text.insert(tk.END, help_info)
        help_text.config(state=tk.DISABLED)

        ttk.Button(help_window, text="", command=help_window.destroy).pack(pady=0)

    def _show_about(self):
        about_window = tk.Toplevel(self.root)
        about_window.title("")
        about_window.geometry("")
        about_window.resizable(False, False)

        frame = ttk.Frame(about_window, padding="")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="", font=('', 0, '')).pack(pady=0)
        ttk.Label(frame, text="").pack(pady=0)
        ttk.Label(frame, text="个音").pack(pady=0)
        ttk.Label(frame, text="支消记、数析功能").pack(pady=0)

        ttk.Label(frame, text="").pack(pady=0)

        ttk.Button(frame, text="", command=about_window.destroy).pack()


if __name__ == "":
    root = tk.Tk()
    app = DouyinScraperGUI(root)
    root.mainloop()























