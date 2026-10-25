import requests

cookies = {
    'passport_csrf_token': 'dd48b0183960d3004d0e818880b12afb',
    'passport_csrf_token_default': 'dd48b0183960d3004d0e818880b12afb',
    'passport_mfa_token': 'CjZxhsgB2EpdCzTQpp6MwJYJ7rk6zwZaEIxPYK4INdU%2FdcJ4nARJr1oCAyRflkUkTqijJKsU5ukaSgo8AAAAAAAAAAAAAFCUL%2FRILeJhWorT8RXizY%2FOuakiJ0jlOvmKtaPzuEEJJU16oNnGVdopcOzBlb4ydYrKELeFlQ4Y9rHRbCACIgEDXOw38w%3D%3D',
    'd_ticket': 'b5e0ed12fe7d6129b3399997ff1a66af08c87',
    'multi_sids': '664563206062128%3Aaae4c3e4b06417605a1ff40e55558611',
    'passport_assist_user': 'Ck_yapevMSrIICSBh8Y8gBdiS0at5OqcmkOmPBAHhz_08hIrp7G6HURPM7ZaqSFKpk6hh8auYqQ0EPazgJL55CrXTeG8A3OWE12vPE8sQLWAGkoKPAAAAAAAAAAAAABQlPTCxJ8-4mq-kMhvMKInwPli199deXbbkYpLCM6ZKQHbC7cNKanvIiSAfQEosBQPbRD_hZUOGImv1lQgASIBA5WJxx0%3D',
    'n_mh': '9-mIeuD4wZnlYrrOvfzG3MuT6aQmCUtmr8FxV8Kl8xY',
    'uid_tt': '7b6e6daa481baba608d187db24c380eb',
    'uid_tt_ss': '7b6e6daa481baba608d187db24c380eb',
    'sid_tt': 'aae4c3e4b06417605a1ff40e55558611',
    'sessionid': 'aae4c3e4b06417605a1ff40e55558611',
    'sessionid_ss': 'aae4c3e4b06417605a1ff40e55558611',
    'is_staff_user': 'false',
    'has_biz_token': 'false',
    'store-region': 'cn-hb',
    'store-region-src': 'uid',
    'ticket_guard_has_set_public_key': '1',
    'odin_tt': 'da1dd24bd469ab51ff5907b44e3cebc601dcdee1e92d33c18ee03985414aff7e835bbca2ef527be25a789fae2e4d2232b16cfbaaa287d4024af6894408370e55b470a447d69b3e7de6862335b8dd75f9',
    'install_id': '7657511015009437233',
    'ttreq': '1$410a9708864cdef38dbf9bed122e459637aab0dd',
    'sid_guard': 'aae4c3e4b06417605a1ff40e55558611%7C1782903266%7C4591163%7CSun%2C+23-Aug-2026+14%3A13%3A49+GMT',
    'session_tlb_tag': 'sttt%7C10%7CquTD5LBkF2BaH_QOVVWGEf________-qK5k8JteYXQM4B4ZZjce451_VIKWH7SfSgaEsOtRzEok%3D',
}

