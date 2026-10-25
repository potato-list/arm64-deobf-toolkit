import os
import re
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, colorchooser
from datetime import datetime

import pandas as pd
import requests
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# 解决 Matplotlib 中文显示问题
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

# ================== 主窗口初始化 ==================
root = tk.Tk()
root.title("Excel/CSV 全能数据处理工具 5.0 (增强专业版)")
root.geometry("1100x750")
root.minsize(900, 600)

# 全局状态变量
file_path = ""
df = None
file_type = ""
current_sheet = ""
sheet_names = []
hidden_columns = []  # 隐藏列记录
hidden_rows = []     # 隐藏行记录
frozen_columns = 0   # 冻结列数
cell_styles = {}     # 单元格样式记录

# ================== 核心工具函数 ==================
def select_file():
    global file_path, df, file_type, current_sheet, sheet_names, hidden_columns, hidden_rows
    path = filedialog.askopenfilename(
        filetypes=[
            ("所有支持的文件", "*.xlsx *.xls *.csv *.tsv *.txt"),
            ("Excel 文件", "*.xlsx *.xls"),
            ("CSV 文件", "*.csv"),
            ("TSV/TXT 文本", "*.tsv *.txt"),
            ("所有文件", "*.*")
        ]
    )
    if not path:
        return

    file_path = path
    entry_path.delete(0, tk.END)
    entry_path.insert(0, path)
    hidden_columns = []
    hidden_rows = []
    frozen_columns = 0

    try:
        if path.lower().endswith(('.xlsx', '.xls')):
            excel_file = pd.ExcelFile(path)
            sheet_names = excel_file.sheet_names
            if len(sheet_names) > 1:
                selected = simpledialog.askstring("选择工作表", f"检测到 {len(sheet_names)} 个 Sheet，请输入名称：\n{sheet_names}")
                if selected and selected in sheet_names:
                    current_sheet = selected
                else:
                    current_sheet = sheet_names[0]
            else:
                current_sheet = sheet_names[0] if sheet_names else "Sheet1"
            df = pd.read_excel(path, sheet_name=current_sheet, dtype=str)
            file_type = "excel"

        elif path.lower().endswith('.csv'):
            try:
                df = pd.read_csv(path, dtype=str, encoding="utf-8")
            except UnicodeDecodeError:
                df = pd.read_csv(path, dtype=str, encoding="gbk")
            file_type = "csv"
            sheet_names = []
            current_sheet = ""

        elif path.lower().endswith(('.tsv', '.txt')):
            try:
                df = pd.read_csv(path, sep="\t", dtype=str, encoding="utf-8")
            except UnicodeDecodeError:
                df = pd.read_csv(path, sep="\t", dtype=str, encoding="gbk")
            file_type = "tsv"
            sheet_names = []
            current_sheet = ""

        df = df.fillna("")
        load_table()
        messagebox.showinfo("加载成功", f"文件载入成功！\n共 {len(df.columns)} 列，{len(df)} 行数据。")

    except Exception as e:
        messagebox.showerror("打开文件失败", f"错误详情：{str(e)}")

def load_table():
    if df is None:
        return
    # 清除现有数据
    for item in tree.get_children():
        tree.delete(item)

    # 过滤隐藏列
    visible_cols = [col for col in df.columns if col not in hidden_columns]
    tree["columns"] = visible_cols

    # 计算自适应列宽
    total_width = tree_frame.winfo_width() if tree_frame.winfo_width() > 100 else 1000
    col_width = max(90, total_width // len(visible_cols)) if visible_cols else 100

    # 设置表头与列配置
    for i, col in enumerate(visible_cols):
        tree.heading(col, text=col, anchor="center")
        is_frozen = (i < frozen_columns)
        tree.column(col, width=col_width, minwidth=60, anchor="center", stretch=not is_frozen)

    # 过滤隐藏行，批量插入数据
    for idx, row in df.iterrows():
        if idx not in hidden_rows:
            visible_row = [str(row[col]) for col in visible_cols]
            tree.insert("", tk.END, values=visible_row, iid=str(idx))

def save_file():
    if df is None or not file_path:
        messagebox.showwarning("提示", "未打开任何文件或数据为空！")
        return
    try:
        if file_type == "excel":
            book = openpyxl.load_workbook(file_path)
            if current_sheet in book.sheetnames:
                del book[current_sheet]
            ws = book.create_sheet(current_sheet)
            # 写入表头及数据
            for r in dataframe_to_rows(df, index=False, header=True):
                ws.append(r)
            # 应用保存的样式
            for col_idx, col_name in enumerate(df.columns, start=1):
                if col_name in cell_styles:
                    style = cell_styles[col_name]
                    for row_idx in range(1, ws.max_row + 1):
                        cell = ws.cell(row=row_idx, column=col_idx)
                        if "font" in style: cell.font = style["font"]
                        if "fill" in style: cell.fill = style["fill"]
                        if "alignment" in style: cell.alignment = style["alignment"]
                        if "border" in style: cell.border = style["border"]
            book.save(file_path)
            book.close()
        elif file_type == "csv":
            df.to_csv(file_path, index=False, encoding="utf-8-sig")
        elif file_type == "tsv":
            df.to_csv(file_path, sep="\t", index=False, encoding="utf-8-sig")
        messagebox.showinfo("保存成功", "数据已成功保存至原文件！")
    except Exception as e:
        messagebox.showerror("保存失败", f"保存出错：{str(e)}\n请检查文件是否被其他软件占用。")

def save_as_new_file():
    if df is None:
        messagebox.showwarning("提示", "当前无有效数据可保存！")
        return
    save_path = filedialog.asksaveasfilename(
        defaultextension=".xlsx",
        filetypes=[("Excel 文件", "*.xlsx"), ("CSV 文件", "*.csv"), ("TSV 文本", "*.tsv"), ("PDF 文件", "*.pdf")]
    )
    if not save_path:
        return
    try:
        if save_path.lower().endswith('.xlsx'):
            df.to_excel(save_path, index=False)
        elif save_path.lower().endswith('.csv'):
            df.to_csv(save_path, index=False, encoding="utf-8-sig")
        elif save_path.lower().endswith('.tsv'):
            df.to_csv(save_path, sep="\t", index=False, encoding="utf-8-sig")
        elif save_path.lower().endswith('.pdf'):
            try:
                from reportlab.lib.pagesizes import landscape, A4
                from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
                from reportlab.lib import colors

                doc = SimpleDocTemplate(save_path, pagesize=landscape(A4))
                elements = []
                data = [df.columns.tolist()] + df.values.tolist()
                table = Table(data)
                style = TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.black)
                ])
                table.setStyle(style)
                elements.append(table)
                doc.build(elements)
            except ImportError:
                messagebox.showerror("导出失败", "导出 PDF 需要安装 reportlab 库：pip install reportlab")
                return
        messagebox.showinfo("导出成功", f"文件已另存为：\n{save_path}")
    except Exception as e:
        messagebox.showerror("导出失败", str(e))

