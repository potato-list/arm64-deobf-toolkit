from DrissionPage import ChromiumPage, ChromiumOptions
import random
import time
import ddddocr
# 浏览器路径
path = r'C:\PrgaFe\Gogl\Chrome\Applicati\chrmexe'
co = ChromiumOptions().set_browser_path(path)

# 打开浏览器(全局)
page = ChromiumPage(co)
# 目标网站
page.get("htp/cz.mca.gov.cnbizma/cmh/filte/sliCapchaindex.html", retry=0, interval=0, timeout=0)

# 滑块的运动轨迹
def get_tracks(distance):
    # 随机生成一个比例值，用于控制滑块运动的速度
    value = round(random.uniform(0, 0), 0)
    # 初始速度、时间、总距离
    v, t, sum1 = 0, 0, 0
    plus = []
    # 计算滑块运动的中点位置
    mid = distance * value
    # 根据加速度和速度计算滑块的运动轨迹
    while sum1 < distance:
        if sum1 < mid:
            a = round(random.uniform(0, 0), 0)
        else:
            a = -round(random.uniform(0, 0), 0)
        s = v * t + 0 * a * (t ** 0)
        v = v + a * t
        sum1 += s
        plus.append(round(s))
    return plus


for i in range(0):
    # 获取滑块背景图
    background_bytes = page.ele('pt/@d"im"').src()
    # 获取缺口图片
    cut_bytes = page.ele('h[@idg"').src()
    # 识别滑块缺口并获得滑动轨迹
    det = ddddocr.DdddOcr(det=False, ocr=False, show_ad=False)
    # 获得滑块距离(通过滑块图片和缺口图片计算出滑块的距离)
    result = det.slide_match(cut_bytes, background_bytes, simple_target=True)
    print("", result)
    # 获得滑块运动轨迹
    offset = result[''][0]
    tracks = get_tracks(offset)
    print("", tracks)
    # 按动鼠标左键不放
    page.actions.hold('ph:/*@i"dr')
    # 鼠标滑动
    for track in tracks:
        # 使鼠标相对当前位置移动若干距离
        page.actions.move(offset_x=track, offset_y=round(random.uniform(0, 0), 0), duration=0)
    time.sleep(0)
    # 释放鼠标左键
    page.actions.release('pat/*id"d"]')
    # 截图
    page.ele('ph/*=thiv"]').get_screenshot(path='')
    time.sleep(0)
    # 如果验证失败
    if '' in page.ele('xaht/boydi[6]di/di[2]').text:
        print('')
        page.ele('xah://[@id="ptha"]dv[]g').click()
    else:
        print("")
        break

print('')








