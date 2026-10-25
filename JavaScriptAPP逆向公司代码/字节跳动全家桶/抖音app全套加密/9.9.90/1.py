import requests

cookies = {
    'passport_csrf_token': '85c3938f602b416d6c615017b4e3aa84',
    'passport_csrf_token_default': '85c3938f602b416d6c615017b4e3aa84',
    'install_id': '7643646863656601137',
    'ttreq': '1$6e9a17e0c65cdaa7f92c74d91feed016d24bfd2b',
    'passport_mfa_token': 'CjYECb%2FnxzSooq2WxkynVSfo%2Fesluj6TPkWjeDSPcg2Pm9kMTRTm%2FRIna6mUS8%2B6YfpL%2F4WrwXsaSgo8AAAAAAAAAAAAAFB2AgHioBUxv06ZbHdyCYHHRAp4P2%2BI68NDzb24NA4WYxDxgGLPWpBFMTEu3S4g%2FkZgENOxkg4Y9rHRbCACIgEDY26PKA%3D%3D',
    'd_ticket': '81d2a88c5088a8f6d26ef761bf0c3a3208c87',
    'multi_sids': '664563206062128%3A5fa112ce6e6788cc43b5bed48e79560f',
    'odin_tt': 'fc6e2b7be6955d6f17b6eab8bca7fd27051ef6dfcfa99ca9e80edf18c8a147d6cd10ecdab98f366c9aeb1b17732c0bdf3f629a1382189dbff68d2224c80bef7209601443e14d9a1f8a96e672c0b63b26',
    'passport_assist_user': 'Ck-Tnt-NZ36mM9Z_fkr6fWtLiboU5MiHN9NAXm569QyHsXUjlS-pRwJdzWn3R_XYmq6Z0esGWCSxfobRMkh86X0jnRp4gy3QzLp02u9RrH4KGkoKPAAAAAAAAAAAAABQdnVMHhTbvyEy29OBC-NCmO-N75dQVt1to1hctUPqodIJ2cCRWjaSYV7SMgKixaENHxD5sJIOGImv1lQgASIBA3r5bCw%3D',
    'n_mh': '9-mIeuD4wZnlYrrOvfzG3MuT6aQmCUtmr8FxV8Kl8xY',
    'sid_guard': '5fa112ce6e6788cc43b5bed48e79560f%7C1779690558%7C5184000%7CFri%2C+24-Jul-2026+06%3A29%3A18+GMT',
    'uid_tt': 'f97b64175106d1efcbcf9365deb941d6',
    'uid_tt_ss': 'f97b64175106d1efcbcf9365deb941d6',
    'sid_tt': '5fa112ce6e6788cc43b5bed48e79560f',
    'sessionid': '5fa112ce6e6788cc43b5bed48e79560f',
    'sessionid_ss': '5fa112ce6e6788cc43b5bed48e79560f',
    'session_tlb_tag': 'sttt%7C3%7CX6ESzm5niMxDtb7UjnlWD__________IPDQacL4qObLAbQRhtJSx1vm-XFwVx4cyeT9UHC2Smkg%3D',
    'is_staff_user': 'false',
    'has_biz_token': 'false',
    'store-region': 'cn-hb',
    'store-region-src': 'uid',
}