# ================== 基础增删改查 ==================
def add_row():
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    top = tk.Toplevel(root)
    top.title("新增行记录")
    top.geometry("450x500")
    top.transient(root)
    top.grab_set()

    canvas = tk.Canvas(top)
    scrollbar = ttk.Scrollbar(top, orient="vertical", command=canvas.yview)
    scroll_frame = ttk.Frame(canvas)
    scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    entrys = []
    for idx, col in enumerate(df.columns):
        tk.Label(scroll_frame, text=col, font=("微软雅黑", 9)).grid(row=idx, column=0, padx=10, pady=5, sticky="w")
        e = tk.Entry(scroll_frame, font=("微软雅黑", 9), width=28)
        e.grid(row=idx, column=1, padx=10, pady=5, sticky="ew")
        entrys.append(e)

    def save_new():
        new_data = [e.get() for e in entrys]
        df.loc[len(df)] = new_data
        save_file()
        load_table()
        top.destroy()
        messagebox.showinfo("成功", "已追加新行数据！")

    tk.Button(scroll_frame, text="确认新增", font=("微软雅黑", 10, "bold"), bg="#4CAF50", fg="white", command=save_new).grid(row=len(entrys), column=0, columnspan=2, pady=15)

def delete_row():
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("提示", "请先在列表中选中需要删除的行！")
        return
    if messagebox.askyesno("删除确认", f"确定删除选中的 {len(selected)} 行数据吗？"):
        idx_list = [int(item) for item in selected]
        df.drop(idx_list, inplace=True)
        df.reset_index(drop=True, inplace=True)
        global hidden_rows
        hidden_rows = [i for i in hidden_rows if i not in idx_list]
        save_file()
        load_table()
        messagebox.showinfo("删除成功", f"已成功删除 {len(selected)} 行。")

def edit_row():
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("提示", "请选择需要编辑的行！")
        return
    if len(selected) > 1:
        messagebox.showwarning("提示", "单次只能编辑一行，请仅选中单行！")
        return
    idx = int(selected[0])
    old = df.iloc[idx].tolist()

    top = tk.Toplevel(root)
    top.title("编辑行数据")
    top.geometry("450x500")
    top.transient(root)
    top.grab_set()

    canvas = tk.Canvas(top)
    scrollbar = ttk.Scrollbar(top, orient="vertical", command=canvas.yview)
    scroll_frame = ttk.Frame(canvas)
    scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    entrys = []
    for i, col in enumerate(df.columns):
        tk.Label(scroll_frame, text=col, font=("微软雅黑", 9)).grid(row=i, column=0, padx=10, pady=5, sticky="w")
        e = tk.Entry(scroll_frame, font=("微软雅黑", 9), width=28)
        e.insert(0, str(old[i]))
        e.grid(row=i, column=1, padx=10, pady=5, sticky="ew")
        entrys.append(e)

    def save_edit():
        new_data = [e.get() for e in entrys]
        df.iloc[idx] = new_data
        save_file()
        load_table()
        top.destroy()
        messagebox.showinfo("编辑成功", "行数据更新完成！")

    tk.Button(scroll_frame, text="保存修改", font=("微软雅黑", 10, "bold"), bg="#2196F3", fg="white", command=save_edit).grid(row=len(entrys), column=0, columnspan=2, pady=15)

def search_row():
    key = entry_search.get().strip()
    if not key:
        load_table()
        return
    for item in tree.get_children():
        tree.delete(item)
    mask = df.apply(lambda row: key.lower() in str(row).lower(), axis=1)
    result = df[mask]
    visible_cols = [col for col in df.columns if col not in hidden_columns]
    for idx, row in result.iterrows():
        if idx not in hidden_rows:
            visible_row = [str(row[col]) for col in visible_cols]
            tree.insert("", tk.END, values=visible_row, iid=str(idx))

# ================== 数据处理核心操作 ==================
def clear_empty_rows():
    global df, hidden_rows
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    initial_len = len(df)
    df = df.dropna(how='all')
    df = df[df.apply(lambda x: x.astype(str).str.strip().ne('').any(), axis=1)]
    df.reset_index(drop=True, inplace=True)
    hidden_rows = []
    save_file()
    load_table()
    messagebox.showinfo("清理完成", f"已清除 {initial_len - len(df)} 个全空行！")

def remove_duplicates():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("去重", "请输入依据的列名（留空则对全列一致去重）：")
    if col and col not in df.columns:
        messagebox.showerror("错误", f"未找到列：{col}")
        return
    before_len = len(df)
    if col:
        df = df.drop_duplicates(subset=[col], keep='first')
    else:
        df = df.drop_duplicates(keep='first')
    df.reset_index(drop=True, inplace=True)
    save_file()
    load_table()
    messagebox.showinfo("去重完成", f"成功移除 {before_len - len(df)} 行重复项！")

def split_column():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("拆分列", "请输入要拆分的列名：")
    if not col or col not in df.columns:
        messagebox.showerror("错误", "列名不存在！")
        return
    sep = simpledialog.askstring("分隔符", "请输入分隔符（如逗号、空格、- 等）：")
    if not sep:
        return
    split_df = df[col].astype(str).str.split(sep, expand=True)
    for i in split_df.columns:
        df[f"{col}_{i+1}"] = split_df[i].fillna("")
    save_file()
    load_table()
    messagebox.showinfo("拆分完成", f"列 [{col}] 已拆分为 {len(split_df.columns)} 个新列！")

def merge_columns():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    cols = simpledialog.askstring("合并列", "请输入需要合并的列（以英文逗号分隔，如：姓名,电话）：")
    if not cols:
        return
    col_list = [c.strip() for c in cols.split(",") if c.strip()]
    for c in col_list:
        if c not in df.columns:
            messagebox.showerror("错误", f"未找到列名：{c}")
            return
    sep = simpledialog.askstring("分隔符", "请输入合并连接符（如 -、空格，可留空）：") or ""
    new_col = simpledialog.askstring("新列名", "请输入合并生成的新列名：") or "合并结果"
    df[new_col] = df[col_list].astype(str).agg(sep.join, axis=1)
    save_file()
    load_table()
    messagebox.showinfo("合并成功", f"新列 [{new_col}] 创建完成！")

def batch_replace():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    old_str = simpledialog.askstring("替换查找", "请输入需要被替换的旧文本：")
    if old_str is None:
        return
    new_str = simpledialog.askstring("替换目标", "请输入替换后的新文本：") or ""
    col = simpledialog.askstring("目标列", "请输入目标列名（留空则针对全表所有列）：")
    if col and col not in df.columns:
        messagebox.showerror("错误", f"未找到指定列：{col}")
        return
    if col:
        df[col] = df[col].astype(str).str.replace(old_str, new_str, regex=False)
    else:
        df = df.astype(str).replace(old_str, new_str, regex=False)
    save_file()
    load_table()
    messagebox.showinfo("替换完成", "批量替换操作已执行！")

def sort_data():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("排序", "请输入要排序的列名：")
    if not col or col not in df.columns:
        messagebox.showerror("错误", "列名不存在！")
        return
    order = messagebox.askyesno("排序方向", "选择排序方式：\n【是】升序排列\n【否】降序排列")
    df = df.sort_values(by=col, ascending=order)
    df.reset_index(drop=True, inplace=True)
    save_file()
    load_table()
    messagebox.showinfo("排序成功", f"已按 [{col}] 完成排序！")

