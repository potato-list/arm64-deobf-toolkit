import requests

cookies = {
    'passport_csrf_token': '7ed3e9dc75a8430e253297b6e66e50be',
    'passport_csrf_token_default': '7ed3e9dc75a8430e253297b6e66e50be',
    'install_id': '2134570039314312',
    'ttreq': '1$e756119859cfdc54886acd40cb9ae4b25705adf8',
    'odin_tt': 'ce377f6c4b3718cf0b73a9d6091fa80f1ab8f90ce8f49750fc4f7d3f88c3c4d3f41ce93c777dbebad553b963d2e38ce525733217dd3e3749e2cd72a35527ddff2817187cfe2058b645ac1ed909a30208',
    'uid_tt': 'cc078788803ebfab4c76dc346cd2a2cc',
    'uid_tt_ss': 'cc078788803ebfab4c76dc346cd2a2cc',
    'sid_guard': 'f10fce00486fd075c450b5be833741a7%7C1780151467%7C5182468%7CWed%2C+29-Jul-2026+14%3A05%3A35+GMT',
    'sid_tt': 'f10fce00486fd075c450b5be833741a7',
    'sessionid': 'f10fce00486fd075c450b5be833741a7',
    'sessionid_ss': 'f10fce00486fd075c450b5be833741a7',
    'is_staff_user': 'false',
    'has_biz_token': 'false',
    'session_tlb_tag': 'sttt%7C4%7C8Q_OAEhv0HXEULW-gzdBp_________-8udGssjttQdh66S_HbnTTahcu9AkOubqSI7qNHw2Vn44%3D',
    'passport_assist_user': 'Ck9j1C_Def8CVHHxO_QbZQZbH9291Vb6svR0A2o_8v350d0DYnGlzN31H6azoTsl5QQF41yXlBYnhsVUul6ALC1uuWWf0B0SDC0uY__oU5nIGkoKPAAAAAAAAAAAAABQeyhf-ZcyorU_NE6S1YnxxUnTUh4Ix-V68BM9ckLMovfWd-td91eRDPjt4Wdr-EUgvRCS7pIOGImv1lQgASIBA83Pa_I=',
    'store-region': 'cn-hb',
    'store-region-src': 'uid',
}