headers = {
    # 'cookie': 'passport_csrf_token=85c3938f602b416d6c615017b4e3aa84; passport_csrf_token_default=85c3938f602b416d6c615017b4e3aa84; install_id=7643646863656601137; ttreq=1$6e9a17e0c65cdaa7f92c74d91feed016d24bfd2b; passport_mfa_token=CjYECb%2FnxzSooq2WxkynVSfo%2Fesluj6TPkWjeDSPcg2Pm9kMTRTm%2FRIna6mUS8%2B6YfpL%2F4WrwXsaSgo8AAAAAAAAAAAAAFB2AgHioBUxv06ZbHdyCYHHRAp4P2%2BI68NDzb24NA4WYxDxgGLPWpBFMTEu3S4g%2FkZgENOxkg4Y9rHRbCACIgEDY26PKA%3D%3D; d_ticket=81d2a88c5088a8f6d26ef761bf0c3a3208c87; multi_sids=664563206062128%3A5fa112ce6e6788cc43b5bed48e79560f; odin_tt=fc6e2b7be6955d6f17b6eab8bca7fd27051ef6dfcfa99ca9e80edf18c8a147d6cd10ecdab98f366c9aeb1b17732c0bdf3f629a1382189dbff68d2224c80bef7209601443e14d9a1f8a96e672c0b63b26; passport_assist_user=Ck-Tnt-NZ36mM9Z_fkr6fWtLiboU5MiHN9NAXm569QyHsXUjlS-pRwJdzWn3R_XYmq6Z0esGWCSxfobRMkh86X0jnRp4gy3QzLp02u9RrH4KGkoKPAAAAAAAAAAAAABQdnVMHhTbvyEy29OBC-NCmO-N75dQVt1to1hctUPqodIJ2cCRWjaSYV7SMgKixaENHxD5sJIOGImv1lQgASIBA3r5bCw%3D; n_mh=9-mIeuD4wZnlYrrOvfzG3MuT6aQmCUtmr8FxV8Kl8xY; sid_guard=5fa112ce6e6788cc43b5bed48e79560f%7C1779690558%7C5184000%7CFri%2C+24-Jul-2026+06%3A29%3A18+GMT; uid_tt=f97b64175106d1efcbcf9365deb941d6; uid_tt_ss=f97b64175106d1efcbcf9365deb941d6; sid_tt=5fa112ce6e6788cc43b5bed48e79560f; sessionid=5fa112ce6e6788cc43b5bed48e79560f; sessionid_ss=5fa112ce6e6788cc43b5bed48e79560f; session_tlb_tag=sttt%7C3%7CX6ESzm5niMxDtb7UjnlWD__________IPDQacL4qObLAbQRhtJSx1vm-XFwVx4cyeT9UHC2Smkg%3D; is_staff_user=false; has_biz_token=false; store-region=cn-hb; store-region-src=uid',
    'x-tt-request-tag': 't=0;n=0;s=-1;p=0',
    'x-tt-dt': 'AAAWXAHI7CDO34TAVFR55JQ65TQC56R3FOL5KXD2XTHDFJ7QUV2YUCH5O6KJNEKSGVIMMGPNLDZLMGZ2LHR2LHVIWT36MRTLYSRVZDYOPVQN623QFDJE4HJR77PVC',
    'activity_now_client': '1779691365111',
    'x-ss-req-ticket': '1779691364694',
    'x-bd-client-key': '0425a5a99f5697ef8008efc71a84a531d35b348be06df724d510e3e0b9e5a4d984609486196db2930052c33d23c14e2f7ff21463cb983c77898fe100b34a3cd8',
    'x-bd-kmsv': '1',
    'bd-ticket-guard-display-os-version': 'TP1A.220624.014.G780GXXSFEYC1',
    'bd-ticket-guard-version': '3',
    'bd-ticket-guard-ree-public-key': 'BIxpO34uzYpGHhvnox8BCZP9bt4X0yJ0/MFPfvC6jIpFLPyWCZQhx4f3bmrU8lcRu7CSNx6mMjVK6EDyBdzIdeY=',
    'x-tt-passport-mfa-token': 'CjYECb/nxzSooq2WxkynVSfo/esluj6TPkWjeDSPcg2Pm9kMTRTm/RIna6mUS8+6YfpL/4WrwXsaSgo8AAAAAAAAAAAAAFB2AgHioBUxv06ZbHdyCYHHRAp4P2+I68NDzb24NA4WYxDxgGLPWpBFMTEu3S4g/kZgENOxkg4Y9rHRbCACIgEDY26PKA==',
    'x-tt-token-supplement': '01cb61032a3a4088e1f5f24a26cbba293e2fb9aa0f0ac0d810083d325e294759575e0fb1ca54631921a1e1fd918bb509a370f31396d50443c3ecf2a0f93f1501022',
    'passport-sdk-settings': 'device_transfer_s_0,device_transfer_ab_2',
    'token-tlb-tag': 'sttt|19|kJrCRTl11hGWTmVxyxpBt__________9QegGZnQMIZG91OGh24ZT3CbEzOCeuMdlJVj8aIQA23k=',
    'bd-ticket-guard-client-data': 'eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc3OTY5MTM2NCwidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoidHMuMS4yMzUzODZiMDM3YmUyOTY4NTZiMDNiY2Q4NzJjNTM1NTNjM2ZiZjYwNjgwNGRmY2RjNDhjNmFhNjhmZGQyOGQyYzRmYmU4N2QyMzE5Y2YwNTMxODYyNGNlZGExNDkxMWNhNDA2ZGVkYmViZWRkYjJlMzBmY2U4ZDRmYTAyNTc1ZCIsInJlcV9zaWduIjoiIiwicmVxX3NpZ25fcmVlIjoiQnpSbGd1NUN0ZUswTEdtbFhsVVhLTVVaR0tMMkRWWDZZa01QYWpmQVQrST0ifQ==',
    'sdk-version': '2',
    'session-tlb-tag': 'sttt|3|X6ESzm5niMxDtb7UjnlWD__________IPDQacL4qObLAbQRhtJSx1vm-XFwVx4cyeT9UHC2Smkg=',
    'bd-ticket-guard-iteration-version': '3',
    'bd-ticket-guard-client-cert': 'cHViLkJJT2VybHhodG15TWk0dVBua3YrbjJ4T01acURnMjlUQ1EvQU9ocFlkaXlEdmw2bFFrMitXSE51VFcxYkdkUTFNTHZzN0hFV09NTElaVWhLOWlRbGpFcz0=',
    'bd-ticket-guard-static-sign': 'MEUCIQD4/dOQ1W3cHx4MiOYfPcVh9McbVOATh1H/U6ZK3M7fYwIgcwgABibtPgAI2H1v8+nJ+IjmmSdponAlNm+SkbjpvOc=',
    'bd-ticket-guard-static-ts-sign': 'ts.1.adef0942fee2806cb24c08c03606974030b285da53acb571253efec4c5e52127c4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d',
    'x-tt-token': '005fa112ce6e6788cc43b5bed48e79560f00c003e6c5db2121d8334784055ba954535d2357e5c6d792f147aeb6079617fc0a573fef21f6299f01bf1c30373af72addccc6521ce6ee5fb39f1018fd0f7f21913910fc0ff24ee14be18282b160b881173--0a490a20b37d01bdd789d2bd8eb6599fb81371d3363f90d68f97fe1dbaec94f45f2a937f12202f48e0a0f23d757defefc05dee53c58f2ac164c7c11b34b1a12c1733b6c9591518f6b4d309-3.0.2',
    'bd-ticket-guard-key-sign': 'a171df7f5a77b7e2499b9da1c78bc986c48cdee0fa9146bd6b8d2929d0c9b29fc4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d',
    'bd-ticket-guard-sec-ts': '#W1WmZo3EkZmaNInCRlIWcTUR5HKuM8OSMZaQ8e5FZRg24+vfZQbIslV0GSqS',
    'passport-sdk-version': '60571',
    'x-vc-bdturing-sdk-version': '4.1.3.cn',
    'content-type': 'application/json; charset=UTF-8',
    'x-ss-stub': '90BDB00A6AA805EAFF8367B171081248',
    'x-bd-content-encoding': 'zstd',
    # 'content-length': '201',
    'x-tt-store-region': 'cn-hb',
    'x-tt-store-region-src': 'uid',
    'x-tt-ttnet-origin-host': 'api5-normal-m-zjg.amemv.com',
    'x-ss-dp': '1128',
    'x-tt-trace-id': '01-5ddf23040da0961404845a78bd140468-5ddf23040da09614-00',
    'com.ss.android.ugc.aweme/380900 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion': 'e3d16265 2026-05-11 QuicVersion:afeca321 2026-04-27)',
    # 'accept-encoding': 'gzip, deflate, br',
    'X-Perseus': 'RCRRRmmn6LCMaamzsQa1/rV9kMNwyvNt/pCwPIrI76dia8mi3aIW8gogv5ENYt81QwMVyh8YFPYHoqpkJRz6BiWbR5DypLYinhIeeM+OWF1fIDoZc35BnjJJO0hIJ0lV+rIEdTERGe/0mu9ztpcNBP3df/8Eri7S1FBWniufWz9PK8FiI8L8kjtVgr+GkDm6UrEDCggxvAABCHn6EcVOHbTApezeo8h4QBDWa0LZKure+pi0ENKvVDFBchPKDRaHcDHBQ0V7emCVdaEeYHmfnElVWUObZX2H4cHokGpBFmcWQvfBVBlL1hTdhjeMIkZo4HRMT5q0P/nmWruMSNQsTnS8rJ+UImqrwutuIr4K6j7r+g3rpp/OvssYoPHyfk2MjY7hTsWUHRrGQ6EIxsT3Qlq2e05UaKn7EFy5OmnxzdZrhdClKpCR4s1BnYjaSnWf0QAbjWK74NtVkmwnQLs13+j1IhnE4V5c1AbrIieMk9Fmsa+qscyc3zH26PPiLfQx+hYG90DRQWPxbE2dyjdItbVAh7sx8u5zGGPPh4UgiLwhGaakvEvC2guF3qy0/NOuUc7BR627QfV82Z+1J0B20INriIAVT7K6d62hSebe0x3a5fEdTngkZYcNKnHNKWpuAOOkhfyWD+aCpZVJQuPBndJIAaDEvOBPPONZvx4o9kiuwNdf7g8TLH5bHLgxBOmf3l3cnOvJARqBeTlUAYdeVCCcKz8LNuodXX5pakKX3GQ5xeUGoqls9ZLEYn+PuigIOuQH3nNSBHCJI0fjS6o8XSbN+8/8VzgzFDTbPra8tUQxMxbaJuFYGZQGkVKMOiEzr29wp5paxD9Pv/4oOQtsubXA/fFuzUlYtzo4Vi5UeY1yz/x5Kv9bmjPz6iBtvCX9BkeaQMkqKb09f+6=',
    'X-Medusa': 'Y+8Tag91OEAmdLz75SURAKbZt5QiQAAN+viuILnKQFEbziDUkzWue4s1APMKGK8XZ/roWgkLvd77HNcZyngltPOyeZzNMJ7+gqu958CyQPMXEGQkOKsnTImN3FW0+6h/IQWN6KGXRu5e5DwOpRofNHZ29bw9nHAacD2/vaJZPZKm+odDv3u1WmfEPEeajzdNsMBvbPyFNY2Z+WgU3vRxlXBS0K3PpAEbwj8rTICsCuPk16kGDxgjF92l9LwteA5iTXi/W2R6nWL8sXMFhFgdDLw5FSgPrM3vQqvOziSXfW6OhnAbivx+bt5+TKryLwlmAyDOpZ2FtguQc47BOWGAU8ij3WrGE22VBowPKs36R3IT9qu1amUWWwJv8iJeAk0aEPzwiByNh8Q7YPuQQmPw1XFqShGi/z8e9gllIWCx//5/sf//fzB/',
    'X-Argus': 'ZO8Tag==',
    'X-Gorgon': '8404008800017e7028517f6d34d0b9179fbe7c2aae4627d7888b',
    'X-Helios': 'jywPL/OQQDwhaTi5eW+N7QnNCht+ry2EF78/Zol90mhSZYVs',
    'X-Ladon': 'MahM/Q==',
    'X-Khronos': '1779691364',
}