def filter_data():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("条件筛选", "请输入要筛选的列名：")
    if not col or col not in df.columns:
        messagebox.showerror("错误", "列名不存在！")
        return
    condition = simpledialog.askstring("筛选规则", "支持操作：\n- 包含某个文本（直接输入）\n- 大于某数值（格式：>数字）\n- 小于某数值（格式：<数字）\n- 等于某文本（格式：=文本）")
    if not condition:
        return

    try:
        if condition.startswith(">"):
            val = float(condition[1:].strip())
            mask = pd.to_numeric(df[col], errors='coerce') > val
        elif condition.startswith("<"):
            val = float(condition[1:].strip())
            mask = pd.to_numeric(df[col], errors='coerce') < val
        elif condition.startswith("="):
            val = condition[1:].strip()
            mask = df[col].astype(str) == val
        else:
            mask = df[col].astype(str).str.contains(condition, na=False)

        df = df[mask]
        df.reset_index(drop=True, inplace=True)
        save_file()
        load_table()
        messagebox.showinfo("筛选完成", f"筛选保留了 {len(df)} 行数据！")
    except Exception as e:
        messagebox.showerror("筛选失败", f"表达式解析出错：{str(e)}")

def add_serial_number():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    if "序号" in df.columns:
        if not messagebox.askyesno("覆盖提示", "已存在名为【序号】的列，是否覆盖重建？"):
            return
        df["序号"] = range(1, len(df) + 1)
    else:
        df.insert(0, "序号", range(1, len(df) + 1))
    save_file()
    load_table()
    messagebox.showinfo("完成", "序号列添加完毕！")

def delete_column():
    global df, hidden_columns
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("删除列", "请输入要删除的列名：")
    if not col or col not in df.columns:
        messagebox.showerror("错误", "该列不存在！")
        return
    if messagebox.askyesno("删除确认", f"确定彻底删除列 [{col}] 吗？"):
        df = df.drop(columns=[col])
        if col in hidden_columns:
            hidden_columns.remove(col)
        save_file()
        load_table()
        messagebox.showinfo("删除成功", f"列 [{col}] 已移除！")

def rename_column():
    global df, hidden_columns
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    old_col = simpledialog.askstring("重命名列", "请输入当前列名：")
    if not old_col or old_col not in df.columns:
        messagebox.showerror("错误", "未找到原列！")
        return
    new_col = simpledialog.askstring("重命名列", "请输入新的列名称：")
    if not new_col:
        return
    df = df.rename(columns={old_col: new_col})
    if old_col in hidden_columns:
        hidden_columns.remove(old_col)
        hidden_columns.append(new_col)
    save_file()
    load_table()
    messagebox.showinfo("成功", f"列名已由 [{old_col}] 修改为 [{new_col}]！")

def fill_empty():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    fill_value = simpledialog.askstring("填充缺失值", "请输入用于填充空单元格的值（默认 0）：") or "0"
    df = df.fillna(fill_value)
    df = df.replace("", fill_value)
    save_file()
    load_table()
    messagebox.showinfo("完成", "已将全部空单元格填充完毕！")

def data_statistics():
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    stats = "============== 数据统计概览 ==============\n"
    stats += f"总记录行数: {len(df)}\n"
    stats += f"总有效列数: {len(df.columns)}\n"
    stats += f"包含列字段: {', '.join(df.columns)}\n"
    stats += "------------------------------------------\n"
    stats += "各列非空计数：\n"
    for col in df.columns:
        stats += f"  - {col}: {df[col].astype(str).str.strip().ne('').sum()} 项有效\n"

    stats += "\n数值列统计特性 (Sum / Mean / Max / Min)：\n"
    has_num = False
    for col in df.columns:
        try:
            num_series = pd.to_numeric(df[col], errors='coerce').dropna()
            if len(num_series) > 0:
                has_num = True
                stats += f"  - [{col}]:\n"
                stats += f"      求和(Sum): {num_series.sum():.2f}\n"
                stats += f"      均值(Mean): {num_series.mean():.2f}\n"
                stats += f"      最大值(Max): {num_series.max():.2f}\n"
                stats += f"      最小值(Min): {num_series.min():.2f}\n"
        except Exception:
            continue
    if not has_num:
        stats += "  (当前数据集中未识别出可转换为数值的列)\n"

    top = tk.Toplevel(root)
    top.title("数据统计报表")
    top.geometry("520x450")
    text = tk.Text(top, font=("Consolas", 10), wrap="word")
    text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    text.insert(tk.END, stats)
    text.config(state=tk.DISABLED)

def show_chart():
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("图表生成", "请输入用于绘制频次统计的列名：")
    if not col or col not in df.columns:
        messagebox.showerror("错误", "列名不存在！")
        return
    chart_type = simpledialog.askstring("图表类型", "请选择图表种类：\n1 = 柱状图 (Bar)\n2 = 饼图 (Pie)\n3 = 折线图 (Line)", initialvalue="1")
    count_data = df[col].value_counts().head(10)
    if count_data.empty:
        messagebox.showwarning("提示", "该列没有足够的数据进行绘图！")
        return

    top = tk.Toplevel(root)
    top.title(f"数据可视化统计 - [{col}]")
    top.geometry("640x480")
    fig, ax = plt.subplots(figsize=(6, 4.5))

    if chart_type == "2":
        count_data.plot(kind='pie', ax=ax, autopct='%1.1f%%', startangle=90)
        ax.set_title(f"[{col}] Top 10 分布饼图", fontsize=11)
        ax.set_ylabel("")
    elif chart_type == "3":
        count_data.plot(kind='line', ax=ax, marker='o', color='#E91E63')
        ax.set_title(f"[{col}] 频次折线图", fontsize=11)
        ax.set_xlabel(col, fontsize=10)
        ax.set_ylabel("频次", fontsize=10)
        plt.xticks(rotation=45)
    else:
        count_data.plot(kind='bar', ax=ax, color='#1E88E5')
        ax.set_title(f"[{col}] Top 10 频次柱状图", fontsize=11)
        ax.set_xlabel(col, fontsize=10)
        ax.set_ylabel("频次", fontsize=10)
        plt.xticks(rotation=45)

    plt.tight_layout()
    canvas = FigureCanvasTkAgg(fig, master=top)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

def batch_format():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("格式化", "请输入要格式化的列名：")
    if not col or col not in df.columns:
        messagebox.showerror("错误", "列名不存在！")
        return
    opt = simpledialog.askstring("格式类型", "请选择格式化操作：\n1 = 转大写\n2 = 转小写\n3 = 首字母大写\n4 = 日期格式化 (YYYY-MM-DD)\n5 = 保留2位小数")
    if opt == "1":
        df[col] = df[col].astype(str).str.upper()
    elif opt == "2":
        df[col] = df[col].astype(str).str.lower()
    elif opt == "3":
        df[col] = df[col].astype(str).str.title()
    elif opt == "4":
        df[col] = pd.to_datetime(df[col], errors='coerce').dt.strftime('%Y-%m-%d').fillna(df[col])
    elif opt == "5":
        df[col] = pd.to_numeric(df[col], errors='coerce').round(2).fillna(df[col]).astype(str)
    else:
        messagebox.showwarning("提示", "操作取消或选项无效！")
        return
    save_file()
    load_table()
    messagebox.showinfo("完成", f"列 [{col}] 格式化已应用！")

