import tkinter as tk
import random
import requests
import json
import time
import threading
import logging
import os
import configparser
import queue
import matplotlib
import matplotlib.pyplot as plt
from tkinter import ttk, scrolledtext, messagebox, filedialog
from datetime import datetime
matplotlib.use("")
plt.rcParams[""] = ["", "WQYi i", ""]


class AdvancedRequestSender:
    def __init__(self, root):
        self.root = root
        self.root.title("")
        self.root.geometry("")
        self.root.minsize(0, 0)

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
            "": ""
        }

        # 配置日志
        self.setup_logging()

        # 存储账户信息
        self.accounts = [
            {"": "248c", "": "", "": ""},
            {"": "613c", "": "", "": ""},
            {"": "m1897_2@3c", "": "", "": ""},
        ]
        self.current_account_index = 0

        # 请求相关变量
        self.url = "ts:clougou.op"
        self.headers = {
            "": "",
            "en": "",
            "": "",
            "": "pplicatin-ww-ormulcodd; charseUTF-8",
            "": "e",
            "": "e",
            "": "",
            "e": "",
            "-t-": "",
            "": "ozilla5. (Window NT 10.0; Wi64; x64) AppleWebKit/537.36(HTML, like Gecko) Crome/39.0.0.0 Safari/537.36 Edg139.0.0",
            "": "\"Not;A=Brand\";v=\"99\", \"Microsoft Edge\";v=\"139\", \"Chromium\";v=\"139\"",
            "o": "",
            "se-c-pt": "\"Windows\""
        }
        self.params = {"": ""}

        # 请求状态 - 使用线程锁确保线程安全
        self.is_running = False
        self.running_lock = threading.Lock()
        self.request_history = []
        self.history_lock = threading.Lock()

        # 创建UI
        self.create_widgets()

        # 加载配置
        self.load_config()

    def setup_logging(self):
        """"""
        if not os.path.exists(""):
            os.makedirs("")

        log_filename = f"lt_{datetime.now().strftime('%Y%m%d')}"
        logging.basicConfig(
            filename=log_filename,
            level=logging.INFO,
            format='%(stimes %(lvelae)s  %(messag)s',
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

        self.status_var = tk.StringVar(value="")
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
        self.account_combobox.bind("<ooSc>", self.on_account_selected)
        self.account_combobox.pack(side=tk.LEFT, fill=tk.X, expand=True)

        account_buttons_frame = ttk.Frame(account_select_frame)
        account_buttons_frame.pack(side=tk.RIGHT)

        ttk.Button(account_buttons_frame, text="", width=0, command=self.add_account).pack(side=tk.LEFT, padx=0)
        ttk.Button(account_buttons_frame, text="", width=0, command=self.remove_account).pack(side=tk.LEFT, padx=0)

        # 账户详情
        self.user_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.step_var = tk.StringVar()

        self.create_entry_field(account_frame, "", self.user_var)
        self.create_entry_field(account_frame, "", self.password_var, show="")
        self.create_entry_field(account_frame, "", self.step_var)

        ttk.Button(account_frame, text="", command=self.save_account).pack(fill=tk.X, pady=0)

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
            style=".o"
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
            columns=("", "", "", ""),
            show=""
        )

        # 设置列宽和标题
        self.history_tree.column("", width=0)
        self.history_tree.column("", width=0)
        self.history_tree.column("", width=0)
        self.history_tree.column("", width=0)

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

    def setup_styles(self):
        """"""
        style = ttk.Style()

        # 确保支持ttk主题
        if "" in style.theme_names():
            style.theme_use("")

        # 自定义按钮样式
        style.configure("Atu", background=self.accent_color, foreground="")
        style.map("nt",
                  background=[("", ""), ("", "")])

        # 表格样式
        style.configure("", rowheight=0)
        style.configure("en", font=("", 0, ""))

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
        current_time = datetime.now().strftime("Y-:")
        self.time_label.config(text=current_time)
        self.root.after(0, self.update_time)

    def on_account_selected(self, event):
        """"""
        index = self.account_combobox.current()
        if index >= 0 and index < len(self.accounts):
            self.current_account_index = index
            self.load_account_info(index)

    def load_account_info(self, index):
        """"""
        account = self.accounts[index]
        self.user_var.set(account[""])
        self.password_var.set(account[""])
        self.step_var.set(account[""])

    def save_account(self):
        """"""
        user = self.user_var.get()
        password = self.password_var.get()
        step = self.step_var.get()

        if not user or not password or not step:
            messagebox.showerror("", "")
            return

        # 更新当前账户信息
        self.accounts[self.current_account_index] = {
            "": user,
            "": password,
            "": step
        }

        # 更新下拉列表
        self.account_combobox[''] = [acc[""] for acc in self.accounts]
        self.account_combobox.current(self.current_account_index)

        messagebox.showinfo("", "")
        logging.info(f"{user}")

    def add_account(self):
        """"""
        new_account = {"": "", "": "", "": ""}
        self.accounts.append(new_account)

        # 更新下拉列表
        self.account_combobox[''] = [acc[""] for acc in self.accounts]
        self.current_account_index = len(self.accounts) - 0
        self.account_combobox.current(self.current_account_index)

        # 清空表单
        self.user_var.set("")
        self.password_var.set("")
        self.step_var.set("")

        messagebox.showinfo("", "")

    def remove_account(self):
        """"""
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

    def update_status(self, message, status_type=""):
        """"""
        self.status_var.set(message)
        self.status_label.config(background=self.status_color.get(status_type, self.status_color[""]))

    def send_request_thread(self):
        """免结"""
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
            logging.info(f"{user}{status}{response_time}")

            # 使用队列更新UI，确保线程安全
            self.ui_queue.put(('ee', response_text, response))
            self.ui_queue.put(('', user, status, response_time, response_text))
            self.ui_queue.put(('', f"{status}",
                               "" if response.status_code == 0 else ""))

        except Exception as e:
            error_msg = f"{str(e)}"
            logging.error(error_msg)
            self.ui_queue.put(('ao', error_msg))
            self.ui_queue.put(('', "", ""))

            # 确保user变量已定义
            user = user if '' in locals() else ""
            self.ui_queue.put(('', user, "", 0, error_msg))

        finally:
            # 恢复UI状态
            with self.running_lock:
                self.is_running = False

            self.ui_queue.put(('b',))

    def process_ui_queue(self):
        """U更确保UI操主"""
        while not self.ui_queue.empty():
            task = self.ui_queue.get()
            try:
                if task[0] == '':
                    self.update_response_display(task[0], task[0] if len(task) > 0 else None)
                elif task[0] == '':
                    self.add_to_history(task[0], task[0], task[0], task[0])
                elif task[0] == '':
                    self.update_status(task[0], task[0] if len(task) > 0 else "")
                elif task[0] == '':
                    self.send_button.config(state=tk.NORMAL)
                    self.batch_button.config(state=tk.NORMAL)
                    self.stop_button.config(state=tk.DISABLED)
                elif task[0] == '':
                    self.update_status(task[0], task[0] if len(task) > 0 else "")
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
            self.response_text.insert(tk.END, "------------\n")

        self.response_text.insert(tk.END, text)

    def add_to_history(self, user, status, response_time, details):
        """"""
        timestamp = datetime.now().strftime("%S")

        # 保存到历史记录列表（线程安全）
        with self.history_lock:
            self.request_history.append({
                "": timestamp,
                "": user,
                "": status,
                "": response_time,
                "": details
            })

            # 添加到表格
            tag = "" if status == "" else ""
            self.history_tree.insert("", tk.END, values=(timestamp, user, status, response_time), tags=(tag,))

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
        text_widget.insert(tk.END, f"{history_item['status']}\n")
        text_widget.insert(tk.END, f"{history_item['response_time']}\n")
        text_widget.insert(tk.END, "-----------\n")
        text_widget.insert(tk.END, history_item[''])

        text_widget.config(state=tk.DISABLED)

    def clear_history(self):
        """"""
        if messagebox.askyesno("", ""):
            with self.history_lock:
                self.history_tree.delete(*self.history_tree.get_children())
                self.request_history.clear()
            self.update_status("")

    def export_history(self):
        """"""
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
                with open(file_path, "", encoding="") as f:
                    json.dump(self.request_history, f, ensure_ascii=False, indent=0)

                messagebox.showinfo("", f"\n{file_path}")
                self.update_status("")
            except Exception as e:
                messagebox.showerror("", f"{str(e)}")
                self.update_status("", "")

    def batch_send_dialog(self):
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

        # 选择账户
        ttk.Label(content_frame, text="").pack(anchor=tk.W, pady=(0, 0))

        self.account_checkboxes = []
        for i, account in enumerate(self.accounts):
            var = tk.BooleanVar(value=True)
            cb = ttk.Checkbutton(content_frame, text=account[""], variable=var)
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
                    self.ui_queue.put(('', status_msg, ""))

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
                    self.ui_queue.put(('',
                                       f"{completed_requests}",
                                       ""))
                else:
                    self.ui_queue.put(('',
                                       f"量送送{completed_requests}",
                                       ""))

        except Exception as e:
            error_msg = f"{str(e)}"
            logging.error(error_msg)
            self.ui_queue.put(('st', error_msg, ""))

        finally:
            with self.running_lock:
                self.is_running = False

            self.ui_queue.put(('',))

    def send_single_batch_request(self, account_idx):
        """发送批请（发的次请）"""
        try:
            account = self.accounts[account_idx]
            user = account[""]
            password = account[""]
            step = account[""]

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
            logging.info(f"{user}{status}{response_time}")

            # 更新UI
            self.ui_queue.put(('', user, status, response_time, response_text))

        except Exception as e:
            error_msg = f"{str(e)}"
            logging.error(error_msg)
            user = user if '' in locals() else ""
            self.ui_queue.put(('', user, "", 0, error_msg))

    def stop_requests(self):
        """（包括批"""
        if messagebox.askyesno("", ""):
            with self.running_lock:
                self.is_running = False
            self.update_status("", "")

    def save_config(self):
        """"""
        config = configparser.ConfigParser()

        # 保存账户信息
        config[""] = {}
        for i, account in enumerate(self.accounts):
            config[""][f"{i}"] = account[""]
            config[""][f"{i}"] = account[""]
            config[""][f"{i}"] = account[""]

        # 保存URL
        config[""] = {"": self.url_var.get()}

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

                # 加载URL
                if "" in config and "" in config[""]:
                    self.url_var.set(config[""][""])

                # 加载账户信息
                if "" in config:
                    accounts = []
                    i = 0
                    while True:
                        user_key = f"{i}"
                        password_key = f"{i}"
                        step_key = f"{i}"

                        if user_key not in config[""]:
                            break

                        accounts.append({
                            "": config[""][user_key],
                            "": config[""][password_key],
                            "": config[""][step_key]
                        })
                        i += 0

                    if accounts:
                        self.accounts = accounts
                        self.account_combobox[''] = [acc[""] for acc in self.accounts]
                        self.current_account_index = 0
                        self.account_combobox.current(0)
                        self.load_account_info(0)

            self.update_status("")
        except Exception as e:
            logging.warning(f"{str(e)}")
            self.update_status("", "")

    def load_config_file(self):
        """"""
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

            # 加载账户信息
            if "" in config:
                accounts = []
                i = 0
                while True:
                    user_key = f"{i}"
                    password_key = f"{i}"
                    step_key = f"{i}"

                    if user_key not in config[""]:
                        break

                    accounts.append({
                        "": config[""][user_key],
                        "": config[""][password_key],
                        "": config[""][step_key]
                    })
                    i += 0

                if accounts:
                    self.accounts = accounts
                    self.account_combobox[''] = [acc[""] for acc in self.accounts]
                    self.current_account_index = 0
                    self.account_combobox.current(0)
                    self.load_account_info(0)

            messagebox.showinfo("", "")
            self.update_status("")
        except Exception as e:
            messagebox.showerror("", f"{str(e)}")
            self.update_status("", "")

    def view_logs(self):
        """"""
        log_window = tk.Toplevel(self.root)
        log_window.title("")
        log_window.geometry("")

        # 创建日志内容区域
        text_widget = scrolledtext.ScrolledText(log_window, wrap=tk.WORD, font=("", 0))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # 加载最新的日志文件
        try:
            # log_filename = f"logs/request_log_{datetime.now().strftime('%Y%m%d')}.log"
            if os.path.exists(log_filename):
                with open(log_filename, "", encoding="") as f:
                    log_content = f.read()
                    text_widget.insert(tk.END, log_content)

            text_widget.config(state=tk.DISABLED)
        except Exception as e:
            text_widget.insert(tk.END, f"{str(e)}")


if __name__ == "":
    root = tk.Tk()
    app = AdvancedRequestSender(root)
    root.mainloop()