headers = {
    # 'cookie': 'passport_csrf_token=7ed3e9dc75a8430e253297b6e66e50be; passport_csrf_token_default=7ed3e9dc75a8430e253297b6e66e50be; install_id=2134570039314312; ttreq=1$e756119859cfdc54886acd40cb9ae4b25705adf8; odin_tt=ce377f6c4b3718cf0b73a9d6091fa80f1ab8f90ce8f49750fc4f7d3f88c3c4d3f41ce93c777dbebad553b963d2e38ce525733217dd3e3749e2cd72a35527ddff2817187cfe2058b645ac1ed909a30208; uid_tt=cc078788803ebfab4c76dc346cd2a2cc; uid_tt_ss=cc078788803ebfab4c76dc346cd2a2cc; sid_guard=f10fce00486fd075c450b5be833741a7%7C1780151467%7C5182468%7CWed%2C+29-Jul-2026+14%3A05%3A35+GMT; sid_tt=f10fce00486fd075c450b5be833741a7; sessionid=f10fce00486fd075c450b5be833741a7; sessionid_ss=f10fce00486fd075c450b5be833741a7; is_staff_user=false; has_biz_token=false; session_tlb_tag=sttt%7C4%7C8Q_OAEhv0HXEULW-gzdBp_________-8udGssjttQdh66S_HbnTTahcu9AkOubqSI7qNHw2Vn44%3D; passport_assist_user=Ck9j1C_Def8CVHHxO_QbZQZbH9291Vb6svR0A2o_8v350d0DYnGlzN31H6azoTsl5QQF41yXlBYnhsVUul6ALC1uuWWf0B0SDC0uY__oU5nIGkoKPAAAAAAAAAAAAABQeyhf-ZcyorU_NE6S1YnxxUnTUh4Ix-V68BM9ckLMovfWd-td91eRDPjt4Wdr-EUgvRCS7pIOGImv1lQgASIBA83Pa_I=; store-region=cn-hb; store-region-src=uid',
    'accept': 'image/heif,image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
    'user-agent': 'Mozilla/5.0 (Linux; Android 13; SM-G780G Build/TP1A.220624.014; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/144.0.7559.59 Mobile Safari/537.36  aweme_390000 JsSdk/1.0 NetType/WIFI Channel/gray_39000100 AppName/aweme app_version/39.0.0 ByteLocale/zh-Hans-CN Region/CN AppSkin/white AppTheme/light  BULLET/1  IsPreInstallApp/0 BytedanceWebview/d8a21c6 TTWebView/1441130073512',
    'x-security-argus': 'StaticResource/file/Forest aid/1128/gray_39000100/Android',
    'resource-type': '12',
    '"Not(A': 'Brand";v="8", "Chromium";v="144", "Android WebView";v="144"',
    'sec-ch-ua-mobile': '?1',
    'sec-ch-ua-platform': '"Android"',
    'ttweb_adblock': 'true',
    'x-bd-client-key': 'f21928cfc1df0febca86cb3169628a15a935a1656723cdf9b6cd568ba663896484609486196db2930052c33d23c14e2f7ff21463cb983c77898fe100b34a3cd8',
    'x-bd-kmsv': '1',
    'bd-ticket-guard-display-os-version': 'TP1A.220624.014.G780GXXSFEYC1',
    'bd-ticket-guard-version': '3',
    'bd-ticket-guard-ree-public-key': 'BNlKWhXOHsTxZmkc6iPdMDdQLIVoTjh3wmLVoURBToUKG6/cHMclg/dvMOAipBDYhN1KixVY05OBcai3x1YwrAM=',
    'x-tt-passport-mfa-token': 'CjYJMH30l61JiOL4xb2Nge0SV0lMMHZDrk0sREZMhDUE8FHnspWd0V4UMKFw0k/iJywF1lTJCJIaSgo8AAAAAAAAAAAAAFB7f33Hqa8t0wrR4IuOdddSips30jVZ/YprCQQHR6SRKJhyBtTdubUHr8+a5TS+s32TEKXtkg4Y9rHRbCACIgEDWrOb/g==',
    'x-tt-token-supplement': '03eb61032a3a4088e1f5f24a26cbba293e21dc5ad0bb3dcf5f326d7ebe986951beff30822eff541a432f398cef66bd6070fdaf90d634fb864dea3dab3035ff86521',
    'passport-sdk-settings': 'device_transfer_s_0,device_transfer_ab_0',
    'token-tlb-tag': 'sttt|18|Yi6P1gwLbWWpCyqaA-X65v________-qU3DuIBtcQgBmhBBaf7TtirhzV-25R9oi_Vp3qkt-hTw=',
    'bd-ticket-guard-client-data': 'eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc4MDIwMjAwMiwidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoidHMuMS5kZTQ1MDQwZmJiZTU1NzQyNDIzNDA1NzRjYTEwZWQ4MzE2ZWY1Njg0NDdkNjdlNDZjODRkMWQzYWQ0MmVhMzgzYzRmYmU4N2QyMzE5Y2YwNTMxODYyNGNlZGExNDkxMWNhNDA2ZGVkYmViZWRkYjJlMzBmY2U4ZDRmYTAyNTc1ZCIsInJlcV9zaWduIjoiIiwicmVxX3NpZ25fcmVlIjoiOVdrM1lzMThYemYxS09rUXJBbE1xeDNmTDNUSmhGcVdPWmg5VHZFZURZOD0ifQ==',
    'sdk-version': '2',
    'session-tlb-tag': 'sttt|4|8Q_OAEhv0HXEULW-gzdBp_________-8udGssjttQdh66S_HbnTTahcu9AkOubqSI7qNHw2Vn44=',
    'bd-ticket-guard-iteration-version': '3',
    'bd-ticket-guard-client-cert': 'cHViLkJBTXo2ZlY0ODZ0ZGtCbjUxT3VEZzlHckV4aFFQdlY5dTdIMXkyU2tOTlhwYzdpcUxiTjhIa3FGZjRHSGtqVS9pM3oycXl3RkZSZWt3dVErWEdPSm9ZWT0=',
    'bd-ticket-guard-static-sign': 'MEQCIE/eOw4gxqf+Zmz9l7tglElb2WPoTgCh0/l/DHePItWXAiBby0/J7znP66IUvDDEpBJ61TZCav8dop/LGa+JOTFm8g==',
    'bd-ticket-guard-static-ts-sign': 'ts.1.75a7e1c4da74b64f4d1aabbb80444a3c7baf2b37c53329aea0fe57fa1fec5a2dc4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d',
    'x-tt-token': '00f10fce00486fd075c450b5be833741a704ad9e142ba57f3d99190f7f1e92f2038bccbc6f6e51ef64fcca964c01e54c8899d983f618220774d457a386b0e32e52715f7a2f8f8625205e8d597cc11b655d4bad157d8be4047fb7520722cc708ba8cf6--0a490a20037d8584dffab2ee1c04e9321bb5757e47f9a7fe01798d3ef07edcd7855fb4751220ebc302ea069fc1cc44dbdc315039339b95829344557fb301171c2653d2995fcc18f6b4d309-3.0.2',
    'bd-ticket-guard-key-sign': '64ca051100dc073e503bedb15c4c1be3bfc188779098e19cd982e634a97f6160c4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d',
    'bd-ticket-guard-sec-ts': '#J1pdfraa0uUBenxGzrIPv6JJ7/X2003CqEEfBDoojL1aGY0fCNmD8zKasx5h',
    'passport-sdk-version': '60572',
    'x-vc-bdturing-sdk-version': '4.1.3.cn',
    'x-tt-store-region': 'cn-hb',
    'x-tt-store-region-src': 'uid',
    'x-tt-request-tag': 's=-1;p=0',
    'x-tt-ttnet-origin-host': 'api5-normal-lf.amemv.com',
    'x-ss-dp': '1128',
    'x-tt-trace-id': '01-7c4ed9180da0961404845a71dad10468-7c4ed9180da09614-00',
    'https': '//api.amemv.com/ucenter_web/app/aweme/account_rebind_auth_verify?enter_from=login_panel&use_saas=1&native_enable_preload=1',
    # 'accept-encoding': 'gzip, deflate, br',
    'X-Neptune': '-8|50:51:59:30:40:47:49:39',
}

response = requests.get('https://aggr5-normal-s7.amemv.com/favicon.ico', cookies=cookies, headers=headers)
print(response.text)






