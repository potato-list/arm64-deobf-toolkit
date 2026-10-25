import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import threading


class AdbPushTool:

    def __init__(self, root):
        self.root = root
        self.root.title("抖音 SO 库推送与替换工具")
        self.root.geometry("650x550")

        # 设置整体样式
        style = ttk.Style()
        style.theme_use("clam")

        self.create_widgets()

    def create_widgets(self):
        # --- 参数配置区域 ---
        config_frame = ttk.LabelFrame(self.root, text=" 参数配置 ", padding=10)
        config_frame.pack(fill="x", padx=15, pady=10)

        # 1. 本地 SO 文件路径
        ttk.Label(config_frame, text="本地 SO 路径:").grid(
            row=0, column=0, sticky="w", pady=5
        )
        self.local_so_entry = ttk.Entry(config_frame, width=55)
        self.local_so_entry.insert(
            0, r"C:\Users\Acer\Desktop\zwdzjs\libsscronet.so"
        )
        self.local_so_entry.grid(row=0, column=1, pady=5, padx=5)

        # 2. 手机临时/sdcard路径
        ttk.Label(config_frame, text="手机临时路径:").grid(
            row=1, column=0, sticky="w", pady=5
        )
        self.sdcard_entry = ttk.Entry(config_frame, width=55)
        self.sdcard_entry.insert(0, "/sdcard/")
        self.sdcard_entry.grid(row=1, column=1, pady=5, padx=5)

        # 3. 抖音 App 目标 Lib 目录
        ttk.Label(config_frame, text="抖音 Lib 目录:").grid(
            row=2, column=0, sticky="w", pady=5
        )
        self.target_dir_entry = ttk.Entry(config_frame, width=55)
        self.target_dir_entry.insert(
            0,
            "/data/app/~~9WoOdSArPunxgW38ociRfQ==/com.ss.android.ugc.aweme-lXlwhrMbDRNDpEOKJEICrA==/lib/arm64",
        )
        self.target_dir_entry.grid(row=2, column=1, pady=5, padx=5)

        # 4. 抖音包名
        ttk.Label(config_frame, text="抖音包名:").grid(
            row=3, column=0, sticky="w", pady=5
        )
        self.package_entry = ttk.Entry(config_frame, width=55)
        self.package_entry.insert(0, "com.ss.android.ugc.aweme")
        self.package_entry.grid(row=3, column=1, pady=5, padx=5)

        # --- 控制按钮 ---
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill="x", padx=15, pady=5)

        self.run_btn = ttk.Button(
            btn_frame, text="🚀 开始一键替换并重启", command=self.start_process
        )
        self.run_btn.pack(side="left", fill="x", expand=True, ipady=5)

        # --- 日志输出区域 ---
        log_frame = ttk.LabelFrame(self.root, text=" 执行日志 ", padding=10)
        log_frame.pack(fill="both", expand=True, padx=15, pady=10)

        self.log_text = tk.Text(log_frame, wrap="word", height=15)
        self.log_text.pack(fill="both", expand=True, side="left")

        # 滚动条
        scrollbar = ttk.Scrollbar(
            log_frame, orient="vertical", command=self.log_text.yview
        )
        scrollbar.pack(side="right", fill="y")
        self.log_text.config(yscrollcommand=scrollbar.set)

    def log(self, message):
        """向日志框输出信息"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)

    def run_command(self, cmd):
        """执行系统命令并返回标准输出"""
        try:
            result = subprocess.run(
                cmd,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=15,
            )
            if result.returncode == 0:
                return True, result.stdout
            else:
                return False, result.stderr
        except Exception as e:
            return False, str(e)

    def start_process(self):
        """使用线程启动，防止界面卡死"""
        self.run_btn.config(state="disabled")
        self.log_text.delete("1.0", tk.END)
        threading.Thread(target=self.execute_adb_flow, daemon=True).start()

    def execute_adb_flow(self):
        # 获取输入框中的最新参数
        local_so = self.local_so_entry.get().strip()
        sdcard_path = self.sdcard_entry.get().strip()
        target_dir = self.target_dir_entry.get().strip()
        package_name = self.package_entry.get().strip()

        # 提取 SO 文件名
        so_name = local_so.split("\\")[-1].split("/")[-1]
        sdcard_so = (
            f"{sdcard_path}/{so_name}"
            if not sdcard_path.endswith("/")
            else f"{sdcard_path}{so_name}"
        )

        self.log("▶️ 开始检查 ADB 连接状态...")
        success, out = self.run_command("adb devices")
        self.log(out)

        # 1. 推送 SO 到 /sdcard/
        self.log(f"▶️ 正在推送文件到临时目录: {sdcard_path} ...")
        push_cmd = f'adb push "{local_so}" {sdcard_path}'
        success, out = self.run_command(push_cmd)
        if not success:
            self.log(f"❌ 推送失败:\n{out}")
            self.end_process(False)
            return
        self.log(f"✅ 推送成功: {out.strip()}")

        # 2. Root 覆盖、赋权、强杀抖音
        # 这里使用 adb shell "su -c '命令'" 的方式，可以免去手动交互交互式 shell
        self.log("▶️ 正在请求 Root 权限并执行覆盖与赋权...")

        # 拼接在 su -c 后执行的一连串 Shell 命令
        shell_commands = (
            f"cd {target_dir} && "
            f"cp {sdcard_so} ./ && "
            f"chmod 644 {so_name} && "
            f"chown system:system {so_name} && "
            f"am force-stop {package_name}"
        )

        # 最终组装成一条 adb 命令
        # 注意：部分老旧设备的 su 不支持直接跟多条命令，若遇报错，可改为分段调用 su
        adb_root_cmd = f'adb shell "su -c \'{shell_commands}\'"'

        self.log(f"执行命令: {adb_root_cmd}")
        success, out = self.run_command(adb_root_cmd)

        if not success:
            self.log(f"❌ Root 内部命令执行失败，请检查手机是否已解锁 Root 或授权:\n{out}")
            self.end_process(False)
            return

        if out:
            self.log(f"ℹ️ 手机返回信息:\n{out}")

        self.log("✅ 覆盖、赋权、强杀抖音全部完成！")
        self.end_process(True)

    def end_process(self, is_success):
        self.run_btn.config(state="normal")
        if is_success:
            messagebox.showinfo("成功", "所有操作已顺利完成！")
        else:
            messagebox.showerror(
                "失败", "脚本中途出错，请查看日志排查。"
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = AdbPushTool(root)
    root.mainloop()

