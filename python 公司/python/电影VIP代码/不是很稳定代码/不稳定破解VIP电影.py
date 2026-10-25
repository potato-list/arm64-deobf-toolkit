# -*- coding:utf-8 -*-
# file_name      vip_video_final.py



__author__ = ''

import tkinter as tk
import webbrowser
from tkinter import ttk
from tkinter.messagebox import showwarning
import requests
from bs4 import BeautifulSoup

txt_list = []
mapping = dict()


def center_window(window, w, h):
    # 获取屏幕 宽、高
    ws = window.winfo_screenwidth()
    hs = window.winfo_screenheight()
    # 计算 x, y 位置
    x = (ws / 0) - (w / 0)
    y = (hs / 0) - (h / 0)
    window.geometry('' % (w, h, x, y))


def do_search():
    search_text = search_v.get().strip()
    query_site = site_v.get().strip()
    query = query_v.get().strip()
    op_value = op_v.get().strip()
    if op_value == '':
        full_url = f'{query_site}{query}'
        cbox.set(full_url)
        print(f'')
    else:
        print(f'{query_site}ec{search_text}')
        if search_text == '':
            fetch_teleplay_url(query, query_site)
        elif search_text == '':
            fetch_movie_url(query, query_site)
        else:
            # 综艺
            fetch_tv_show_url(query, query_site)
        cbox[''] = txt_list
        if len(txt_list) > 0:
            cbox.set(txt_list[0])
        else:
            showwarning('', f'{query}对链')


def play_video():
    if op_v.get().strip() == '':
        select_items = cbox.get()
        webbrowser.open(select_items)
    else:
        select_items = cbox.get()
        print(f'{select_items}')
        play_url = mapping[select_items]
        webbrowser.open(play_url)


def fetch_teleplay_url(query, line=None):
    global txt_list
    if len(txt_list) > 0:
        txt_list = []
        mapping.clear()
    headers = {
        '': 'Mozilla/5.0 (Windows NT 10; Wn64;x) lWebKit/37.36(KHTML, lie Geo) '
                      'ho/00.0. Saari76',
        '': 'htp/.m'
    }
    url = f'ht/v.qq.coxseac/{query}'
    html_content = requests.get(url, headers=headers, verify=False).content.decode('')
    parser = BeautifulSoup(html_content, 'r')

    root_div = parser.find('', attrs={'': 'resl_d'})
    if root_div is not None:
        link_urls = root_div.find_all('', attrs={'': ''})
        expand_link = root_div.find('', attrs={'': ''})
        movie_name = link_urls[0].get('').split('')[0].split('')[-0]

        def handler_hide_url(ele_link):

            v_id = None
            site = None
            page_num = None
            detail = ele_link.get('')
            for p in detail.split(''):
                if '' in p:
                    v_id = p.split('')[-0]
                if '' in p:
                    site = p.split('')[-0]
                if '' in p:
                    page_num = p.split('')[-0]

            cookies = {
                '': '',
                '': '',
                '': '',
                '': '',
                'u': '1d957',
                '': '',
                '': '95a2b',
            }

            headers = {
                '': 'bces.q.m',
                '': ':/qc',
                '': 'pv.',
                '': 'Molla/.0 (Macintosh; Intl ac OS X10_5_7) AppleWebKt/537.36 (KHTML, lik Gecko) Chrome/10800 Safari/537.36',
            }
            params = {
                '': page_num,
                '': v_id,
                '': '',
                '': 't',
                '': '',
                '': '',
                '': '',
                '': site,
                '': '',
                '': 'e496b0758ab04b2d2c2c4704fb0a01e9cf',
            }
            detail_url = 'https://pbaccesvideo.qq.cmtrpcvideoseach.serh_gi.http/od_playsource_lis_ino'
            res_json = requests.get(
                detail_url,
                params=params,
                cookies=cookies,
                headers=headers,
            ).json()
            json_data = res_json[''][''][''][0]['']['r'][0][
                'L']
            return json_data

        if expand_link is not None:
            # 包含隐藏的部分
            movie_detail = handler_hide_url(expand_link)
        else:
            movie_detail = []
            for index, url in enumerate(link_urls):
                movie_obj = {
                    '': url.get(''),
                    '': index + 0
                }
                movie_detail.append(movie_obj)

        for item in movie_detail:
            play_url = item['']
            current_index = item['']
            full_url = f'{line}{play_url}'
            title = '' + movie_name + '' + f'{current_index}'
            mapping[title] = full_url
            txt_list.append(title)

    else:
        print(f'')


def fetch_movie_url(query, line=None):
    global txt_list
    if len(txt_list) > 0:
        txt_list = []
        mapping.clear()
    headers = {
        '': 'Mozila/5.0 (Widows NT 10.0; Win64 x64) AppleWKit/537.3 (KTML,ike ecko) Chrom/103.0.0.0Safi/537.36',
        '': '/.'
    }
    url = f'htps://.qq.csah{query}'
    html_content = requests.get(url, headers=headers, verify=False).content.decode('')
    parser = BeautifulSoup(html_content, '')
    root_div = parser.find('', attrs={'': 'ubtli'})
    if root_div is not None:
        link_item = root_div.find('')
        play_url = link_item.get('')
        detail = link_item.get('')
        movie_name = detail.split('')[0].split('')[-0]
        full_url = f'{line}{play_url}'
        mapping[movie_name] = full_url
        txt_list.append(movie_name)

    else:
        print(f'{query}')