headers = {
    # 'cookie': 'passport_csrf_token=dd48b0183960d3004d0e818880b12afb; passport_csrf_token_default=dd48b0183960d3004d0e818880b12afb; passport_mfa_token=CjZxhsgB2EpdCzTQpp6MwJYJ7rk6zwZaEIxPYK4INdU%2FdcJ4nARJr1oCAyRflkUkTqijJKsU5ukaSgo8AAAAAAAAAAAAAFCUL%2FRILeJhWorT8RXizY%2FOuakiJ0jlOvmKtaPzuEEJJU16oNnGVdopcOzBlb4ydYrKELeFlQ4Y9rHRbCACIgEDXOw38w%3D%3D; d_ticket=b5e0ed12fe7d6129b3399997ff1a66af08c87; multi_sids=664563206062128%3Aaae4c3e4b06417605a1ff40e55558611; passport_assist_user=Ck_yapevMSrIICSBh8Y8gBdiS0at5OqcmkOmPBAHhz_08hIrp7G6HURPM7ZaqSFKpk6hh8auYqQ0EPazgJL55CrXTeG8A3OWE12vPE8sQLWAGkoKPAAAAAAAAAAAAABQlPTCxJ8-4mq-kMhvMKInwPli199deXbbkYpLCM6ZKQHbC7cNKanvIiSAfQEosBQPbRD_hZUOGImv1lQgASIBA5WJxx0%3D; n_mh=9-mIeuD4wZnlYrrOvfzG3MuT6aQmCUtmr8FxV8Kl8xY; uid_tt=7b6e6daa481baba608d187db24c380eb; uid_tt_ss=7b6e6daa481baba608d187db24c380eb; sid_tt=aae4c3e4b06417605a1ff40e55558611; sessionid=aae4c3e4b06417605a1ff40e55558611; sessionid_ss=aae4c3e4b06417605a1ff40e55558611; is_staff_user=false; has_biz_token=false; store-region=cn-hb; store-region-src=uid; ticket_guard_has_set_public_key=1; odin_tt=da1dd24bd469ab51ff5907b44e3cebc601dcdee1e92d33c18ee03985414aff7e835bbca2ef527be25a789fae2e4d2232b16cfbaaa287d4024af6894408370e55b470a447d69b3e7de6862335b8dd75f9; install_id=7657511015009437233; ttreq=1$410a9708864cdef38dbf9bed122e459637aab0dd; sid_guard=aae4c3e4b06417605a1ff40e55558611%7C1782903266%7C4591163%7CSun%2C+23-Aug-2026+14%3A13%3A49+GMT; session_tlb_tag=sttt%7C10%7CquTD5LBkF2BaH_QOVVWGEf________-qK5k8JteYXQM4B4ZZjce451_VIKWH7SfSgaEsOtRzEok%3D',
    'x-tt-request-tag': 't=0;n=0;s=0;p=0;mp=0',
    'x-tt-dt': 'AAAURYO636FBMAMWMDYOCORFWIGDVR7EXKSFLYP5A2RYEDV524F7I3OFCDRDKSQBBAARE3E5M6VFUJMZ6TKHSC4FKRQTUWVEAMSWN5UBZ4CCA7NEJVAMNPK42Z4FS',
    'activity_now_client': '1783223402965',
    'x-ss-req-ticket': '1783223402158',
    'x-bd-client-key': '56d683e624f571a6ba2252fcdcb0e640714fa9f14b7eaad32a789eed6547bb5e84609486196db2930052c33d23c14e2f7ff21463cb983c77898fe100b34a3cd8',
    'x-bd-kmsv': '1',
    'sdk-version': '2',
    'session-tlb-tag': 'sttt|10|quTD5LBkF2BaH_QOVVWGEf________-qK5k8JteYXQM4B4ZZjce451_VIKWH7SfSgaEsOtRzEok=',
    'x-tt-passport-mfa-token': 'CjZxhsgB2EpdCzTQpp6MwJYJ7rk6zwZaEIxPYK4INdU/dcJ4nARJr1oCAyRflkUkTqijJKsU5ukaSgo8AAAAAAAAAAAAAFCUL/RILeJhWorT8RXizY/OuakiJ0jlOvmKtaPzuEEJJU16oNnGVdopcOzBlb4ydYrKELeFlQ4Y9rHRbCACIgEDXOw38w==',
    'x-tt-token': '00aae4c3e4b06417605a1ff40e5555861102628715ff34fadd4badf339cd9a59a9f683ede870255e9086588a04a1228f23834424f02ff6865dd4d56edd24aab1770ca9cfe91092887851cf3b6689e8533b07cc13c3ad1b1da0b41111d99a994e44e60--0a490a202a91c40dfe5e18eb304ca58de9c822871603ea50b464610f2e255874d31121de12200310ec0f35790f369e592d16e0ce8db7cafed717f08a323a35aba5a9ec52794418f6b4d309-3.0.2',
    'bd-ticket-guard-key-sign': '91ff89418621a554251d806b25ceebb21a17326fa133b771892215eec086825dc4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d',
    'x-tt-token-supplement': '03bb61032a3a4088e1f5f24a26cbba293e291cb23b6237a55d28e2a0936f7c1318afa644765ffbd8f99b4cbfe392106c23a6979f9b3e0ef6f3cf6c38da54502a746',
    'passport-sdk-settings': 'device_transfer_s_0,device_transfer_ab_0',
    'passport-sdk-version': '60589',
    'token-tlb-tag': 'sttt|2|6_92wTx5xJrDEFuTbsVs7wAAAAAAAAAAUTGEGxU0_pj1Ly57cH0GlFitdwt8TtCJ_rzB0yhGzwQ=',
    'x-vc-bdturing-sdk-version': '4.1.3.cn',
    'content-type': 'application/json; charset=UTF-8',
    'x-ss-stub': 'D87E65DBA99A8C7D0DC9FBA1DC745781',
    'x-bd-content-encoding': 'zstd',
    # 'content-length': '718',
    'x-tt-store-region': 'cn-hb',
    'x-tt-store-region-src': 'uid',
    'x-ss-dp': '1128',
    'x-tt-trace-id': '00-3065c0870da0961404845a7f6ad10468-3065c0870da09614-01',
    'com.ss.android.ugc.aweme/390401 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion': '58056684 2026-06-09 QuicVersion:afeca321 2026-04-27)',
    # 'accept-encoding': 'gzip, deflate, br',
    'X-Perseus': '7R777Pvxs80OIvEm/zQxLQ7cSyRfV/bIToZhX7So+kjuHRVBST6JG68Xz2yKyS4lFjGPh55XmsXnkVRJTV1yutVip+cG3PMngxiUHGTH2k+QX9OK4YW5faSPsP9VPBwny0bacLjzbDc47G6sMoRtAPl4RfJ3gYTGUZvQ+2HxL05gGvfV5ZnMeoejeuZjOU4bmJa0fLWJ/AZJwUU/Q5M2nk9ObMHjW1ykQ1Mk1AbtvnWxpNoKvllSraERDYvlcGc7W5bM7gP9WIL4jbjglGG4KZrHCuewsObocT+2iCNBafLlGPGQCx2rVmns1TQI1pHb4YeZkfmPYf5ppvY0zZ8sdrVDorh9ZHPhDUODH/KKlFQDrVvWtZCEAbKwAEFg9/0aXEFWAXOV0KHLAq76OOEJaCN+ToF/215RYCHYmAlpf8SNwX/gisJdmKX1SOJgn8m1qVFdt9BomH2noLsyxSKEjgDX3b0xBZOV0nzr5DQuPz5f2EsGMoi82yWJkJZXHArME/kdNHX3qVMPt1aNyNatvQyW1SKy4n+QWFCOSigfRg4ZtG1LFfS0oVzHEIv8tlUU3O/Ocy0OLLKbQtjTK/U1K3YXhd/yTKaXn7+gtujYMEcD5lZFrI6VuoHuIB73Gar8kenRVaP8IDWSUNPUU4lU3xN2vaZA53SY7VAxbMeBsZQLKy9XbOoJIPjW3Y8Tv2IYpsLZitzZXvQ2xLI9pagExygT3ojAECD/glRYWeeSy6qvNjCa59OBlJbEDsWALKoYECGB5hnyBg3SAhiFEdWbI5zulG7QxzdFWb7Y27sJ1sBC0oE/bOTJximwM2sI/NNEZPFqIZzqC8FN4KUuNOsXHG9DsvPc+8zB+R==',
    'X-Medusa': 'bdRJagFOYkAoT+b76x5LAKji7ZT90AANJga5CsxhIfyiDjLOnLWjdsBLAeocmHbsI0dRNs6x+ac+up+vRHrR0neSCamA74INoUANXrX+unJMUOdfSuRGnQuPJmnz22W2qhonfvNyO0hvx/7fH/d4fAKI9N1CB3wAY4d7pdnj8AFigvTPYi9jS15UVbSkMYRVjFAoCUKDwoA4U9ndq5PF8J4rEkTqPFFU6oQnO1AvgSVCgZpEJegTOiOmkwJUJjVw/LHowncE1maqCE9GieKQmhxZpdzJD6k+BcVMIlcIuxGskSl8cFPBsAuxjBXinu3fKCHAqTaD+O+awzpIlPoWZhtMDgbBdJThbJSlEFcSFeDYb+p8WIovlZ3LzidfNyqpP0g6321yfE5AbsNcyS4gC5r9WhPthWrmSg2FNW36qfo/Wf/6P1n/uBs=',
    'X-Argus': 'atRJag==',
    'X-Gorgon': '840480d5000059e62d2b560a5071983587f06210fac2e45ffed9',
    'X-Helios': 'nOv7ZPJ3TPKtadAIdmCI5Qd4s4LDtDmIjoERefWW/JZvj5Ys',
    'X-Ladon': 'VlXE9A==',
    'X-Khronos': '1783223402',
}

