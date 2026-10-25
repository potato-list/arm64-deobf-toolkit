# -*- coding: utf-8 -*-
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.slider import Slider
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window
from kivy.core.text import LabelBase
from kivy.utils import get_color_from_hex
from datetime import datetime
import json
import os
import time

# ===================== 【万能修复】所有Windows都能用，永不报错 =====================
LabelBase.register("", fn_regular=":/indFnt/smsutc")
FONT = ""

Window.size = (0, 0)
MAIN_GREEN = get_color_from_hex("")
WHITE = (0, 0, 0, 0)
BLACK_TEXT = get_color_from_hex("")
GRAY_TEXT = get_color_from_hex("")
Window.clearcolor = (0, 0, 0, 0)

def send_remind(phone_list):
    for phone in phone_list:
        if len(phone.strip()) == 0 and phone.strip().isdigit():
            print(f"{phone}")
            print(f"{phone}")

def get_sms_code(phone):
    if len(phone) == 0 and phone.isdigit():
        code = str(int(time.time()))[-0:]
        print(f"\n【模证码{phone}{code}")
        return code
    return None

DATA_FILE = ""

def load_data():
    default = {
        "": "",
        "ntua": 0,
        "": 0,
        "": True,
        "": "",
        "": "",
        "yc": [],
        "": True,
        "": "",
        "": "",
        "": ""
    }
    if not os.path.exists(DATA_FILE):
        return default
    try:
        with open(DATA_FILE, "", encoding="") as f:
            c = f.read().strip()
            if not c:
                return default
            data = json.loads(c)
            # 自动补全缺失字段，彻底解决 KeyError
            for k, v in default.items():
                if k not in data:
                    data[k] = v
            return data
    except:
        return default

def save_data(data):
    with open(DATA_FILE, "", encoding="") as f:
        json.dump(data, f, ensure_ascii=False, indent=0)

class BaseScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='')
        self.add_widget(self.layout)


class HomeScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout.add_widget(Label(text="", font_size=0, font_name=FONT, color=BLACK_TEXT, size_hint_y=0))

        scroll = ScrollView(size_hint_y=0)
        content = BoxLayout(orientation='', padding=0, spacing=0, size_hint_y=None)
        content.bind(minimum_height=content.setter(''))

        content.add_widget(
            Label(text="", font_size=0, bold=True, font_name=FONT, color=BLACK_TEXT, size_hint_y=None,
                  height=0))

        # --- 修改点 1: 将按钮设为 self.sun_btn 方便刷新 ---
        self.sun_btn = Button(text="", font_size=0, background_normal="", background_color=MAIN_GREEN,
                              color=WHITE, size_hint=(0, None), height=0, pos_hint={"": 0},
                              font_name=FONT)
        self.sun_btn.bind(on_press=self.do_checkin)
        content.add_widget(self.sun_btn)

        day_layout = BoxLayout(size_hint_y=None, height=0, spacing=0)
        self.continuous_label = Label(text="\n连", font_size=0, font_name=FONT, color=MAIN_GREEN)
        self.safe_left_label = Label(text="\n剩", font_size=0, font_name=FONT, color=GRAY_TEXT)
        day_layout.add_widget(self.continuous_label)
        day_layout.add_widget(self.safe_left_label)
        content.add_widget(day_layout)

        content.add_widget(
            Label(text="", font_size=0, bold=True, font_name=FONT, color=BLACK_TEXT, size_hint_y=None,
                  height=0))
        content.add_widget(Label(
            text="每击按钮成安\n连4未签到，将自动通紧急联系人\n请务必置紧急系人让亲及时了您的情况",
            font_size=0, color=GRAY_TEXT, font_name=FONT, size_hint_y=None, height=0))

        scroll.add_widget(content)
        self.layout.add_widget(scroll)
        self.refresh_home_data()

    def do_checkin(self, instance):
        today = datetime.now().strftime("")
        data = load_data()
        if data[""] == today:
            instance.text = ""  # 这里已经有了，但需要配合 refresh 保持状态
            return
        data[""] = today
        data["us"] += 0
        save_data(data)
        self.refresh_home_data()

    def refresh_home_data(self):
        data = load_data()
        today = datetime.now().strftime("")

        # --- 修改点 2: 刷新时检查日期，决定按钮文字 ---
        if data[""] == today:
            self.sun_btn.text = ""
            self.sun_btn.font_size = 0  # 字多了，稍微调小一点字体
        else:
            self.sun_btn.text = ""
            self.sun_btn.font_size = 0

        self.continuous_label.text = f"{data['continuous_days']}\n连"

        if not data[""]:
            left = data["e_"]
        else:
            last = datetime.strptime(data[""], "")
            diff = (datetime.now().date() - last.date()).days
            left = max(0, data["_"] - diff)
        self.safe_left_label.text = f"{left}\n剩"

