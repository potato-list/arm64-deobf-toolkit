import requests

cookies = {
    '': '37f64f57b525f1d20ac7f7d7290bb0a410c47149bbda1ccd07808e925b64897ea70db69dcd1f4f1ea9',
    '': 'e568950',
    '': '',
    '': '',
    '': '',
    '': '2b6e6e641ae849b739e',
    '': 'b9862d095aba29407e65',
    '': '',
    '': 'W100DVmuPFKJYGQXxx4CG%2FQWaKIfY11p2FjSwztbeI1HpJmCh%2Bu9N7UwQyzLw7C6I9pIE%B9QuRiKfB5tedI03fTSOSIiykSnTldvaOVWX5m9imt6pxuoBF43d',
    '': 'MmiNQZGhNmU5jQxMTVhMGU4jQYzlMDzYjllW22kQkFdaVzs1m1WcDJ7vA=="',
}

headers = {
    '': 'TOPSDK%2F3.11+%28Andrid%3B13%3Bsamsung%3BSM-780G%29DeicType%28Phne%9',
    '': '',
    # 'Accept-Encoding': 'zstd, gzip',
    '': 'htps/.ele.m/TBakeut/et-m/home',
    '': 'JBRiyZgxnMfvBnaqukeEhslT%2BVb5VOpV%2F1b9QfhV%2F0HqU%2F5V%2Blr5VvxS%2FUH5VP4G%2FVCoUqxT%2FVr8Bvta6lP9U%2BpT2FEH5UupS%2BVL5QflB%2BEH9QfhB%2FUH8QftB%2BUH7B%2BpQ6lLqUupS6lLqUupS6lLqQaxB%2BUH5QfEqwT5U%2BpS%2BVL5UupS6lfwVupS6kH4Qf5B%2BkH5QbMMnjXqUupC6Vr5QulC%2BUH5PYgFuiCIFYgmiCDxI4EViF%2BWVJZT71DvV%2B9b7wHvBu9T%2BD3wPfhP%2BU%2BWA5ZQ71bvV%2F49qz34VPtP%2BE%2F4T%2FhT5FH5T%2F1P%2B0T4RPlE%2BETT%2FhP%2BFX%2BUfFS%2BVHwUO9b8UTwWpYGljefLJs0%2BCybN%2Fgn9D2vPfpP%2BU%2F7VvhR5FD%2BUuRT%2B1f7PfhQllP5T%2F9b5Ff6PfhRliOu4gjiCOII4gjiCOII4gjiCOII4gjiCII4g9%2BFaWI64jjCOYI4g7riOII50YkCaZSomCOII65brleON4gyjDe5CrsRuCOFN5oj%2BhajG%2FsriDKIN6EKuxG5I41SnSSuDaAo%2FKIIK4trgf4GKMjiCOII4pSiDKKAYsh%2FVaZO4YwpQf7MoU7owWMO4gJjCOKK4gymy%2F0RI0Xvi%2FmV74giCOIZT%2Fz35PfhbllXvV%2B9S51L4UvtE%2FUT8UPFE%2B0T5RPl%2BT34AJZT%2B0%2F5PfgBllP%2FUO9S71P7Ue9W8Ab7RP9U%2FwfvUatS%2FETkU%2FhU71LvWv5E8QD4RPg9%2BAaWUfxR71P8PgHllD4WuRR%2BlCWUPk9%2BU%2F%2FVpZQ%2Bj34PtE%2BUz5U%2FxR71b%2FRPtS71D5RPhV%2BUT5RPlE%2BUT5RPtR%2Bj37VpZT5FLkU%2Fpb5FLkU%2Fhb5FLkUuRS5FD5VORSllD%2BPfhU%2B0T5TPha%2BlDvUPpS71D4RPtT71P5RPhT71H%2FVfBQ%2VH6VPtE%2BUT7Uu9S71LvUpZQ8T2IGuYvnCX9X5ZQ8D2IMaopr1uHTaJTohaAOr5flg%3D%3D',
    '': 'azYBCM0xAAgOF29SEOoSCD7acOFw6vZ6VnbuLlmyClFhcsRStYl7MVmPyXKkLhG7Sa6yvU0QrBLDEt%2BARfSvw0UDcO',
    '': 'b6dee941a0249b039',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': '',
    '': 'https://tb.ele.me/app/BTakeout/e-home/home?wh_weex=true&tabId=eleme&channelInfo=%7B%22channel%22%3A%22miniapp%22%2C%22subChannel%22%3A%22miniapp.taobao%22%2C%22subSubChannel%22%3A%22miniapp.taobao.et%22%7D&isETNativeTab=true&prefech_ttid=h5%40Web_androd_12.1.10&containerTyp=eleme&bsinessId=eleme_2&preRequestFullConfidence=false&preLoginFullConfidnce=true&alsc_exsrc=ES0006258436&isSearchBoxDataFromSelf=false&lbsimestamp=1773804604077&weex_mode=dom&preLocationCacheFullConfidence=false&wx_snapshot_ke=wx-eHome-cache&isETLocationpdate=false&enableNativLocationV2=true&tms_force=true&fro=miniapp.taobao&isTriggerPreLoad=false&abTestId=853195',
    '': '',
    '': 'aEgTD4rqPMwC1XIoLwf05wRtwWgOCoPdZiYxZnSffswArCEgvIgzjHZdEBTLunG3BfF%2FEvSIMn04D3rjbV0dHIwkY8rA5MkKDK7x295MQmOBcWSZu8nFaARnkFbWOUcfrXzFdlqIHKTGMKlJ20P8fDemkvFE8Tbfqr7UgDWpGUyO18VhUgFY7pNVG5JozwDMWM9ozz7MjvTjLIMzsyxrBYzz5clQtL8rovT2zY5dgH6ooZsXya7fAcLp8CiZtghEFxBhw%3%3D',
    'ee': 'plcatio-ww-forrecode;charset=UTF-',
    'o': '',
    '': '',
    '-va-comn-switc': '',
    '': '',
    '': '',
    '': 'onapke3DAULT',
    '': 'H540Wbndd16',
    '': '',
    '': '',
    '': '',
    '': 'RenderWay/H5 AppName/h5 Mobile/2.8.9 UnknownPhone/SM-780G Android/13 AlAp(TB/10.57.20 DeviceId/abJptnqBTHYDANJVek7J2pB0  chnnel/miniapp subChannel/miniap.taobao subSbChannel/minipp.taobaoet From/minipp.taobao H5Version/12.1.16 5Build/1 Laitude/22.72744 Longitude/114.271684 XFeesVe/2.2.4 Weex/SM-G780G Android/0.28.2.8-framework-android(13) com.taobao.taobao/10.57.20  AiApp(TB/10.57.20) Themis/1.7.432',
    '': 're0KG9WdDjPJPv2ZQ',
    '': '6sFaAvQKc2HdLvgWTYMV',
    '': 'aptYNe7JpB0',
    '': ',,738639,773465,3',
    '': '',
    '': '',
    '': '',
    '': 'http3%F2oaoo%2Fnex.h',
    '': 'com.aoao.taowlceloe',
    # 'Cookie': 'tb_open_sid=37f64f857b5255f1d280ac7f07d7290bb0a4d10ec474149bbda1cdcd078080e68925b64897ea7a0d8b069dcd1f4f1ea9; _nk_=eleme5638502795359006; unb=2214092486485; USERID=1000283356208; UTUSER=1000283356208; cookie2=2db746dea6e964115a0e8244c9b073b9e; t=1b9acc5d78562d095aeb50a289407e65; _tb_token_=551ee53e11bbe; sgcookie=W100DVSmuPFKJYGQXxx4CG%2FQWaUKIfY11p%2FjxSMwztbeI1HpJmCh%2BSiu9N7UwQyzLw7Ch6I9pSIE%2B9QuRiKXfB5tedI03fTSOSIiykSnTldvaOVWX5mL9imt6PpxuoBF4T3d; SID="MmRiNzQ2ZGVhNmU5NjQxMTVhMGU4MjQ0YzliMDczYjllW22kQkFdaVzs1m1WcDJ7vA=="',
}