def extract_data():
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    key = simpledialog.askstring("关键词提取", "请输入要在数据中提取的关键字：")
    if not key:
        return
    mask = df.apply(lambda row: key.lower() in str(row).lower(), axis=1)
    result = df[mask]
    if len(result) == 0:
        messagebox.showinfo("结果", "未找到包含该关键字的数据。")
        return
    save_path = filedialog.asksaveasfilename(
        defaultextension=".xlsx",
        filetypes=[("Excel 文件", "*.xlsx"), ("CSV 文件", "*.csv")]
    )
    if save_path:
        if save_path.lower().endswith('.xlsx'):
            result.to_excel(save_path, index=False)
        else:
            result.to_csv(save_path, index=False, encoding="utf-8-sig")
        messagebox.showinfo("成功", f"匹配的 {len(result)} 条数据已导出至：\n{save_path}")

# ================== 扩展操作 (增行列/冻结/计算/透视) ==================
def insert_row():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    pos = simpledialog.askinteger("插入行", f"请输入插入位置（行号从 1 到 {len(df)+1}）：", initialvalue=1)
    if not pos or pos < 1 or pos > len(df) + 1:
        messagebox.showerror("错误", "位置无效！")
        return
    empty_df = pd.DataFrame([[""] * len(df.columns)], columns=df.columns)
    df = pd.concat([df.iloc[:pos-1], empty_df, df.iloc[pos-1:]]).reset_index(drop=True)
    save_file()
    load_table()
    messagebox.showinfo("成功", f"在第 {pos} 行成功插入空行！")

def insert_column():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col_name = simpledialog.askstring("插入列", "请输入新列名称：")
    if not col_name:
        return
    if col_name in df.columns:
        messagebox.showerror("错误", "列名已存在！")
        return
    pos = simpledialog.askinteger("插入位置", f"请输入插入位置（从 1 到 {len(df.columns)+1}）：", initialvalue=len(df.columns)+1)
    if not pos or pos < 1 or pos > len(df.columns) + 1:
        pos = len(df.columns) + 1
    df.insert(pos - 1, col_name, "")
    save_file()
    load_table()
    messagebox.showinfo("成功", f"新列 [{col_name}] 插入成功！")

def hide_column():
    global hidden_columns
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("隐藏列", "请输入需要隐藏的列名：")
    if not col or col not in df.columns or col in hidden_columns:
        messagebox.showerror("错误", "列名不存在或已处于隐藏状态！")
        return
    hidden_columns.append(col)
    load_table()
    messagebox.showinfo("完成", f"列 [{col}] 已在视图中隐藏。")

def unhide_column():
    global hidden_columns
    if not hidden_columns:
        messagebox.showinfo("提示", "当前无隐藏列。")
        return
    col = simpledialog.askstring("取消隐藏", f"当前隐藏列列表：{hidden_columns}\n请输入需要恢复显示的列名：")
    if col not in hidden_columns:
        messagebox.showerror("错误", "该列未处于隐藏列表内！")
        return
    hidden_columns.remove(col)
    load_table()
    messagebox.showinfo("完成", f"列 [{col}] 已恢复显示。")

def freeze_column():
    global frozen_columns
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    num = simpledialog.askinteger("冻结前N列", f"请输入需要固定/冻结的前几列数量（0 到 {len(df.columns)}）：", initialvalue=1)
    if num is None or num < 0 or num > len(df.columns):
        messagebox.showerror("错误", "输入的列数超出有效范围！")
        return
    frozen_columns = num
    load_table()
    messagebox.showinfo("冻结设定", f"已成功设定前 {frozen_columns} 列为固定显示。")

def batch_sum():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    cols = simpledialog.askstring("求和", "请输入需要求和的数值列（逗号分隔，如：语文,数学）：")
    if not cols:
        return
    col_list = [c.strip() for c in cols.split(",") if c.strip()]
    for c in col_list:
        if c not in df.columns:
            messagebox.showerror("错误", f"未找到列：{c}")
            return
    new_col = simpledialog.askstring("结果保存列", "请输入保存总和的新列名：") or "求和结果"
    df[new_col] = df[col_list].apply(pd.to_numeric, errors='coerce').sum(axis=1).fillna(0).astype(str)
    save_file()
    load_table()
    messagebox.showinfo("求和成功", f"计算结果已填入列 [{new_col}]！")

def batch_avg():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    cols = simpledialog.askstring("平均值", "请输入需要求平均的列名（逗号分隔）：")
    if not cols:
        return
    col_list = [c.strip() for c in cols.split(",") if c.strip()]
    for c in col_list:
        if c not in df.columns:
            messagebox.showerror("错误", f"未找到列：{c}")
            return
    new_col = simpledialog.askstring("新列名", "请输入保存平均值的新列名：") or "平均值"
    df[new_col] = df[col_list].apply(pd.to_numeric, errors='coerce').mean(axis=1).round(2).fillna(0).astype(str)
    save_file()
    load_table()
    messagebox.showinfo("计算成功", f"平均值结果已记录于列 [{new_col}]！")

def set_cell_style():
    global cell_styles
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("样式配置", "请输入需要美化样式的列名：")
    if not col or col not in df.columns:
        messagebox.showerror("错误", "列名不存在！")
        return
    # 选取前景色
    fg_res = colorchooser.askcolor(title="选择字体颜色")
    fg_color = fg_res[1].replace("#", "") if fg_res and fg_res[1] else "000000"

    # 选取背景色
    bg_res = colorchooser.askcolor(title="选择单元格背景色")
    bg_color = bg_res[1].replace("#", "") if bg_res and bg_res[1] else "FFFFFF"

    font_size = simpledialog.askinteger("字号", "请输入字体大小（默认 11）：", initialvalue=11) or 11
    align = simpledialog.askstring("对齐方式", "输入对齐（left / center / right）：", initialvalue="center") or "center"

    font = Font(name='微软雅黑', size=font_size, color=fg_color)
    fill = PatternFill(start_color=bg_color, end_color=bg_color, fill_type="solid")
    alignment = Alignment(horizontal=align, vertical="center")
    border = Border(
        left=Side(style='thin', color="DDDDDD"),
        right=Side(style='thin', color="DDDDDD"),
        top=Side(style='thin', color="DDDDDD"),
        bottom=Side(style='thin', color="DDDDDD")
    )

    cell_styles[col] = {
        "font": font,
        "fill": fill,
        "alignment": alignment,
        "border": border
    }
    save_file()
    messagebox.showinfo("应用成功", f"列 [{col}] 样式已设置，将在 Excel 保存时保留。")

