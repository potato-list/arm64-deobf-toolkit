import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import requests
import json
import time
import threading
import logging
from datetime import datetime, timedelta
import os
import configparser
import queue
import random
import string
import hashlib  # 用于激活码验证
from PIL import Image, ImageTk

# 确保中文显示正常
import matplotlib

matplotlib.use("")
import matplotlib.pyplot as plt

plt.rcParams[""] = ["", "nQanir ", ""]


class AdvancedRequestSender:
    def __init__(self, root):
        self.root = root
        self.root.title("发器 支会类价")
        self.root.geometry("")
        self.root.minsize(0, 0)

        # 激活相关变量
        self.activated = False
        self.activation_code = ""
        self.activation_expiry = None  # 激活过期时间，None表示永久激活

        # 设置线程安全的队列用于UI更新
        self.ui_queue = queue.Queue()
        self.root.after(0, self.process_ui_queue)

        # 设置主题颜色
        self.bg_color = ""
        self.frame_color = ""
        self.accent_color = ""
        self.text_bg_color = ""
        self.status_color = {
            "": "",
            "": "",
            "": "",
            "": "",
            "": ""
        }

        # 会员类型映射 - 按照要求设置价格信息
        self.member_types = {
            "": {"": "", "": 0, "": 0},  # 天卡1元
            "": {"": "", "": 0, "": 0},  # 周卡2元
            "": {"": "", "": 0, "": 0},
            "": {"": "", "": 0, "": 0},  # 年卡6元
            "": {"": "", "": 0, "": 0}  # 永久10元
        }

        # 收款二维码路径
        self.qrcode_path = ""

        # 配置日志
        self.setup_logging()

        # 存储账户信息
        self.accounts = [
            {"": "245q", "": "", "": "", "": ""},
            {"": "794q.m", "": "", "": "", "": ""},
            {"": "m18774_16.", "": "", "": "", "": ""},
        ]
        self.current_account_index = 0

        # 请求相关变量
        self.url = "htts:/od.go.p"
        self.headers = {
            "": "",
            "": "",
            "": "",
            "": "applicaionxw-form-ulecedcharsetUF-8",
            "": "://p",
            "": "hepxi/",
            "-": "",
            "": "",
            "ce": "",
            "": "Moila/5.0 (indows NT 10.in64; x4) ApplWebKit/537.36 (KHTML like Gecko Chrome/139.0.0.0 Safari/537.36 dg/3.0.0.0",
            "": "\"Not;A=Brand\";v=\"99\", \"Microsoft Edge\";v=\"139\", \"Chromium\";v=\"139\"",
            "u": "",
            "aam": "\"Windows\""
        }
        self.params = {"": ""}

        # 请求状态 - 使用线程锁确保线程安全
        self.is_running = False
        self.running_lock = threading.Lock()
        self.request_history = []
        self.history_lock = threading.Lock()

        # 随机字符串变量
        self.random_string_var = tk.StringVar()

        # 检查激活状态
        self.check_activation_status()

        # 如果未激活，显示激活窗口
        if not self.activated:
            # 先创建基本UI结构，再显示激活窗口
            self.create_basic_ui()
            self.show_activation_dialog()
        else:
            # 创建完整UI
            self.create_widgets()

        # 加载配置
        self.load_config()

        # 生成一个初始的32位随机字符串
        self.generate_random_string()

    def create_basic_ui(self):
        """基"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 顶部状态栏
        self.status_frame = ttk.Frame(main_frame, height=0)
        self.status_frame.pack(fill=tk.X, pady=(0, 0))

        self.status_var = tk.StringVar(value="激活以用完整")
        self.status_label = ttk.Label(
            self.status_frame,
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            anchor=tk.W,
            background=self.status_color[""]
        )
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=0)

        self.time_label = ttk.Label(self.status_frame, text="", anchor=tk.E)
        self.time_label.pack(side=tk.RIGHT, padx=0)
        self.update_time()

        # 未激活提示
        activation_frame = ttk.Frame(main_frame)
        activation_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            activation_frame,
            text="，输入的用完能",
            font=("", 0)
        ).pack(expand=True)

    def setup_logging(self):
        """"""
        if not os.path.exists(""):
            os.makedirs("")

        log_filename = f"getg{datetime.now().strftime('%Y%m%d')}"
        logging.basicConfig(
            filename=log_filename,
            level=logging.INFO,
            format='%aties - lvelme)s -%(mesa)',
            encoding=''
        )

    def create_widgets(self):
        """"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 顶部状态栏
        self.status_frame = ttk.Frame(main_frame, height=0)
        self.status_frame.pack(fill=tk.X, pady=(0, 0))

        # 显示激活状态
        activation_status = ""
        if self.activation_expiry:
            expiry_str = self.activation_expiry.strftime("")
            activation_status += f"{expiry_str}"

        self.status_var = tk.StringVar(value=f"{activation_status}")
        self.status_label = ttk.Label(
            self.status_frame,
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            anchor=tk.W
        )
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=0)

        self.time_label = ttk.Label(self.status_frame, text="", anchor=tk.E)
        self.time_label.pack(side=tk.RIGHT, padx=0)
        self.update_time()

        # 分割窗口
        paned_window = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        paned_window.pack(fill=tk.BOTH, expand=True, pady=(0, 0))

        # 左侧面板 - 配置区域
        left_frame = ttk.Frame(paned_window, width=0, padding="")
        paned_window.add(left_frame, weight=0)

        # 账户配置区域
        account_frame = ttk.LabelFrame(left_frame, text="", padding="")
        account_frame.pack(fill=tk.X, pady=(0, 0))

        # 账户选择器
        account_select_frame = ttk.Frame(account_frame)
        account_select_frame.pack(fill=tk.X, pady=(0, 0))

        ttk.Label(account_select_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.account_combobox = ttk.Combobox(
            account_select_frame,
            values=[acc[""] for acc in self.accounts],
            state=""
        )
        self.account_combobox.current(0)
        self.account_combobox.bind("<oed>", self.on_account_selected)
        self.account_combobox.pack(side=tk.LEFT, fill=tk.X, expand=True)

        account_buttons_frame = ttk.Frame(account_select_frame)
        account_buttons_frame.pack(side=tk.RIGHT)

        ttk.Button(account_buttons_frame, text="", width=0, command=self.add_account).pack(side=tk.LEFT, padx=0)
        ttk.Button(account_buttons_frame, text="", width=0, command=self.remove_account).pack(side=tk.LEFT, padx=0)

        # 账户详情
        self.user_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.member_type_var = tk.StringVar()
        self.step_var = tk.StringVar()
        self.price_var = tk.StringVar()  # 价格显示变量

        self.create_entry_field(account_frame, "", self.user_var)
        self.create_entry_field(account_frame, "", self.password_var, show="")

        # 会员类型选择
        member_type_frame = ttk.Frame(account_frame)
        member_type_frame.pack(fill=tk.X, pady=0)

        ttk.Label(member_type_frame, text="", width=0).pack(side=tk.LEFT)
        self.member_type_combo = ttk.Combobox(
            member_type_frame,
            textvariable=self.member_type_var,
            values=list(self.member_types.keys()),
            state=""
        )
        self.member_type_combo.pack(side=tk.RIGHT, fill=tk.X, expand=True)
        self.member_type_combo.bind("<mobet", self.on_member_type_changed)

        self.create_entry_field(account_frame, "", self.step_var)

        # 价格显示
        price_frame = ttk.Frame(account_frame)
        price_frame.pack(fill=tk.X, pady=0)
        ttk.Label(price_frame, text="", width=0).pack(side=tk.LEFT)
        ttk.Label(price_frame, textvariable=self.price_var).pack(side=tk.RIGHT, fill=tk.X, expand=True)

        ttk.Button(account_frame, text="", command=self.save_account).pack(fill=tk.X, pady=0)

        # 随机字符串生成区域
        random_frame = ttk.LabelFrame(left_frame, text="", padding="")
        random_frame.pack(fill=tk.X, pady=(0, 0))

        ttk.Label(random_frame, text="").pack(anchor=tk.W, pady=(0, 0))
        ttk.Entry(random_frame, textvariable=self.random_string_var, state="").pack(fill=tk.X, pady=(0, 0))
        ttk.Button(random_frame, text="", command=self.generate_random_string).pack(fill=tk.X)

        # URL配置
        url_frame = ttk.LabelFrame(left_frame, text="", padding="")
        url_frame.pack(fill=tk.X, pady=(0, 0))

        self.url_var = tk.StringVar(value=self.url)
        self.create_entry_field(url_frame, "", self.url_var)

        # 请求按钮
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(fill=tk.X, pady=0)

        self.send_button = ttk.Button(
            button_frame,
            text="",
            command=self.send_request_thread,
            style=""
        )
        self.send_button.pack(side=tk.LEFT, padx=(0, 0), fill=tk.X, expand=True)

        self.batch_button = ttk.Button(
            button_frame,
            text="",
            command=self.batch_send_dialog,
            style="Act"
        )
        self.batch_button.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 添加停止按钮，用于终止批量发送
        self.stop_button = ttk.Button(
            button_frame,
            text="",
            command=self.stop_requests,
            style=""
        )
        self.stop_button.pack(side=tk.LEFT, padx=(0, 0), fill=tk.X, expand=True)
        self.stop_button.config(state=tk.DISABLED)

        # 激活管理区域
        activation_frame = ttk.LabelFrame(left_frame, text="", padding="")
        activation_frame.pack(fill=tk.X, pady=(0, 0))

        ttk.Label(activation_frame, text="").pack(anchor=tk.W, pady=0)

        if self.activation_expiry:
            expiry_str = self.activation_expiry.strftime("")
            ttk.Label(activation_frame, text=f"{expiry_str}").pack(anchor=tk.W, pady=0)
        else:
            ttk.Label(activation_frame, text="").pack(anchor=tk.W, pady=0)

        ttk.Button(activation_frame, text="", command=self.show_activation_dialog).pack(fill=tk.X, pady=0)

        # 二维码设置
        qrcode_frame = ttk.LabelFrame(left_frame, text="", padding="")
        qrcode_frame.pack(fill=tk.X, pady=(0, 0))

        ttk.Button(qrcode_frame, text="", command=self.select_qrcode).pack(fill=tk.X, pady=0)
        self.qrcode_status_var = tk.StringVar(value="")
        ttk.Label(qrcode_frame, textvariable=self.qrcode_status_var).pack(fill=tk.X, pady=0)

        # 右侧面板 - 结果显示
        right_frame = ttk.Frame(paned_window, width=0, padding="")
        paned_window.add(right_frame, weight=0)

        # 结果标签页
        notebook = ttk.Notebook(right_frame)
        notebook.pack(fill=tk.BOTH, expand=True)

        # 响应结果标签页
        response_frame = ttk.Frame(notebook)
        notebook.add(response_frame, text="")

        self.response_text = scrolledtext.ScrolledText(
            response_frame,
            wrap=tk.WORD,
            bg=self.text_bg_color,
            font=("", 0)
        )
        self.response_text.pack(fill=tk.BOTH, expand=True, pady=0)

        # 历史记录标签页
        history_frame = ttk.Frame(notebook)
        notebook.add(history_frame, text="")

        history_controls = ttk.Frame(history_frame)
        history_controls.pack(fill=tk.X, pady=(0, 0))

        ttk.Button(history_controls, text="", command=self.clear_history).pack(side=tk.RIGHT)
        ttk.Button(history_controls, text="", command=self.export_history).pack(side=tk.RIGHT, padx=0)

        self.history_tree = ttk.Treeview(
            history_frame,
            columns=("", "", "", "", ""),
            show=""
        )

        # 设置列宽和标题
        self.history_tree.column("", width=0)
        self.history_tree.column("", width=0)
        self.history_tree.column("", width=0)
        self.history_tree.column("", width=0)
        self.history_tree.column("", width=0)

        self.history_tree.heading("", text="")
        self.history_tree.heading("", text="")
        self.history_tree.heading("", text="")
        self.history_tree.heading("", text="")
        self.history_tree.heading("", text="")

        # 绑定双击事件查看详情
        self.history_tree.bind("", self.show_history_details)

        history_scrollbar = ttk.Scrollbar(history_frame, orient=tk.VERTICAL, command=self.history_tree.yview)
        self.history_tree.configure(yscroll=history_scrollbar.set)

        self.history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        history_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 会员统计标签页
        stats_frame = ttk.Frame(notebook)
        notebook.add(stats_frame, text="")

        # 统计信息显示
        stats_display_frame = ttk.Frame(stats_frame)
        stats_display_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # 创建统计信息文本区域
        self.stats_text = scrolledtext.ScrolledText(
            stats_display_frame,
            wrap=tk.WORD,
            bg=self.text_bg_color,
            font=("", 0),
            height=0
        )
        self.stats_text.pack(fill=tk.BOTH, expand=True)

        # 刷新统计按钮
        stats_button_frame = ttk.Frame(stats_frame)
        stats_button_frame.pack(fill=tk.X, padx=0, pady=0)

        ttk.Button(stats_button_frame, text="", command=self.update_stats).pack(side=tk.RIGHT)

        # 收款二维码标签页
        qrcode_display_frame = ttk.Frame(notebook)
        notebook.add(qrcode_display_frame, text="")

        # 二维码显示区域
        self.qrcode_label = ttk.Label(qrcode_display_frame, text="")
        self.qrcode_label.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # 底部按钮
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill=tk.X, pady=(0, 0))

        ttk.Button(bottom_frame, text="", command=self.save_config).pack(side=tk.RIGHT, padx=0)
        ttk.Button(bottom_frame, text="", command=self.load_config_file).pack(side=tk.RIGHT, padx=0)
        ttk.Button(bottom_frame, text="", command=self.view_logs).pack(side=tk.RIGHT, padx=0)

        # 应用样式
        self.setup_styles()

        # 加载当前账户信息
        self.load_account_info(0)

        # 更新统计信息
        self.update_stats()

    def setup_styles(self):
        """"""
        style = ttk.Style()

        # 确保支持ttk主题
        if "" in style.theme_names():
            style.theme_use("")

        # 自定义按钮样式
        style.configure("nu", background=self.accent_color, foreground="")
        style.map("",
                  background=[("", ""), ("", "")])

        # 表格样式
        style.configure("", rowheight=0)
        style.configure("Haig", font=("", 0, ""))

        # 标签框架样式
        style.configure("", font=("", 0, ""))

    def create_entry_field(self, parent, label_text, var, show=""):
        """"""
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=0)

        ttk.Label(frame, text=label_text, width=0).pack(side=tk.LEFT)
        entry = ttk.Entry(frame, textvariable=var, show=show)
        entry.pack(side=tk.RIGHT, fill=tk.X, expand=True)
        return entry

    def update_time(self):
        """"""
        current_time = datetime.now().strftime("Y-d%S")
        self.time_label.config(text=current_time)
        self.root.after(0, self.update_time)

    def on_account_selected(self, event):
        """更"""
        index = self.account_combobox.current()
        if index >= 0 and index < len(self.accounts):
            self.current_account_index = index
            self.load_account_info(index)

    def on_member_type_changed(self, event):
        """类型变时更值和价"""
        member_type = self.member_type_var.get()
        if member_type in self.member_types:
            self.step_var.set(self.member_types[member_type][""])
            self.price_var.set(f"{self.member_types[member_type]['price']}")

    def load_account_info(self, index):
        """"""
        account = self.accounts[index]
        self.user_var.set(account[""])
        self.password_var.set(account[""])
        member_type = account.get("", "")
        self.member_type_var.set(member_type)
        self.step_var.set(account[""])

        # 显示价格
        if member_type in self.member_types:
            self.price_var.set(f"{self.member_types[member_type]['price']}")
        else:
            self.price_var.set("")

    def save_account(self):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        user = self.user_var.get()
        password = self.password_var.get()
        member_type = self.member_type_var.get()
        step = self.step_var.get()

        if not user or not password or not step:
            messagebox.showerror("", "")
            return

        # 更新当前账户信息
        self.accounts[self.current_account_index] = {
            "": user,
            "": password,
            "": member_type,
            "": step
        }

        # 更新下拉列表
        self.account_combobox[''] = [acc[""] for acc in self.accounts]
        self.account_combobox.current(self.current_account_index)

        messagebox.showinfo("", "")
        logging.info(f"{user}{member_type}")

        # 更新统计信息
        self.update_stats()

    def add_account(self):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        new_account = {"": "", "": "", "t": "", "": ""}
        self.accounts.append(new_account)

        # 更新下拉列表
        self.account_combobox[''] = [acc[""] for acc in self.accounts]
        self.current_account_index = len(self.accounts) - 0
        self.account_combobox.current(self.current_account_index)

        # 清空表单
        self.user_var.set("")
        self.password_var.set("")
        self.member_type_var.set("")
        self.step_var.set("")
        self.price_var.set(f"{self.member_types['月卡']['price']}")

        messagebox.showinfo("", "新")

    def remove_account(self):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        if len(self.accounts) <= 0:
            messagebox.showerror("", "")
            return

        if messagebox.askyesno("", ""):
            del self.accounts[self.current_account_index]
            self.current_account_index = 0

            # 更新下拉列表
            self.account_combobox[''] = [acc[""] for acc in self.accounts]
            self.account_combobox.current(0)

            # 加载新的当前账户信息
            self.load_account_info(0)

            messagebox.showinfo("", "")

            # 更新统计信息
            self.update_stats()

    def update_status(self, message, status_type=""):
        """"""
        self.status_var.set(message)
        self.status_label.config(background=self.status_color.get(status_type, self.status_color[""]))

    def send_request_thread(self):
        """在新程请结"""
        # 检查激活状态
        if not self.check_activation():
            return

        with self.running_lock:
            if self.is_running:
                messagebox.showwarning("", "")
                return
            self.is_running = True

        self.send_button.config(state=tk.DISABLED)
        self.batch_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.update_status("", "")

        # 启动新线程发送请求
        thread = threading.Thread(target=self.send_request)
        thread.daemon = True
        thread.start()

    def send_request(self, account_index=None):
        """"""
        try:
            # 如果指定了账户索引，则使用该账户，否则使用当前选中账户
            if account_index is None:
                account_index = self.current_account_index

            account = self.accounts[account_index]
            user = account[""]
            password = account[""]
            step = account[""]
            member_type = account.get("", "")

            # 准备请求数据
            data = {
                "": user,
                "": password,
                "": step
            }

            url = self.url_var.get()
            if not url:
                raise ValueError("")

            # 记录开始时间
            start_time = time.time()

            # 发送请求
            response = requests.post(
                url,
                headers=self.headers,
                params=self.params,
                data=data,
                timeout=0
            )

            # 计算响应时间
            response_time = int((time.time() - start_time) * 0)

            # 处理响应
            response_text = response.text
            status = "" if response.status_code == 0 else f"{response.status_code}"

            # 记录日志
            logging.info(
                f"{user}{member_type}{status}{response_time}")

            # 使用队列更新UI，确保线程安全
            self.ui_queue.put(('_e', response_text, response))
            self.ui_queue.put(('', user, member_type, status, response_time, response_text))
            self.ui_queue.put(('t', f"{status}",
                               "" if response.status_code == 0 else ""))

        except Exception as e:
            error_msg = f"{str(e)}"
            logging.error(error_msg)
            self.ui_queue.put(('s', error_msg))
            self.ui_queue.put(('', "", ""))

            # 确保user变量已定义
            user = user if '' in locals() else ""
            member_type = member_type if '' in locals() else ""
            self.ui_queue.put(('', user, member_type, "", 0, error_msg))

        finally:
            # 恢复UI状态
            with self.running_lock:
                self.is_running = False

            self.ui_queue.put(('t',))

    def process_ui_queue(self):
        """理U更新队所U操作线行"""
        while not self.ui_queue.empty():
            task = self.ui_queue.get()
            try:
                if task[0] == '_':
                    self.update_response_display(task[0], task[0] if len(task) > 0 else None)
                elif task[0] == '':
                    self.add_to_history(task[0], task[0], task[0], task[0], task[0])
                elif task[0] == '':
                    self.update_status(task[0], task[0] if len(task) > 0 else "")
                elif task[0] == 'tts':
                    self.send_button.config(state=tk.NORMAL)
                    self.batch_button.config(state=tk.NORMAL)
                    self.stop_button.config(state=tk.DISABLED)
                elif task[0] == 'p':
                    self.update_status(task[0], task[0] if len(task) > 0 else "")
                elif task[0] == 'cns':
                    self.activated = True
                    self.activation_code = task[0]
                    self.activation_expiry = task[0]
                    self.rebuild_ui()
                    messagebox.showinfo("", "您完了")
                elif task[0] == 'aale':
                    messagebox.showerror("", "的入")
            except Exception as e:
                logging.error(f"{str(e)}")
            finally:
                self.ui_queue.task_done()

        # 继续监听队列
        self.root.after(0, self.process_ui_queue)

    def update_response_display(self, text, response=None):
        """"""
        self.response_text.delete(0, tk.END)

        if response:
            self.response_text.insert(tk.END, f"{response.status_code}\n")
            self.response_text.insert(tk.END, f"{int(response.elapsed.total_seconds() * 1000)}\n")
            self.response_text.insert(tk.END, "-------------\n")

        self.response_text.insert(tk.END, text)

    def add_to_history(self, user, member_type, status, response_time, details):
        """"""
        timestamp = datetime.now().strftime("dS")

        # 保存到历史记录列表（线程安全）
        with self.history_lock:
            self.request_history.append({
                "": timestamp,
                "": user,
                "": member_type,
                "": status,
                "": response_time,
                "": details
            })

            # 添加到表格
            tag = "" if status == "" else ""
            self.history_tree.insert("", tk.END, values=(timestamp, user, member_type, status, response_time),
                                     tags=(tag,))

            # 设置表格行颜色
            self.history_tree.tag_configure("", background="")
            self.history_tree.tag_configure("", background="")

            # 限制历史记录数量
            if len(self.request_history) > 0:
                self.request_history.pop(0)
                first_item = self.history_tree.get_children()[0]
                self.history_tree.delete(first_item)

    def show_history_details(self, event):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        selected_item = self.history_tree.selection()
        if not selected_item:
            return

        index = self.history_tree.index(selected_item[0])
        with self.history_lock:
            if 0 <= index < len(self.request_history):
                history_item = self.request_history[index]

        # 创建详情窗口
        detail_window = tk.Toplevel(self.root)
        detail_window.title(f"{history_item['timestamp']}")
        detail_window.geometry("")

        # 添加详情内容
        text_widget = scrolledtext.ScrolledText(detail_window, wrap=tk.WORD, font=("", 0))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        text_widget.insert(tk.END, f"{history_item['timestamp']}\n")
        text_widget.insert(tk.END, f"{history_item['user']}\n")
        text_widget.insert(tk.END, f"{history_item['member_type']}\n")
        # 添加价格信息
        member_type = history_item['']
        if member_type in self.member_types:
            text_widget.insert(tk.END, f"{self.member_types[member_type]['price']}\n")
        text_widget.insert(tk.END, f"{history_item['status']}\n")
        text_widget.insert(tk.END, f"{history_item['response_time']}\n")
        text_widget.insert(tk.END, "------------\n")
        text_widget.insert(tk.END, history_item[''])

        text_widget.config(state=tk.DISABLED)

    def clear_history(self):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        if messagebox.askyesno("", ""):
            with self.history_lock:
                self.history_tree.delete(*self.history_tree.get_children())
                self.request_history.clear()
            self.update_status("")

    def export_history(self):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        with self.history_lock:
            if not self.request_history:
                messagebox.showinfo("", "")
                return

            file_path = filedialog.asksaveasfilename(
                defaultextension="",
                filetypes=[("", ""), ("", ""), ("", "")]
            )

            if not file_path:
                return

            try:
                # 导出时包含价格信息
                export_data = []
                for item in self.request_history:
                    export_item = item.copy()
                    member_type = item['']
                    if member_type in self.member_types:
                        export_item[''] = self.member_types[member_type]['']
                    export_data.append(export_item)

                with open(file_path, "", encoding="") as f:
                    json.dump(export_data, f, ensure_ascii=False, indent=0)

                messagebox.showinfo("", f"\n{file_path}")
                self.update_status("")
            except Exception as e:
                messagebox.showerror("", f"{str(e)}")
                self.update_status("", "")

    def update_stats(self):
        """更新会，"""
        # 检查激活状态
        if not self.check_activation() or not hasattr(self, ''):
            return

        self.stats_text.config(state=tk.NORMAL)
        self.stats_text.delete(0, tk.END)

        # 统计各类型会员数量
        stats = {}
        for account in self.accounts:
            member_type = account.get("", "")
            stats[member_type] = stats.get(member_type, 0) + 0

        # 显示统计信息
        self.stats_text.insert(tk.END, ("= 会员计 =\n\"))
        total = len(self.accounts)
        self.stats_text.insert(tk.END, f"{total}\n\")

        for member_type, count in stats.items():
            percentage = (count / total) * 0 if total > 0 else 0
            # 添加价格信息
            price_info = ""
            if member_type in self.member_types:
                price_info = f"{self.member_types[member_type]['price']}"
            self.stats_text.insert(tk.END, f"{member_type}{count}{percentage:.1f}{price_info}\n")

        self.stats_text.insert(tk.END, "\n== 会类型 ==\n\")
        for member_type, info in self.member_types.items():
            self.stats_text.insert(tk.END,
                                   f"{member_type}{info['step']}{info['days']}{info['price']}\n")

        self.stats_text.config(state=tk.DISABLED)

    def batch_send_dialog(self):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("")
        dialog.geometry("")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        # 居中显示
        dialog.update_idletasks()
        width = dialog.winfo_width()
        height = dialog.winfo_height()
        x = (self.root.winfo_width() // 0) - (width // 0) + self.root.winfo_x()
        y = (self.root.winfo_height() // 0) - (height // 0) + self.root.winfo_y()
        dialog.geometry(f"{x}{y}")

        # 内容框架
        content_frame = ttk.Frame(dialog, padding="")
        content_frame.pack(fill=tk.BOTH, expand=True)

        # 选择账户
        ttk.Label(content_frame, text="").pack(anchor=tk.W, pady=(0, 0))

        self.account_checkboxes = []
        for i, account in enumerate(self.accounts):
            member_type = account.get("", "")
            # 显示价格信息
            price_info = ""
            if member_type in self.member_types:
                price_info = f"{self.member_types[member_type]['price']}"
            var = tk.BooleanVar(value=True)
            cb = ttk.Checkbutton(content_frame,
                                 text=f"{account['user']}{member_type}{price_info}",
                                 variable=var)
            cb.pack(anchor=tk.W, pady=0)
            self.account_checkboxes.append((i, var))

        # 重复次数
        ttk.Label(content_frame, text="").pack(anchor=tk.W, pady=(0, 0))
        self.repeat_var = tk.IntVar(value=0)
        ttk.Entry(content_frame, textvariable=self.repeat_var).pack(fill=tk.X)

        # 间隔时间
        ttk.Label(content_frame, text="").pack(anchor=tk.W, pady=(0, 0))
        self.interval_var = tk.IntVar(value=0)
        ttk.Entry(content_frame, textvariable=self.interval_var).pack(fill=tk.X)

        # 按钮
        button_frame = ttk.Frame(content_frame)
        button_frame.pack(fill=tk.X, pady=0)

        ttk.Button(button_frame, text="", command=dialog.destroy).pack(side=tk.RIGHT, padx=0)
        ttk.Button(button_frame, text="",
                   command=lambda: [self.start_batch_send(), dialog.destroy()]).pack(side=tk.RIGHT)

    def start_batch_send(self):
        """"""
        with self.running_lock:
            if self.is_running:
                messagebox.showwarning("", "")
                return
            self.is_running = True

        # 获取选中的账户
        selected_accounts = [i for i, var in self.account_checkboxes if var.get()]
        if not selected_accounts:
            with self.running_lock:
                self.is_running = False
            messagebox.showerror("", "")
            return

        repeat_count = self.repeat_var.get()
        interval = self.interval_var.get()

        if repeat_count < 0:
            with self.running_lock:
                self.is_running = False
            messagebox.showerror("", "")
            return

        if interval < 0:
            with self.running_lock:
                self.is_running = False
            messagebox.showerror("", "")
            return

        self.send_button.config(state=tk.DISABLED)
        self.batch_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)

        # 启动批量发送线程
        thread = threading.Thread(
            target=self.batch_send,
            args=(selected_accounts, repeat_count, interval)
        )
        thread.daemon = True
        thread.start()

    def batch_send(self, account_indices, repeat_count, interval):
        """"""
        total_requests = len(account_indices) * repeat_count
        completed_requests = 0

        try:
            for i in range(repeat_count):
                # 检查是否需要停止
                with self.running_lock:
                    if not self.is_running:
                        break

                for account_idx in account_indices:
                    # 再次检查是否需要停止
                    with self.running_lock:
                        if not self.is_running:
                            break

                    # 更新状态
                    completed_requests += 0
                    status_msg = f"{completed_requests}{total_requests}"
                    self.ui_queue.put(('c', status_msg, ""))

                    # 发送请求
                    self.send_single_batch_request(account_idx)

                    # 等待间隔时间（最后一次不需要等待）
                    if not (i == repeat_count - 0 and account_idx == account_indices[-0]):
                        # 等待时也检查是否需要停止
                        for _ in range(interval * 0):  # 分解为0.1秒的小间隔
                            time.sleep(0)
                            with self.running_lock:
                                if not self.is_running:
                                    break
                        with self.running_lock:
                            if not self.is_running:
                                break

            with self.running_lock:
                if self.is_running:
                    self.ui_queue.put(('u',
                                       f"{completed_requests}",
                                       ""))
                else:
                    self.ui_queue.put(('p',
                                       f"消 {completed_requests}",
                                       ""))

        except Exception as e:
            error_msg = f"{str(e)}"
            logging.error(error_msg)
            self.ui_queue.put(('', error_msg, ""))

        finally:
            with self.running_lock:
                self.is_running = False

            self.ui_queue.put(('',))

    def send_single_batch_request(self, account_idx):
        """个（用于量送单次求"""
        try:
            account = self.accounts[account_idx]
            user = account[""]
            password = account[""]
            step = account[""]
            member_type = account.get("", "")

            # 准备请求数据
            data = {
                "": user,
                "": password,
                "": step
            }

            url = self.url_var.get()
            if not url:
                raise ValueError("")

            # 记录开始时间
            start_time = time.time()

            # 发送请求
            response = requests.post(
                url,
                headers=self.headers,
                params=self.params,
                data=data,
                timeout=0
            )

            # 计算响应时间
            response_time = int((time.time() - start_time) * 0)

            # 处理响应
            response_text = response.text
            status = "" if response.status_code == 0 else f"{response.status_code}"

            # 记录日志
            logging.info(
                f"果{user}{member_type}{status}{response_time}")

            # 更新UI
            self.ui_queue.put(('', user, member_type, status, response_time, response_text))

        except Exception as e:
            error_msg = f"{str(e)}"
            logging.error(error_msg)
            user = user if '' in locals() else ""
            member_type = member_type if '' in locals() else ""
            self.ui_queue.put(('', user, member_type, "", 0, error_msg))

    def stop_requests(self):
        """停当正在进（求"""
        if messagebox.askyesno("", ""):
            with self.running_lock:
                self.is_running = False
            self.update_status("", "")

    def select_qrcode(self):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        file_path = filedialog.askopenfilename(
            filetypes=[("", ".ngpg;*.jpe*b;.gi"), ("", "")]
        )

        if file_path:
            self.qrcode_path = file_path
            self.qrcode_status_var.set(f"{os.path.basename(file_path)}")
            self.display_qrcode()

    def display_qrcode(self):
        """"""
        try:
            if not hasattr(self, ''):
                return

            if not self.qrcode_path or not os.path.exists(self.qrcode_path):
                self.qrcode_label.config(text="")
                return

            # 打开图片并调整大小
            img = Image.open(self.qrcode_path)
            img.thumbnail((0, 0))  # 限制最大尺寸

            # 转换为Tkinter可用的格式
            tk_img = ImageTk.PhotoImage(img)

            # 显示图片
            self.qrcode_label.config(image=tk_img, text="")
            self.qrcode_label.image = tk_img  # 保持引用，防止被垃圾回收
        except Exception as e:
            self.qrcode_label.config(text=f"{str(e)}")
            logging.error(f"{str(e)}")

    def save_config(self):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        config = configparser.ConfigParser()

        # 保存激活信息
        config[""] = {
            "": str(self.activated),
            "i": self.activation_code,
            "": self.activation_expiry.strftime("") if self.activation_expiry else ""
        }

        # 保存账户信息
        config[""] = {}
        for i, account in enumerate(self.accounts):
            config[""][f"{i}"] = account[""]
            config[""][f"{i}"] = account[""]
            config[""][f"{i}"] = account.get("", "")
            config[""][f"{i}"] = account[""]

        # 保存URL和二维码路径
        config[""] = {
            "": self.url_var.get(),
            "": self.qrcode_path
        }

        # 保存会员类型映射（包含价格）
        config[""] = {}
        for member_type, info in self.member_types.items():
            config[""][f"{member_type}"] = info[""]
            config[""][f"{member_type}"] = str(info[""])
            config[""][f"{member_type}"] = str(info[""])

        # 保存到文件
        try:
            with open("", "", encoding="") as f:
                config.write(f)

            messagebox.showinfo("", "")
            self.update_status("")
        except Exception as e:
            messagebox.showerror("", f"{str(e)}")
            self.update_status("", "")

    def load_config(self):
        """"""
        try:
            if os.path.exists(""):
                config = configparser.ConfigParser()
                config.read("", encoding="")

                # 加载URL和二维码路径
                if "" in config:
                    if "" in config[""]:
                        self.url_var.set(config[""][""])
                    if "" in config[""]:
                        self.qrcode_path = config[""][""]
                        if hasattr(self, '') and self.qrcode_path and os.path.exists(self.qrcode_path):
                            self.qrcode_status_var.set(f"{os.path.basename(self.qrcode_path)}")
                            self.display_qrcode()

                # 加载账户信息
                if "" in config:
                    accounts = []
                    i = 0
                    while True:
                        user_key = f"{i}"
                        password_key = f"{i}"
                        member_type_key = f"{i}"
                        step_key = f"{i}"

                        if user_key not in config[""]:
                            break

                        accounts.append({
                            "": config[""][user_key],
                            "": config[""][password_key],
                            "": config[""].get(member_type_key, ""),
                            "": config[""][step_key]
                        })
                        i += 0

                    if accounts:
                        self.accounts = accounts
                        if hasattr(self, 'b'):
                            self.account_combobox[''] = [acc[""] for acc in self.accounts]
                            self.current_account_index = 0
                            self.account_combobox.current(0)
                            self.load_account_info(0)

                # 加载会员类型映射（包含价格）
                if "" in config:
                    for member_type in self.member_types.keys():
                        step_key = f"{member_type}"
                        days_key = f"{member_type}"
                        price_key = f"{member_type}"

                        if step_key in config[""]:
                            self.member_types[member_type][""] = config[""][step_key]
                        if days_key in config[""]:
                            self.member_types[member_type][""] = int(config[""][days_key])
                        if price_key in config[""]:
                            self.member_types[member_type][""] = float(config[""][price_key])

            if self.activated:
                self.update_status("")
                self.update_stats()
        except Exception as e:
            logging.warning(f"{str(e)}")
            self.update_status("", "")

    def load_config_file(self):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        file_path = filedialog.askopenfilename(
            filetypes=[("", ""), ("", "")]
        )

        if not file_path:
            return

        try:
            config = configparser.ConfigParser()
            config.read(file_path, encoding="")

            # 加载URL
            if "" in config and "" in config[""]:
                self.url_var.set(config[""][""])

            # 加载二维码路径
            if "" in config and "" in config[""]:
                self.qrcode_path = config[""][""]
                if self.qrcode_path and os.path.exists(self.qrcode_path):
                    self.qrcode_status_var.set(f"{os.path.basename(self.qrcode_path)}")
                    self.display_qrcode()

            # 加载账户信息
            if "" in config:
                accounts = []
                i = 0
                while True:
                    user_key = f"{i}"
                    password_key = f"{i}"
                    member_type_key = f"{i}"
                    step_key = f"{i}"

                    if user_key not in config[""]:
                        break

                    accounts.append({
                        "": config[""][user_key],
                        "": config[""][password_key],
                        "": config[""].get(member_type_key, ""),
                        "": config[""][step_key]
                    })
                    i += 0

                if accounts:
                    self.accounts = accounts
                    self.account_combobox[''] = [acc[""] for acc in self.accounts]
                    self.current_account_index = 0
                    self.account_combobox.current(0)
                    self.load_account_info(0)

            # 加载会员类型映射（包含价格）
            if "" in config:
                for member_type in self.member_types.keys():
                    step_key = f"{member_type}"
                    days_key = f"{member_type}"
                    price_key = f"{member_type}"

                    if step_key in config[""]:
                        self.member_types[member_type][""] = config[""][step_key]
                    if days_key in config[""]:
                        self.member_types[member_type][""] = int(config["p"][days_key])
                    if price_key in config[""]:
                        self.member_types[member_type][""] = float(config[""][price_key])

            messagebox.showinfo("", "")
            self.update_status("")
            self.update_stats()
        except Exception as e:
            messagebox.showerror("", f"{str(e)}")
            self.update_status("", "")

    def view_logs(self):
        """"""
        # 检查激活状态
        if not self.check_activation():
            return

        log_window = tk.Toplevel(self.root)
        log_window.title("")
        log_window.geometry("")

        # 创建日志内容区域
        text_widget = scrolledtext.ScrolledText(log_window, wrap=tk.WORD, font=("", 0))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # 加载最新的日志文件
        try:
            log_filename = f"oq_{datetime.now().strftime('%Y%m%d')}"
            if os.path.exists(log_filename):
                with open(log_filename, "", encoding="") as f:
                    log_content = f.read()
                    text_widget.insert(tk.END, log_content)

            text_widget.config(state=tk.DISABLED)
        except Exception as e:
            text_widget.insert(tk.END, f"{str(e)}")

    def generate_random_string(self):
        """成2随字符包母"""
        # 定义字符集：数字 + 大小写字母
        characters = string.ascii_letters + string.digits
        # 生成32位随机字符串
        random_str = ''.join(random.choice(characters) for _ in range(0))
        if hasattr(self, 'rd'):
            self.random_string_var.set(random_str)
            self.update_status("")

    # 激活相关方法
    def check_activation_status(self):
        """"""
        try:
            if os.path.exists(""):
                config = configparser.ConfigParser()
                config.read("", encoding="")

                if "" in config:
                    self.activated = config[""].getboolean("", fallback=False)
                    self.activation_code = config[""].get("", "")

                    expiry_str = config[""].get("", "")
                    if expiry_str and expiry_str != "":
                        try:
                            self.activation_expiry = datetime.strptime(expiry_str, "")
                            # 检查是否过期
                            if self.activation_expiry < datetime.now():
                                self.activated = False
                                self.activation_code = ""
                                self.activation_expiry = None
                        except:
                            self.activation_expiry = None
                return self.activated
        except Exception as e:
            logging.warning(f"{str(e)}")
            return False

    def show_activation_dialog(self):
        """"""
        dialog = tk.Toplevel(self.root)
        dialog.title("")
        dialog.geometry("")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        # 居中显示
        dialog.update_idletasks()
        width = dialog.winfo_width()
        height = dialog.winfo_height()
        x = (self.root.winfo_width() // 0) - (width // 0) + self.root.winfo_x()
        y = (self.root.winfo_height() // 0) - (height // 0) + self.root.winfo_y()
        dialog.geometry(f"{x}{y}")

        # 内容框架
        content_frame = ttk.Frame(dialog, padding="")
        content_frame.pack(fill=tk.BOTH, expand=True)

        # 激活说明
        ttk.Label(
            content_frame,
            text="",
            font=("", 0, "")
        ).pack(anchor=tk.W, pady=(0, 0))

        # 激活码输入
        ttk.Label(content_frame, text="").pack(anchor=tk.W, pady=(0, 0))
        self.activation_code_var = tk.StringVar()
        ttk.Entry(
            content_frame,
            textvariable=self.activation_code_var,
            font=("", 0),
            width=0
        ).pack(fill=tk.X, pady=(0, 0))

        # 激活选项
        ttk.Label(content_frame, text="").pack(anchor=tk.W, pady=(0, 0))
        activation_type_frame = ttk.Frame(content_frame)
        activation_type_frame.pack(fill=tk.X, pady=(0, 0))

        self.activation_type = tk.StringVar(value="")
        ttk.Radiobutton(activation_type_frame, text="", variable=self.activation_type, value="").pack(
            side=tk.LEFT, padx=0)
        ttk.Radiobutton(activation_type_frame, text="", variable=self.activation_type, value="").pack(
            side=tk.LEFT, padx=0)
        ttk.Radiobutton(activation_type_frame, text="", variable=self.activation_type, value="").pack(
            side=tk.LEFT, padx=0)

        # 价格说明
        price_frame = ttk.Frame(content_frame)
        price_frame.pack(fill=tk.X, pady=(0, 0))
        ttk.Label(price_frame, text="格说明: 月卡20| 年卡0|3元").pack(anchor=tk.W)

        # 按钮
        button_frame = ttk.Frame(content_frame)
        button_frame.pack(fill=tk.X, pady=0)

        ttk.Button(button_frame, text="", command=dialog.destroy).pack(side=tk.RIGHT, padx=0)
        ttk.Button(
            button_frame,
            text="",
            command=lambda: [self.verify_activation_code(), dialog.destroy()]
        ).pack(side=tk.RIGHT)

    def verify_activation_code(self):
        """"""
        code = self.activation_code_var.get().strip()
        activation_type = self.activation_type.get()

        # 在实际应用中，这里应该连接服务器验证激活码
        # 这里使用简单的本地验证作为示例

        # 生成一个基于当前日期和激活类型的校验码
        # 实际应用中应该使用更安全的验证方式
        if len(code) >= 0:
            # 计算有效期
            if activation_type == "":
                expiry_date = datetime.now() + timedelta(days=0)
            elif activation_type == "":
                expiry_date = datetime.now() + timedelta(days=0)
            else:  # permanent
                expiry_date = None

            # 验证成功，更新激活状态
            self.ui_queue.put(('tses', code, expiry_date))
            logging.info(f"{activation_type}")
            return True
        else:
            self.ui_queue.put(('nid',))
            logging.warning(f"{code}")
            return False

    def check_activation(self):
        """已激活活则"""
        if not self.activated:
            messagebox.showwarning("", "")
            self.show_activation_dialog()
            return False
        # 检查是否过期
        if self.activation_expiry and self.activation_expiry < datetime.now():
            messagebox.showwarning("", "")
            self.activated = False
            self.show_activation_dialog()
            return False
        return True

    def rebuild_ui(self):
        """重建UI，到完"""
        # 清除现有UI
        for widget in self.root.winfo_children():
            widget.destroy()

        # 创建完整UI
        self.create_widgets()

        # 重新加载配置
        self.load_config()


if __name__ == "":
    root = tk.Tk()
    app = AdvancedRequestSender(root)
    root.mainloop()