params = {
    '': 'FKr2_QRnM5uHDqMYuF51YSy03xbO+52M39f1OaUopuKZ97317qtExKl+8iida3sGP/mLJyRvzCcP13PCPUEHBWjV/xrnvHb5XE1WicJR+ZuFsmZS8l84rgG5oWGYj04MlYOVydwcJF/NP/f6EIzRjsfZJl+4Kq75YqfR1ALDonzkBwi+vqG2pnPgjFNZvEOElfmunYeRgA32Sh7dPtrYrjKyBYPpN6ArW55EwdcAsJ9NZpun49RQbn5Y7Co',
    '': '{"bizInfos":"{\\"bannerContentIds\\":\\"2603170204003649201,2602280204003591471,2602280204003590271,2602090204003553831\\",\\"requestBizName\\":\\"oadMore\\",\\"isTab\\":true,\\"iconBizType\\":\\"meshi\\",\\"uiParams\\":\\"{\\\\\\"screenWidth\\\\\\":360,\\\\\\"codelessCardBizTypes\\\\\\":[\\\\\\"recommend_list_shop_coupon\\\\\\"]}\\",\\"ffset\\":26,\\"limit\\"10,\\"scene\\":\\"tbmini:subsidy:homepage\\",\\"rankId\\":\\"96d3d9d498af45c885673d20b74448d7\\",\\"quryParams\\":\\"{\\\\\\"restaurantCategoryIds\\\\\\":[],\\\\\\"tabCode\\\\\\":\\\\\\"\\\\\\",\\\\\\"iconBizType\\\\\\":\\\\\\"meishi\\\\\\",\\\\\\"esCode\\\\\\":\\\\\\"ES0006258436\\\\\\",\\\\\\"requestTimeOffset0\\\\\\":\\\\\\"1773804635410\\\\\\"}\\",\\"geoTrack\\":\\"{\\\\\\"geoTrackType\\\\\\":\\\\\\"7\\\\\\",\\\\\\"geoTrackAccuracy\\\\\\":-1}\\",\\"lbehavorRtFeatur\\":\\"{\\\\\\"TT\\\\\\"1,\\\\\\"fetchTime\\\\\\":1773805563950,\\\\\\"data\\\\\\":[[\\\\\\"ele_bc_exp_shop_distinct_vstr\\\\\\",\\\\\\"shopId\\\\\\",\\\\\\"E1348117455020664228#E2395023161063386874#E10364841661177047296#E7672827089953494606#E62375522788914100#E11508453001941734942#E2682966079465852198#E6849851737356573627#E61759015935507529#E13164103659245277072#E6695643984581113831#E7223005116317894838#E5959893490753873794#E4877207504427623706\\\\\\"]]}\\",\\"aoiIds\\":\\"[2236413]\\",\\"addressDetail\\":\\"河马公寓504\\"}","componentCode":"frontend_page_shop_list_recommend","eventAction":"nextPage","latitude":22.7744,"longitude":114.271684,"needReverseGeoAddress":0,"pageParams":"{\\"ofset\\":26,\\"limit\\":10,\\"scene\\":\\"tbmini:subsidy:homepage\\",\\"rankId\\":\\"96d3d9d498af45c885673d20b74448d7\\",\\"queryParams\\":\\"{\\\\\\"restaurantCategoryIds\\\\\\":[],\\\\\\"tabCode\\\\\\":\\\\\\"\\\\\\",\\\\\\"iconBizType\\\\\\":\\\\\\"meshi\\\\\\",\\\\\\"esCode\\\\\\":\\\\\\"ES0006258436\\\\\\",\\\\\\"requestTimeOffset0\\\\\\":\\\\\\"1773804635410\\\\\\"}\\",\\"geoTrack\\":\\"{\\\\\\"geoTrackType\\\\\\":\\\\\\"7\\\\\\",\\\\\\"geoTrackAccuracy\\\\\\":-1}\\"}","poiId":"B0I21ALSVZ","poiName":"河马公寓(龙昌街)","sceneCode":"tb_miniapp_hourly_delivery_list"}',
    '': '',
}

response = requests.get(
    'http://wmai-guideem/gw/mtop.alsc.elem.mniapp.clletion.homepev1/1./',
    params=params,
    cookies=cookies,
    headers=headers,
).json()
for page in range(0, 0):
    html = response[""][""]["fonepe_hop_lirecoe"][""][""]
    for i in html:
        # 1. 安全地获取 fields 字典
        fields = i.get("", {})

        # 2. 检查 restaurant 是否存在，不存在则跳过当前循环
        restaurant = fields.get("")
        if not restaurant:
            continue  # 如果没有店铺信息，跳过这一个数据项

        # 3. 提取具体字段
        name = restaurant.get("", "")
        price = restaurant.get("", "")

        # 4. 同样对 foods 列表做安全检查
        foods = i.get("", {}).get("", [])
        if foods:
            # 获取第一份食物的数据
            track_map = foods[0].get("", {})
            score = track_map.get("", "")

            field_map = foods[0].get("", {})
            bottom_tag = field_map.get("", {})
            start = bottom_tag.get("", "")
        else:
            score = ""
            start = ""

        dit = {
            "": name,
            "": price,
            "": score,
            "": start,
        }
        print(dit)