def create_pivot_table():
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    rows = simpledialog.askstring("行索引", "请输入作为行维度的列名：")
    if not rows or rows not in df.columns:
        messagebox.showerror("错误", "行索引列不存在！")
        return
    cols = simpledialog.askstring("列标签", "请输入作为列标签的列名（无则直接留空）：")
    values = simpledialog.askstring("数值指标", "请输入需要统计的值列：")
    if not values or values not in df.columns:
        messagebox.showerror("错误", "数值列不存在！")
        return
    aggfunc = simpledialog.askstring("聚合函数", "请输入聚合计算方式（sum / mean / count）：", initialvalue="sum") or "sum"

    try:
        temp_df = df.copy()
        temp_df[values] = pd.to_numeric(temp_df[values], errors='coerce')
        if cols and cols in temp_df.columns:
            pivot = pd.pivot_table(temp_df, index=rows, columns=cols, values=values, aggfunc=aggfunc, fill_value=0)
        else:
            pivot = pd.pivot_table(temp_df, index=rows, values=values, aggfunc=aggfunc, fill_value=0)
        pivot = pivot.reset_index()

        save_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel 文件", "*.xlsx")],
            initialfile="数据透视结果.xlsx"
        )
        if save_path:
            pivot.to_excel(save_path, index=False)
            messagebox.showinfo("生成完成", f"数据透视表已导出至：\n{save_path}")
    except Exception as e:
        messagebox.showerror("创建透视表出错", str(e))

def batch_import_files():
    global df, file_path, file_type, current_sheet, sheet_names
    files = filedialog.askopenfilenames(
        filetypes=[("表格及文本文件", "*.xlsx *.xls *.csv *.tsv *.txt")],
        title="选择多个文件批量合并"
    )
    if not files:
        return
    try:
        dfs = []
        for f in files:
            if f.lower().endswith(('.xlsx', '.xls')):
                temp_df = pd.read_excel(f, dtype=str)
            elif f.lower().endswith('.csv'):
                try:
                    temp_df = pd.read_csv(f, dtype=str, encoding="utf-8")
                except UnicodeDecodeError:
                    temp_df = pd.read_csv(f, dtype=str, encoding="gbk")
            else:
                try:
                    temp_df = pd.read_csv(f, sep="\t", dtype=str, encoding="utf-8")
                except UnicodeDecodeError:
                    temp_df = pd.read_csv(f, sep="\t", dtype=str, encoding="gbk")
            dfs.append(temp_df)
        df = pd.concat(dfs, ignore_index=True).fillna("")
        file_path = ""
        file_type = ""
        current_sheet = ""
        sheet_names = []
        load_table()
        messagebox.showinfo("批量合并完成", f"已成功合并 {len(files)} 个文件！\n合并后共 {len(df.columns)} 列，{len(df)} 行记录。")
    except Exception as e:
        messagebox.showerror("批量导入失败", str(e))

def switch_sheet():
    global df, current_sheet
    if file_type != "excel" or len(sheet_names) <= 1:
        messagebox.showwarning("提示", "当前文件并非多 Sheet 的 Excel 工作簿！")
        return
    selected = simpledialog.askstring("切换 Sheet", f"当前工作表：{current_sheet}\n所有工作表：\n{sheet_names}\n请输入目标工作表名称：")
    if not selected or selected not in sheet_names:
        messagebox.showerror("错误", "工作表名称无效！")
        return
    current_sheet = selected
    df = pd.read_excel(file_path, sheet_name=current_sheet, dtype=str).fillna("")
    load_table()
    messagebox.showinfo("已切换", f"当前显示工作表：{current_sheet}")

# ================== 辅助进阶功能 ==================
def hide_row():
    global hidden_rows
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("提示", "请选择需要隐藏的行！")
        return
    for item in selected:
        idx = int(item)
        if idx not in hidden_rows:
            hidden_rows.append(idx)
    load_table()
    messagebox.showinfo("完成", f"已隐藏选中的 {len(selected)} 行。")

def unhide_row():
    global hidden_rows
    if not hidden_rows:
        messagebox.showinfo("提示", "当前无隐藏行。")
        return
    hidden_rows = []
    load_table()
    messagebox.showinfo("完成", "已恢复显示所有被隐藏的行。")

def export_selected():
    if df is None:
        messagebox.showwarning("提示", "当前无数据！")
        return
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("提示", "请先勾选/选中需要导出的记录！")
        return
    idx_list = [int(item) for item in selected]
    selected_df = df.iloc[idx_list]
    save_path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel 文件", "*.xlsx"), ("CSV 文件", "*.csv")])
    if save_path:
        if save_path.lower().endswith('.xlsx'):
            selected_df.to_excel(save_path, index=False)
        else:
            selected_df.to_csv(save_path, index=False, encoding="utf-8-sig")
        messagebox.showinfo("导出完成", f"选中的 {len(selected_df)} 行已导出至：\n{save_path}")

def trim_all():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    df = df.apply(lambda col: col.astype(str).str.strip())
    save_file()
    load_table()
    messagebox.showinfo("清洗完成", "所有单元格首尾多余空格已清除！")

def reset_view():
    global hidden_columns, hidden_rows, frozen_columns
    hidden_columns = []
    hidden_rows = []
    frozen_columns = 0
    load_table()
    messagebox.showinfo("重置视图", "视图显示与列冻结均已恢复默认！")

def split_file_by_col():
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("按列拆分", "请输入要作为拆分依据的分类列名：")
    if not col or col not in df.columns:
        messagebox.showerror("错误", "列名不存在！")
        return
    folder = filedialog.askdirectory(title="选择保存生成文件的目录")
    if not folder:
        return
    unique_vals = df[col].dropna().unique()
    for val in unique_vals:
        sub_df = df[df[col] == val]
        safe_val = re.sub(r'[\/:*?"<>|]', '_', str(val))
        sub_path = os.path.join(folder, f"{col}_{safe_val}.xlsx")
        sub_df.to_excel(sub_path, index=False)
    messagebox.showinfo("拆分完成", f"已按 [{col}] 拆分出 {len(unique_vals)} 个子表文件！")

def change_case():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    mode = simpledialog.askstring("大小写转换", "请输入转换方式：\nupper = 全大写\nlower = 全小写\ntitle = 首字母大写")
    if not mode or mode.lower() not in ["upper", "lower", "title"]:
        messagebox.showwarning("提示", "取消或未知操作。")
        return
    mode = mode.lower()
    df = df.apply(lambda col: col.astype(str).str.upper() if mode == "upper" else
                             col.astype(str).str.lower() if mode == "lower" else
                             col.astype(str).str.title())
    save_file()
    load_table()
    messagebox.showinfo("转换成功", "整表文本大小写已转换完成！")

def split_by_rows():
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    typ = simpledialog.askstring("行拆分", "输入：\nfront = 取前 N 行\nback = 取后 N 行", initialvalue="front")
    n = simpledialog.askinteger("行数设定", "请输入 N 的具体行数值：", initialvalue=100)
    if not typ or typ.lower() not in ["front", "back"] or n is None or n <= 0:
        messagebox.showwarning("提示", "输入参数无效！")
        return
    out_df = df.head(n) if typ.lower() == "front" else df.tail(n)
    path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel 文件", "*.xlsx")])
    if path:
        out_df.to_excel(path, index=False)
        messagebox.showinfo("导出成功", f"已成功抽取并保存 {len(out_df)} 行数据！")

def move_column():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return
    col = simpledialog.askstring("移动列", "请输入要移动的列名：")
    pos = simpledialog.askinteger("目标列位", f"请输入移动到的目标列序号 (1 到 {len(df.columns)})：")
    if not col or col not in df.columns or pos is None:
        return
    cols = list(df.columns)
    old_idx = cols.index(col)
    cols.pop(old_idx)
    target_idx = max(0, min(pos - 1, len(cols)))
    cols.insert(target_idx, col)
    df = df[cols]
    save_file()
    load_table()
    messagebox.showinfo("移动完成", f"列 [{col}] 已移动至第 {target_idx + 1} 位。")

