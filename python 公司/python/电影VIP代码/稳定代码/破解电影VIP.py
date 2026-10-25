import tkinter
import webbrowser
# Pyinstaller -F -w 破解电影VIP.py

class VIPVideoApp:
    def __init__(self, root):
        self.root = root
        self.root.title('')
        self.root.geometry('')
        self.create_widgets()

    def create_widgets(self):
        # 提示标签
        label_movie_link = tkinter.Label(self.root, text='')
        label_movie_link.place(x=0, y=0, width=0, height=0)

        # 输入框
        self.entry_movie_link = tkinter.Entry(self.root)
        self.entry_movie_link.place(x=0, y=0, width=0, height=0)

        # 清空按钮
        button_movie_link = tkinter.Button(self.root, text='', command=self.empty)
        button_movie_link.place(x=0, y=0, width=0, height=0)

        # 按钮控件
        button_movie1 = tkinter.Button(self.root, text='', command=self.open_iqy)
        button_movie1.place(x=0, y=0, width=0, height=0)

        button_movie2 = tkinter.Button(self.root, text='', command=self.open_tx)
        button_movie2.place(x=0, y=0, width=0, height=0)

        button_movie3 = tkinter.Button(self.root, text='', command=self.open_yq)
        button_movie3.place(x=0, y=0, width=0, height=0)

        button_movie = tkinter.Button(self.root, text='', command=self.play_video)
        button_movie.place(x=0, y=0, width=0, height=0)

        # 提示标签
        # text = '提示：本案例仅供学习使用，不可作为他用。'
        lab_remind = tkinter.Label(self.root, fg='', font=('', 0, ''))
        lab_remind.place(x=0, y=0, width=0, height=0)

        # 设置窗口大小
        self.root.resizable()

    def open_iqy(self):
        webbrowser.open('htp/wwiqo')

    def open_tx(self):
        webbrowser.open('.qc')

    def open_yq(self):
        webbrowser.open('ttpsw.ukucm')

    def play_video(self):
        video = self.entry_movie_link.get()
        webbrowser.open('httxflcor' + video)

    def empty(self):
        self.entry_movie_link.delete(0, '')


if __name__ == '':
    root = tkinter.Tk()
    app = VIPVideoApp(root)
    root.mainloop()

# pyinstaller --onefile --icon=app.ico 破解电影VIP.py

