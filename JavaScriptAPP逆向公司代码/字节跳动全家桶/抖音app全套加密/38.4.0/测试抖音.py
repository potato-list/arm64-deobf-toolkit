import requests

cookies = {
    'passport_csrf_token': 'e70b98ea4a0003950532cbcc7bebcf56',
    'passport_csrf_token_default': 'e70b98ea4a0003950532cbcc7bebcf56',
    'store-region': 'cn-bj',
    'install_id': '2297356205962532',
    'ttreq': '1$5bc951ea5de152d0f88c11bb07b75236ffe08015',
    'passport_mfa_token': 'CjQk4uIxEez6MT6cmVVQVFvehCMDEG85xebCEfvrAWEGbroagIzUn%2FHoi%2BWbOy7Gr7Q2plbtGkoKPAAAAAAAAAAAAABQWVhYgfPLv96me%2FI75ioD1FFFPW7rUCoshFSreynXfq1e9yicgJ%2FRKnKE6iPuXsXuQBDv848OGPax0WwgAiIBAzbGRGA%3D',
    'd_ticket': 'f3070a11a68c0e3afec4e04825364b82f5efb',
    'multi_sids': '111292672801%3A4da8a5b0fe36d417e920a5759a6295a9',
    'odin_tt': '4ab0887d898b8149143b76521887098ae51d63cbfec01f1bcdf2ec2623308938c48e108198dc3de90f8fb26e75306afeee9e1f35301ca94f97b089d42b9fd799f326e33fc713ebac614f1760a9d4f368',
    'passport_assist_user': 'Cj3knvWQnUiEkUHU2HdKaMMNV76Ib9f0mITr-qEz96SutpDwU-Yss-MobePKPQASNYxIOQzugw5nIs0N_Fp5GkoKPAAAAAAAAAAAAABQWX_7xzEmuajIdTYs5GoMrok3pRPc75fpEIu-oetTnOe8KbSAPB0yOQy2FNKc0DbBHxDv848OGImv1lQgASIBA865WHY%3D',
    'n_mh': 'gwpzYVrBdls7OMUnSxJJZsA6_ublnzn4n530AV7Tr00',
    'sid_guard': '4da8a5b0fe36d417e920a5759a6295a9%7C1777256889%7C5184000%7CFri%2C+26-Jun-2026+02%3A28%3A09+GMT',
    'uid_tt': 'c9a5b2a75df2e203c180e6c6772f133c',
    'uid_tt_ss': 'c9a5b2a75df2e203c180e6c6772f133c',
    'sid_tt': '4da8a5b0fe36d417e920a5759a6295a9',
    'sessionid': '4da8a5b0fe36d417e920a5759a6295a9',
    'sessionid_ss': '4da8a5b0fe36d417e920a5759a6295a9',
    'session_tlb_tag': 'sttt%7C7%7CTailsP421BfpIKV1mmKVqf________-gJpfv80nXnbNgl2udpDR2yb9DJ7lGXWowfa-RsmCWAKw%3D',
    'is_staff_user': 'false',
    'has_biz_token': 'false',
    'store-region-src': 'uid',
}