def find_and_jump():
    if df is None or tree is None:
        return
    key = simpledialog.askstring("快速查找定位", "请输入要检索定位的关键字：")
    if not key:
        return
    for idx, row in df.iterrows():
        if key.lower() in str(row).lower():
            tree.selection_set(str(idx))
            tree.focus(str(idx))
            tree.see(str(idx))
            return
    messagebox.showinfo("未找到", "在当前表格中未匹配到该关键字。")

def auto_column_width():
    if df is None:
        return
    cols = [c for c in df.columns if c not in hidden_columns]
    for col in cols:
        max_content_len = df[col].astype(str).str.len().max() if not df.empty else 0
        max_len = max(max_content_len, len(str(col))) + 3
        tree.column(col, width=min(max(max_len * 12, 70), 300))
    messagebox.showinfo("自适应列宽", "已根据内容长度自动适配列宽！")

def regex_replace():
    global df
    if df is None:
        return
    pat = simpledialog.askstring("正则替换", "请输入正则表达式模式 (Pattern)：")
    if not pat:
        return
    repl = simpledialog.askstring("正则替换", "请输入替换目标文本：") or ""
    col = simpledialog.askstring("目标列", "请输入目标列名（留空则对全表所有列执行）：")
    try:
        if col and col in df.columns:
            df[col] = df[col].astype(str).str.replace(pat, repl, regex=True)
        else:
            for c in df.columns:
                df[c] = df[c].astype(str).str.replace(pat, repl, regex=True)
        save_file()
        load_table()
        messagebox.showinfo("替换完成", "正则表达式替换已生效！")
    except Exception as e:
        messagebox.showerror("正则错误", f"执行异常：{str(e)}")

def drop_empty_cols():
    global df
    if df is None:
        return
    init_cols = len(df.columns)
    df = df.dropna(axis=1, how="all")
    # 进一步移除内容全为空字符的列
    cols_to_keep = [c for c in df.columns if df[c].astype(str).str.strip().ne('').any()]
    df = df[cols_to_keep]
    save_file()
    load_table()
    messagebox.showinfo("清理完成", f"已移除 {init_cols - len(df.columns)} 个全空列！")

def sample_rows():
    if df is None:
        return
    n = simpledialog.askinteger("随机抽样", "请输入抽取样本行数：", initialvalue=min(10, len(df)))
    if n and n > 0:
        out = df.sample(n=min(n, len(df)))
        save_path = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel 文件", "*.xlsx")])
        if save_path:
            out.to_excel(save_path, index=False)
            messagebox.showinfo("采样成功", f"已随机抽取 {len(out)} 行并导出保存！")

def download_images():
    if df is None:
        return
    col = simpledialog.askstring("下载图片", "请输入包含图片 URL 链接的列名：")
    if not col or col not in df.columns:
        messagebox.showerror("错误", "列名不存在！")
        return
    folder = filedialog.askdirectory(title="选择图片下载保存文件夹")
    if not folder:
        return
    success, fail = 0, 0
    for i, url in enumerate(df[col]):
        url_str = str(url).strip()
        if not url_str.startswith("http"):
            continue
        try:
            r = requests.get(url_str, timeout=6)
            if r.status_code == 200:
                ext = ".jpg"
                if ".png" in url_str: ext = ".png"
                elif ".gif" in url_str: ext = ".gif"
                with open(os.path.join(folder, f"img_{i+1}{ext}"), "wb") as f:
                    f.write(r.content)
                success += 1
            else:
                fail += 1
        except Exception:
            fail += 1
    messagebox.showinfo("下载完成", f"下载统计：\n成功：{success} 张\n失败：{fail} 张")

