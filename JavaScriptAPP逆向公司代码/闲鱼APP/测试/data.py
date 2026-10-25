import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox, Menu
import random
import string
import re
import base64
from selenium import webdriver
import zlib
import json

# 自定义Tkinter样式（高级版）
def setup_style():
    style = ttk.Style()
    # 主色调：深蓝+浅灰（专业高级感）
    style.theme_use("clam")  # 切换主题以支持更多样式自定义
    
    # 框架/标签基础样式
    style.configure("Main.TFrame", background="#f8f9fa")
    style.configure("Side.TFrame", background="#165DFF")  # 侧边栏纯蓝色
    style.configure("Title.TLabel", background="#165DFF", foreground="white", font=("微软雅黑", 12, "bold"), padding=10)
    style.configure("Label.TLabel", background="#165DFF", foreground="white", font=("微软雅黑", 10))
    style.configure("Check.TCheckbutton", background="#165DFF", foreground="white", font=("微软雅黑", 10))
    style.configure("Radio.TRadiobutton", background="#165DFF", foreground="white", font=("微软雅黑", 10))
    
    # 按钮样式（渐变+圆角）
    style.configure("Primary.TButton", 
                    font=("微软雅黑", 10, "bold"), 
                    padding=8, 
                    background="#165DFF", 
                    foreground="white",
                    borderwidth=0,
                    relief="flat")
    style.map("Primary.TButton",
              background=[("active", "#0E42CC"), ("pressed", "#0A3191")],
              foreground=[("active", "white"), ("pressed", "white")])
    
    style.configure("Accent.TButton",
                    font=("微软雅黑", 10, "bold"),
                    padding=8,
                    background="#FF7D00",
                    foreground="white",
                    borderwidth=0,
                    relief="flat")
    style.map("Accent.TButton",
              background=[("active", "#E06B00"), ("pressed", "#B35500")],
              foreground=[("active", "white"), ("pressed", "white")])
    
    # 标签页样式
    style.configure("Notebook.TNotebook", background="#f8f9fa", borderwidth=0)
    style.configure("Notebook.TNotebook.Tab",
                    font=("微软雅黑", 10, "bold"),
                    padding=[15, 8],
                    background="#e9ecef",
                    foreground="#495057")
    style.map("Notebook.TNotebook.Tab",
              background=[("selected", "#165DFF"), ("active", "#dee2e6")],
              foreground=[("selected", "white"), ("active", "#212529")])