json_data = {
    'component_v2': {
        'domain_data_hash': {
            'homepage': 'fe74c3f0bdd34848bf90501d7da4a6c7',
            'feed': 'dd80676eddbc9994a78cbdd96eacf786',
            'pop_view': '5a6ee62a2dc480122c94bae781829546',
            'banner': '5122c4500235882a4c4189dffb32a4b7',
            'profile': 'd7d2cb913178485dceec8f9f00c3f1d2',
            'sidebar': '9bc7423bd345328a44f1340cf9790948',
        },
    },
    'combine_config': {
        'data_hash': 'a57de9030926fa01dd1f3122072b6e6e',
    },
    'sidebar': {
        'reason': 'cold_launch',
        'im_plus_refactor': 1,
        'data_hash': 'eb96132b4cb131f9d4ab0589f4a58e9a',
    },
    'hp_config': {
        'data_hash': '4023f75509ee64dbe0313ec331dcdec9',
    },
    'home_tab': {
        'edit_timestamp': 0,
        'is_edited_tabs': False,
        'is_edited_bottom_tabs': False,
        'tabs': [
            {
                'sub_channels': [
                    {
                        'tab_id': 'homepage_mediumvideo',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_hangout',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_pad_hot',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_tablive',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_groupon',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_nearby',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_follow',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_mall',
                        'is_show': True,
                    },
                    {
                        'sub_channels': [
                            {
                                'tab_id': 'homepage_hot',
                                'is_show': True,
                            },
                        ],
                        'tab_id': 'homepage_hot_container',
                        'is_show': True,
                    },
                ],
                'tab_id': 'homepage_home',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_familiar',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_publish',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_notification',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_profile',
                'is_show': True,
            },
        ],
        'showing_tabs': [
            {
                'sub_channels': [
                    {
                        'tab_id': 'homepage_mediumvideo',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_hangout',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_pad_hot',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_tablive',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_groupon',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_nearby',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_follow',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_mall',
                        'is_show': True,
                    },
                    {
                        'sub_channels': [
                            {
                                'tab_id': 'homepage_hot',
                                'is_show': True,
                            },
                        ],
                        'tab_id': 'homepage_hot_container',
                        'is_show': True,
                    },
                ],
                'tab_id': 'homepage_home',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_familiar',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_publish',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_notification',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_profile',
                'is_show': True,
            },
        ],
        'user_tabs': [
            {
                'sub_channels': [
                    {
                        'tab_id': 'homepage_mediumvideo',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_hangout',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_pad_hot',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_tablive',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_groupon',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_nearby',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_follow',
                        'is_show': True,
                    },
                    {
                        'tab_id': 'homepage_mall',
                        'is_show': True,
                    },
                    {
                        'sub_channels': [
                            {
                                'tab_id': 'homepage_hot',
                                'is_show': True,
                            },
                        ],
                        'tab_id': 'homepage_hot_container',
                        'is_show': True,
                    },
                ],
                'tab_id': 'homepage_home',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_familiar',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_publish',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_notification',
                'is_show': True,
            },
            {
                'tab_id': 'homepage_profile',
                'is_show': True,
            },
        ],
        'edit_pre_tabs': [],
        'edit_types': [],
        'im_plus_refactor': 1,
        'reason': 'cold_launch',
        'req_interval': '0',
        'trace_info': '{"log_id":"20260624221351A352CA61CBA4153E3E8B","time":1782310431471,"no_need_check":false}',
        'data_hash': '88b9fb55c3078401798d3035a12bc59f',
        'lg_hit_video_tab_reversal_ab': 0,
    },
}