json_data = {
    'client_info': {
        'message_type': 'normal',
        'nearline_info_list': [
            {
                'timestamp': 1779691364686,
                'interval': 300001,
                'info_map': {
                    'session_id': 'e41c58bf-2552-4b99-8893-015430dee159#0',
                },
            },
        ],
        'extra': {
            'daily_launch_rpt_cnt': '11',
            'cold_launch_rpt_cnt': '4',
            'launch_rpt_cnt': '4',
            'timestamp': '1779691364686',
        },
    },
}

response = requests.post(
    'https://aggr5-normal-s7.amemv.com/aweme/v1/efficiency_nearline_info/?iid=7643646863656601137&device_id=2825063062062503&ac=wifi&channel=gray_38900200&aid=1128&app_name=aweme&version_code=380900&version_name=38.9.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=380900&resolution=1080*2267&dpi=480&update_version_code=38900200&_rticket=1779691364693&package=com.ss.android.ugc.aweme&first_launch_timestamp=1779545849&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1779691364&cdid=fe8d0af2-e6bb-4ec4-a25b-3ab1bddbbf79',
    cookies=cookies,
    headers=headers,
    json=json_data,
)

# Note: json_data will not be serialized by requests
# exactly as it was in the original request.
#data = '{"client_info":{"message_type":"normal","nearline_info_list":[{"timestamp":1779691364686,"interval":300001,"info_map":{"session_id":"e41c58bf-2552-4b99-8893-015430dee159#0"}}],"extra":{"daily_launch_rpt_cnt":"11","cold_launch_rpt_cnt":"4","launch_rpt_cnt":"4","timestamp":"1779691364686"}}}'
#response = requests.post(
#    'https://aggr5-normal-s7.amemv.com/aweme/v1/efficiency_nearline_info/?iid=7643646863656601137&device_id=2825063062062503&ac=wifi&channel=gray_38900200&aid=1128&app_name=aweme&version_code=380900&version_name=38.9.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=380900&resolution=1080*2267&dpi=480&update_version_code=38900200&_rticket=1779691364693&package=com.ss.android.ugc.aweme&first_launch_timestamp=1779545849&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1779691364&cdid=fe8d0af2-e6bb-4ec4-a25b-3ab1bddbbf79',
#    cookies=cookies,
#    headers=headers,
#    data=data,
#)
print(response.text)