# ================== 可视化点击式自动公式 ==================
def write_excel_formula():
    global df
    if df is None:
        messagebox.showwarning("提示", "请先加载数据！")
        return

    # 1. 选择结果填充目标列
    top = tk.Toplevel(root)
    top.title("选择目标结果列")
    top.geometry("320x360")
    top.transient(root)
    top.grab_set()

    ttk.Label(top, text="选择公式计算结果写入的目标列：", font=("微软雅黑", 10)).pack(pady=8)
    listbox_col = tk.Listbox(top, font=("微软雅黑", 9), height=12)
    listbox_col.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)
    for col in df.columns:
        listbox_col.insert(tk.END, col)

    target_col = None

    def select_target_col():
        nonlocal target_col
        if not listbox_col.curselection():
            messagebox.showwarning("提示", "请先点击选中目标列！")
            return
        target_col = listbox_col.get(listbox_col.curselection())
        top.destroy()

    ttk.Button(top, text="确认目标列", command=select_target_col).pack(pady=8)
    top.wait_window()
    if not target_col:
        return

    # 2. 公式交互构建窗口
    formula_top = tk.Toplevel(root)
    formula_top.title("点击生成 Excel 函数公式 (全功能合集)")
    formula_top.geometry("620x680")
    formula_top.transient(root)
    formula_top.grab_set()

    main_frame_form = ttk.Frame(formula_top)
    main_frame_form.pack(fill=tk.BOTH, expand=True)

    canvas_form = tk.Canvas(main_frame_form, highlightthickness=0)
    scrollbar_form = ttk.Scrollbar(main_frame_form, orient="vertical", command=canvas_form.yview)
    scrollable_frame = ttk.Frame(canvas_form)

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas_form.configure(scrollregion=canvas_form.bbox("all"))
    )
    canvas_window = canvas_form.create_window((0, 0), window=scrollable_frame, anchor="nw")

    def on_canvas_configure(e):
        canvas_form.itemconfig(canvas_window, width=e.width)

    canvas_form.bind("<Configure>", on_canvas_configure)
    canvas_form.pack(side="left", fill="both", expand=True)
    scrollbar_form.pack(side="right", fill="y")
    canvas_form.configure(yscrollcommand=scrollbar_form.set)

    def _on_mousewheel(event):
        canvas_form.yview_scroll(int(-1 * (event.delta / 120)), "units")

    canvas_form.bind_all("<MouseWheel>", _on_mousewheel)

    def on_closing():
        canvas_form.unbind_all("<MouseWheel>")
        formula_top.destroy()

    formula_top.protocol("WM_DELETE_WINDOW", on_closing)

    formula_type = tk.StringVar(value="SUM")

    # 分类组件生成辅助函数
    def create_radio_group(parent, title, options, row_idx):
        frame = ttk.LabelFrame(parent, text=title, padding=8)
        frame.grid(row=row_idx, column=0, padx=10, pady=5, sticky="ew")
        for i, (text, val) in enumerate(options):
            r = i // 4
            c = i % 4
            ttk.Radiobutton(frame, text=text, variable=formula_type, value=val).grid(row=r, column=c, padx=6, pady=4, sticky="w")
        return row_idx + 1

    curr_row = 0
    curr_row = create_radio_group(scrollable_frame, "1. 基础统计运算", [
        ("求和 (SUM)", "SUM"), ("均值 (AVERAGE)", "AVERAGE"),
        ("最大值 (MAX)", "MAX"), ("最小值 (MIN)", "MIN"),
        ("计数 (COUNT)", "COUNT"), ("乘积 (PRODUCT)", "PRODUCT")
    ], curr_row)

    curr_row = create_radio_group(scrollable_frame, "2. 文本字符串处理", [
        ("转大写 (UPPER)", "UPPER"), ("转小写 (LOWER)", "LOWER"),
        ("字符长度 (LEN)", "LEN"), ("去除空格 (TRIM)", "TRIM"),
        ("左截取 (LEFT)", "LEFT"), ("右截取 (RIGHT)", "RIGHT")
    ], curr_row)

    curr_row = create_radio_group(scrollable_frame, "3. 逻辑与数值进阶", [
        ("绝对值 (ABS)", "ABS"), ("四舍五入 (ROUND)", "ROUND"),
        ("向上取整 (ROUNDUP)", "ROUNDUP"), ("开方 (SQRT)", "SQRT"),
        ("判断空值 (ISBLANK)", "ISBLANK")
    ], curr_row)

    # 计算参与列多选
    ttk.Label(scrollable_frame, text="选择参与计算的数据列（支持按住 Ctrl 多选）：", font=("微软雅黑", 9, "bold")).grid(
        row=curr_row, column=0, padx=10, pady=(10, 4), sticky="w"
    )
    curr_row += 1

    listbox_calc = tk.Listbox(scrollable_frame, font=("微软雅黑", 9), height=6, selectmode=tk.MULTIPLE)
    listbox_calc.grid(row=curr_row, column=0, padx=10, pady=4, sticky="ew")
    for col in df.columns:
        listbox_calc.insert(tk.END, col)
    curr_row += 1

    def col_to_letter(col_idx):
        """数字索引转 Excel 字母：0->A, 25->Z, 26->AA"""
        letter = ""
        col_idx += 1
        while col_idx > 0:
            col_idx, remainder = divmod(col_idx - 1, 26)
            letter = chr(65 + remainder) + letter
        return letter

    def generate_formula():
        selected_indices = listbox_calc.curselection()
        if not selected_indices:
            messagebox.showwarning("提示", "请在上方列表中至少选择一列参与计算！")
            return

        col_letters = [col_to_letter(idx) for idx in selected_indices]
        typ = formula_type.get()

        try:
            formula_list = []
            for i in range(len(df)):
                row_idx = i + 2  # Excel 从第 2 行开始为数据行（第 1 行为表头）
                if len(col_letters) == 1:
                    ref = f"{col_letters[0]}{row_idx}"
                    if typ in ["SUM", "AVERAGE", "MAX", "MIN", "COUNT", "PRODUCT", "ABS", "LEN", "TRIM", "UPPER", "LOWER", "ISBLANK", "SQRT"]:
                        formula_str = f"={typ}({ref})"
                    elif typ == "ROUND":
                        formula_str = f"=ROUND({ref}, 2)"
                    elif typ == "ROUNDUP":
                        formula_str = f"=ROUNDUP({ref}, 0)"
                    elif typ == "LEFT":
                        formula_str = f"=LEFT({ref}, 3)"
                    elif typ == "RIGHT":
                        formula_str = f"=RIGHT({ref}, 3)"
                    else:
                        formula_str = f"={typ}({ref})"
                else:
                    # 多列区域计算（如 A2:C2）
                    first_ref = f"{col_letters[0]}{row_idx}"
                    last_ref = f"{col_letters[-1]}{row_idx}"
                    if typ in ["SUM", "AVERAGE", "MAX", "MIN", "COUNT", "PRODUCT"]:
                        formula_str = f"={typ}({first_ref}:{last_ref})"
                    else:
                        refs = ",".join([f"{c}{row_idx}" for c in col_letters])
                        formula_str = f"={typ}({refs})"

                formula_list.append(formula_str)

            df[target_col] = formula_list
            save_file()
            load_table()
            on_closing()
            messagebox.showinfo("公式写入成功", f"公式已成功应用并写入列 [{target_col}]！\n样例公式：{formula_list[0] if formula_list else ''}")
        except Exception as e:
            messagebox.showerror("生成失败", f"错误详情：{str(e)}")

    ttk.Button(scrollable_frame, text="立即构建并应用公式", command=generate_formula).grid(
        row=curr_row, column=0, padx=10, pady=15, sticky="ew"
    )

def about_window():
    messagebox.showinfo(
        "关于软件",
        "Excel/CSV 全能数据处理工具 v5.0\n"
        "功能集成：\n"
        "1. 表格多源快速加载、清洗与多维导出\n"
        "2. 可视化点击式公式构造与一键填充\n"
        "3. 数据透视表分析、图形统计与文本正则批处理\n"
        "© 2026 专业增强版"
    )

# 快捷键绑定
root.bind("<Control-s>", lambda e: save_file())
root.bind("<Control-f>", lambda e: find_and_jump())

# ================== 界面布局构建 ==================
main_frame = ttk.Frame(root)
main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

# 1. 顶部文件控制栏
frame1 = ttk.Frame(main_frame)
frame1.pack(pady=4, fill=tk.X)
ttk.Label(frame1, text="文件路径:", font=("微软雅黑", 9)).pack(side=tk.LEFT, padx=4)
entry_path = ttk.Entry(frame1, font=("微软雅黑", 9))
entry_path.pack(side=tk.LEFT, padx=4, fill=tk.X, expand=True)
ttk.Button(frame1, text="选择文件", command=select_file).pack(side=tk.LEFT, padx=3)
ttk.Button(frame1, text="批量合并导入", command=batch_import_files).pack(side=tk.LEFT, padx=3)
ttk.Button(frame1, text="另存为...", command=save_as_new_file).pack(side=tk.LEFT, padx=3)
ttk.Button(frame1, text="切换Sheet", command=switch_sheet).pack(side=tk.LEFT, padx=3)

# 2. 检索控制栏
frame2 = ttk.Frame(main_frame)
frame2.pack(pady=4, fill=tk.X)
ttk.Label(frame2, text="全表过滤:", font=("微软雅黑", 9)).pack(side=tk.LEFT, padx=4)
entry_search = ttk.Entry(frame2, font=("微软雅黑", 9), width=24)
entry_search.pack(side=tk.LEFT, padx=4)
ttk.Button(frame2, text="搜索过滤", command=search_row).pack(side=tk.LEFT, padx=3)
ttk.Button(frame2, text="清空重置", command=load_table).pack(side=tk.LEFT, padx=3)
ttk.Button(frame2, text="定位查找 (Ctrl+F)", command=find_and_jump).pack(side=tk.LEFT, padx=3)

# 3. 数据表格展示区
tree_frame = ttk.Frame(main_frame)
tree_frame.pack(pady=4, fill=tk.BOTH, expand=True)
tree_scroll_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
tree_scroll_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
tree = ttk.Treeview(
    tree_frame,
    show="headings",
    yscrollcommand=tree_scroll_y.set,
    xscrollcommand=tree_scroll_x.set
)
tree_scroll_y.config(command=tree.yview)
tree_scroll_x.config(command=tree.xview)
tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
tree_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
tree.pack(fill=tk.BOTH, expand=True)

# 右键快捷菜单
def on_right_click(event):
    item = tree.identify_row(event.y)
    if item:
        tree.selection_set(item)
        menu.post(event.x_root, event.y_root)