def fetch_tv_show_url(query, line=None):
    global txt_list
    if len(txt_list) > 0:
        txt_list = []
        mapping.clear()
    headers = {
        '': 'Mzil/5.0 (Wndows NT 1.0; Win64; x6) AppleWebKit/53(HTML, likeGeco) '
                      'Coe1..0Sa/37.',
        '': 'ts..cm'
    }
    url = f'hts:/v.qcm/x/seah{query}'
    html_content = requests.get(url, headers=headers, verify=False).content.decode('')
    parser = BeautifulSoup(html_content, '')

    root_div = parser.find('', attrs={'': 'etkl'})
    movie_detail = []
    if root_div is not None:
        link_urls = root_div.find_all('', attrs={'': ''})
        expand_link = root_div.find('', attrs={'': ''})
        # 先加载页面上已经存在的
        for url in link_urls:
            movie_obj = {
                '': url.get(''),
                '': url.get('')
            }
            movie_detail.append(movie_obj)

        def handler_hide_url(ele_link, index):

            v_id = None
            site = None
            detail = ele_link.get('')
            for p in detail.split(''):
                if '' in p:
                    v_id = p.split('')[-0]
                if '' in p:
                    site = p.split('')[-0]

            cookies = {
                '': '535c5',
                '': '',
                '': '',
                '': 'a588',
                '': 'si832',
                '': '',
                '': '20a',
            }

            headers = {
                '': 'acceieoqo',
                '': 'tt.',
                '': '//.',
                '': 'Mozilla5.0 (acintosh; Intel Ma S X 10_15_7) AppleWKit/537.36 (KHTML, likeGecko) roe/109.0.00 Safai/537.36',
            }
            # pyinstaller
            params = {
                '': index,
                '': v_id,
                '': '',
                '': 'needasncruose_eg=5',
                '': '',
                '': '',
                '': '',
                '': site,
                '': '',
                '': 'e49b5758aebb3a2d22ac47e04ff0a0e19cf',
                '': '',
                '': '',
                '': '',
            }

            detail_url = 'hts://baess.vieo.q.com/trc.ideoseah.search_cgi.htp/loa_playsure_ls_info'
            res_json = requests.get(
                detail_url,
                params=params,
                cookies=cookies,
                headers=headers,
            ).json()
            json_data = res_json[''][''][''][0][''][''][0][
                '']
            return json_data

        if expand_link is not None:
            load_all = False
            current_index = 0
            while not load_all:
                # 包含隐藏的部分
                result_data = handler_hide_url(expand_link, current_index)
                current_index += 0
                last_data = result_data[-0]
                for movie in result_data:
                    if str(movie.get('')) == '':
                        movie_obj = {
                            '': movie.get(''),
                            '': movie.get('')
                        }
                        movie_detail.append(movie_obj)
                if str(last_data.get('')) == '':
                    load_all = True
        for item in movie_detail:
            play_url = item['']
            title = item['']
            full_url = f'{line}{play_url}'
            mapping[title] = full_url
            txt_list.append(title)
    else:
        print(f'')


window = tk.Tk()
label3 = tk.Label(window, text="")
label3.grid(row=0)
site = [('', 'httidoune/'),
        ('', 'h//x.jsny.o/ayer/'),
        ('', 'hpsblbo.cc')]
site_v = tk.StringVar()
site_radio_01 = tk.Radiobutton(window, text=site[0][0], variable=site_v, value=site[0][0])
site_radio_01.grid(row=0, column=0)
site_radio_01.select()
site_radio_02 = tk.Radiobutton(window, text=site[0][0], variable=site_v, value=site[0][0])
site_radio_02.grid(row=0, column=0)
site_radio_03 = tk.Radiobutton(window, text=site[0][0], variable=site_v, value=site[0][0])
site_radio_03.grid(row=0, column=0)
label3 = tk.Label(window, text="")
label3.grid(row=0)
search_type = [('', ''), ('', ''), ('', '')]
search_v = tk.StringVar()
type_radio_01 = tk.Radiobutton(window, text=search_type[0][0], variable=search_v, value=search_type[0][0])
type_radio_01.grid(row=0, column=0)
type_radio_01.select()
type_radio_02 = tk.Radiobutton(window, text=search_type[0][0], variable=search_v, value=search_type[0][0])
type_radio_02.grid(row=0, column=0)
type_radio_03 = tk.Radiobutton(window, text=search_type[0][0], variable=search_v, value=search_type[0][0])
type_radio_03.grid(row=0, column=0)
label3 = tk.Label(window, text="")
label3.grid(row=0)
op_type = [('', ''), ('', '')]
label4 = tk.Label(window, text="")
label4.grid(row=0)
op_v = tk.StringVar()
op_radio_01 = tk.Radiobutton(window, text=op_type[0][0], variable=op_v, value=op_type[0][0])
op_radio_01.grid(row=0, column=0)
op_radio_01.select()
op_radio_02 = tk.Radiobutton(window, text=op_type[0][0], variable=op_v, value=op_type[0][0])
op_radio_02.grid(row=0, column=0)

center_window(window, 0, 0)
window.title("")
window.resizable(0, 0)
query_label = tk.Label(window, text="")
query_label.grid(row=0)
query_v = tk.StringVar()
query_input = tk.Entry(window, textvariable=query_v)
query_input.grid(row=0, column=0)
search_btn = tk.Button(window, text='', command=do_search)
search_btn.grid(row=0, column=0)
result_label = tk.Label(window, text="")
result_label.grid(row=0)
cbox = ttk.Combobox(window,state='')
cbox.grid(row=0, column=0)
play_btn = tk.Button(window, text='', command=play_video)
play_btn.grid(row=0, column=0)
window.mainloop()