response = requests.post(
    'https://api5-normal-m-zjg.amemv.com/aweme/homepage/combine/?scene=cold_launch&interface_version=v2&optimize_link_enable=1&is_click_agree_privacy=false&sec_uid=MS4wLjABAAAAF629Jklod09-NTjMNRUAI-s2z2fLwc_uTnrLfaRkRz8&klink_egdi=AAJs4G9FIPSU9HqtwblsX4gng2fUrvfqSt1qGRzBU5tHKMXrCuoRlGHl&iid=7657511015009437233&device_id=2825063062062503&channel=huawei_1128_64&aid=1128&app_name=aweme&version_code=390400&version_name=39.4.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=390401&resolution=1080*2267&dpi=480&update_version_code=39409900&_rticket=1783223402152&package=com.ss.android.ugc.aweme&first_launch_timestamp=1782309229&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1783223402&cdid=a1815d65-1699-407a-bd2d-b310bfa29b99',
    cookies=cookies,
    headers=headers,
    json=json_data,
)

# Note: json_data will not be serialized by requests
# exactly as it was in the original request.
#data = '{"component_v2":{"domain_data_hash":{"homepage":"fe74c3f0bdd34848bf90501d7da4a6c7","feed":"dd80676eddbc9994a78cbdd96eacf786","pop_view":"5a6ee62a2dc480122c94bae781829546","banner":"5122c4500235882a4c4189dffb32a4b7","profile":"d7d2cb913178485dceec8f9f00c3f1d2","sidebar":"9bc7423bd345328a44f1340cf9790948"}},"combine_config":{"data_hash":"a57de9030926fa01dd1f3122072b6e6e"},"sidebar":{"reason":"cold_launch","im_plus_refactor":1,"data_hash":"eb96132b4cb131f9d4ab0589f4a58e9a"},"hp_config":{"data_hash":"4023f75509ee64dbe0313ec331dcdec9"},"home_tab":{"edit_timestamp":0,"is_edited_tabs":false,"is_edited_bottom_tabs":false,"tabs":[{"sub_channels":[{"tab_id":"homepage_mediumvideo","is_show":true},{"tab_id":"homepage_hangout","is_show":true},{"tab_id":"homepage_pad_hot","is_show":true},{"tab_id":"homepage_tablive","is_show":true},{"tab_id":"homepage_groupon","is_show":true},{"tab_id":"homepage_nearby","is_show":true},{"tab_id":"homepage_follow","is_show":true},{"tab_id":"homepage_mall","is_show":true},{"sub_channels":[{"tab_id":"homepage_hot","is_show":true}],"tab_id":"homepage_hot_container","is_show":true}],"tab_id":"homepage_home","is_show":true},{"tab_id":"homepage_familiar","is_show":true},{"tab_id":"homepage_publish","is_show":true},{"tab_id":"homepage_notification","is_show":true},{"tab_id":"homepage_profile","is_show":true}],"showing_tabs":[{"sub_channels":[{"tab_id":"homepage_mediumvideo","is_show":true},{"tab_id":"homepage_hangout","is_show":true},{"tab_id":"homepage_pad_hot","is_show":true},{"tab_id":"homepage_tablive","is_show":true},{"tab_id":"homepage_groupon","is_show":true},{"tab_id":"homepage_nearby","is_show":true},{"tab_id":"homepage_follow","is_show":true},{"tab_id":"homepage_mall","is_show":true},{"sub_channels":[{"tab_id":"homepage_hot","is_show":true}],"tab_id":"homepage_hot_container","is_show":true}],"tab_id":"homepage_home","is_show":true},{"tab_id":"homepage_familiar","is_show":true},{"tab_id":"homepage_publish","is_show":true},{"tab_id":"homepage_notification","is_show":true},{"tab_id":"homepage_profile","is_show":true}],"user_tabs":[{"sub_channels":[{"tab_id":"homepage_mediumvideo","is_show":true},{"tab_id":"homepage_hangout","is_show":true},{"tab_id":"homepage_pad_hot","is_show":true},{"tab_id":"homepage_tablive","is_show":true},{"tab_id":"homepage_groupon","is_show":true},{"tab_id":"homepage_nearby","is_show":true},{"tab_id":"homepage_follow","is_show":true},{"tab_id":"homepage_mall","is_show":true},{"sub_channels":[{"tab_id":"homepage_hot","is_show":true}],"tab_id":"homepage_hot_container","is_show":true}],"tab_id":"homepage_home","is_show":true},{"tab_id":"homepage_familiar","is_show":true},{"tab_id":"homepage_publish","is_show":true},{"tab_id":"homepage_notification","is_show":true},{"tab_id":"homepage_profile","is_show":true}],"edit_pre_tabs":[],"edit_types":[],"im_plus_refactor":1,"reason":"cold_launch","req_interval":"0","trace_info":"{\\"log_id\\":\\"20260624221351A352CA61CBA4153E3E8B\\",\\"time\\":1782310431471,\\"no_need_check\\":false}","data_hash":"88b9fb55c3078401798d3035a12bc59f","lg_hit_video_tab_reversal_ab":0}}'
#response = requests.post(
#    'https://api5-normal-m-zjg.amemv.com/aweme/homepage/combine/?scene=cold_launch&interface_version=v2&optimize_link_enable=1&is_click_agree_privacy=false&sec_uid=MS4wLjABAAAAF629Jklod09-NTjMNRUAI-s2z2fLwc_uTnrLfaRkRz8&klink_egdi=AAJs4G9FIPSU9HqtwblsX4gng2fUrvfqSt1qGRzBU5tHKMXrCuoRlGHl&iid=7657511015009437233&device_id=2825063062062503&channel=huawei_1128_64&aid=1128&app_name=aweme&version_code=390400&version_name=39.4.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=390401&resolution=1080*2267&dpi=480&update_version_code=39409900&_rticket=1783223402152&package=com.ss.android.ugc.aweme&first_launch_timestamp=1782309229&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1783223402&cdid=a1815d65-1699-407a-bd2d-b310bfa29b99',
#    cookies=cookies,
#    headers=headers,
#    data=data,
#)

print(response.text)
print(response)