class JSObfuscatorTool:
    def __init__(self, root):
        self.root = root
        self.root.title("JS高级混淆工具 | 终极版")
        self.root.geometry("1400x900")
        self.root.resizable(True, True)
        self.root.configure(background="#f8f9fa")

        # 初始化混淆配置（包含所有主流混淆方式）
        self.obfuscation_level = tk.StringVar(value="medium")
        self.var_rename_mode = tk.StringVar(value="哈希式变量名")
        
        # 基础混淆
        self.enable_dispatcher = tk.BooleanVar(value=True)
        self.enable_deadcode = tk.BooleanVar(value=True)  # 默认开启死代码
        self.enable_string_encrypt = tk.BooleanVar(value=True)
        self.enable_number_split = tk.BooleanVar(value=True)
        self.enable_var_rename = tk.BooleanVar(value=True)
        self.enable_opaque_predicates = tk.BooleanVar(value=True)
        self.enable_binarytofun = tk.BooleanVar(value=True)
        self.enable_exptofun = tk.BooleanVar(value=True)
        self.enable_varcomma = tk.BooleanVar(value=True)  # 默认开启逗号表达式
        self.enable_control_flow = tk.BooleanVar(value=True)
        self.enable_string_split = tk.BooleanVar(value=True)
        self.enable_code_en = tk.BooleanVar(value=True)  # 默认开启eval加密
        self.enable_ascii = tk.BooleanVar(value=True)
        self.enable_insert_abnormal = tk.BooleanVar(value=True)  # 默认开启异常字符
        self.enable_vmp = tk.BooleanVar(value=True)  # 默认开启VM保护
        self.enable_ob = tk.BooleanVar(value=True)
        
        # 新增主流混淆方式
        self.enable_code_compress = tk.BooleanVar(value=True)  # 代码压缩
        self.enable_hex_number = tk.BooleanVar(value=True)  # 数字转十六进制
        self.enable_unicode_encode = tk.BooleanVar(value=True)  # Unicode编码
        self.enable_self_exec_func = tk.BooleanVar(value=True)  # 自执行函数
        self.enable_loop_unroll = tk.BooleanVar(value=True)  # 循环展开
        self.enable_condition_obf = tk.BooleanVar(value=True)  # 条件语句混淆
        self.enable_arg_obf = tk.BooleanVar(value=True)  # 函数参数混淆
        self.enable_exception_obf = tk.BooleanVar(value=True)  # 异常捕获混淆
        self.enable_timer_obf = tk.BooleanVar(value=True)  # 定时器混淆
        self.enable_array_string = tk.BooleanVar(value=True)  # 数组乱序字符串
        self.enable_logic_obf = tk.BooleanVar(value=True)  # 逻辑运算符混淆
        self.enable_garbage_code = tk.BooleanVar(value=True)  # 大量垃圾代码
        self.enable_var_hoist = tk.BooleanVar(value=True)  # 变量提升混淆
        self.enable_base64_string = tk.BooleanVar(value=True)  # Base64字符串加密

        # 创建UI
        setup_style()
        self._create_menu()
        self._create_main_layout()

    def _create_menu(self):
        """创建顶部菜单（精简+高级样式）"""
        menu_bar = Menu(self.root, bg="#f8f9fa", fg="#212529", font=("微软雅黑", 10))
        self.root.config(menu=menu_bar)

        # 文件菜单
        file_menu = Menu(menu_bar, tearoff=0, bg="#ffffff", fg="#212529", font=("微软雅黑", 10))
        file_menu.add_command(label="打开JS文件", command=self._load_js_file)
        file_menu.add_command(label="保存混淆结果", command=self._save_obfuscated_js)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        menu_bar.add_cascade(label="文件", menu=file_menu)

        # 工具菜单
        tool_menu = Menu(menu_bar, tearoff=0, bg="#ffffff", fg="#212529", font=("微软雅黑", 10))
        tool_menu.add_command(label="混淆配置", command=self._show_config_dialog)
        tool_menu.add_separator()
        tool_menu.add_command(label="关于", command=self._show_about)
        menu_bar.add_cascade(label="工具", menu=tool_menu)

    def _create_main_layout(self):
        """创建主布局（分栏+高级层级）"""
        # 主容器（带阴影边框）
        main_container = ttk.Frame(self.root, style="Main.TFrame", padding=0)
        main_container.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # 左侧侧边栏（纯蓝色）
        sidebar_frame = ttk.Frame(main_container, style="Side.TFrame", width=260)
        sidebar_frame.pack(side=tk.LEFT, fill=tk.Y, padx=0, pady=0)

        # 侧边栏标题
        ttk.Label(sidebar_frame, text="JS混淆工具 | 终极版", style="Title.TLabel").pack(fill=tk.X, pady=(0, 15))

        # 混淆级别（侧边栏内容）
        ttk.Label(sidebar_frame, text="混淆级别", style="Label.TLabel").pack(anchor=tk.W, padx=20, pady=(0, 5))
        level_frame = ttk.Frame(sidebar_frame, style="Side.TFrame")
        level_frame.pack(anchor=tk.W, padx=20, pady=(0, 15))
        ttk.Radiobutton(level_frame, text="低", variable=self.obfuscation_level, value="low", style="Radio.TRadiobutton").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(level_frame, text="中", variable=self.obfuscation_level, value="medium", style="Radio.TRadiobutton").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(level_frame, text="高", variable=self.obfuscation_level, value="high", style="Radio.TRadiobutton").pack(side=tk.LEFT, padx=5)

        # 核心功能开关（侧边栏）
        ttk.Label(sidebar_frame, text="核心保护", style="Label.TLabel").pack(anchor=tk.W, padx=20, pady=(0, 5))
        func_frame = ttk.Frame(sidebar_frame, style="Side.TFrame")
        func_frame.pack(anchor=tk.W, padx=20, pady=(0, 15))
        ttk.Checkbutton(func_frame, text="VM整体保护", variable=self.enable_vmp, style="Check.TCheckbutton").pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(func_frame, text="字符串加密", variable=self.enable_string_encrypt, style="Check.TCheckbutton").pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(func_frame, text="变量名混淆", variable=self.enable_var_rename, style="Check.TCheckbutton").pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(func_frame, text="控制流平坦化", variable=self.enable_control_flow, style="Check.TCheckbutton").pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(func_frame, text="垃圾代码注入", variable=self.enable_garbage_code, style="Check.TCheckbutton").pack(anchor=tk.W, pady=2)

        # 操作按钮组（侧边栏底部）
        btn_container = ttk.Frame(sidebar_frame, style="Side.TFrame", padding=20)
        btn_container.pack(fill=tk.X, side=tk.BOTTOM)
        ttk.Button(btn_container, text="加载JS文件", command=self._load_js_file, style="Primary.TButton").pack(fill=tk.X, pady=4)
        ttk.Button(btn_container, text="高级配置", command=self._show_config_dialog, style="Primary.TButton").pack(fill=tk.X, pady=4)
        ttk.Button(btn_container, text="执行混淆", command=self._obfuscate_js, style="Accent.TButton").pack(fill=tk.X, pady=4)
        ttk.Button(btn_container, text="清空内容", command=self._clear_all, style="Primary.TButton").pack(fill=tk.X, pady=4)
        ttk.Button(btn_container, text="保存结果", command=self._save_obfuscated_js, style="Primary.TButton").pack(fill=tk.X, pady=4)

        # 右侧编辑区域（带标签页+阴影）
        edit_container = ttk.Frame(main_container, style="Main.TFrame", padding=20)
        edit_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # 标签页（高级样式）
        edit_notebook = ttk.Notebook(edit_container, style="Notebook.TNotebook")
        edit_notebook.pack(fill=tk.BOTH, expand=True, pady=10)

        # 原始JS标签页（带代码高亮底色）
        original_frame = ttk.Frame(edit_notebook)
        edit_notebook.add(original_frame, text="原始JS代码")
        self.original_text = scrolledtext.ScrolledText(
            original_frame, 
            wrap=tk.WORD, 
            font=("Consolas", 11), 
            bg="#ffffff", 
            fg="#212529",
            padx=15, 
            pady=15,
            insertbackground="#165DFF",
            selectbackground="#CCE5FF"
        )
        self.original_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 混淆后JS标签页
        obfuscated_frame = ttk.Frame(edit_notebook)
        edit_notebook.add(obfuscated_frame, text="混淆后JS代码")
        self.obfuscated_text = scrolledtext.ScrolledText(
            obfuscated_frame, 
            wrap=tk.WORD, 
            font=("Consolas", 11), 
            bg="#ffffff", 
            fg="#212529",
            padx=15, 
            pady=15,
            insertbackground="#165DFF",
            selectbackground="#CCE5FF"
        )
        self.obfuscated_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def _show_config_dialog(self):
        """显示高级配置弹窗（模态+高级样式）"""
        config_win = tk.Toplevel(self.root)
        config_win.title("高级混淆配置 | 全功能版")
        config_win.geometry("850x700")
        config_win.resizable(False, False)
        config_win.transient(self.root)
        config_win.configure(bg="#f8f9fa")

        # 标签页布局
        config_notebook = ttk.Notebook(config_win, style="Notebook.TNotebook", padding=20)
        config_notebook.pack(fill=tk.BOTH, expand=True)

        # 基础配置标签页
        basic_frame = ttk.Frame(config_notebook, style="Main.TFrame", padding=15)
        config_notebook.add(basic_frame, text="基础混淆")

        ttk.Label(basic_frame, text="变量重命名方式", font=("微软雅黑", 10, "bold"), background="#f8f9fa").grid(row=0, column=0, sticky=tk.W, padx=10, pady=15)
        rename_combo = ttk.Combobox(
            basic_frame, 
            textvariable=self.var_rename_mode, 
            values=["哈希式变量名", "混淆(OO0o形式)", "随机字符串", "短变量名"], 
            state="readonly",
            font=("微软雅黑", 10),
            width=20
        )
        rename_combo.grid(row=0, column=1, sticky=tk.W, padx=10, pady=15)

        # 基础配置选项
        basic_opts = [
            ("函数调度器", self.enable_dispatcher),
            ("死代码注入", self.enable_deadcode),
            ("字符串加密", self.enable_string_encrypt),
            ("数字拆分", self.enable_number_split),
            ("变量重命名", self.enable_var_rename),
            ("不透明谓词", self.enable_opaque_predicates),
            ("二元表达式函数化", self.enable_binarytofun),
            ("表达式包装", self.enable_exptofun),
            ("逗号表达式压缩", self.enable_varcomma),
            ("控制流平坦化", self.enable_control_flow),
            ("字符串拆分", self.enable_string_split),
            ("代码Eval化", self.enable_code_en),
            ("ASCII编码", self.enable_ascii),
            ("异常字符插入", self.enable_insert_abnormal),
            ("VM整体保护", self.enable_vmp),
            ("基础OB混淆", self.enable_ob)
        ]
        for i, (text, var) in enumerate(basic_opts):
            col = 0 if i < 8 else 1
            row = i if i < 8 else i - 8
            ttk.Checkbutton(
                basic_frame, 
                text=text, 
                variable=var,
                font=("微软雅黑", 9),
                background="#f8f9fa"
            ).grid(row=row+1, column=col, sticky=tk.W, padx=15, pady=6)

        # 高级混淆标签页
        advanced_frame = ttk.Frame(config_notebook, style="Main.TFrame", padding=15)
        config_notebook.add(advanced_frame, text="高级保护")

        # 高级混淆选项（市面主流全部集成）
        advanced_opts = [
            ("代码压缩(去空格注释)", self.enable_code_compress),
            ("数字转十六进制", self.enable_hex_number),
            ("Unicode字符串编码", self.enable_unicode_encode),
            ("自执行函数封装", self.enable_self_exec_func),
            ("循环展开混淆", self.enable_loop_unroll),
            ("条件语句混淆", self.enable_condition_obf),
            ("函数参数混淆", self.enable_arg_obf),
            ("异常捕获混淆", self.enable_exception_obf),
            ("定时器混淆封装", self.enable_timer_obf),
            ("数组乱序字符串", self.enable_array_string),
            ("逻辑运算符混淆", self.enable_logic_obf),
            ("大量垃圾代码注入", self.enable_garbage_code),
            ("变量提升混淆", self.enable_var_hoist),
            ("Base64字符串加密", self.enable_base64_string)
        ]
        for i, (text, var) in enumerate(advanced_opts):
            col = 0 if i < 7 else 1
            row = i if i < 7 else i - 7
            ttk.Checkbutton(
                advanced_frame, 
                text=text, 
                variable=var,
                font=("微软雅黑", 9),
                background="#f8f9fa"
            ).grid(row=row, column=col, sticky=tk.W, padx=15, pady=8)

        # 按钮区域
        btn_frame = ttk.Frame(config_win, background="#f8f9fa", padding=15)
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="重置为默认", command=self._reset_config, style="Primary.TButton").pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="关闭", command=config_win.destroy, style="Primary.TButton").pack(side=tk.RIGHT, padx=10)
        ttk.Button(btn_frame, text="确定", command=config_win.destroy, style="Accent.TButton").pack(side=tk.RIGHT, padx=10)

    def _reset_config(self):
        """重置配置为默认值（全功能开启）"""
        self.obfuscation_level.set("medium")
        self.var_rename_mode.set("哈希式变量名")
        
        # 基础配置
        self.enable_dispatcher.set(True)
        self.enable_deadcode.set(True)
        self.enable_string_encrypt.set(True)
        self.enable_number_split.set(True)
        self.enable_var_rename.set(True)
        self.enable_opaque_predicates.set(True)
        self.enable_binarytofun.set(True)
        self.enable_exptofun.set(True)
        self.enable_varcomma.set(True)
        self.enable_control_flow.set(True)
        self.enable_string_split.set(True)
        self.enable_code_en.set(True)
        self.enable_ascii.set(True)
        self.enable_insert_abnormal.set(True)
        self.enable_vmp.set(True)
        self.enable_ob.set(True)
        
        # 高级配置
        self.enable_code_compress.set(True)
        self.enable_hex_number.set(True)
        self.enable_unicode_encode.set(True)
        self.enable_self_exec_func.set(True)
        self.enable_loop_unroll.set(True)
        self.enable_condition_obf.set(True)
        self.enable_arg_obf.set(True)
        self.enable_exception_obf.set(True)
        self.enable_timer_obf.set(True)
        self.enable_array_string.set(True)
        self.enable_logic_obf.set(True)
        self.enable_garbage_code.set(True)
        self.enable_var_hoist.set(True)
        self.enable_base64_string.set(True)

    def _show_about(self):
        """显示关于窗口（高级样式）"""
        about_win = tk.Toplevel(self.root)
        about_win.title("关于JS高级混淆工具")
        about_win.geometry("500x300")
        about_win.resizable(False, False)
        about_win.transient(self.root)
        about_win.configure(bg="#f8f9fa")

        ttk.Label(
            about_win, 
            text="JS高级混淆工具 | 终极版", 
            font=("微软雅黑", 18, "bold"), 
            foreground="#165DFF",
            background="#f8f9fa"
        ).pack(pady=30)
        ttk.Label(
            about_win, 
            text="集成18种主流混淆算法，全方位保护JS代码安全", 
            font=("微软雅黑", 11),
            background="#f8f9fa"
        ).pack(pady=8)
        ttk.Label(
            about_win, 
            text="包含：死代码、垃圾代码、VM保护、控制流平坦化、Unicode编码等", 
            font=("微软雅黑", 10),
            background="#f8f9fa"
        ).pack(pady=5)
        ttk.Label(
            about_win, 
            text="© 2025 JS混淆工具 终极版", 
            font=("微软雅黑", 10, "italic"),
            background="#f8f9fa"
        ).pack(pady=20)
        ttk.Button(
            about_win, 
            text="关闭", 
            command=about_win.destroy, 
            style="Primary.TButton",
            width=10
        ).pack(pady=10)

    def _load_js_file(self):
        """加载JS文件"""
        file_path = filedialog.askopenfilename(
            filetypes=[("JS文件", "*.js"), ("所有文件", "*.*")],
            title="选择要混淆的JS文件"
        )
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    js_code = f.read()
                    self.original_text.delete(1.0, tk.END)
                    self.original_text.insert(tk.END, js_code)
            except Exception as e:
                messagebox.showerror("错误", f"加载文件失败：{str(e)}")

    def _save_obfuscated_js(self):
        """保存混淆后的JS"""
        obfuscated_code = self.obfuscated_text.get(1.0, tk.END)
        if not obfuscated_code.strip():
            messagebox.showwarning("警告", "没有可保存的混淆代码")
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".js",
            filetypes=[("JS文件", "*.js"), ("所有文件", "*.*")],
            title="保存混淆后的JS文件"
        )
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(obfuscated_code)
                messagebox.showinfo("成功", "混淆代码已保存")
            except Exception as e:
                messagebox.showerror("错误", f"保存文件失败：{str(e)}")

    def _clear_all(self):
        """清空所有内容"""
        self.original_text.delete(1.0, tk.END)
        self.obfuscated_text.delete(1.0, tk.END)

    # ---------------------- 核心混淆算法（增强版） ----------------------
    def _generate_random_name(self, mode=None):
        """生成随机变量名（多种模式）"""
        mode = mode or self.var_rename_mode.get()
        if mode == "哈希式变量名":
            hex_chars = "0123456789abcdef"
            return "_0x" + ''.join(random.choice(hex_chars) for _ in range(8))  # 加长到8位
        elif mode == "混淆(OO0o形式)":
            chars = "Oo0l1I"  # 更易混淆的字符
            length = random.randint(6, 10)
            return ''.join(random.choice(chars) for _ in range(length))
        elif mode == "短变量名":
            return self._generate_random_name_short()
        else:
            prefix = random.choice(string.ascii_lowercase + '_$')
            chars = string.ascii_letters + string.digits + "_$"
            length = random.randint(8, 15)
            return prefix + ''.join(random.choice(chars) for _ in range(length-1))

    def _generate_random_name_short(self):
        """生成短变量名"""
        chars = string.ascii_lowercase + '_'
        length = random.randint(1, 3)
        return ''.join(random.choice(chars) for _ in range(length))

    # 1. 增强版死代码注入
    def _deadcode_inject(self, js_code):
        """注入多种类型的死代码"""
        if not self.enable_deadcode.get() or not js_code:
            return js_code
        
        # 多种死代码模板（市面主流）
        dead_code_templates = [
            # 基础死代码
            "var {0} = Math.random() * {1}; if ({0} > 9999) {{ console.log({0}); }}",
            "function {0}() {{ var a={1},b={2}; return a+b; }} {0}();",
            "for (var {0}=0;{0}<{1};{0}++) {{ if ({0} < 0) {{ break; }} }}",
            "try {{ var {0} = JSON.parse('{1}'); }} catch(e) {{}}",
            "var {0} = new Array({1}).fill({2}); if ({0}.length < 0) {{ alert({0}); }}",
            # 复杂死代码
            "function {0}(x) {{ return x.toString(16); }} if ({0}({1}) === 'zz') {{ console.log('dead'); }}",
            "var {0} = {{a:{1},b:{2}}}; if ({0}.a > {0}.b * 100) {{ delete {0}; }}",
            "while (false) {{ var {0} = {1}; break; }}"
        ]
        
        dead_codes = []
        dead_code_count = 3 if self.obfuscation_level.get() == "low" else 6 if self.obfuscation_level.get() == "medium" else 10
        
        for _ in range(dead_code_count):
            var_name = self._generate_random_name()
            num1 = random.randint(100, 9999)
            num2 = random.randint(1, 99)
            json_str = json.dumps({"d": random.randint(1, 999)})
            template = random.choice(dead_code_templates)
            
            if 'JSON.parse' in template:
                dead_code = template.format(var_name, json_str)
            else:
                dead_code = template.format(var_name, num1, num2)
            
            dead_codes.append("    " + dead_code + ";")
        
        # 插入到函数开头和结尾
        func_pattern = r'(function\s+.*?\{)([\s\S]*?)(\})'
        def insert_deadcode(match):
            func_head = match.group(1)
            body = match.group(2)
            func_foot = match.group(3)
            dead_code = '\n'.join(dead_codes[:len(dead_codes)//2]) + '\n'
            return func_head + dead_code + body + '\n' + '\n'.join(dead_codes[len(dead_codes)//2:]) + '\n' + func_foot
        
        result = re.sub(func_pattern, insert_deadcode, js_code, flags=re.DOTALL)
        # 在全局也添加死代码
        return '\n'.join(dead_codes[:2]) + '\n\n' + result

    # 2. 大量垃圾代码生成
    def _generate_garbage_code(self, js_code):
        """生成大量无意义但合法的垃圾代码"""
        if not self.enable_garbage_code.get() or not js_code:
            return js_code
        
        garbage_count = 10 if self.obfuscation_level.get() == "low" else 20 if self.obfuscation_level.get() == "medium" else 35
        
        # 垃圾代码模板
        garbage_templates = [
            "var {0} = {1};",
            "function {0}() {{ return {1}; }}",
            "var {0} = [{1},{2},{3}];",
            "var {0} = '{1}';",
            "var {0} = {1} + {2} * {3};",
            "if ({1}) {{ var {0} = true; }}",
            "for (var {0}=0;{0}<{1};{0}++) {{}}",
            "var {0} = function(x) {{ return x; }};",
            "var {0} = new Date({1});",
            "var {0} = Math.sin({1}) + Math.cos({2});"
        ]
        
        garbage_codes = []
        for _ in range(garbage_count):
            var_name = self._generate_random_name()
            num1 = random.randint(1, 9999)
            num2 = random.randint(1, 999)
            num3 = random.randint(1, 99)
            str_val = ''.join(random.choice(string.ascii_letters) for _ in range(random.randint(3, 10)))
            template = random.choice(garbage_templates)
            
            if '{1}' in template and '{2}' in template and '{3}' in template:
                garbage = template.format(var_name, num1, num2, num3)
            elif '{1}' in template and '{2}' in template:
                garbage = template.format(var_name, num1, num2)
            elif "'{1}'" in template:
                garbage = template.format(var_name, str_val)
            else:
                garbage = template.format(var_name, num1)
            
            garbage_codes.append(garbage)
        
        # 随机插入垃圾代码
        lines = js_code.split('\n')
        insert_positions = random.sample(range(len(lines)), min(len(lines), garbage_count//2))
        
        for pos in insert_positions:
            garbage_line = random.choice(garbage_codes)
            lines.insert(pos, "    " + garbage_line)
        
        # 在开头和结尾添加大量垃圾代码
        header_garbage = '\n'.join(garbage_codes[:garbage_count//3])
        footer_garbage = '\n'.join(garbage_codes[garbage_count//3:])
        
        return header_garbage + '\n\n' + '\n'.join(lines) + '\n\n' + footer_garbage

    # 3. 代码压缩（去空格、注释）
    def _compress_code(self, js_code):
        """压缩代码，去除空格、注释"""
        if not self.enable_code_compress.get() or not js_code:
            return js_code
        
        # 移除单行注释
        js_code = re.sub(r'//.*?$', '', js_code, flags=re.MULTILINE)
        # 移除非闭合的多行注释
        js_code = re.sub(r'/\*.*?\*/', '', js_code, flags=re.DOTALL)
        # 移除多余空格和换行
        js_code = re.sub(r'\s+', ' ', js_code)
        # 移除行尾分号后的空格
        js_code = re.sub(r';\s+', ';', js_code)
        # 移除括号周围的空格
        js_code = re.sub(r'\s*([\{\}\(\)\[\]\,\;])\s*', r'\1', js_code)
        
        return js_code

    # 4. 数字转十六进制
    def _hex_number(self, js_code):
        """将数字转换为十六进制"""
        if not self.enable_hex_number.get() or not js_code:
            return js_code
        
        num_pattern = r'\b([1-9]\d*)\b'
        def to_hex(match):
            num = int(match.group(1))
            if num < 10:  # 小数字不转换
                return match.group(0)
            return "0x" + hex(num)[2:]
        
        return re.sub(num_pattern, to_hex, js_code)

    # 5. Unicode编码字符串
    def _unicode_encode(self, js_code):
        """将字符串转换为Unicode编码"""
        if not self.enable_unicode_encode.get() or not js_code:
            return js_code
        
        str_pattern = r'"([^"\\]*(?:\\.[^"\\]*)*)"|\'([^\'\\]*(?:\\.[^\'\\]*)*)\''
        def to_unicode(match):
            s = match.group(1) or match.group(2) or ""
            if len(s) < 2:
                return match.group(0)
            # 随机选择部分字符转Unicode
            unicode_chars = []
            for c in s:
                if random.random() > 0.3:  # 70%的字符转Unicode
                    unicode_chars.append(f"\\u{ord(c):04x}")
                else:
                    unicode_chars.append(c)
            unicode_str = ''.join(unicode_chars)
            return f"'{unicode_str}'" if match.group(2) else f'"{unicode_str}"'
        
        return re.sub(str_pattern, to_unicode, js_code)

    # 6. 自执行函数封装
    def _self_exec_func(self, js_code):
        """将代码封装到自执行函数中"""
        if not self.enable_self_exec_func.get() or not js_code:
            return js_code
        
        func_name = self._generate_random_name()
        # 多层自执行函数嵌套
        wrapper = f"""
(function {func_name}() {{
    {js_code}
}})();

// 多层嵌套保护
(function() {{
    (function() {{
        var {self._generate_random_name()} = {func_name};
    }})();
}})();
"""
        return wrapper

    # 7. 循环展开
    def _loop_unroll(self, js_code):
        """循环展开混淆"""
        if not self.enable_loop_unroll.get() or not js_code:
            return js_code
        
        # 匹配for循环
        loop_pattern = r'for\s*\(\s*var\s+(\w+)\s*=\s*(\d+)\s*;\s*\1\s*<\s*(\d+)\s*;\s*\1\+\+\s*\)\s*\{\s*([^}]+)\s*\}'
        def unroll_loop(match):
            var_name = match.group(1)
            start = int(match.group(2))
            end = int(match.group(3))
            body = match.group(4).strip()
            
            if end - start > 10 or end - start < 2:  # 只展开小循环
                return match.group(0)
            
            # 展开循环
            unrolled = []
            for i in range(start, end):
                replaced_body = body.replace(var_name, str(i))
                unrolled.append(replaced_body)
            
            return '\n    '.join(unrolled) + ';'
        
        return re.sub(loop_pattern, unroll_loop, js_code, flags=re.DOTALL)

    # 8. 条件语句混淆
    def _condition_obf(self, js_code):
        """条件语句混淆（把简单判断改成复杂逻辑）"""
        if not self.enable_condition_obf.get() or not js_code:
            return js_code
        
        # 匹配if条件
        cond_pattern = r'if\s*\(\s*([^)]+)\s*\)'
        logic_ops = ['&&', '||', '^', '==', '!=', '>=', '<=']
        
        def obfuscate_cond(match):
            cond = match.group(1)
            if any(op in cond for op in logic_ops) and len(cond) < 50:
                # 添加无意义的逻辑运算
                fake_conds = [
                    f"({cond}) && (1+1===2)",
                    f"({cond}) || (0>1)",
                    f"!(!({cond}))",
                    f"({cond}) ^ (false)",
                    f"Boolean({cond})"
                ]
                return f"if ({random.choice(fake_conds)})"
            return match.group(0)
        
        return re.sub(cond_pattern, obfuscate_cond, js_code)

    # 9. 函数参数混淆
    def _arg_obf(self, js_code):
        """函数参数混淆"""
        if not self.enable_arg_obf.get() or not js_code:
            return js_code
        
        # 匹配函数定义
        func_pattern = r'function\s+(\w+)?\s*\(([^)]*)\)\s*\{([\s\S]*?)\}'
        def obfuscate_args(match):
            func_name = match.group(1) or ''
            args = match.group(2).strip()
            body = match.group(3)
            
            if not args:
                return match.group(0)
            
            # 拆分参数
            arg_list = [a.strip() for a in args.split(',') if a.strip()]
            if not arg_list:
                return match.group(0)
            
            # 生成新参数名
            new_args = [self._generate_random_name() for _ in arg_list]
            arg_map = dict(zip(arg_list, new_args))
            
            # 替换函数体中的参数
            new_body = body
            for old, new in arg_map.items():
                new_body = re.sub(r'(?<![\w$.])' + re.escape(old) + r'(?![\w$.])', new, new_body)
            
            # 重构函数
            new_arg_str = ', '.join(new_args)
            if func_name:
                return f"function {func_name}({new_arg_str}) {{{new_body}}}"
            else:
                return f"function({new_arg_str}) {{{new_body}}}"
        
        return re.sub(func_pattern, obfuscate_args, js_code, flags=re.DOTALL)

    # 10. 异常捕获混淆
    def _exception_obf(self, js_code):
        """添加异常捕获混淆"""
        if not self.enable_exception_obf.get() or not js_code:
            return js_code
        
        # 在函数中添加try-catch
        func_pattern = r'(function\s+.*?\{)([\s\S]*?)(\})'
        def add_try_catch(match):
            func_head = match.group(1)
            body = match.group(2)
            func_foot = match.group(3)
            
            var_name = self._generate_random_name()
            try_catch = f"""
    try {{
{body}
    }} catch({var_name}) {{
        // 假的异常处理
        var {self._generate_random_name()} = {var_name}.toString();
    }}
"""
            return func_head + try_catch + func_foot
        
        return re.sub(func_pattern, add_try_catch, js_code, flags=re.DOTALL)

    # 11. 定时器混淆
    def _timer_obf(self, js_code):
        """定时器混淆封装"""
        if not self.enable_timer_obf.get() or not js_code:
            return js_code
        
        # 随机选择setTimeout或setInterval
        timer_type = random.choice(['setTimeout', 'setInterval'])
        delay = random.randint(0, 10)
        var_name = self._generate_random_name()
        
        # 封装到定时器中
        wrapper = f"""
var {var_name} = function() {{
    {js_code}
}};

// 定时器混淆执行
{timer_type}({var_name}, {delay});
// 冗余定时器
{timer_type}(function() {{ var {self._generate_random_name()} = true; }}, {delay + 100});
"""
        return wrapper

    # 12. 数组乱序字符串
    def _array_string(self, js_code):
        """将字符串拆分为数组乱序存储，运行时拼接"""
        if not self.enable_array_string.get() or not js_code:
            return js_code
        
        str_pattern = r'"([^"\\]{3,}(?:\\.[^"\\]*)*)"|\'([^\'\\]{3,}(?:\\.[^\'\\]*)*)\''
        def array_obf(match):
            s = match.group(1) or match.group(2) or ""
            if len(s) < 3:
                return match.group(0)
            
            # 拆分为字符数组
            chars = list(s)
            # 生成乱序索引
            indexes = list(range(len(chars)))
            random.shuffle(indexes)
            
            # 构建数组和索引
            array_name = self._generate_random_name()
            index_array_name = self._generate_random_name()
            
            # 重构字符串
            array_def = f"var {array_name} = ['{','.join(chars)}'];"
            index_def = f"var {index_array_name} = [{','.join(map(str, indexes))}];"
            rebuild = f"{array_name}[{index_array_name}[{0}]]".join([f"{index_array_name}[{i}]" for i in range(len(indexes))])
            
            return f"({array_def} {index_def} '{rebuild}')"
        
        return re.sub(str_pattern, array_obf, js_code)

    # 13. 逻辑运算符混淆
    def _logic_obf(self, js_code):
        """逻辑运算符混淆（把简单逻辑改成复杂表达式）"""
        if not self.enable_logic_obf.get() or not js_code:
            return js_code
        
        # 匹配逻辑判断
        logic_pattern = r'([a-zA-Z_$]\w*)\s*===\s*([a-zA-Z_$]\w*)'
        logic_replacements = [
            r'!(!(\1) || !(\2))',
            r'(\1 && \2) || (!\1 && !\2)',
            r'Boolean(\1) === Boolean(\2)',
            r'(\1 ^ \2) === false'
        ]
        
        def obfuscate_logic(match):
            return random.choice(logic_replacements).format(match.group(1), match.group(2))
        
        return re.sub(logic_pattern, obfuscate_logic, js_code)

    # 14. 变量提升混淆
    def _var_hoist(self, js_code):
        """变量提升混淆"""
        if not self.enable_var_hoist.get() or not js_code:
            return js_code
        
        # 提取所有变量声明
        var_pattern = r'var\s+([a-zA-Z_$]\w*)\s*='
        vars_found = re.findall(var_pattern, js_code)
        
        if vars_found:
            # 在函数开头声明变量（提升）
            func_pattern = r'(function\s+.*?\{)([\s\S]*?)(\})'
            def hoist_vars(match):
                func_head = match.group(1)
                body = match.group(2)
                func_foot = match.group(3)
                
                # 随机选择部分变量提前声明
                hoist_vars = random.sample(vars_found, min(len(vars_found), 5))
                hoist_decl = "    var " + ", ".join(hoist_vars) + ";\n"
                
                return func_head + hoist_decl + body + func_foot
            
            return re.sub(func_pattern, hoist_vars, js_code, flags=re.DOTALL)
        
        return js_code

    # 15. Base64字符串加密
    def _base64_string(self, js_code):
        """Base64加密字符串"""
        if not self.enable_base64_string.get() or not js_code:
            return js_code
        
        str_pattern = r'"([^"\\]{2,}(?:\\.[^"\\]*)*)"|\'([^\'\\]{2,}(?:\\.[^\'\\]*)*)\''
        def b64_encrypt(match):
            s = match.group(1) or match.group(2) or ""
            if len(s) < 2:
                return match.group(0)
            
            # Base64加密
            b64_encoded = base64.b64encode(s.encode('utf-8')).decode('utf-8')
            # 构建解密代码
            return f"atob('{b64_encoded}')"
        
        return re.sub(str_pattern, b64_encrypt, js_code)

    # 原有混淆函数保持不变（增强部分逻辑）
    def _encrypt_string(self, s):
        """增强版字符串加密"""
        if not s or not isinstance(s, str) or not self.enable_string_encrypt.get():
            return f"'{s}'" if s else "''"
        
        s_escaped = s.replace("'", "\\'").replace('"', '\\"')
        
        # 多重加密
        if self.enable_ascii.get() and len(s_escaped) > 0:
            ascii_codes = '+'.join([str(ord(c)) for c in s_escaped])
            result = f"String.fromCharCode({ascii_codes})"
        else:
            result = f"'{s_escaped}'"
        
        if self.enable_string_split.get() and len(s) > 3:
            split_pos = random.randint(1, len(s)-1)
            s1 = s[:split_pos].replace("'", "\\'").replace('"', '\\"')
            s2 = s[split_pos:].replace("'", "\\'").replace('"', '\\"')
            result = f"'{s1}' + '{s2}'"
        
        # 增加Base64加密选项
        if self.enable_base64_string.get() and random.random() > 0.5:
            b64 = base64.b64encode(s.encode('utf-8')).decode('utf-8')
            result = f"atob('{b64}')"
        
        return result

    def _rename_variables(self, js_code):
        """增强版变量重命名"""
        if not self.enable_var_rename.get() or not js_code:
            return js_code
        
        keywords = {
            "var", "let", "const", "function", "if", "else", "for", "while", "do", "return", 
            "true", "false", "null", "undefined", "this", "window", "document", "console",
            "Array", "Object", "String", "Number", "Boolean", "Function", "Date", "Math",
            "case", "switch", "break", "default", "try", "catch", "finally", "throw",
            "class", "extends", "super", "static", "import", "export", "from", "in", "of", "typeof",
            "instanceof", "new", "delete", "void", "with", "yield", "await", "async",
            "setTimeout", "setInterval", "atob", "btoa", "JSON", "parseInt", "parseFloat"
        }
        
        var_pattern = r'(?<![\w$.])([a-zA-Z_$][a-zA-Z0-9_$]*)(?![\w$.])'
        vars_found = set(re.findall(var_pattern, js_code)) - keywords
        var_map = {var: self._generate_random_name() for var in vars_found if var}
        
        # 按长度排序避免部分替换
        sorted_vars = sorted(var_map.items(), key=lambda x: len(x[0]), reverse=True)
        lines = js_code.split('\n')
        new_lines = []
        
        for line in lines:
            if not line.strip():
                new_lines.append(line)
                continue
            new_line = line
            for old, new in sorted_vars:
                if old and new:
                    new_line = re.sub(r'(?<![\w$.])' + re.escape(old) + r'(?![\w$.])', new, new_line)
            new_lines.append(new_line)
        
        return '\n'.join(new_lines)

    # 其他原有函数保持不变...
    def _number_split(self, js_code):
        if not self.enable_number_split.get() or not js_code:
            return js_code
        lines = js_code.split('\n')
        new_lines = []
        num_pattern = r'\b(\d+)\b'
        def split_num(match):
            num_str = match.group(1)
            if not num_str:
                return match.group(0)
            num = int(num_str)
            if num < 10:
                return match.group(0)
            a = random.randint(1, num-1)
            b = num - a
            return f"({a} + {b})"
        for line in lines:
            if not line.strip():
                new_lines.append(line)
                continue
            new_line = re.sub(num_pattern, split_num, line)
            new_lines.append(new_line)
        return '\n'.join(new_lines)

    def _opaque_predicates(self, js_code):
        if not self.enable_opaque_predicates.get() or not js_code:
            return js_code
        predicates = [
            "    if (1 + 1 === 2) {}",
            "    while (0) { break; }",
            "    for (; false;) {}",
            "    if (Math.PI > 3) {}",
            "    if ('a'.charCodeAt(0) === 97) {}"
        ]
        func_pattern = r'(function\s+.*?\{|\(\s*\)\s*=>\s*\{)(\n|)'
        def insert_predicate(match):
            func_head = match.group(1)
            newline = match.group(2) or '\n'
            return func_head + newline + random.choice(predicates) + newline
        return re.sub(func_pattern, insert_predicate, js_code, flags=re.DOTALL)

    def _binarytofun(self, js_code):
        if not self.enable_binarytofun.get() or not js_code:
            return js_code
        lines = js_code.split('\n')
        new_lines = []
        bin_pattern = r'(?<!function\s)(\w+)\s*([+\-*/])\s*(\w+)(?!\s*\{)'
        def to_fun(match):
            a = match.group(1)
            op = match.group(2)
            b = match.group(3)
            if not a or not b:
                return match.group(0)
            fun_name = self._generate_random_name()
            indent = re.match(r'^\s*', match.string[:match.start()]).group() if match.string[:match.start()] else ''
            fun_def = f"\n{indent}function {fun_name}(x, y) {{ return x {op} y; }}"
            return fun_def + f"\n{indent}{fun_name}({a}, {b})"
        for line in lines:
            if not line.strip():
                new_lines.append(line)
                continue
            new_line = re.sub(bin_pattern, to_fun, line)
            new_lines.append(new_line)
        return '\n'.join(new_lines)

    def _varcomma(self, js_code):
        if not self.enable_varcomma.get() or not js_code:
            return js_code
        var_pattern = r'^(\s*)var\s+(\w+)\s*=\s*(\w+);\s*\n\s*var\s+(\w+)\s*=\s*(\w+)'
        return re.sub(var_pattern, r'\1var \2 = \3, \4 = \5', js_code, flags=re.MULTILINE)

    def _control_flow_flattening(self, js_code):
        if not self.enable_control_flow.get() or not js_code:
            return js_code
        func_pattern = r'(function\s+(\w+)?\s*\(([^)]*)\)\s*\{|\(\s*\)\s*=>\s*\{)([\s\S]*?)(\})'
        def flatten_func(match):
            func_head = match.group(1)
            body = match.group(4).strip() if match.group(4) else ''
            func_foot = match.group(5) if match.group(5) else '}'
            if not body:
                return match.group(0)
            indent_match = re.match(r'^\s*', body)
            base_indent = indent_match.group() if indent_match else '    '
            statements = re.split(r';\s*\n', body)
            statements = [s.strip() for s in statements if s.strip()]
            if len(statements) < 2:
                return match.group(0)
            state_var = self._generate_random_name()
            flat_body = [
                f"{base_indent}var {state_var} = 0;",
                f"{base_indent}while (true) {{",
                f"{base_indent}    switch ({state_var}) {{"
            ]
            for i, stmt in enumerate(statements):
                flat_body.append(f"{base_indent}        case {i}:")
                flat_body.append(f"{base_indent}            {stmt};")
                if i < len(statements)-1:
                    flat_body.append(f"{base_indent}            {state_var} = {i+1};")
                else:
                    flat_body.append(f"{base_indent}            break;")
            flat_body.extend([
                f"{base_indent}        default: break;",
                f"{base_indent}    }}",
                f"{base_indent}    if ({state_var} >= {len(statements)}) break;",
                f"{base_indent}}}"
            ])
            return func_head + '\n' + '\n'.join(flat_body) + '\n' + func_foot
        return re.sub(func_pattern, flatten_func, js_code, flags=re.DOTALL)

    def _vm_protection(self, js_code):
        """增强版VM保护"""
        if not self.enable_vmp.get() or not js_code:
            return js_code
        try:
            lines = [line.strip() for line in js_code.split('\n') if line.strip() and not line.strip().startswith('//')]
            if not lines:
                return js_code
            
            main_func_name = self._generate_random_name()
            dispatch_var = self._generate_random_name()
            sub_func_prefix = self._generate_random_name()[:8]
            total_lines = len(lines)
            sub_func_count = max(3, min(10, total_lines // 4))  # 增加子函数数量
            lines_per_func = total_lines // sub_func_count
            sub_functions = []
            sub_func_names = []
            
            for i in range(sub_func_count):
                start_idx = i * lines_per_func
                end_idx = (i + 1) * lines_per_func if i < sub_func_count - 1 else total_lines
                func_lines = lines[start_idx:end_idx]
                sub_func_name = f"{sub_func_prefix}_{i}"
                sub_func_names.append(sub_func_name)
                func_body = '\n        '.join(func_lines) + ';' if func_lines else ''
                # 添加混淆代码到每个子函数
                func_body += f"\n        var {self._generate_random_name()} = Math.random();"
                sub_function = f"""
    function {sub_func_name}() {{
        {func_body}
    }}"""
                sub_functions.append(sub_function)
            
            # 乱序执行子函数
            random.shuffle(sub_func_names)
            
            main_function = f"""// 高级VM保护：多层封装+乱序执行
function {main_func_name}() {{
    // 子函数定义（混淆）
    {''.join(sub_functions)}
    
    // 复杂调度执行逻辑
    var {dispatch_var} = [{', '.join(sub_func_names)}];
    var {self._generate_random_name()} = {dispatch_var}.length;
    for (var i = 0; i < {self._generate_random_name()}; i++) {{
        var idx = i % {dispatch_var}.length;
        {dispatch_var}[idx]();
    }}
}}

// 多重自执行函数封装
(function() {{
    (function() {{
        {main_func_name}();
    }})();
}})();"""
            
            # 双重Base64编码
            encoded_main = base64.b64encode(main_function.encode('utf-8')).decode('utf-8')
            encoded_main = base64.b64encode(encoded_main.encode('utf-8')).decode('utf-8')
            
            final_code = f"""// 终极VM保护代码（双重Base64+解密执行）
var _vm_key = '{self._generate_random_name()[:10]}';
var _vm_decode = atob(atob('{encoded_main}'));
// 混淆执行
eval(_vm_decode.replace(_vm_key, ''));"""
            
            return final_code
        except Exception as e:
            messagebox.showwarning("提示", f"VM保护失败，跳过：{str(e)}")
            return js_code

    def _obfuscate_ob(self, js_code):
        """增强版OB混淆"""
        if not self.enable_ob.get() or not js_code:
            return js_code
        
        # 根据混淆级别生成不同数量的垃圾代码
        garbage_count = 8 if self.obfuscation_level.get() == "low" else 15 if self.obfuscation_level.get() == "medium" else 25
        garbage_code = []
        
        for _ in range(garbage_count):
            garbage_var = self._generate_random_name()
            garbage_val = random.choice([
                "Math.random() * 1e6",
                "new Date().getTime() % 1e4",
                "'abcdefg'.charAt(Math.floor(Math.random()*7))",
                "(1234 + 5678) * Math.PI",
                "JSON.stringify(Math.random())",
                "Array(10).fill(0).map(x=>x+1)"
            ])
            garbage_code.append(f"var {garbage_var} = {garbage_val};")
        
        # 添加混淆注释
        fake_comments = [
            "// Generated by obfuscator v9.9.9",
            "// Protected by JS Shield",
            "// Anti-debug: enabled",
            "// Anti-tamper: enabled",
            "// VM保护已启用",
            f"// {self._generate_random_name()}"
        ]
        
        obfuscated = '\n'.join(fake_comments) + '\n' + '\n'.join(garbage_code) + '\n\n' + js_code
        
        # 添加尾部混淆
        tail_obf = f"""
// 尾部混淆
var {self._generate_random_name()} = function(x) {{
    return x.toString(36);
}};
{self._generate_random_name()}({random.randint(1000, 9999)});
"""
        return obfuscated + tail_obf

    def _obfuscate_js(self):
        """主混淆函数（集成所有算法）"""
        original_code = self.original_text.get(1.0, tk.END)
        if not original_code.strip():
            messagebox.showwarning("警告", "请输入或加载JS代码")
            return
        
        try:
            obfuscated_code = original_code
            
            # 执行顺序：先轻量级混淆，再重量级保护
            steps = [
                self._rename_variables,          # 变量重命名
                self._number_split,              # 数字拆分
                self._opaque_predicates,         # 不透明谓词
                self._binarytofun,               # 二元表达式函数化
                self._varcomma,                  # 逗号表达式
                self._control_flow_flattening,   # 控制流平坦化
                self._deadcode_inject,           # 死代码注入
                self._unicode_encode,            # Unicode编码
                self._base64_string,             # Base64字符串
                self._hex_number,                # 数字转十六进制
                self._condition_obf,             # 条件语句混淆
                self._arg_obf,                   # 参数混淆
                self._exception_obf,             # 异常捕获混淆
                self._loop_unroll,               # 循环展开
                self._logic_obf,                 # 逻辑运算符混淆
                self._var_hoist,                 # 变量提升
                self._generate_garbage_code,     # 垃圾代码
                self._self_exec_func,            # 自执行函数
                self._timer_obf,                 # 定时器混淆
                self._array_string,              # 数组乱序字符串
                self._obfuscate_ob,              # OB混淆
                self._vm_protection,             # VM保护
            ]
            
            # 根据混淆级别调整执行步骤
            if self.obfuscation_level.get() == "low":
                steps = steps[:10]  # 只执行前10步
            elif self.obfuscation_level.get() == "medium":
                steps = steps[:18]  # 执行前18步
            # high级别执行所有步骤
            
            # 执行混淆步骤
            for step in steps:
                obfuscated_code = step(obfuscated_code)
            
            # 最后压缩代码（如果启用）
            if self.enable_code_compress.get():
                obfuscated_code = self._compress_code(obfuscated_code)
            
            # 显示结果
            self.obfuscated_text.delete(1.0, tk.END)
            self.obfuscated_text.insert(tk.END, obfuscated_code)
            
            # 显示完成提示
            level_text = {"low": "低级", "medium": "中级", "high": "高级"}
            messagebox.showinfo("成功", f"JS混淆完成！\n混淆级别：{level_text.get(self.obfuscation_level.get(), '中级')}\n集成{len(steps)}种混淆算法")
            
        except Exception as e:
            messagebox.showerror("错误", f"混淆过程出错：{str(e)}\n请检查代码格式是否正确")


if __name__ == "__main__":
    root = tk.Tk()
    app = JSObfuscatorTool(root)
    root.mainloop()