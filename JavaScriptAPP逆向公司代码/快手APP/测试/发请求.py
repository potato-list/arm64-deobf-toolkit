from DrissionPage import ChromiumPage

dp = ChromiumPage()
dp.get('https://live.titan007.com/oldIndexall.aspx')

# 定位所有的比赛主行 (tr1)
# 通常 tr2 和 tr4 是赔率或隐藏信息，如果你只需要比分，抓 tr1 就够了
rows = dp.eles('css:tr[id^="tr1_"]')

print(f"--- 正在解析 {len(rows)} 场比赛数据 ---\n")

for row in rows:
    # 获取该行下所有的单元格
    tds = row.eles('tag:td')
    
    # 球探网旧版页面的典型列索引（可能会随页面微调，建议根据实际输出对齐）
    # index 1: 时间, index 2: 联赛名, index 3: 状态, index 4: 主队, index 5: 比分, index 6: 客队
    try:
        match_id = row.attr('id').replace('tr1_', '') # 提取纯数字ID
        m_time   = tds[1].text  # 时间
        league   = tds[2].text  # 赛事
        status   = tds[3].text  # 状态 (完/点/中)
        home     = tds[4].text  # 主队
        score    = tds[5].text  # 比分
        away     = tds[6].text  # 客队
        corner   = tds[12].text if len(tds) > 12 else "" # 角球通常在靠后的位置
        
        print(f"[{league}] {m_time} | {home} {score} {away} ({status}) ID:{match_id}")
        
    except Exception as e:
        # 针对广告行或标题行做跳过处理
        continue

print("\n--- 解析完成 ---")