menu = tk.Menu(root, tearoff=0)
menu.add_command(label="复制当前单元格行数据", command=lambda: root.clipboard_clear() or root.clipboard_append(str(tree.item(tree.selection())["values"])))
menu.add_command(label="选中全部", command=lambda: [tree.selection_add(i) for i in tree.get_children()])
menu.add_separator()
menu.add_command(label="编辑此行", command=edit_row)
menu.add_command(label="删除此行", command=delete_row)
tree.bind("<Button-3>", on_right_click)

# 4. 基础操作工具栏
frame3 = ttk.Frame(main_frame)
frame3.pack(pady=4, fill=tk.X)
ttk.Button(frame3, text="新增行", command=add_row).pack(side=tk.LEFT, padx=3)
ttk.Button(frame3, text="插入空行", command=insert_row).pack(side=tk.LEFT, padx=3)
ttk.Button(frame3, text="编辑选定行", command=edit_row).pack(side=tk.LEFT, padx=3)
ttk.Button(frame3, text="删除选定行", command=delete_row).pack(side=tk.LEFT, padx=3)
ttk.Button(frame3, text="新增列", command=insert_column).pack(side=tk.LEFT, padx=3)
ttk.Button(frame3, text="保存文件 (Ctrl+S)", command=save_file).pack(side=tk.LEFT, padx=3)

# 5. 高级功能操作面板
btn_frame = ttk.LabelFrame(main_frame, text="数据处理与分析工具箱", padding=6)
btn_frame.pack(pady=4, fill=tk.X)

# 行 0
ttk.Button(btn_frame, text="清除全空行", command=clear_empty_rows, width=12).grid(row=0, column=0, padx=3, pady=3)
ttk.Button(btn_frame, text="数据去重", command=remove_duplicates, width=12).grid(row=0, column=1, padx=3, pady=3)
ttk.Button(btn_frame, text="单列拆分", command=split_column, width=12).grid(row=0, column=2, padx=3, pady=3)
ttk.Button(btn_frame, text="多列合并", command=merge_columns, width=12).grid(row=0, column=3, padx=3, pady=3)
ttk.Button(btn_frame, text="隐藏指定列", command=hide_column, width=12).grid(row=0, column=4, padx=3, pady=3)
ttk.Button(btn_frame, text="取消列隐藏", command=unhide_column, width=12).grid(row=0, column=5, padx=3, pady=3)
ttk.Button(btn_frame, text="冻结前N列", command=freeze_column, width=12).grid(row=0, column=6, padx=3, pady=3)
ttk.Button(btn_frame, text="可视化公式", command=write_excel_formula, width=12).grid(row=0, column=7, padx=3, pady=3)

# 行 1
ttk.Button(btn_frame, text="批量替换", command=batch_replace, width=12).grid(row=1, column=0, padx=3, pady=3)
ttk.Button(btn_frame, text="列排序", command=sort_data, width=12).grid(row=1, column=1, padx=3, pady=3)
ttk.Button(btn_frame, text="条件筛选", command=filter_data, width=12).grid(row=1, column=2, padx=3, pady=3)
ttk.Button(btn_frame, text="添加序号列", command=add_serial_number, width=12).grid(row=1, column=3, padx=3, pady=3)
ttk.Button(btn_frame, text="多列求和", command=batch_sum, width=12).grid(row=1, column=4, padx=3, pady=3)
ttk.Button(btn_frame, text="多列求均值", command=batch_avg, width=12).grid(row=1, column=5, padx=3, pady=3)
ttk.Button(btn_frame, text="数据透视表", command=create_pivot_table, width=12).grid(row=1, column=6, padx=3, pady=3)
ttk.Button(btn_frame, text="删除选定列", command=delete_column, width=12).grid(row=1, column=7, padx=3, pady=3)

# 行 2
ttk.Button(btn_frame, text="重命名列", command=rename_column, width=12).grid(row=2, column=0, padx=3, pady=3)
ttk.Button(btn_frame, text="填充缺失值", command=fill_empty, width=12).grid(row=2, column=1, padx=3, pady=3)
ttk.Button(btn_frame, text="列格式化", command=batch_format, width=12).grid(row=2, column=2, padx=3, pady=3)
ttk.Button(btn_frame, text="单元格样式", command=set_cell_style, width=12).grid(row=2, column=3, padx=3, pady=3)
ttk.Button(btn_frame, text="关键字提取", command=extract_data, width=12).grid(row=2, column=4, padx=3, pady=3)
ttk.Button(btn_frame, text="统计报表", command=data_statistics, width=12).grid(row=2, column=5, padx=3, pady=3)
ttk.Button(btn_frame, text="生成图表", command=show_chart, width=12).grid(row=2, column=6, padx=3, pady=3)
ttk.Button(btn_frame, text="隐藏选中行", command=hide_row, width=12).grid(row=2, column=7, padx=3, pady=3)

# 行 3
ttk.Button(btn_frame, text="取消行隐藏", command=unhide_row, width=12).grid(row=3, column=0, padx=3, pady=3)
ttk.Button(btn_frame, text="导出选中行", command=export_selected, width=12).grid(row=3, column=1, padx=3, pady=3)
ttk.Button(btn_frame, text="去首尾空格", command=trim_all, width=12).grid(row=3, column=2, padx=3, pady=3)
ttk.Button(btn_frame, text="重置视图", command=reset_view, width=12).grid(row=3, column=3, padx=3, pady=3)
ttk.Button(btn_frame, text="按列拆分表", command=split_file_by_col, width=12).grid(row=3, column=4, padx=3, pady=3)
ttk.Button(btn_frame, text="整表大小写", command=change_case, width=12).grid(row=3, column=5, padx=3, pady=3)
ttk.Button(btn_frame, text="按行截取拆分", command=split_by_rows, width=12).grid(row=3, column=6, padx=3, pady=3)
ttk.Button(btn_frame, text="移动列位置", command=move_column, width=12).grid(row=3, column=7, padx=3, pady=3)

# 行 4
ttk.Button(btn_frame, text="自适应列宽", command=auto_column_width, width=12).grid(row=4, column=0, padx=3, pady=3)
ttk.Button(btn_frame, text="正则替换", command=regex_replace, width=12).grid(row=4, column=1, padx=3, pady=3)
ttk.Button(btn_frame, text="删除全空列", command=drop_empty_cols, width=12).grid(row=4, column=2, padx=3, pady=3)
ttk.Button(btn_frame, text="随机抽样", command=sample_rows, width=12).grid(row=4, column=3, padx=3, pady=3)
ttk.Button(btn_frame, text="批量下载图片", command=download_images, width=12).grid(row=4, column=4, padx=3, pady=3)
ttk.Button(btn_frame, text="关于软件", command=about_window, width=12).grid(row=4, column=5, padx=3, pady=3)

# 表格外观样式统一微调
style = ttk.Style(root)
if "clam" in style.theme_names():
    style.theme_use("clam")

style.configure("Treeview.Heading", font=("微软雅黑", 9, "bold"), background="#E0E0E0")
style.configure("Treeview", font=("微软雅黑", 9), rowheight=24)

if __name__ == "__main__":
    root.mainloop()