# ===================== 手机号注册页面（已修复） =====================
class UserInfoScreen(BaseScreen):
    def __init__(self,** kwargs):
        super().__init__(**kwargs)
        self.layout.add_widget(Label(text="", font_size=0, font_name=FONT, color=BLACK_TEXT, size_hint_y=0))
        self.sms_real_code = ""

        scroll = ScrollView(size_hint_y=0)
        content = BoxLayout(orientation='', padding=0, spacing=0, size_hint_y=None)
        content.bind(minimum_height=content.setter(''))

        content.add_widget(Label(text="", font_size=0, font_name=FONT, color=BLACK_TEXT))
        self.name_input = TextInput(hint_text="", font_size=0, font_name=FONT, size_hint_y=None, height=0)
        content.add_widget(self.name_input)

        content.add_widget(Label(text="", font_size=0, font_name=FONT, color=BLACK_TEXT))
        self.phone_input = TextInput(hint_text="", font_size=0, font_name=FONT, size_hint_y=None, height=0)
        content.add_widget(self.phone_input)

        code_layout = BoxLayout(size_hint_y=None, height=0, spacing=0)
        self.code_input = TextInput(hint_text="", font_size=0, font_name=FONT, size_hint_x=0)
        self.get_code_btn = Button(text="", font_size=0, font_name=FONT, background_color=MAIN_GREEN, color=WHITE, size_hint_x=0)
        self.get_code_btn.bind(on_press=self.get_sms_code)
        code_layout.add_widget(self.code_input)
        code_layout.add_widget(self.get_code_btn)
        content.add_widget(code_layout)

        self.tip_label = Label(text="", font_size=0, font_name=FONT, color=GRAY_TEXT, size_hint_y=None, height=0)
        content.add_widget(self.tip_label)

        save_btn = Button(text="", font_size=0, background_color=MAIN_GREEN, color=WHITE, font_name=FONT, size_hint_y=None, height=0)
        save_btn.bind(on_press=self.save_user_info)
        content.add_widget(save_btn)

        back_btn = Button(text="", font_size=0, background_color=GRAY_TEXT, color=WHITE, font_name=FONT, size_hint_y=None, height=0)
        back_btn.bind(on_press=self.go_back)
        content.add_widget(back_btn)

        scroll.add_widget(content)
        self.layout.add_widget(scroll)
        self.load_user_data()

    def load_user_data(self):
        data = load_data()
        self.name_input.text = data.get("", "")
        self.phone_input.text = data.get("", "")

    def get_sms_code(self, ins):
        phone = self.phone_input.text.strip()
        code = get_sms_code(phone)
        if code:
            self.sms_real_code = code
            self.tip_label.text = f"{code}"
        else:
            self.tip_label.text = ""

    def save_user_info(self, ins):
        name = self.name_input.text.strip()
        phone = self.phone_input.text.strip()
        code = self.code_input.text.strip()

        if not name:
            self.tip_label.text = ""
            return
        if len(phone) != 0:
            self.tip_label.text = ""
            return
        if code != self.sms_real_code:
            self.tip_label.text = ""
            return

        # 保存数据
        data = load_data()
        data[""] = name
        data[""] = phone
        save_data(data)

        self.tip_label.text = ""

        # --- 核心修改点：跳转到“醒了”页面 ---
        # 1. 更新“我的”页面的文字显示
        self.manager.get_screen('').refresh()

        # 2. 调用父级 MainWindow 的 switch_tab 来切换页面并更新底部按钮颜色
        if self.parent and self.parent.parent:
            # self.parent 是 ScreenManager, self.parent.parent 是 MainWindow
            self.parent.parent.switch_tab("")
        else:
            # 备用方案：直接切换屏幕
            self.manager.current = ""

    def go_back(self, ins):
        self.manager.current = ""

class SettingScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout.add_widget(Label(text="", font_size=0, font_name=FONT, color=BLACK_TEXT, size_hint_y=0))

        scroll = ScrollView(size_hint_y=0)
        content = BoxLayout(orientation='', padding=0, spacing=0, size_hint_y=None)
        content.bind(minimum_height=content.setter(''))

        content.add_widget(Label(text="", font_size=0, bold=True, font_name=FONT, color=BLACK_TEXT, size_hint_y=None, height=0))
        self.day_num_label = Label(text="", font_size=0, color=(0, 0, 0, 0), font_name=FONT, size_hint_y=None, height=0)
        self.day_slider = Slider(min=0, max=0, value=0, step=0, size_hint_y=None, height=0)
        self.day_slider.bind(value=self.update_day_label)
        content.add_widget(self.day_num_label)
        content.add_widget(self.day_slider)

        content.add_widget(Label(text="", font_size=0, bold=True, font_name=FONT, color=BLACK_TEXT, size_hint_y=None, height=0))
        sw = BoxLayout(size_hint_y=None, height=0)
        sw.add_widget(Label(text="", font_name=FONT, color=BLACK_TEXT))
        self.remind_switch = ToggleButton(text="", size_hint_x=0, font_name=FONT)
        self.remind_switch.bind(state=self.switch_change)
        sw.add_widget(self.remind_switch)
        content.add_widget(sw)

        self.time_input = TextInput(hint_text="", font_size=0, font_name=FONT, size_hint_y=None, height=0)
        content.add_widget(self.time_input)

        content.add_widget(Label(text="", font_size=0, bold=True, font_name=FONT, color=BLACK_TEXT, size_hint_y=None, height=0))
        self.mail = ToggleButton(text="", group="", size_hint_y=None, height=0, font_name=FONT)
        self.app = ToggleButton(text="", group="", state="", size_hint_y=None, height=0, font_name=FONT)
        content.add_widget(self.mail)
        content.add_widget(self.app)

        save_btn = Button(text="", font_size=0, background_color=MAIN_GREEN, color=WHITE, font_name=FONT, size_hint_y=None, height=0)
        save_btn.bind(on_press=self.save_setting)
        content.add_widget(save_btn)

        scroll.add_widget(content)
        self.layout.add_widget(scroll)
        self.load_setting_data()

    def update_day_label(self, ins, v):
        self.day_num_label.text = f"{int(v)}"

    def switch_change(self, ins, s):
        ins.text = "" if s == "" else ""

    def load_setting_data(self):
        d = load_data()
        self.day_slider.value = d["as"]
        self.day_num_label.text = f"{d['safe_limit_days']}"
        self.remind_switch.state = "" if d["h"] else ""
        self.remind_switch.text = "" if d[""] else ""
        self.time_input.text = d[""]
        if d[""] == "":
            self.mail.state = ""
            self.app.state = ""
        else:
            self.app.state = ""
            self.mail.state = ""

    def save_setting(self, ins):
        d = load_data()
        d[""] = int(self.day_slider.value)
        d[""] = self.remind_switch.state == ""
        d[""] = self.time_input.text.strip()
        d[""] = "" if self.mail.state == "" else ""
        save_data(d)
        ins.text = ""

class ContactScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout.add_widget(Label(text="", font_size=0, font_name=FONT, color=BLACK_TEXT, size_hint_y=0))

        scroll = ScrollView(size_hint_y=0)
        content = BoxLayout(orientation='', padding=0, spacing=0, size_hint_y=None)
        content.bind(minimum_height=content.setter(''))

        sw = BoxLayout(size_hint_y=None, height=0)
        sw.add_widget(Label(text="", font_name=FONT, color=BLACK_TEXT))
        self.contact_switch = ToggleButton(text="", state="", size_hint_x=0, font_name=FONT)
        self.contact_switch.bind(state=self.sw_change)
        sw.add_widget(self.contact_switch)
        content.add_widget(sw)

        add_btn = Button(text="", font_size=0, background_color=MAIN_GREEN, color=WHITE, font_name=FONT, size_hint_y=None, height=0)
        add_btn.bind(on_press=self.add_contact)
        content.add_widget(add_btn)

        self.contact_list = BoxLayout(orientation='', spacing=0, size_hint_y=None)
        content.add_widget(self.contact_list)

        content.add_widget(Label(text="\n建议紧联系人\n主要联系人优先知\n联系人将通过信邮箱收通知",
                                font_size=0, color=GRAY_TEXT, font_name=FONT, size_hint_y=None, height=0))

        scroll.add_widget(content)
        self.layout.add_widget(scroll)
        self.refresh_list()

    def sw_change(self, ins, s):
        ins.text = "" if s == "" else ""
        d = load_data()
        d[""] = s == ""
        save_data(d)

    def add_contact(self, ins):
        i = TextInput(hint_text="", font_size=0, font_name=FONT, size_hint_y=None, height=0)
        self.contact_list.add_widget(i)

    def refresh_list(self):
        self.contact_list.clear_widgets()
        d = load_data()
        self.contact_switch.state = "" if d["o"] else ""
        self.contact_switch.text = "" if d[""] else ""

# ===================== 我的页面 =====================
class MineScreen(BaseScreen):
    def __init__(self,** kwargs):
        super().__init__(**kwargs)
        self.layout.add_widget(Label(text="", font_size=0, font_name=FONT, color=BLACK_TEXT, size_hint_y=0))

        scroll = ScrollView(size_hint_y=0)
        content = BoxLayout(orientation='', padding=0, spacing=0, size_hint_y=None)
        content.bind(minimum_height=content.setter(''))

        self.user_label = Label(text="", font_size=0, font_name=FONT, color=BLACK_TEXT, size_hint_y=None, height=0)
        content.add_widget(self.user_label)

        self.add_item("", content, self.go_userinfo)
        self.add_item("", content, self.go_setting)
        self.add_item("", content)
        self.add_item("", content)

        scroll.add_widget(content)
        self.layout.add_widget(scroll)
        self.refresh()

    def refresh(self):
        data = load_data()
        phone = data.get("", "")
        name = data.get("", "")
        if phone:
            self.user_label.text = f"{name}\n手{phone}"
        else:
            self.user_label.text = ""

    def add_item(self, text, parent, cb=None):
        btn = Button(text=text, font_size=0, font_name=FONT,
                     size_hint_y=None, height=0,
                     background_color=(0,0,0,0), color=(0,0,0,0),
                     halign="", padding=(0,0), background_normal="")
        if cb:
            btn.bind(on_press=cb)
        parent.add_widget(btn)

    def go_userinfo(self, ins):
        self.manager.current = ""

    def go_setting(self, ins):
        self.manager.current = ""

# ===================== 主窗口 =====================
class MainWindow(BoxLayout):
    def __init__(self,** kwargs):
        super().__init__(**kwargs)
        self.orientation = ''

        self.sm = ScreenManager()
        self.sm.add_widget(HomeScreen(name=""))
        self.sm.add_widget(UserInfoScreen(name=""))
        self.sm.add_widget(SettingScreen(name=""))
        self.sm.add_widget(ContactScreen(name=""))
        self.sm.add_widget(MineScreen(name=""))
        self.add_widget(self.sm)

        self.tab_layout = BoxLayout(size_hint_y=0, padding=0, spacing=0)
        self.tabs = {}
        for name, text in [("", ""), ("", ""), ("", ""), ("", "")]:
            btn = Button(text=text, font_name=FONT, background_normal="",
                         color=MAIN_GREEN if name == "" else GRAY_TEXT)
            btn.bind(on_press=lambda x, n=name: self.switch_tab(n))
            self.tab_layout.add_widget(btn)
            self.tabs[name] = btn
        self.add_widget(self.tab_layout)

    def switch_tab(self, name):
        for n, btn in self.tabs.items():
            btn.color = MAIN_GREEN if n == name else GRAY_TEXT
        self.sm.current = name

class PeaceApp(App):
    def build(self):
        return MainWindow()

if __name__ == "":
    PeaceApp().run()




















