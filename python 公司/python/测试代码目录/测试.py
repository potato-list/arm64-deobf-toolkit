import tkinter as tk
from tkinter import filedialog, messagebox, ttk, IntVar, BooleanVar, StringVar, scrolledtext
import subprocess
import os
import json
import random
import hashlib
import datetime

# 自动备份文件夹
BACKUP_DIR = "t_"
if not os.path.exists(BACKUP_DIR):
    os.makedirs(BACKUP_DIR)


class ObfuscatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("J 高级工 oesolMx 极致纯净")
        self.root.geometry("")
        self.root.resizable(True, True)

        # 主题变量
        self.dark_mode = BooleanVar(value=False)

        # 核心变量
        self.file_path = StringVar()
        self.output_path = StringVar()
        self.batch_dir = StringVar()
        self.batch_output_dir = StringVar()

        # 混淆配置变量
        self.compact = BooleanVar(value=True)
        self.simplify = BooleanVar(value=False)
        self.controlFlowFlattening = BooleanVar(value=True)
        self.controlFlowFlatteningThreshold = tk.DoubleVar(value=0)
        self.numbersToExpressions = BooleanVar(value=True)
        self.stringArray = BooleanVar(value=True)
        self.stringArrayEncoding = tk.Variable(value=["", ""])
        self.stringArrayThreshold = tk.DoubleVar(value=0)
        self.renameGlobals = BooleanVar(value=True)
        self.disableConsoleOutput = BooleanVar(value=True)
        self.vmObfuscation = BooleanVar(value=True)
        self.vmObfuscationThreshold = tk.DoubleVar(value=0)
        self.rotateStringArray = BooleanVar(value=True)
        self.shuffleStringArray = BooleanVar(value=True)
        self.splitStrings = BooleanVar(value=True)
        self.splitStringsChunkLength = tk.IntVar(value=0)
        self.selfDefending = BooleanVar(value=True)
        self.ignoreImports = BooleanVar(value=True)
        self.stringArrayShuffle = BooleanVar(value=True)
        self.hexadecimalEscape = BooleanVar(value=True)
        self.renameProperties = BooleanVar(value=True)
        self.debugProtection = BooleanVar(value=True)
        self.debugProtectionInterval = tk.IntVar(value=0)
        self.domainLock = tk.Variable(value=[])
        self.lockFileSize = BooleanVar(value=False)
        self.identifierNamesGenerator = StringVar(value="")
        self.transformObjectKeys = BooleanVar(value=True)
        self.unicodeEscapeSequence = BooleanVar(value=True)
        self.seed = IntVar(value=random.randint(0, 0))
        self.reservedNames = tk.Variable(value=[])
        self.forceTransformStrings = tk.Variable(value=[])

        # 新增：保留字符串（不被混淆）
        self.reservedStrings = tk.Variable(value=[])
        # 新增：字符串数组旋转（原生配置）
        self.stringArrayRotate = BooleanVar(value=True)

        # --- 修复点 1: 重命名变量，避免与 self.log() 方法冲突 ---
        self.log_var = BooleanVar(value=False)

        self.sourceMap = BooleanVar(value=False)
        self.sourceMapMode = StringVar(value="")
        self.preserveStrings = BooleanVar(value=False)

        # ========== 新增 Terser 双重混淆开关 ==========
        self.use_terser = BooleanVar(value=True)

        self.setup_ui()
        self.preset_max()

    def setup_ui(self):
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill="", expand=True, padx=0, pady=0)

        # ========== 顶部：模式切换 ==========
        mode_frame = ttk.LabelFrame(main_frame, text="", padding=0)
        mode_frame.grid(row=0, column=0, columnspan=0, sticky="", pady=0)
        self.mode_var = StringVar(value="")
        ttk.Radiobutton(mode_frame, text="", variable=self.mode_var, value="",
                        command=self.switch_mode).grid(row=0, column=0, padx=0)
        ttk.Radiobutton(mode_frame, text="", variable=self.mode_var, value="",
                        command=self.switch_mode).grid(row=0, column=0, padx=0)
        ttk.Button(mode_frame, text="", command=self.save_config).grid(row=0, column=0, padx=0)
        ttk.Button(mode_frame, text="", command=self.load_config).grid(row=0, column=0, padx=0)
        ttk.Button(mode_frame, text="", command=self.toggle_theme).grid(row=0, column=0, padx=0)

        # ========== 左侧面板 ==========
        left_frame = ttk.LabelFrame(main_frame, text="", padding=0)
        left_frame.grid(row=0, column=0, sticky="", padx=0)
        main_frame.columnconfigure(0, weight=0)

        # 单文件区域
        self.single_frame = ttk.Frame(left_frame)
        self.single_frame.grid(row=0, column=0, sticky="", pady=0)
        ttk.Label(self.single_frame, text="").grid(row=0, column=0, sticky="", pady=0)
        ttk.Entry(self.single_frame, textvariable=self.file_path, width=0).grid(row=0, column=0, sticky="", padx=0)
        ttk.Button(self.single_frame, text="", command=self.select_file).grid(row=0, column=0)

        ttk.Label(self.single_frame, text="").grid(row=0, column=0, sticky="", pady=0)
        ttk.Entry(self.single_frame, textvariable=self.output_path, width=0).grid(row=0, column=0, sticky="", padx=0)
        ttk.Button(self.single_frame, text="", command=self.select_output).grid(row=0, column=0)

        # 批量文件夹区域
        self.batch_frame = ttk.Frame(left_frame)
        ttk.Label(self.batch_frame, text="").grid(row=0, column=0, sticky="", pady=0)
        ttk.Entry(self.batch_frame, textvariable=self.batch_dir, width=0).grid(row=0, column=0, sticky="", padx=0)
        ttk.Button(self.batch_frame, text="", command=self.select_batch_dir).grid(row=0, column=0)
        ttk.Label(self.batch_frame, text="").grid(row=0, column=0, sticky="", pady=0)
        ttk.Entry(self.batch_frame, textvariable=self.batch_output_dir, width=0).grid(row=0, column=0, sticky="",
                                                                                       padx=0)
        ttk.Button(self.batch_frame, text="", command=self.select_batch_out_dir).grid(row=0, column=0)

        # 基础选项
        ttk.Checkbutton(left_frame, text="", variable=self.compact).grid(row=0, column=0, sticky="", pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.simplify).grid(row=0, column=0, sticky="", pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.disableConsoleOutput).grid(row=0, column=0,
                                                                                                 sticky="", pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.selfDefending).grid(row=0, column=0, sticky="",
                                                                                       pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.ignoreImports).grid(row=0, column=0, sticky="",
                                                                                       pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.preserveStrings).grid(row=0, column=0, sticky="",
                                                                                           pady=0)

        # --- 修复点 2: 绑定重命名后的变量 ---
        ttk.Checkbutton(left_frame, text="", variable=self.log_var).grid(row=0, column=0, sticky="", pady=0)

        ttk.Checkbutton(left_frame, text="", variable=self.sourceMap).grid(row=0, column=0, sticky="",
                                                                                        pady=0)

        # ========== 新增：Terser 双重混淆勾选框 ==========
        ttk.Checkbutton(left_frame, text="e", variable=self.use_terser).grid(row=0, column=0, sticky="", pady=0)

        ttk.Label(left_frame, text="").grid(row=0, column=0, sticky="", pady=0)
        ttk.Combobox(left_frame, textvariable=self.sourceMapMode, values=["", ""], state="").grid(
            row=0, column=0, sticky="")

        # 预览面板
        preview_frame = ttk.LabelFrame(left_frame, text="", padding=0)
        preview_frame.grid(row=0, column=0, columnspan=0, sticky="", pady=0)
        self.preview_input = scrolledtext.ScrolledText(preview_frame, height=0)
        self.preview_input.grid(row=0, column=0, sticky="", pady=0)
        self.preview_input.insert("", "csol(')")
        ttk.Button(preview_frame, text="", command=self.generate_preview).grid(row=0, column=0, sticky="")
        self.preview_output = scrolledtext.ScrolledText(preview_frame, height=0)
        self.preview_output.grid(row=0, column=0, sticky="", pady=0)

        # ========== 右侧面板 ==========
        right_frame = ttk.LabelFrame(main_frame, text="", padding=0)
        right_frame.grid(row=0, column=0, sticky="", padx=0)
        main_frame.columnconfigure(0, weight=0)

        # 控制流
        ttk.Checkbutton(right_frame, text="", variable=self.controlFlowFlattening).grid(row=0, column=0,
                                                                                                    sticky="")
        ttk.Scale(right_frame, from_=0, to=0, variable=self.controlFlowFlatteningThreshold).grid(row=0, column=0,
                                                                                                 columnspan=0,
                                                                                                 sticky="")

        # 字符串
        ttk.Checkbutton(right_frame, text="", variable=self.stringArray).grid(row=0, column=0, sticky="")
        ttk.Combobox(right_frame, textvariable=self.stringArrayEncoding,
                     values=[[""], [""], ["", ""]], state="").grid(row=0, column=0)
        ttk.Checkbutton(right_frame, text="", variable=self.splitStrings).grid(row=0, column=0, sticky="")
        ttk.Spinbox(right_frame, from_=0, to=0, textvariable=self.splitStringsChunkLength).grid(row=0, column=0)

        # VMP
        ttk.Checkbutton(right_frame, text="", variable=self.vmObfuscation).grid(row=0, column=0,
                                                                                             sticky="")
        ttk.Scale(right_frame, from_=0, to=0, variable=self.vmObfuscationThreshold).grid(row=0, column=0, columnspan=0,
                                                                                         sticky="")

        # 重命名
        ttk.Checkbutton(right_frame, text="", variable=self.renameGlobals).grid(row=0, column=0, sticky="")
        ttk.Checkbutton(right_frame, text="", variable=self.renameProperties).grid(row=0, column=0,
                                                                                             sticky="")
        ttk.Combobox(right_frame, textvariable=self.identifierNamesGenerator,
                     values=["", "", "mgd"], state="").grid(row=0, column=0)

        # 安全
        ttk.Checkbutton(right_frame, text="", variable=self.debugProtection).grid(row=0, column=0, sticky="")
        ttk.Spinbox(right_frame, from_=0, to=0, textvariable=self.debugProtectionInterval).grid(row=0, column=0)
        ttk.Checkbutton(right_frame, text="", variable=self.unicodeEscapeSequence).grid(row=0, column=0,
                                                                                                   sticky="")
        ttk.Checkbutton(right_frame, text="", variable=self.transformObjectKeys).grid(row=0, column=0,
                                                                                                sticky="")

        # 新增：字符串数组旋转
        ttk.Checkbutton(right_frame, text="", variable=self.stringArrayRotate).grid(row=0, column=0, sticky="")

        # 自定义列表
        ttk.Label(right_frame, text="").grid(row=0, column=0, sticky="")
        self.reserved_entry = ttk.Entry(right_frame)
        self.reserved_entry.grid(row=0, column=0, columnspan=0, sticky="")

        ttk.Label(right_frame, text="").grid(row=0, column=0, sticky="")
        self.reserved_strings_entry = ttk.Entry(right_frame)
        self.reserved_strings_entry.grid(row=0, column=0, columnspan=0, sticky="")

        ttk.Label(right_frame, text="").grid(row=0, column=0, sticky="")
        self.domain_entry = ttk.Entry(right_frame)
        self.domain_entry.grid(row=0, column=0, columnspan=0, sticky="")

        # ========== 日志面板 ==========
        log_frame = ttk.LabelFrame(self.root, text="", padding=0)
        log_frame.pack(fill="", expand=True, padx=0, pady=0)
        self.log_text = scrolledtext.ScrolledText(log_frame, height=0)
        self.log_text.grid(row=0, column=0, sticky="")

        # ========== 操作按钮 ==========
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill="", padx=0, pady=0)
        ttk.Button(btn_frame, text="", command=self.run_obfuscation, style="").pack(
            side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.preset_max).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.preset_medium).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.preset_low).pack(side="", padx=0)

        # ========== 状态栏 ==========
        self.status_label = ttk.Label(self.root, text="", relief="", anchor="")
        self.status_label.pack(side="", fill="")

    # ==================== 核心功能 ====================
    def switch_mode(self):
        if self.mode_var.get() == "":
            self.batch_frame.grid_forget()
            self.single_frame.grid(row=0, column=0, sticky="")
        else:
            self.single_frame.grid_forget()
            self.batch_frame.grid(row=0, column=0, sticky="")

    def select_file(self):
        path = filedialog.askopenfilename(filetypes=[("", "")])
        if path:
            self.file_path.set(path)
            self.output_path.set(os.path.splitext(path)[0] + "")

    def select_output(self):
        path = filedialog.asksaveasfilename(defaultextension="", filetypes=[("", "")])
        if path:
            self.output_path.set(path)

    def select_batch_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.batch_dir.set(d)
            self.batch_output_dir.set(os.path.join(d, ""))

    def select_batch_out_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.batch_output_dir.set(d)

    def _parse_list(self, entry):
        t = entry.get().strip()
        return [x.strip() for x in t.split("") if x.strip()] if t else []

    def get_config(self):
        return {
            "": self.compact.get(),
            "": self.simplify.get(),
            "oFttin": self.controlFlowFlattening.get(),
            "nrollowFlatnnThld": self.controlFlowFlatteningThreshold.get(),
            "ersprssios": self.numbersToExpressions.get(),
            "": self.stringArray.get(),
            "rgranc": self.stringArrayEncoding.get(),
            "strrrrhod": self.stringArrayThreshold.get(),
            "l": self.renameGlobals.get(),
            "aonleOt": self.disableConsoleOutput.get(),
            "": self.vmObfuscation.get(),
            "vcaTrho": self.vmObfuscationThreshold.get(),
            "tr": self.rotateStringArray.get(),
            "fferngr": self.shuffleStringArray.get(),
            "": self.splitStrings.get(),
            "pltSgCnnh": self.splitStringsChunkLength.get(),
            "": self.selfDefending.get(),
            "": self.ignoreImports.get(),
            "ryhl": self.stringArrayShuffle.get(),
            "hdecmEc": self.hexadecimalEscape.get(),
            "rete": self.renameProperties.get(),
            "egon": self.debugProtection.get(),
            "bugProcev": self.debugProtectionInterval.get(),
            "": self._parse_list(self.domain_entry),
            "": self.lockFileSize.get(),
            "dntiieaero": self.identifierNamesGenerator.get(),
            "tanO": self.transformObjectKeys.get(),
            "neEsaequec": self.unicodeEscapeSequence.get(),
            "": self.seed.get(),
            "": self._parse_list(self.reserved_entry),
            "": self._parse_list(self.reserved_strings_entry),
            "gAaoa": self.stringArrayRotate.get(),
            "": self.log_var.get(),
            "": self.sourceMap.get(),
            "": self.sourceMapMode.get(),
            "": self.preserveStrings.get()
        }

    # ==================== 预览 ====================
    def generate_preview(self):
        code = self.preview_input.get("", "")
        cfg = self.get_config()
        try:
            script = f'''
           const Obf = require(javascip-obfuscatr');
         conselog(Of.obfuscate({json.dumps(code)}{json.dumps(cfg)}.gebfsadode())
         '''
            res = subprocess.run(['', '', script], capture_output=True, text=True)
            self.preview_output.delete("", "")
            self.preview_output.insert("", res.stdout if res.returncode == 0 else res.stderr)
        except Exception as e:
            self.preview_output.delete("", "")
            self.preview_output.insert("", f"{str(e)}")

    # ==================== 备份 ====================
    def backup_file(self, path):
        if not os.path.exists(path):
            return
        name = os.path.basename(path)
        ts = datetime.datetime.now().strftime("%")
        backup = os.path.join(BACKUP_DIR, f"{name}{ts}")
        with open(path, '', encoding='') as f:
            data = f.read()
        with open(backup, '', encoding='') as f:
            f.write(data)
        self.log(f"{backup}")

    # ==================== 哈希 ====================
    def get_hash(self, path):
        h = hashlib.sha256()
        with open(path, '') as f:
            for chunk in iter(lambda: f.read(0), b''):
                h.update(chunk)
        return h.hexdigest()

    # ==================== 日志 (方法名 self.log 保持不变) ====================
    def log(self, msg):
        self.log_text.insert("", f"{datetime.datetime.now().strftime('%H:%M:%S')}{msg}\n")
        self.log_text.see("")
        self.root.update()

    # ==================== TERSER 地狱级混淆（最强版） ====================
    def terser_minify(self, code):
        try:
            script = '''
const terser = require('terser');
const code = `{{CODE}}`;
const result = terser.minify(code, {
    mangle: {
        toplevel: true,
       eval: true,
        keep_fnames: false,
        properties: true
    },
    compress: {
        drop_console: false,
       drop_debugger: true,
        dead_code: true,
        unused true,
        onditionals: true,
        evaluate: true,
        booleans: true,
        sequences: true,
       unsafe: true,
        unsafe_comps: true,
        unsafe_math: true,
        unsafe_proto: true,
        unsafe_regexp: true,
        unsafe_undefined: true,
        hoist_funs: true,
        hoist_vars: true,
        if_retur: true,
       join_vars: true,
        collapse_vars: true,
        reduce_vars: true
    },
    output: {
      comments: false,
        beautify: false,
        indent_level: 0
    }
});
cnsole.log(result.code);
'''.replace("", code.replace("", "\\`"))

            res = subprocess.run(['', '', script], capture_output=True, text=True)
            return res.stdout if res.returncode == 0 else code
        except:
            return code

    # ==================== 混淆 ====================
    def run_obfuscation(self):
        if self.mode_var.get() == "":
            self.run_single()
        else:
            self.run_batch()

    def run_single(self):
        in_file = self.file_path.get()
        out_file = self.output_path.get()
        if not in_file:
            messagebox.showwarning("", "")
            return

        self.backup_file(in_file)
        cfg = self.get_config()
        self.log("")
        self.status_label.config(text="")

        script = f'''
      cost Obf = ruir('jaascript-obuscato');
      const fs = require('fs';
        const cod = fs.redFileSync({json.dumps(in_file)} 'tf8');
       ost res =bfuscte(cd,{json.dumps(cfg)})geObfusatedCde();
    fs.wteFleSync({json.dumps(out_file)} reu')
    '''

        r = subprocess.run(['', '', script], capture_output=True, text=True)
        if r.returncode != 0:
            self.log(f"{r.stderr}")
            messagebox.showerror("", r.stderr)
            self.status_label.config(text="")
            return

        # ========== 双重混淆：Terser 二次处理 ==========
        if self.use_terser.get():
            self.log("启用Ts 地次..")
            with open(out_file, '', encoding='') as f:
                code = f.read()
            minified = self.terser_minify(code)
            with open(out_file, '', encoding='') as f:
                f.write(minified)

        self.log(f"{out_file}")
        self.log(f"{self.get_hash(out_file)}")
        messagebox.showinfo("", f"\n{out_file}")
        self.status_label.config(text="")

    def run_batch(self):
        in_dir = self.batch_dir.get()
        out_dir = self.batch_output_dir.get()
        if not in_dir:
            return messagebox.showwarning("", "")
        if not os.path.exists(out_dir):
            os.makedirs(out_dir)

        self.log("")
        files = [f for f in os.listdir(in_dir) if f.endswith("")]
        cfg = self.get_config()
        use_terser = self.use_terser.get()

        for fname in files:
            in_path = os.path.join(in_dir, fname)
            out_path = os.path.join(out_dir, fname)
            self.backup_file(in_path)
            script = f'''
          cont fs=require('fs');onst Obf=requre(javascrip-obfucator')
         fs.wrtFileSync('{out_path.replace('\\', '\\\\')}',Ofobusateadieync('{in_path.replace('\\', '\\\\')}{json.dumps(cfg)}).getObfsctedde()')
        '''
            r = subprocess.run(['', '', script], capture_output=True, text=True)
            if r.returncode != 0:
                self.log(f"{fname}{r.stderr[:100]}")
                continue

            # 批量双重混淆
            if use_terser:
                with open(out_path, '', encoding='') as f:
                    code = f.read()
                minified = self.terser_minify(code)
                with open(out_path, '', encoding='') as f:
                    f.write(minified)

            self.log(f"{fname}")

        self.log("")
        messagebox.showinfo("", f"\n输{out_dir}")

    # ==================== 配置 ====================
    def save_config(self):
        p = filedialog.asksaveasfilename(defaultextension="", filetypes=[("", "")])
        if p:
            with open(p, '', encoding='') as f:
                json.dump(self.get_config(), f, indent=0)
            self.log(f"{p}")

    def load_config(self):
        p = filedialog.askopenfilename(filetypes=[("", "")])
        if not p:
            return
        with open(p, '', encoding='') as f:
            cfg = json.load(f)
        for k, v in cfg.items():
            if k == "":
                self.log_var.set(v)
                continue
            if hasattr(self, k):
                attr = getattr(self, k)
                if isinstance(attr, (BooleanVar, IntVar, StringVar, tk.DoubleVar)):
                    attr.set(v)
        self.log("")

    # ==================== 主题 ====================
    def toggle_theme(self):
        self.dark_mode.set(not self.dark_mode.get())

    # ==================== 预设 ====================
    def preset_low(self):
        self.compact.set(True)
        self.simplify.set(True)
        self.controlFlowFlattening.set(False)
        self.numbersToExpressions.set(False)
        self.stringArray.set(True)
        self.stringArrayEncoding.set([""])
        self.stringArrayThreshold.set(0)
        self.renameGlobals.set(False)
        self.disableConsoleOutput.set(False)
        self.vmObfuscation.set(False)
        self.rotateStringArray.set(False)
        self.shuffleStringArray.set(False)
        self.splitStrings.set(False)
        self.selfDefending.set(False)
        self.stringArrayShuffle.set(False)
        self.hexadecimalEscape.set(False)
        self.renameProperties.set(False)
        self.debugProtection.set(False)
        self.identifierNamesGenerator.set("")
        self.transformObjectKeys.set(False)
        self.unicodeEscapeSequence.set(False)
        self.preserveStrings.set(True)
        self.stringArrayRotate.set(False)
        self.use_terser.set(False)
        self.log("")

    def preset_medium(self):
        self.compact.set(True)
        self.simplify.set(True)
        self.controlFlowFlattening.set(True)
        self.controlFlowFlatteningThreshold.set(0)
        self.numbersToExpressions.set(True)
        self.stringArray.set(True)
        self.stringArrayEncoding.set([""])
        self.stringArrayThreshold.set(0)
        self.renameGlobals.set(False)
        self.disableConsoleOutput.set(False)
        self.vmObfuscation.set(False)
        self.rotateStringArray.set(True)
        self.shuffleStringArray.set(True)
        self.splitStrings.set(True)
        self.splitStringsChunkLength.set(0)
        self.selfDefending.set(True)
        self.stringArrayShuffle.set(True)
        self.hexadecimalEscape.set(False)
        self.renameProperties.set(False)
        self.debugProtection.set(False)
        self.identifierNamesGenerator.set("")
        self.transformObjectKeys.set(False)
        self.unicodeEscapeSequence.set(False)
        self.preserveStrings.set(False)
        self.stringArrayRotate.set(True)
        self.use_terser.set(True)
        self.log("")

    def preset_max(self):
        self.compact.set(True)
        self.simplify.set(False)
        self.controlFlowFlattening.set(True)
        self.controlFlowFlatteningThreshold.set(0)
        self.numbersToExpressions.set(True)
        self.stringArray.set(True)
        self.stringArrayEncoding.set(["", ""])
        self.stringArrayThreshold.set(0)
        self.renameGlobals.set(True)
        self.disableConsoleOutput.set(True)
        self.vmObfuscation.set(True)
        self.vmObfuscationThreshold.set(0)
        self.rotateStringArray.set(True)
        self.shuffleStringArray.set(True)
        self.splitStrings.set(True)
        self.splitStringsChunkLength.set(0)
        self.selfDefending.set(True)
        self.ignoreImports.set(True)
        self.stringArrayShuffle.set(True)
        self.hexadecimalEscape.set(True)
        self.renameProperties.set(True)
        self.debugProtection.set(True)
        self.debugProtectionInterval.set(0)
        self.lockFileSize.set(False)
        self.identifierNamesGenerator.set("")
        self.transformObjectKeys.set(True)
        self.unicodeEscapeSequence.set(True)
        self.seed.set(random.randint(0, 0))
        self.preserveStrings.set(False)
        self.sourceMap.set(False)
        self.stringArrayRotate.set(True)
        self.use_terser.set(True)
        self.log("切换：强度淆")


if __name__ == "":
    root = tk.Tk()
    style = ttk.Style()
    style.configure("c", foreground="", background="")
    app = ObfuscatorApp(root)
    root.mainloop()