headers = {
    'User-Agent': 'com.ss.android.ugc.aweme/380001 (Linux; U; Android 10; zh_CN; MI 8 Lite; Build/QKQ1.190910.002; Cronet/TTNetVersion:6f1e308d 2025-12-08 QuicVersion:21ac1950 2025-11-18)',
    'x-tt-dt': 'AAAS22JOKE7YXIMPILS7FY45UJCPBRN4BKD7FDMTKF7IECHXVPKC536DEOOLHFOKAIJ6ODWPQ7WWB3YUTFBBNFRYUMYJRCYLCWX2BCL3LZBIG63FUYFWJSL3YUCUM',
    'activity_now_client': '1777257480198',
    'compressed-bcm-chain': 'H4sIAAAAAAAAAI2Qy07EMAxF/yVsx5WTOI/2VxCqbCdRC+oUiaJZVP13KljMAg1i7eN7rr0bnXi+muF5N7ItZjBsO8nYU6fYFTQXo+t1q9fNDPtxXO6UdbkTm6K9k+do/JjW2ziXE6GSUms1QCnVARXHwBEZyKWQhJU1+Cd7rr1+Lu/jbd6mcVvf6tnFoPllorPTAxGrb419D4i5ALXQgB0S9I6csKiEwP8XIfn8QJTYi0gU0FQUyNcGufgINiBq9L5H/OOilzNOl/H73z95fZ9ZK3moNWYg8QrSfINI2bWUiG2I5vgC/m7+v6MBAAA=',
    'x-bd-kmsv': '1',
    'x-vc-bdturing-sdk-version': '4.1.1.cn',
    'bd-ticket-guard-display-os-version': 'QKQ1.190910.002 test-keys',
    'bd-ticket-guard-version': '3',
    'bd-ticket-guard-ree-public-key': 'BMnZtFtrSUNiTFRV1wjvp/zNq3RFCfSsCOWorjPciDIRP3z7MKHg2gJEX4f1lFnSh0cnrOSJG6XVnjBwLJax7yU=',
    'x-tt-passport-mfa-token': 'CjQk4uIxEez6MT6cmVVQVFvehCMDEG85xebCEfvrAWEGbroagIzUn/Hoi+WbOy7Gr7Q2plbtGkoKPAAAAAAAAAAAAABQWVhYgfPLv96me/I75ioD1FFFPW7rUCoshFSreynXfq1e9yicgJ/RKnKE6iPuXsXuQBDv848OGPax0WwgAiIBAzbGRGA=',
    'x-tt-token-supplement': '042303e43e1d8b4319f4cd89c670a37fbd08bd302a6477a3297c5ddcebf3327cbba43510d073b0fa0fdd1711b35797d19610f29b9c2b6f703ddf2f937fdf4e66a95',
    'passport-sdk-settings': 'device_transfer_s_0,device_transfer_ab_0',
    'token-tlb-tag': 'sttt|18|qt4uBx4gQ1Seoayl_VA1K__________7reQJEXF1YQgtE7wV8Ln3XsVrMHvQJERuIP-ePfjAwNY=',
    'bd-ticket-guard-client-data': 'eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc3NzI1NzQ4MCwidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoidHMuMS4wNDIxNmJlMTM2ZGQwMjE4ODNkM2ExYjQ0MDczMDk4YjFmY2Y0Njg0NjIxNzMzNjdhYTM1YmY0NGRmMjZhMzhiYzRmYmU4N2QyMzE5Y2YwNTMxODYyNGNlZGExNDkxMWNhNDA2ZGVkYmViZWRkYjJlMzBmY2U4ZDRmYTAyNTc1ZCIsInJlcV9zaWduIjoiIiwicmVxX3NpZ25fcmVlIjoidkZMbG9RSVhIZ3B1NzNnaE9wMjlCS1RMZWI4ZE9uWWhLMzFTdS9wTDI2MD0ifQ==',
    'sdk-version': '2',
    'session-tlb-tag': 'sttt|7|TailsP421BfpIKV1mmKVqf________-gJpfv80nXnbNgl2udpDR2yb9DJ7lGXWowfa-RsmCWAKw=',
    'bd-ticket-guard-iteration-version': '3',
    'x-tt-token': '004da8a5b0fe36d417e920a5759a6295a9023d282d762b36f74e4d6069a639f5582d6f7fd1f234c1ae5b070f18432ac1fdde6d6e2af61ea8cbba1482a8ca9692970735498c72ed4c615240ce1c33381e78e9cac2e82075ebafad7c87e0567e2db0699--0a490a20adb9fb681a84c925a98c85984924d48347e8ece9fb23374259a26a053765f2b212208628e09e22062a4fd982b9edada377eb59a21d4dc4c16ed0adeb644597eed0a318f6b4d309-3.0.1',
    'bd-ticket-guard-key-sign': '15f390368c1a013cbb4785b97b3f17316d4d3bf23c0d92bd30549f4616ba921ac4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d',
    'passport-sdk-version': '601581',
    'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
    'x-ss-stub': 'EE09E1D74437AAFA63BF32BBEBBC1353',
    'x-bd-content-encoding': 'zstd',
    'x-tt-request-tag': 's=0;p=0',
    'x-ss-dp': '1128',
    'x-tt-trace-id': '01-cccd01690de2166b81955d9c67dc0468-cccd01690de2166b-00',
    'x-perseus': 'RCRRRt5WRoaM0neEGUsH5EQ6qskEeKSb4maVoayj/33NPAnkAfVM0NuUxURO/qq0dPGwGCFWzvecosd1LSvphqTfN+9o1py4+gmzIND+UZs4Vnp8s2TRz2FgSQcgNSZx9W3vP9+NGhhzhkCsLtwEuN8Ov/OfeGPDGrbKHR9RNwvm8O/C+47RItO95af37UaFrWGIRed8zA/Ajb4kONlsBQSJ3TqFtMM3soeSr8V7+bCiKUDrHskm/1oVx7E2xGbjMmvvrIDsZe15sh+2tqe/wEYGQZHL7aJamaJZlHH72BBY/zcUyzQNjo1mG49eEt22rX021uXac6GTh6UiFspbamG3q+aOezJ48xiHbaPQv6Us2WqiKf9SXrr6f30mwzX54KL2QJQ8WMWqMgxFWkGXuHz52eWHg4joZxqZSnew3RkjDl4oyl+zS8CVKRkLjog8MMW3SLE1j4n6in5iPjaWE72ZMYtT1PxVJsCl/hOa0D11wN29xU9R9fhEjNGQgMF9PfK23qRcoBZwWhWRUzOhgdKAnVTKStfD4k7jMojrFZvukhhorbsXnDwvA3AkyUGugn0BQFgqGrSGZKq7R31UwhgC40S9v0q07ZNLaC5POkzqOVcFyUNyR5Qo6iUYHmUE4/7LVGBa4y0MYQOOLeNu+zUtUJ0Hu6BzB4xvyejZ8enzCJ5Nh6cYOus3M1gGOmma0RWafDsl/LEaovm0+sPFOgjZoajqvljHb7Rf0HDhV7oOTwHhOMPKnO9BAdB/qBlcLZMqy/UKR1cAZw9rH4jCayvC5lvJ/QrkLDZNqjBOSzm7qrY4av08TMXYdLqpPHoj5+fv2T53ds5OeRLnxoC2TlXsRsCLnFIaCw0mk286j8zEryOjDh94B9==',
    'x-medusa': 'D8zuaWNWxUNKV0H4iQbsA8r6SpfXlgANz+uAmoVz0buVXdAmf7X5Pe46AB4SGAz5fyz1jdXqcsO05+qcA53WS372j4bbOiupSSAQEZmrkB/hQnj2exbGqhFQkV5nGThb7ieGg/4EV2C+UpUw9I8Atx+apWyoxdZL/yfIZ9OTNR3UJN9XyoeQM6waAJMx3MVtNAZzsgOyoQuzioNxHDdgL8+tpWIZX0Pfi4jrJdCXWrOFo8aINhmFu+P99ohRtKwXc17If6rVtJlovLVgQ20QTFcnMjEO6aFC4MxyWXSHvRhwGsKA1m0B/B/Gn3x9eya9kA+61tmKR61peuagMECY0xYwGy9p878vldbntsff4ylv6bULb4Jju1wnd7p3hjb75cRKqWEEIpIo0WE2QlXgGfXTY7wlkbngIkxYov8z//5nz//+Z88zAg==',
    'x-argus': 'CMzuaQ==',
    'x-helios': 'AbdaGLothfIZG7E6D91AMRfHCfK5o8ysHbwVq30f6xDo8O1D',
    'x-ladon': 'AzOUNw==',
    'x-khronos': '1777257480',
    'x-gorgon': '840420880000b1a07893a5dec3a260c43800b4e844213f713541',
    # 'Cookie': 'passport_csrf_token=e70b98ea4a0003950532cbcc7bebcf56; passport_csrf_token_default=e70b98ea4a0003950532cbcc7bebcf56; store-region=cn-bj; install_id=2297356205962532; ttreq=1$5bc951ea5de152d0f88c11bb07b75236ffe08015; passport_mfa_token=CjQk4uIxEez6MT6cmVVQVFvehCMDEG85xebCEfvrAWEGbroagIzUn%2FHoi%2BWbOy7Gr7Q2plbtGkoKPAAAAAAAAAAAAABQWVhYgfPLv96me%2FI75ioD1FFFPW7rUCoshFSreynXfq1e9yicgJ%2FRKnKE6iPuXsXuQBDv848OGPax0WwgAiIBAzbGRGA%3D; d_ticket=f3070a11a68c0e3afec4e04825364b82f5efb; multi_sids=111292672801%3A4da8a5b0fe36d417e920a5759a6295a9; odin_tt=4ab0887d898b8149143b76521887098ae51d63cbfec01f1bcdf2ec2623308938c48e108198dc3de90f8fb26e75306afeee9e1f35301ca94f97b089d42b9fd799f326e33fc713ebac614f1760a9d4f368; passport_assist_user=Cj3knvWQnUiEkUHU2HdKaMMNV76Ib9f0mITr-qEz96SutpDwU-Yss-MobePKPQASNYxIOQzugw5nIs0N_Fp5GkoKPAAAAAAAAAAAAABQWX_7xzEmuajIdTYs5GoMrok3pRPc75fpEIu-oetTnOe8KbSAPB0yOQy2FNKc0DbBHxDv848OGImv1lQgASIBA865WHY%3D; n_mh=gwpzYVrBdls7OMUnSxJJZsA6_ublnzn4n530AV7Tr00; sid_guard=4da8a5b0fe36d417e920a5759a6295a9%7C1777256889%7C5184000%7CFri%2C+26-Jun-2026+02%3A28%3A09+GMT; uid_tt=c9a5b2a75df2e203c180e6c6772f133c; uid_tt_ss=c9a5b2a75df2e203c180e6c6772f133c; sid_tt=4da8a5b0fe36d417e920a5759a6295a9; sessionid=4da8a5b0fe36d417e920a5759a6295a9; sessionid_ss=4da8a5b0fe36d417e920a5759a6295a9; session_tlb_tag=sttt%7C7%7CTailsP421BfpIKV1mmKVqf________-gJpfv80nXnbNgl2udpDR2yb9DJ7lGXWowfa-RsmCWAKw%3D; is_staff_user=false; has_biz_token=false; store-region-src=uid',
}

with open('C:\\Users\\bj\\AppData\\Roaming\\Reqable\\tmp\\7ca4a6bb-6d27-4d86-bdeb-94b4efdfb0c3', 'rb') as f:
    data = f.read()

response = requests.post(
    'https://ecom5-normal-m-zjg.ecombdapi.com/ecom/product/detail/stream/?klink_egdi=AAJDXaUMT8NAvnigcFufvznd_JQEAcQTKHEtpkX6O96SfkBZPq5NRMK-&iid=2297356205962532&device_id=3977374732998105&ac=wifi&channel=huawei_1128_64&aid=1128&app_name=aweme&version_code=380000&version_name=38.0.0&device_platform=android&os=android&ssmix=a&device_type=MI+8+Lite&device_brand=Xiaomi&language=zh&os_api=29&os_version=10&manifest_version_code=380001&resolution=1080*2154&dpi=440&update_version_code=38009900&_rticket=1777257480077&package=com.ss.android.ugc.aweme&first_launch_timestamp=1777256784&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1777257479&cdid=992f8c35-4cd8-48e3-8451-68bb3ce24ee4',
    cookies=cookies,
    headers=headers,
    data=data,
)
print(response.text)
print(response)