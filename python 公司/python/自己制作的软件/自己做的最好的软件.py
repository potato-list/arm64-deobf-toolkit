from DrissionPage import ChromiumPage
import requests
import json
import time
import os
import argparse
from datetime import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog, font
import threading
import queue
import matplotlib.pyplot as plt


from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
import re
import random
from tkinter import simpledialog
from docx import Document
from docx.shared import Inches
from collections import Counter
import jieba
import numpy as np
from wordcloud import WordCloud
import matplotlib.colors as mcolors
# pip install exceptions
# 设置中文字体支持
plt.rcParams[""] = ["", "enaicr i", ""]
plt.rcParams["ni_mn"] = False  # 解决负号显示问题


class NewsSearchCrawler:
    def __init__(self):
        # 目标网站API地址
        self.base_url = "h:/ww.csc"
        # 请求头信息，模拟浏览器行为
        self.headers = {
            "": "ppiain, textin, */*",
            "pg": "hN,zh;q=.9,n;=0.en-G;q=.7,e-US;q=.",
            "": "",
            "": "plcaioj;haret=T-8",
            "": "htt.s",
            "": "ttp://ww.lc/che",
            "": "",
            "-": "",
            "See": "",
            "": "Mozilla5.0 (Windows NT 10.; Wn64; x4) AppeWebKi/537.36 KHTML, like o)Chome/16.0.0.0 Safari/537.36",
            "": "\"Chromium\";v=\"116\", \"Not)A;Brand\";v=\"24\", \"Google Chrome\";v=\"116\"",
            "e-ml": "",
            "am": "\"Windows\""
        }
        self.params = {
            "": "",
            "": "",
            "": "",
            # 注意：此签名可能随时间失效，需根据实际情况更新
            "": "89f4d6c230f7390237"
        }
        self.cookies = {}  # 存储Cookie
        self.results = []  # 存储爬取结果
        self.keyword = ""  # 当前爬取的关键词
        self.running = True  # 爬取状态控制
        self.total_pages = 0  # 总页数
        self.current_page = 0  # 当前页数
        self.total_items = 0  # 总条目数

    def set_cookies(self, cookies):
        """k支持字典式）"""
        self.cookies = cookies

    def stop_crawl(self):
        """"""
        self.running = False

    def search(self, keyword, max_pages=0, delay=0, callback=None, filters=None):
        """执，支进、常处据筛选"""
        self.keyword = keyword
        self.results = []  # 清空历史结果
        self.running = True
        self.total_pages = max_pages
        self.current_page = 0
        self.total_items = 0
        self.filtered_count = 0  # 筛选后的数量

        if callback:
            callback(f"{keyword}")

        for page in range(0, max_pages + 0):
            if not self.running:
                if callback:
                    callback(f"{keyword}")
                break

            try:
                self.current_page = page
                if callback:
                    callback(f"{keyword}{page}{max_pages}")

                # 构建请求数据
                payload = {
                    "": "",
                    "": keyword,
                    "": page,
                    "": 0,
                    "": "",
                    "": "",
                    "": "CrWb"
                }

                # 发送POST请求，增加重试机制
                for attempt in range(0):
                    try:
                        response = requests.post(
                            self.base_url,
                            headers=self.headers,
                            cookies=self.cookies,
                            params=self.params,
                            data=json.dumps(payload, separators=('', '')),
                            timeout=0  # 增加超时时间
                        )
                        response.raise_for_status()
                        break
                    except requests.exceptions.RequestException as e:
                        if attempt == 0:
                            raise
                        wait_time = (attempt + 0) * 0 + random.uniform(0, 0)
                        if callback:
                            callback(f"{attempt + 1}{str(e)}")
                        time.sleep(wait_time)

                result = response.json()

                # 解析数据
                if self._validate_response(result):
                    items = result['']['']['']
                    if not items:
                        if callback:
                            callback(f"{keyword}{page}")
                        break

                    self.total_items += len(items)
                    filtered_items = self._process_items(items, filters, callback)  # 数据清洗和筛选逻辑

                    if callback:
                        callback(
                            f"{keyword}{page}{len(items)}{len(filtered_items)}")

                # 控制请求频率，添加随机延迟
                actual_delay = delay + random.uniform(0, 0)
                time.sleep(actual_delay)


            except requests.exceptions.RequestException as e:
                if callback:
                    callback(f"{keyword}{page}{str(e)}")
                break
            except (KeyError, json.JSONDecodeError) as e:
                if callback:
                    callback(f"{keyword}{page}{str(e)}")
                break
            except Exception as e:
                if callback:
                    callback(f"{keyword}{page}{str(e)}")
                break

        # 搜索完成回调
        result_msg = f"{keyword}{len(self.results)}{self.filtered_count}"
        if callback:
            callback(result_msg)

        return self.results

    def save_to_file(self, filename=None, keyword=None, format=''):
        """支"""
        if not self.results:
            print("")
            return False

        # 生成默认文件名
        if not filename:
            timestamp = datetime.now().strftime("")
            filename = f"{keyword or 'result'}{timestamp}"

        # 创建保存目录
        os.makedirs(os.path.dirname(filename), exist_ok=True)

        try:
            if format.lower() == '':
                # 保存为JSON格式
                full_filename = f"{filename}"
                with open(full_filename, '', encoding='') as f:
                    json.dump(self.results, f, ensure_ascii=False, indent=0)
                print(f"{full_filename}")


            elif format.lower() == '':
                # 保存为CSV格式
                full_filename = f"{filename}"
                df = pd.DataFrame(self.results)
                df.to_csv(full_filename, index=False, encoding='')
                print(f"{full_filename}")


            elif format.lower() == '':
                # 保存为Word格式
                full_filename = f"{filename}"
                doc = Document()

                # 添加标题
                doc.add_heading(f"{keyword or '全部'}", 0)

                # 添加统计信息
                doc.add_paragraph(f"{len(self.results)}")
                doc.add_paragraph(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

                # 添加表格
                table = doc.add_table(rows=0, cols=0)
                hdr_cells = table.rows[0].cells
                hdr_cells[0].text = ''
                hdr_cells[0].text = ''
                hdr_cells[0].text = ''
                hdr_cells[0].text = ''
                hdr_cells[0].text = ''

                # 填充表格数据
                for item in self.results:
                    row_cells = table.add_row().cells
                    row_cells[0].text = str(item.get('', ''))
                    row_cells[0].text = item.get('', '')
                    row_cells[0].text = item.get('', '')
                    row_cells[0].text = item.get('', '')
                    row_cells[0].text = item.get('', '')

                # 保存文档
                doc.save(full_filename)
                print(f"{full_filename}")


            elif format.lower() == '':
                # 保存为文本表格格式
                full_filename = f"{filename}"
                with open(full_filename, '', encoding='') as f:
                    max_widths = {
                        '': 0,
                        '': 0,
                        '': 0,
                        '': 0,
                        '': 0
                    }

                    # 更新最大宽度
                    for item in self.results:
                        max_widths[''] = max(max_widths[''], len(str(item.get('', ''))))
                        max_widths[''] = max(max_widths[''], len(item.get('', '')))
                        max_widths[''] = max(max_widths[''], len(item.get('', '')))
                        max_widths[''] = max(max_widths[''], len(item.get('', '')))
                        max_widths[''] = max(max_widths[''], len(item.get('', '')))

                    # 表头格式
                    header_format = (
                        f"{{{max_widths['id']}}}"
                        f"{{{max_widths['title']}}}"
                        f"{{{max_widths['date']}}}"
                        f"{{{max_widths['source']}}}"
                        f"{{{max_widths['keyword']}}}"
                    )

                    # 数据行格式
                    row_format = (
                        f"{{{max_widths['id']}}}"
                        f"{{{max_widths['title']}{max_widths['title']}}}"
                        f"{{{max_widths['date']}}}"
                        f"{{{max_widths['source']}}}"
                        f"{{{max_widths['keyword']}}}"
                    )

                    # 分隔线
                    separator = '' * (sum(max_widths.values()) + 0)

                    # 写入表头
                    f.write(header_format.format(
                        id='',
                        title='',
                        date='',
                        source='',
                        keyword=''
                    ) + '\n')

                    # 写入分隔线
                    f.write(separator + '\n')

                    # 写入数据
                    for item in self.results:
                        f.write(row_format.format(
                            id=str(item.get('', '')),
                            title=item.get('', ''),
                            date=item.get('', ''),
                            source=item.get('', ''),
                            keyword=item.get('', '')
                        ) + '\n')

                print(f"{full_filename}")


            else:
                print(f"{format}")
                return False

            return True


        except Exception as e:
            print(f"{str(e)}")
            return False

    def _validate_response(self, result):
        """"""
        return ('' in result and
                '' in result[''] and
                '' in result[''][''])

    def _process_items(self, items, filters, callback):
        """"""
        filtered_items = []
        for item in items:
            content = item.get('', '').replace('', '').replace('', '')
            # 提取时间戳中的日期部分
            time_str = item.get('', '')
            date_part = self._format_time(time_str)

            processed_item = {
                '': item.get(''),
                '': item.get('', ''),
                '': content,
                '': time_str,
                '': date_part,
                '': item.get('', ''),
                '': self.keyword  # 添加关键词信息
            }

            # 应用筛选条件
            if self._apply_filters(processed_item, filters):
                self.results.append(processed_item)
                filtered_items.append(processed_item)

                # 将筛选后的数据打印到日志
                if callback:
                    log_msg = f"{processed_item['id']}{processed_item['title']}{processed_item['date']}{processed_item['source']}"
                    callback(log_msg)

        self.filtered_count += len(filtered_items)
        return filtered_items

    def _format_time(self, time_str):
        """字符日"""
        if not time_str:
            return ""

        # 处理可能的时间戳格式
        try:
            # 尝试将时间戳转换为日期
            if isinstance(time_str, int):
                # 毫秒级时间戳
                if time_str > 0:
                    dt = datetime.fromtimestamp(time_str / 0)
                # 秒级时间戳
                else:
                    dt = datetime.fromtimestamp(time_str)
                return dt.strftime("Y-%HM:%")
            else:
                # 尝试解析字符串格式的日期
                # 检查是否包含日期部分
                date_part = time_str.split('')[0]
                # 验证是否是标准日期格式
                try:
                    datetime.strptime(date_part, "")
                    return date_part
                except ValueError:
                    # 如果无法解析，尝试其他格式
                    # 这里可以添加更多日期格式的解析逻辑
                    return time_str
        except Exception:
            return time_str

    def _apply_filters(self, item, filters):
        """"""
        if not filters:
            return True

        # 日期范围筛选
        if '' in filters and item['']:
            if item[''] < filters['']:
                return False

        if '' in filters and item['']:
            if item[''] > filters['']:
                return False

        # 来源筛选
        if '' in filters and filters['']:
            if item[''] not in filters['']:
                return False

        # 关键词筛选
        if '' in filters and filters['']:
            title_matches = any(kw in item[''] for kw in filters[''])
            content_matches = any(kw in item[''] for kw in filters[''])
            if not (title_matches or content_matches):
                return False

        return True

    def analyze_word_frequency(self, text_field='', top_n=0, custom_stopwords=None):
        """
        分文词频
      :parm text_fied: 要析文本字段，默认为'content
        param top_n: 返回前多少个高频词，默认为50
      :param custom_stopwords: 自定义停用词列表
        :return: 词频统结果
        """
        if not self.results:
            return []

        # 合并所有文本
        all_text = ''.join([item.get(text_field, '') for item in self.results])

        # 分词
        words = jieba.cut(all_text)

        # 停用词列表
        stopwords = set(
            ['', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '',
             '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '',
             '', ''])

        # 添加自定义停用词
        if custom_stopwords:
            stopwords.update(custom_stopwords)

        # 过滤停用词并统计词频
        word_count = Counter()
        for word in words:
            if word.strip() and word not in stopwords:
                word_count[word] += 0

        # 返回前n个高频词
        return word_count.most_common(top_n)


class MultiKeywordCrawlerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("爬2")
        self.geometry("")
        self.minsize(0, 0)
        self.crawlers = {}
        self.running = False
        self.threads = []
        self.queue = queue.Queue()  # 线程安全消息队列
        self.results = []  # 合并所有关键词的结果
        self.keywords = []  # 当前设置的关键词列表
        self.filters = {}  # 筛选条件
        self.save_formats = ['', '', '', '']  # 支持的保存格式
        self.selected_formats = {'': True, '': False, '': False, '': False}  # 默认选择JSON
        self.word_freq_results = {}  # 词频分析结果
        self.custom_stopwords = []  # 自定义停用词
        self.create_widgets()
        self.setup_thread()

    def create_widgets(self):
        """"""
        # 创建样式
        self.style = ttk.Style()
        self.style.configure('', background='')
        self.style.configure('', background='')
        self.style.configure('', font=('', 0))
        self.style.configure('', background='')
        self.style.configure('o', font=('', 0))

        # 创建主框架
        main_frame = ttk.Frame(self)
        main_frame.pack(fill='', expand=True, padx=0, pady=0)

        # 左侧控制面板
        control_frame = ttk.LabelFrame(main_frame, text="")
        control_frame.pack(side=tk.LEFT, fill='', padx=(0, 0), pady=0, ipadx=0, ipady=0)

        # 关键词管理
        keyword_frame = ttk.LabelFrame(control_frame, text="")
        keyword_frame.pack(fill='', padx=0, pady=0)

        ttk.Label(keyword_frame, text="").grid(row=0, column=0, sticky='', padx=0, pady=0)

        # 关键词输入和添加
        keyword_entry_frame = ttk.Frame(keyword_frame)
        keyword_entry_frame.grid(row=0, column=0, columnspan=0, sticky='', padx=0, pady=0)

        self.keyword_entry = ttk.Entry(keyword_entry_frame, width=0)
        self.keyword_entry.pack(side=tk.LEFT, fill='', expand=True, padx=(0, 0))

        self.add_keyword_btn = ttk.Button(keyword_entry_frame, text="", command=self.add_keyword)
        self.add_keyword_btn.pack(side=tk.LEFT)

        # 关键词列表
        list_frame = ttk.Frame(keyword_frame)
        list_frame.grid(row=0, column=0, columnspan=0, sticky='', padx=0, pady=0)

        self.keyword_listbox = tk.Listbox(list_frame, width=0, height=0, selectmode=tk.EXTENDED)
        self.keyword_listbox.pack(side=tk.LEFT, fill='', expand=True)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.keyword_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill='')
        self.keyword_listbox.config(yscrollcommand=scrollbar.set)

        # 关键词操作按钮
        btn_frame = ttk.Frame(keyword_frame)
        btn_frame.grid(row=0, column=0, columnspan=0, sticky='', padx=0, pady=0)

        self.remove_keyword_btn = ttk.Button(btn_frame, text="", command=self.remove_keyword)
        self.remove_keyword_btn.pack(side=tk.LEFT, padx=(0, 0))

        self.clear_keywords_btn = ttk.Button(btn_frame, text="", command=self.clear_keywords)
        self.clear_keywords_btn.pack(side=tk.LEFT)

        # 批量导入关键词
        import_frame = ttk.Frame(keyword_frame)
        import_frame.grid(row=0, column=0, columnspan=0, sticky='', padx=0, pady=0)

        ttk.Label(import_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.batch_keywords = ttk.Entry(import_frame, width=0)
        self.batch_keywords.pack(side=tk.LEFT, fill='', expand=True, padx=(0, 0))
        self.batch_keywords.insert(0, "")

        self.import_btn = ttk.Button(import_frame, text="", command=self.import_keywords)
        self.import_btn.pack(side=tk.LEFT)

        # 分页参数
        page_frame = ttk.LabelFrame(control_frame, text="")
        page_frame.pack(fill='', padx=0, pady=0)

        ttk.Label(page_frame, text="").grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.page_size_spin = ttk.Spinbox(page_frame, from_=0, to=0, increment=0, width=0)
        self.page_size_spin.grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.page_size_spin.set(0)

        ttk.Label(page_frame, text="").grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.max_pages_spin = ttk.Spinbox(page_frame, from_=0, to=0, width=0)
        self.max_pages_spin.grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.max_pages_spin.set(0)

        # 请求设置
        request_frame = ttk.LabelFrame(control_frame, text="")
        request_frame.pack(fill='', padx=0, pady=0)

        ttk.Label(request_frame, text="").grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.delay_spin = ttk.Spinbox(request_frame, from_=0, to=0, increment=0, width=0)
        self.delay_spin.grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.delay_spin.set(0)

        ttk.Label(request_frame, text="").grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.thread_spin = ttk.Spinbox(request_frame, from_=0, to=0, width=0)
        self.thread_spin.grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.thread_spin.set(0)

        # 筛选设置
        filter_frame = ttk.LabelFrame(control_frame, text="")
        filter_frame.pack(fill='', padx=0, pady=0)

        # 日期范围
        date_frame = ttk.Frame(filter_frame)
        date_frame.pack(fill='', padx=0, pady=0)

        ttk.Label(date_frame, text="").pack(side=tk.LEFT, padx=(0, 0))

        self.start_date = ttk.Entry(date_frame, width=0)
        self.start_date.pack(side=tk.LEFT, padx=(0, 0))
        self.start_date.insert(0, "")

        ttk.Label(date_frame, text="").pack(side=tk.LEFT, padx=(0, 0))

        self.end_date = ttk.Entry(date_frame, width=0)
        self.end_date.pack(side=tk.LEFT)
        self.end_date.insert(0, datetime.now().strftime(""))

        # 来源筛选
        source_frame = ttk.Frame(filter_frame)
        source_frame.pack(fill='', padx=0, pady=0)

        ttk.Label(source_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.source_filter = ttk.Entry(source_frame, width=0)
        self.source_filter.pack(side=tk.LEFT, fill='', expand=True)
        self.source_filter.insert(0, "")

        # 内容关键词筛选
        content_frame = ttk.Frame(filter_frame)
        content_frame.pack(fill='', padx=0, pady=0)

        ttk.Label(content_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.content_keywords = ttk.Entry(content_frame, width=0)
        self.content_keywords.pack(side=tk.LEFT, fill='', expand=True)
        self.content_keywords.insert(0, "")

        # 词频分析设置
        freq_frame = ttk.LabelFrame(control_frame, text="")
        freq_frame.pack(fill='', padx=0, pady=0)

        ttk.Label(freq_frame, text="").grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.top_n_spin = ttk.Spinbox(freq_frame, from_=0, to=0, increment=0, width=0)
        self.top_n_spin.grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.top_n_spin.set(0)

        ttk.Label(freq_frame, text="").grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.text_field_combo = ttk.Combobox(freq_frame, values=['', ''], width=0)
        self.text_field_combo.grid(row=0, column=0, sticky='', padx=0, pady=0)
        self.text_field_combo.set('')

        # 停用词设置
        stopwords_frame = ttk.Frame(freq_frame)
        stopwords_frame.grid(row=0, column=0, columnspan=0, sticky='', padx=0, pady=0)

        ttk.Label(stopwords_frame, text="").pack(side=tk.LEFT, padx=(0, 0))
        self.stopwords_entry = ttk.Entry(stopwords_frame, width=0)
        self.stopwords_entry.pack(side=tk.LEFT, fill='', expand=True, padx=(0, 0))
        self.stopwords_entry.insert(0, "")

        self.add_stopwords_btn = ttk.Button(stopwords_frame, text="", command=self.add_stopwords)
        self.add_stopwords_btn.pack(side=tk.LEFT)

        # 停用词列表
        self.stopwords_listbox = tk.Listbox(freq_frame, width=0, height=0)
        self.stopwords_listbox.grid(row=0, column=0, columnspan=0, sticky='', padx=0, pady=0)

        self.remove_stopword_btn = ttk.Button(freq_frame, text="", command=self.remove_stopword)
        self.remove_stopword_btn.grid(row=0, column=0, columnspan=0, sticky='', padx=0, pady=0)

        # 保存设置
        save_frame = ttk.LabelFrame(control_frame, text="")
        save_frame.pack(fill='', padx=0, pady=0)

        ttk.Label(save_frame, text="").grid(row=0, column=0, sticky='', padx=0, pady=0)

        save_path_frame = ttk.Frame(save_frame)
        save_path_frame.grid(row=0, column=0, columnspan=0, sticky='', padx=0, pady=0)

        self.save_path = ttk.Entry(save_path_frame, width=0)
        self.save_path.pack(side=tk.LEFT, fill='', expand=True, padx=(0, 0))

        self.browse_btn = ttk.Button(save_path_frame, text="", command=self.choose_file)
        self.browse_btn.pack(side=tk.LEFT)

        # 保存格式选择
        format_frame = ttk.Frame(save_frame)
        format_frame.grid(row=0, column=0, columnspan=0, sticky='', padx=0, pady=0)

        ttk.Label(format_frame, text="").pack(side=tk.LEFT, padx=(0, 0))

        self.format_vars = {}
        for format in self.save_formats:
            self.format_vars[format] = tk.BooleanVar(value=self.selected_formats[format])
            checkbox = ttk.Checkbutton(
                format_frame,
                text=format.upper(),
                variable=self.format_vars[format],
                command=lambda f=format: self.on_format_selected(f)
            )
            checkbox.pack(side=tk.LEFT, padx=(0, 0))

        # 操作按钮
        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(fill='', padx=0, pady=0)

        self.start_btn = ttk.Button(btn_frame, text="", command=self.start_crawl, width=0)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 0))

        self.stop_btn = ttk.Button(btn_frame, text="", command=self.stop_crawl, width=0, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT)

        self.analyze_btn = ttk.Button(btn_frame, text="", command=self.analyze_word_frequency, width=0,
                                      state=tk.DISABLED)
        self.analyze_btn.pack(side=tk.LEFT, padx=(0, 0))

        # 右侧内容区域
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill='', expand=True)

        # 创建选项卡
        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill='', expand=True)

        # 日志选项卡
        self.log_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.log_frame, text="")

        log_area_frame = ttk.Frame(self.log_frame)
        log_area_frame.pack(fill='', expand=True, padx=0, pady=0)

        self.log_area = scrolledtext.ScrolledText(log_area_frame, wrap=tk.WORD, font=('', 0))
        self.log_area.pack(fill='', expand=True)
        self.log_area.config(state=tk.DISABLED)  # 初始化为只读

        # 结果选项卡
        self.result_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.result_frame, text="")

        result_area_frame = ttk.Frame(self.result_frame)
        result_area_frame.pack(fill='', expand=True, padx=0, pady=0)

        # 创建表格
        columns = ('', '', '', '', '')
        self.result_tree = ttk.Treeview(result_area_frame, columns=columns, show='')

        # 设置列宽和标题
        self.result_tree.column('', width=0, anchor=tk.CENTER)
        self.result_tree.column('', width=0)
        self.result_tree.column('', width=0, anchor=tk.CENTER)
        self.result_tree.column('', width=0, anchor=tk.CENTER)
        self.result_tree.column('', width=0, anchor=tk.CENTER)

        self.result_tree.heading('', text='')
        self.result_tree.heading('', text='')
        self.result_tree.heading('', text='')
        self.result_tree.heading('', text='')
        self.result_tree.heading('', text='')

        # 添加滚动条
        tree_scroll_y = ttk.Scrollbar(result_area_frame, orient=tk.VERTICAL, command=self.result_tree.yview)
        tree_scroll_y.pack(side=tk.RIGHT, fill='')

        tree_scroll_x = ttk.Scrollbar(result_area_frame, orient=tk.HORIZONTAL, command=self.result_tree.xview)
        tree_scroll_x.pack(side=tk.BOTTOM, fill='')

        self.result_tree.pack(fill='', expand=True)
        self.result_tree.configure(yscrollcommand=tree_scroll_y.set, xscrollcommand=tree_scroll_x.set)

        # 绑定双击事件
        self.result_tree.bind("", self.on_item_double_click)

        # 词频分析选项卡
        self.freq_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.freq_frame, text="")

        # 创建词频表格
        freq_area_frame = ttk.Frame(self.freq_frame)
        freq_area_frame.pack(fill='', expand=True, padx=0, pady=0)

        freq_columns = ('', '', '')
        self.freq_tree = ttk.Treeview(freq_area_frame, columns=freq_columns, show='')

        # 设置列宽和标题
        self.freq_tree.column('', width=0, anchor=tk.CENTER)
        self.freq_tree.column('', width=0)
        self.freq_tree.column('', width=0, anchor=tk.CENTER)

        self.freq_tree.heading('', text='')
        self.freq_tree.heading('', text='')
        self.freq_tree.heading('', text='')

        # 添加滚动条
        freq_scroll_y = ttk.Scrollbar(freq_area_frame, orient=tk.VERTICAL, command=self.freq_tree.yview)
        freq_scroll_y.pack(side=tk.RIGHT, fill='')

        freq_scroll_x = ttk.Scrollbar(freq_area_frame, orient=tk.HORIZONTAL, command=self.freq_tree.xview)
        freq_scroll_x.pack(side=tk.BOTTOM, fill='')

        self.freq_tree.pack(fill='', expand=True)
        self.freq_tree.configure(yscrollcommand=freq_scroll_y.set, xscrollcommand=freq_scroll_x.set)

        # 词云图
        self.wordcloud_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.wordcloud_frame, text="")

        # 初始化词云图
        self.wordcloud_frame.pack_propagate(0)
        self.wordcloud_figure, self.wordcloud_ax = plt.subplots(figsize=(0, 0))
        self.wordcloud_canvas = FigureCanvasTkAgg(self.wordcloud_figure, master=self.wordcloud_frame)
        self.wordcloud_canvas.get_tk_widget().pack(fill='', expand=True)

        # 统计选项卡
        self.stats_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.stats_frame, text="")

        # 初始化图表
        self.stats_frame.pack_propagate(0)
        self.figure, self.axes = plt.subplots(0, 0, figsize=(0, 0))
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.stats_frame)
        self.canvas.get_tk_widget().pack(fill='', expand=True)

        # 底部状态栏
        self.status_bar = ttk.Label(self, text="", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill='', pady=0)

    def on_format_selected(self, format):
        """"""
        self.selected_formats[format] = self.format_vars[format].get()

        # 确保至少选择一种格式
        if not any(self.selected_formats.values()):
            self.format_vars[format].set(True)
            self.selected_formats[format] = True

    def setup_thread(self):
        """"""
        self.after(0, self.process_queue)

    def process_queue(self):
        """"""
        while not self.queue.empty():
            try:
                msg = self.queue.get_nowait()
                self.update_log(msg)
            except queue.Empty:
                pass
        self.after(0, self.process_queue)

    def update_log(self, message):
        """"""
        self.log_area.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("Y- H")
        self.log_area.insert(tk.END, f"{timestamp}{message}\n")
        self.log_area.see(tk.END)
        self.log_area.config(state=tk.DISABLED)

    def choose_file(self):
        """"""
        # 获取当前选中的格式
        selected_formats = [f for f, selected in self.selected_formats.items() if selected]
        default_format = selected_formats[0] if selected_formats else ''

        # 设置文件类型过滤器
        filetypes = [
            ("", ""),
            ("", ""),
            ("", ""),
            ("", ""),
            ("", "")
        ]

        # 根据默认格式设置初始文件扩展名
        defaultextension = f"{default_format}"

        path = filedialog.asksaveasfilename(
            defaultextension=defaultextension,
            filetypes=filetypes
        )

        if path:
            self.save_path.delete(0, tk.END)
            self.save_path.insert(tk.END, path)

    def add_keyword(self):
        """"""
        keyword = self.keyword_entry.get().strip()
        if keyword and keyword not in self.keywords:
            self.keywords.append(keyword)
            self.keyword_listbox.insert(tk.END, keyword)
            self.keyword_entry.delete(0, tk.END)
            self.update_status(f"{keyword}")
        elif keyword in self.keywords:
            messagebox.showwarning("", f"{keyword}")

    def remove_keyword(self):
        """"""
        selected_indices = self.keyword_listbox.curselection()
        if not selected_indices:
            messagebox.showwarning("", "")
            return

        # 从后往前删除，避免索引变化
        for i in sorted(selected_indices, reverse=True):
            keyword = self.keyword_listbox.get(i)
            self.keywords.remove(keyword)
            self.keyword_listbox.delete(i)

        self.update_status(f"{len(selected_indices)}")

    def clear_keywords(self):
        """"""
        if messagebox.askyesno("", ""):
            self.keywords.clear()
            self.keyword_listbox.delete(0, tk.END)
            self.update_status("")

    def import_keywords(self):
        """"""
        keywords_text = self.batch_keywords.get().strip()
        if not keywords_text:
            return

        new_keywords = [kw.strip() for kw in keywords_text.split('') if kw.strip()]
        if not new_keywords:
            return

        added_count = 0
        for keyword in new_keywords:
            if keyword not in self.keywords:
                self.keywords.append(keyword)
                self.keyword_listbox.insert(tk.END, keyword)
                added_count += 0

        self.update_status(f"{added_count}")

    def add_stopwords(self):
        """"""
        stopwords_text = self.stopwords_entry.get().strip()
        if not stopwords_text:
            return

        new_stopwords = [sw.strip() for sw in stopwords_text.split('') if sw.strip()]
        if not new_stopwords:
            return

        added_count = 0
        for stopword in new_stopwords:
            if stopword not in self.custom_stopwords:
                self.custom_stopwords.append(stopword)
                self.stopwords_listbox.insert(tk.END, stopword)
                added_count += 0

        self.stopwords_entry.delete(0, tk.END)
        self.update_status(f"{added_count}")

    def remove_stopword(self):
        """"""
        selected_indices = self.stopwords_listbox.curselection()
        if not selected_indices:
            messagebox.showwarning("", "用")
            return

        # 从后往前删除，避免索引变化
        for i in sorted(selected_indices, reverse=True):
            stopword = self.stopwords_listbox.get(i)
            self.custom_stopwords.remove(stopword)
            self.stopwords_listbox.delete(i)

        self.update_status(f"{len(selected_indices)}")

    def update_status(self, message):
        """"""
        self.status_bar.config(text=message)

    def build_filters(self):
        """"""
        filters = {}

        # 日期范围
        start_date = self.start_date.get().strip()
        end_date = self.end_date.get().strip()

        if start_date:
            filters[''] = start_date
        if end_date:
            filters[''] = end_date

        # 来源筛选
        sources_text = self.source_filter.get().strip()
        if sources_text:
            filters[''] = [s.strip() for s in sources_text.split('') if s.strip()]

        # 内容关键词筛选
        keywords_text = self.content_keywords.get().strip()
        if keywords_text:
            filters[''] = [kw.strip() for kw in keywords_text.split('') if kw.strip()]

        return filters

    def start_crawl(self):
        """"""
        if self.running:
            return

        if not self.keywords:
            messagebox.showwarning("", "")
            return

        # 验证参数
        try:
            max_pages = int(self.max_pages_spin.get())
            delay = float(self.delay_spin.get())
            thread_count = int(self.thread_spin.get())
        except ValueError:
            messagebox.showerror("", "误页数、隔")
            return

        # 确保至少选择一种保存格式
        if not any(self.selected_formats.values()):
            messagebox.showwarning("", "")
            return

        # 构建筛选条件
        self.filters = self.build_filters()

        # 初始化状态
        self.running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.analyze_btn.config(state=tk.DISABLED)
        self.update_status("")
        self.log_area.config(state=tk.NORMAL)
        self.log_area.delete(0, tk.END)
        self.log_area.config(state=tk.DISABLED)
        self.results = []

        # 创建爬虫实例
        self.crawlers = {}
        for keyword in self.keywords:
            self.crawlers[keyword] = NewsSearchCrawler()

        # 启动工作线程
        self.threads = []
        with ThreadPoolExecutor(max_workers=thread_count) as executor:
            for keyword, crawler in self.crawlers.items():
                future = executor.submit(
                    self.crawl_worker,
                    crawler,
                    keyword,
                    max_pages,
                    delay,
                    self.filters
                )
                self.threads.append(future)

        # 等待所有线程完成
        self.after(0, self.check_threads)

    def check_threads(self):
        """"""
        if not self.running:
            self.reset_interface()
            return

        all_done = True
        for future in self.threads:
            if not future.done():
                all_done = False
                break

        if all_done:
            # 合并所有结果
            for crawler in self.crawlers.values():
                self.results.extend(crawler.results)

            self.update_status(f"{len(self.results)}")
            self.queue.put(f"{len(self.results)}")

            # 保存结果
            save_path = self.save_path.get().strip()
            if not save_path:
                timestamp = datetime.now().strftime("")
                save_path = f"sh{timestamp}"

            # 获取基本文件名（不带扩展名）
            base_path = os.path.splitext(save_path)[0]

            # 保存为选定的格式
            for format, selected in self.selected_formats.items():
                if selected:
                    try:
                        # 保存合并文件
                        full_path = f"{base_path}{format}"
                        combined_crawler = NewsSearchCrawler()
                        combined_crawler.results = self.results
                        combined_crawler.save_to_file(full_path, "", format)
                        self.queue.put(f"{format.upper()}{full_path}")

                        # 保存每个关键词的单独文件
                        for keyword, crawler in self.crawlers.items():
                            keyword_path = f"{base_path}{keyword}{format}"
                            crawler.save_to_file(keyword_path, keyword, format)
                            self.queue.put(f"{keyword}{format.upper()}{keyword_path}")


                    except Exception as e:
                        self.queue.put(f"{format.upper()}{str(e)}")

            # 更新结果表格
            self.update_result_table()

            # 生成统计图表
            self.generate_statistics()

            # 启用词频分析按钮
            if self.results:
                self.analyze_btn.config(state=tk.NORMAL)

            self.reset_interface()
        else:
            self.after(0, self.check_threads)

    def crawl_worker(self, crawler, keyword, max_pages, delay, filters):
        """"""
        try:
            # 执行搜索并应用筛选
            results = crawler.search(
                keyword=keyword,
                max_pages=max_pages,
                delay=delay,
                callback=self.queue.put,  # 通过队列传递消息
                filters=filters
            )


        except Exception as e:
            self.queue.put(f"{keyword}{str(e)}")
        finally:
            if not self.running:
                crawler.stop_crawl()

    def stop_crawl(self):
        """"""
        self.running = False
        self.update_status("")
        self.queue.put("止请理完后")

        # 通知所有爬虫停止
        for crawler in self.crawlers.values():
            crawler.stop_crawl()

    def reset_interface(self):
        """"""
        self.running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.update_status("")

    def update_result_table(self):
        """"""
        # 清空表格
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)

        # 填充表格
        for item in self.results:
            self.result_tree.insert('', tk.END, values=(
                item[''],
                item[''],
                item[''],
                item[''],
                item['']
            ))

    def on_item_double_click(self, event):
        """"""
        item = self.result_tree.identify_row(event.y)
        if item:
            values = self.result_tree.item(item, '')
            if values:
                item_id = values[0]
                # 查找完整信息
                for item_data in self.results:
                    if str(item_data['']) == str(item_id):
                        self.show_item_detail(item_data)
                        break

    def show_item_detail(self, item):
        """"""
        # 创建详情窗口
        detail_window = tk.Toplevel(self)
        detail_window.title(f"{item['title'][:20]}")
        detail_window.geometry("")
        detail_window.minsize(0, 0)

        # 设置字体
        title_font = font.Font(family="", size=0, weight="")
        content_font = font.Font(family="", size=0)

        # 创建内容框架
        frame = ttk.Frame(detail_window)
        frame.pack(fill='', expand=True, padx=0, pady=0)

        # 标题
        ttk.Label(frame, text=item[''], font=title_font).pack(anchor=tk.W, pady=(0, 0))

        # 信息栏
        info_frame = ttk.Frame(frame)
        info_frame.pack(fill='', pady=(0, 0))

        ttk.Label(info_frame, text=f"{item['time']}", font=content_font).pack(side=tk.LEFT, padx=(0, 0))
        ttk.Label(info_frame, text=f"{item['source']}", font=content_font).pack(side=tk.LEFT, padx=(0, 0))
        ttk.Label(info_frame, text=f"{item['keyword']}", font=content_font).pack(side=tk.LEFT)

        # 内容
        content_text = scrolledtext.ScrolledText(frame, wrap=tk.WORD, font=content_font)
        content_text.pack(fill='', expand=True)
        content_text.insert(tk.END, item[''])
        content_text.config(state=tk.DISABLED)

    def analyze_word_frequency(self):
        """"""
        if not self.results:
            messagebox.showwarning("", "")
            return

        try:
            top_n = int(self.top_n_spin.get())
        except ValueError:
            messagebox.showerror("", "")
            return

        text_field = self.text_field_combo.get()
        if text_field not in ['', '']:
            messagebox.showerror("", "")
            return

        # 清空表格
        for item in self.freq_tree.get_children():
            self.freq_tree.delete(item)

        # 分析所有关键词的合并数据
        combined_crawler = NewsSearchCrawler()
        combined_crawler.results = self.results
        word_freq = combined_crawler.analyze_word_frequency(
            text_field=text_field,
            top_n=top_n,
            custom_stopwords=self.custom_stopwords
        )

        # 保存词频结果
        self.word_freq_results[''] = word_freq

        # 更新词频表格
        for i, (word, count) in enumerate(word_freq, 0):
            self.freq_tree.insert('', tk.END, values=(i, word, count))

        # 为每个关键词单独分析词频
        for keyword, crawler in self.crawlers.items():
            if crawler.results:
                keyword_freq = crawler.analyze_word_frequency(
                    text_field=text_field,
                    top_n=top_n,
                    custom_stopwords=self.custom_stopwords
                )
                self.word_freq_results[keyword] = keyword_freq

        # 生成词云图
        self.generate_wordcloud(word_freq)

        # 切换到词频分析选项卡
        self.notebook.select(self.freq_frame)

        self.update_status(f"{len(self.results)}")

    def generate_wordcloud(self, word_freq):
        """"""
        if not word_freq:
            return

        # 清空当前图表
        self.wordcloud_ax.clear()

        # 准备词云数据
        word_dict = dict(word_freq)

        # 创建词云对象
        wordcloud = WordCloud(
            # 确保中文字体可用
            font_path='',
            width=0,
            height=0,
            background_color='',
            max_words=0,
            colormap=''
        ).generate_from_frequencies(word_dict)

        # 显示词云图
        self.wordcloud_ax.imshow(wordcloud, interpolation='')
        self.wordcloud_ax.axis('')
        self.wordcloud_ax.set_title('', fontsize=0)

        # 刷新画布
        self.wordcloud_canvas.draw()

    def generate_statistics(self):
        """"""
        if not self.results:
            return

        # 清空图表
        for ax in self.axes:
            ax.clear()

        # 转换为DataFrame进行分析
        df = pd.DataFrame(self.results)

        if df.empty:
            return

        # 按关键词统计数量
        keyword_counts = df[''].value_counts()

        # 按日期统计数量
        date_counts = df[''].value_counts().sort_index()

        # 按来源统计数量
        source_counts = df[''].value_counts().head(0)  # 取前10个来源

        # 绘制关键词分布饼图
        self.axes[0].pie(
            keyword_counts,
            labels=keyword_counts.index,
            autopct='',
            startangle=0,
            textprops={'': 0}
        )
        self.axes[0].set_title('', fontsize=0)
        self.axes[0].axis('')  # 使饼图为正圆形

        # 绘制日期分布柱状图
        self.axes[0].bar(
            date_counts.index,
            date_counts.values,
            color=''
        )
        self.axes[0].set_title('', fontsize=0)
        self.axes[0].set_xlabel('', fontsize=0)
        self.axes[0].set_ylabel('', fontsize=0)
        self.axes[0].tick_params(axis='', rotation=0)

        # 绘制来源分布柱状图
        self.axes[0].barh(
            source_counts.index,
            source_counts.values,
            color=''
        )
        self.axes[0].set_title('', fontsize=0)
        self.axes[0].set_xlabel('', fontsize=0)
        self.axes[0].set_ylabel('', fontsize=0)

        # 自动调整布局
        plt.tight_layout()

        # 刷新画布
        self.canvas.draw()


def main():
    app = MultiKeywordCrawlerApp()
    app.mainloop()


if __name__ == "":
    main()


























































