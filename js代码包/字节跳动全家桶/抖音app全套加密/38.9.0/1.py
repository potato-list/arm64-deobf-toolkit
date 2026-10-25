import requests

cookies = {
    'passport_csrf_token': '7a5415f4e9a5e90aaf6e48489bcb4169',
    'passport_csrf_token_default': '7a5415f4e9a5e90aaf6e48489bcb4169',
    'store-region': 'cn-gd',
    'store-region-src': 'did',
    'install_id': '7643646863656601137',
    'ttreq': '1$6e9a17e0c65cdaa7f92c74d91feed016d24bfd2b',
    'odin_tt': '0fa2712f57b30c77c779cfecf81d9da3095e363358e2232626caa6053133a05cfa8e2b0fc1fdfa94a1384ac31ac78deb793a9142ef0a195cc16230fcbda8bfc4dc222904c7e11db679e17e19bd6b0a66',
}

headers = {
    # 'cookie': 'passport_csrf_token=7a5415f4e9a5e90aaf6e48489bcb4169; passport_csrf_token_default=7a5415f4e9a5e90aaf6e48489bcb4169; store-region=cn-gd; store-region-src=did; install_id=7643646863656601137; ttreq=1$6e9a17e0c65cdaa7f92c74d91feed016d24bfd2b; odin_tt=0fa2712f57b30c77c779cfecf81d9da3095e363358e2232626caa6053133a05cfa8e2b0fc1fdfa94a1384ac31ac78deb793a9142ef0a195cc16230fcbda8bfc4dc222904c7e11db679e17e19bd6b0a66',
    'x-tt-request-tag': 't=0;n=0;s=0;p=0',
    'x-tt-dt': 'AAA6NJ7PGBN473DE5RAPK2FKVQKS37LTPHWDS3RTGODSDQRWNZ6CFTJSNGN2YHMZ2GJU3VGGDCENIVKJYB4UA4MWA5MFA3YOTLP4CRDT66ZS3P4DUPUMQ2DQ3Q4KPXHUFKWRRGZR4DC3A5IJHLJ32KI',
    'activity_now_client': '1779700265128',
    'sdk-version': '2',
    'bd-ticket-guard-client-cert': 'cHViLkJIRTJwblNqb0VIL3kvR1AvelZhdHhTYUdKSmVpOXhiai9EdVp2bEtzdElqZ2h2RHU3YVIyVHZJMW9zTzU1aUsrN3BHRnRvUm9zRmhFaDVBUklwdVlyUT0=',
    'bd-ticket-guard-static-sign': 'MEUCIQCvI243bf8UntPWE12f8TJHuwQEOr04u2Owrt65WqVWjAIgNRuN21ijRNaIp/2l7SdpOe6i4h6GOfWDQR2bnd+qr0c=',
    'bd-ticket-guard-sec-ts': '#fH4r+kaUCbqXxAZIqs9jPjakjCIvH59z2ne04LfhNLvGQBiE1wKXMt0SNjUa',
    'passport-sdk-settings': 'device_transfer_s_0,device_transfer_ab_0',
    'passport-sdk-version': '60571',
    'x-vc-bdturing-sdk-version': '4.1.3.cn',
    'content-type': 'application/json',
    'x-ss-stub': 'FFF28C5440120B441FE75C33F85D99CB',
    'x-bd-content-encoding': 'zstd',
    # 'content-length': '2632',
    'x-tt-ttnet-origin-host': 'api5-normal-m-zjg.amemv.com',
    'x-ss-dp': '1128',
    'x-tt-trace-id': '01-5e66f16e0da0961404845a7e3d550468-5e66f16e0da09614-00',
    'com.ss.android.ugc.aweme/380900 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion': 'e3d16265 2026-05-11 QuicVersion:afeca321 2026-04-27)',
    # 'accept-encoding': 'gzip, deflate, br',
    'X-Perseus': 'RCRRRVDx6VeMlFXV/Y9KPitG+FCzqLdhWqOQ29JAsZt4l46vonP6KTj4dTtbNNDfugI1Ar6xBOV11j168UP8sU53FACZIK13BD2ej+moPWHP3VzdVi80WMsH4xVgcy7Qdm1y1031XNVpkW2nf3EfIeLKHUzRx09DgO+GW5ctbA1G7QM0tSJ7bWxXoxL6fn3h/Vr/YyymHrC+qYi/gWUmTKDGpypS8ZWbbjisA359rw1S3aPoIXuydTyF6A+D/Pnzvx9m1PsCk77bxY6uL9vpPas6M6rN953k7UkccIKAVwVlhp0zqtQjEnv+vJ7+qfcdhFHbWD5Q1ugd8xJDrua98kz7egm3sdBwJkb1VigKecyOwyjubTA4lY3u9522InxR26yf8ucpFHzpNVC/KkGyUeYjipCiNuitmHuxALfZlM4dSdrvY/C66ntAtwi/neYZQ56C1cKw31FaALXPOKnVlZ9WtSak6PCDN8s6g+l/AlBKriQfzTvredSyTYe9Y0Jfm4C9OWqKrGMnxGU+mh+5NVsefOoDQ/UICrfqxFjyhB6cMugu/fdlujPdJEuaC99ZOGodI+uHPqwbxtDp/dJpuaVb65nq+p3xyLOlEYRUjKLQgqJ+Wr9HISGezPxMhg24F4+ZC50JoozWcbJan1R0VcCDiorsQ66z0ulb2cKGjYmkYhA4hKqSLNAk4EiIH2+MXZoY80qSy3hqp3lalwQFGOXo05aYg9sFrIuRI/UVrHw0TPn8n77keZgw0JJtTwpEqZS3+JXNeUYVDJLhalu34V2/y2E0xwl7R1Uig0zoO30372oXyN9S21sCqmHS+uK53Hr0WaZb7YBdULkMozdqjiv6PbD2oI0pBcLJPCvys9h2EFzdyqrKHniK',
    'X-Medusa': 'LxIUakOIP0Bqibv7qdgWAOoksJT7JwANbLCWzvExSRMACfeNNLVXcqw5AYsWmLCtxxVteieSk8RKyXOWLsZX9WXzDzHJhzZH5FGsI0aDCDITWuQav1ecoJ+CnZYK5ZewjblU94BT9+RHIlksqkMy6htIshInMcosN3kD6+8mSCt+tpYvC8XLcUCk89ISwFtYzltkuZvTDF2p5nvSjhBg6yrvk+/qlEU/aYBa//yiDYC5mmK/fDJe3XQR1cJPZTQheT6hYFCoQJG9AEZiTlZEi8+Zz0ZCAAiFJMwzDZmm8mRFrJodJPSAq5ysBz+l0NfkeCEy5bxZ45W5zEtSoPXJaJIIHA4o2v/9v+H//b7hSFQ=',
    'X-Argus': 'KBIUag==',
    'X-Gorgon': '840420910001fac3b30336b2db2a2f34a30f29b80f1094690dac',
    'X-Helios': 'hKmkUfYyxkor/xiyw/pLGk5gg+PR006EbAO7+4WWcGYQwFfU',
    'X-Ladon': '5ws79w==',
    'X-Khronos': '1779700264',
}

json_data = {
    'deployments': {},
    'local': {
        '5fb33cde3ebff01c8433ddc22aac0816': {
            'etag_template': {
                'available_meta_id': 7534629320363343881,
                'hash_version': '',
            },
            'ecom_sku_pannel_template': {
                'available_meta_id': 7642267153793597478,
                'hash_version': '',
            },
            'webcast_native_resource_douyin': {
                'available_meta_id': 485467713,
                'hash_version': '',
            },
            'bcm_config': {
                'available_meta_id': 7623324657009066010,
                'hash_version': '',
            },
            'fe_lynx_cashdesk_dynamic': {
                'available_meta_id': 7642366935836950566,
                'hash_version': '',
            },
            'ecommerce_order_detail_aweme': {
                'available_meta_id': 7641485120561479718,
                'hash_version': '',
            },
            'bcm_check': {
                'available_meta_id': 7597980504255692851,
                'hash_version': '',
            },
            'ecom_cart_card_template': {
                'available_meta_id': 7642189331251183662,
                'hash_version': '',
            },
            'ecommerce_market_ug_channel': {
                'available_meta_id': 7639237070216511539,
                'hash_version': '',
            },
            'ecommerce_subsidy_douyin': {
                'available_meta_id': 7629339489185431602,
                'hash_version': '',
            },
            'live_im_push_compress_zstd_dict': {
                'available_meta_id': 7505987315643187226,
                'hash_version': '',
            },
            'ecom_buynow_card_template': {
                'available_meta_id': 7642267108201496585,
                'hash_version': '',
            },
        },
        '37913fa91838dc5ccb399f24439d11c0': {
            'pia_loki_material_h5_manifest': {
                'available_meta_id': 7643655157535834158,
                'hash_version': '',
            },
            'life_live_assistant': {
                'available_meta_id': 7640003747359359014,
                'hash_version': '',
            },
            'life_crowdsourcing_motivation': {
                'available_meta_id': 7595502011286552602,
                'hash_version': '',
            },
        },
        '2373bbcf94c1b893dad48961d0a2d086': {
            'fe_lynx_main_search_transfer_commodity_v2': {
                'available_meta_id': 7642546062116323379,
                'hash_version': '',
            },
            'roma_schema_config_v2': {
                'available_meta_id': 7643668889133432858,
                'hash_version': '',
            },
            'morphling_activity': {
                'available_meta_id': 7642262536582152230,
                'hash_version': '',
            },
            'ad_unity_lynx': {
                'available_meta_id': 7540555215917809705,
                'hash_version': '',
            },
            'morphling_life': {
                'available_meta_id': 7643721519851454515,
                'hash_version': '',
            },
            'sfw_strategies': {
                'available_meta_id': 7549080947811942440,
                'hash_version': '',
            },
            'fe_lynx_main_search_card': {
                'available_meta_id': 516139485,
                'hash_version': '',
            },
            'pns_ruler': {
                'available_meta_id': 7552844069903269938,
                'hash_version': '',
            },
            'morphling_medical': {
                'available_meta_id': 7633688256080642098,
                'hash_version': '',
            },
            'fe_ad_aweme_search': {
                'available_meta_id': 7642229934219345929,
                'hash_version': '',
            },
            'gecko_hybrid_prefetch_config': {
                'available_meta_id': 474904252,
                'hash_version': '',
            },
            'morphling_high': {
                'available_meta_id': 7643708608991051786,
                'hash_version': '',
            },
            'morphling_ecom_v1': {
                'available_meta_id': 7643656410386939950,
                'hash_version': '',
            },
            'fe_lynx_main_resource': {
                'available_meta_id': 7641108582334840883,
                'hash_version': '',
            },
            'morphling_normal': {
                'available_meta_id': 7643709492072333362,
                'hash_version': '',
            },
            'aweme_poi_lynx_poi_detail_cell': {
                'available_meta_id': 7642195019817943091,
                'hash_version': '',
            },
            'search_web_optimization_novel': {
                'available_meta_id': 7535079708266856474,
                'hash_version': '',
            },
            'fe_lynx_playlet_bar': {
                'available_meta_id': 7516382645404565539,
                'hash_version': '',
            },
            'morphling_edu': {
                'available_meta_id': 7642224472165990450,
                'hash_version': '',
            },
            'fe_lynx_yellow_bar': {
                'available_meta_id': 448627346,
                'hash_version': '',
            },
            'fe_lynx_main_v2_high': {
                'available_meta_id': 7529790207118278708,
                'hash_version': '',
            },
            'tabbar_background_images': {
                'available_meta_id': 7543828039759560754,
                'hash_version': '',
            },
            'search_web_optimization_common': {
                'available_meta_id': 7478951307902976019,
                'hash_version': '',
            },
            'fe_lynx_main_v2_normal': {
                'available_meta_id': 7637040395347558438,
                'hash_version': '',
            },
            'ad_lynx_feed_button': {
                'available_meta_id': 7629242604516818970,
                'hash_version': '',
            },
            'fe_lynx_main_search_card_v2': {
                'available_meta_id': 516139481,
                'hash_version': '',
            },
            'morphling_ecom_marketing_high': {
                'available_meta_id': 7642223553210744841,
                'hash_version': '',
            },
            'roma_schema_config': {
                'available_meta_id': 7643669025305673779,
                'hash_version': '',
            },
            'fe_lynx_main_search_card_v1': {
                'available_meta_id': 516139486,
                'hash_version': '',
            },
            'morphling_hotspot': {
                'available_meta_id': 7642609572263313446,
                'hash_version': '',
            },
            'fe_lynx_main_search_transfer_v2': {
                'available_meta_id': 7643728848588193830,
                'hash_version': '',
            },
            'ad-search-brand-v2': {
                'available_meta_id': 7642223953863376906,
                'hash_version': '',
            },
        },
        '6ab2d53193ebc9581a793d930d60a7e3': {
            'life_marketing_industry_access_dito_cards': {
                'available_meta_id': 7629204483062415386,
                'hash_version': '',
            },
        },
    },
    'auth': {
        'random': '1779700264',
        'sign': '273d9b03498f863faa364f0d0c2b8408',
    },
    'common': {
        'app_id': 1128,
        'app_version': '38.9.0',
        'device_id': '2825063062062503',
        'device_model': 'SM-G780G',
        'os_version': '33',
        'platform': 'ANDROID',
        'sdk_env': 'ONLINE',
        'sdk_version': '5.4.2.2-bugfix',
    },
    'custom': {
        'cd5438d4740ea556f5051898ee32fe39': {
            'business_version': '38.9.0',
        },
        '4b23d2f9cfcf36f3fca6d5e78f3b7f98': {
            'business_version': '38.9.0',
        },
        'c44290b03bbed4667c65bfd9f38d5b6c': {
            'business_version': '38.9.0',
        },
        'cb39c3118caac9283f496b7789ec2be4': {
            'business_version': '38.9.0',
        },
        '37913fa91838dc5ccb399f24439d11c0': {
            'business_version': '38.9.0',
        },
        '9e2428abb7ab4f51d21b87e69d485141': {
            'business_version': '38.9.0',
        },
        '4ab312f7094810afa84659d3dc6cf0fe': {
            'business_version': '38.9.0',
        },
        'd1bdd63e84e24442ce489a6b015ec925': {
            'business_version': '38.9.0',
        },
        '5732db7721bbec6f51a3dde6714837a2': {
            'business_version': '38.9.0',
            'lucky_sdk_version': '8.89.0',
            'lucky_app_id': '1128',
            'is_build_32': '0',
        },
        'e97672c63a30502c38cbb1825cb0b410': {
            'business_version': '38.9.0',
        },
        '7f35ba5e229e7adad9f9181311bf2d22': {
            'business_version': '38.9.0',
        },
        '6e5ea4687a1ae236f7677bed242a0bdd': {
            'business_version': '10.4.0',
        },
        '5f9b53de0fe2c2204e38dad97cd75bf6': {
            'business_version': '38.9.0',
        },
        '9fa4d79a4d7f0bdd91840b3a9fef3225': {
            'business_version': '38.9.0',
        },
        '11f41d655db1c7dd83e5c59c5122ca5e': {
            'business_version': '4.3.0',
        },
        '5194cf52a842a932b45e2da53553c014': {
            'business_version': '38.9.0',
        },
        '6ab2d53193ebc9581a793d930d60a7e3': {
            'business_version': '38.9.0',
        },
        'e1fd62accaf5f17fd911f0d0c9b9cfed': {
            'business_version': '38.9.0',
        },
        'd8feacce0eae150c8140e5c435ccbbda': {
            'business_version': '38.9.0',
        },
        '491404b69300c14a41ed45abda53bdd9': {
            'business_version': '38.9.0',
        },
        '5fb33cde3ebff01c8433ddc22aac0816': {
            'business_version': '38.9.0',
        },
        '8a0ee82df6a1920586bd051e978e9a6f': {
            'business_version': '38.9.0',
        },
        '2373bbcf94c1b893dad48961d0a2d086': {
            'business_version': '38.9.0',
        },
        '569b2926bf66d0d3b1d1b2014406e80b': {
            'business_version': '38.9.0',
        },
        'f8fad550a9d458ffac846dc5d6f2151a': {
            'business_version': '38.9.0',
        },
        '64bdb1f77217dba033ded35032b4a60c': {
            'business_version': '38.9.0',
        },
        'a631f961d63a20c50b08b35916af51c3': {
            'business_version': '38.9.0',
        },
        '3833ce7618cdcf6cfab56ec66c3e0bce': {
            'business_version': '38.9.0',
        },
        '07e1c41529457d672e15bb336ce7dbde': {
            'business_version': '38.9.0',
        },
        '17a48564684763017123883363cbd387': {
            'business_version': '38.9.0',
        },
        'b1280020d644faa959393e87db0e3740': {
            'business_version': '38.9.0',
        },
        '2240075df776751327a0f078f51a39e6': {
            'business_version': '38.9.0',
        },
        '44ba76a3d552a688f4ba51e9a5c6f17d': {
            'business_version': '38.9.0',
        },
        '1de58f02169bef5abeb85e5bc7294239': {
            'business_version': '38.9.0',
        },
        'd7d217b992c716256f2ef0a7fadfb73f': {
            'business_version': '38.9.0',
        },
        '4b3b54b83ea38ab421bd2ad868917d9d': {
            'business_version': '38.9.0',
        },
        '4ae8418fbdf2fcc16079fed2fe43d848': {
            'business_version': '38.9.0',
        },
        '2e00ab79b254b2f09ca94ea913ac333c': {
            'business_version': '38.9.0',
        },
        '05d8b4b1c89608061107a9a135fdff9a': {
            'business_version': '38.9.0',
        },
        '3694b5882f2a91c694ef018988fe713f': {
            'business_version': '38.9.0',
        },
        'c6310b2deefbde2ee90b75a8d08a58f1': {
            'business_version': '38.9.0',
        },
        'd2178a711ca3a1966794ddfe5246f320': {
            'business_version': '38.9.0',
        },
        'd232c45c76efd1601acd851990af3683': {
            'business_version': '38.9.0',
        },
        'e70b6ee36e8460d8d70640be5c3f6cdc': {
            'business_version': '38.9.0',
        },
        '33da512c64616e681002b9f3cd27e3ee': {
            'business_version': '38.9.0',
        },
        '5a7fbd59a5def381d34b2666ea7d2455': {
            'business_version': '38.9.0',
        },
        'bcdd42d938cedc2f1ecff19aa408854b': {
            'business_version': '38.9.0',
        },
        '5c7ee26b59edea148ed605d013fd23bb': {
            'business_version': '38.9.0',
        },
        'ddbf1ed8ac706066a27f42ca4aa198d3': {
            'business_version': '38.9.0',
        },
        '1f6c1e80c37bd65f1e769c3987660853': {
            'business_version': '38.9.0',
        },
        '7f1bcc65f5982d90add0bc3a3f73eda6': {
            'business_version': '38.9.0',
        },
        'e7f93aba36d7d196c56dac8d081eff66': {
            'business_version': '38.9.0',
        },
        'efe4f9e0f8680bf2fc3e41f0d11f0db4': {
            'business_version': '38.9.0',
        },
        'c0493580c3e3829043cb33227b6e2d80': {
            'business_version': '8.0.7',
        },
        '597b1f285953f5dd41f171cc6f782c26': {
            'business_version': '38.9.0',
        },
        'f0422741984b436c95f7d24f92f34a97': {
            'business_version': '38.9.0',
        },
        '78f5724a79af085362ee795964410533': {
            'business_version': '38.9.0',
        },
    },
    'req_info': {
        'is_retry': False,
        'req_type': 'QUEUE',
        'sync_task_id': 0,
        'business_tag': 'gecko_backup',
    },
}

response = requests.post(
    'https://aggr5-normal-s7.amemv.com/gkx/api/resource/v7/coldstart?iid=7643646863656601137&device_id=2825063062062503&ac=wifi&channel=gray_38900200&aid=1128&app_name=aweme&version_code=380900&version_name=38.9.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=380900&resolution=1080*2267&dpi=480&update_version_code=38900200&_rticket=1779700264886&package=com.ss.android.ugc.aweme&first_launch_timestamp=1779700100&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1779700264&cdid=a28bc609-aa08-4579-9e4b-4ecb7ba2f336',
    cookies=cookies,
    headers=headers,
    json=json_data,
)

# Note: json_data will not be serialized by requests
# exactly as it was in the original request.
#data = '{"deployments":{},"local":{"5fb33cde3ebff01c8433ddc22aac0816":{"etag_template":{"available_meta_id":7534629320363343881,"hash_version":""},"ecom_sku_pannel_template":{"available_meta_id":7642267153793597478,"hash_version":""},"webcast_native_resource_douyin":{"available_meta_id":485467713,"hash_version":""},"bcm_config":{"available_meta_id":7623324657009066010,"hash_version":""},"fe_lynx_cashdesk_dynamic":{"available_meta_id":7642366935836950566,"hash_version":""},"ecommerce_order_detail_aweme":{"available_meta_id":7641485120561479718,"hash_version":""},"bcm_check":{"available_meta_id":7597980504255692851,"hash_version":""},"ecom_cart_card_template":{"available_meta_id":7642189331251183662,"hash_version":""},"ecommerce_market_ug_channel":{"available_meta_id":7639237070216511539,"hash_version":""},"ecommerce_subsidy_douyin":{"available_meta_id":7629339489185431602,"hash_version":""},"live_im_push_compress_zstd_dict":{"available_meta_id":7505987315643187226,"hash_version":""},"ecom_buynow_card_template":{"available_meta_id":7642267108201496585,"hash_version":""}},"37913fa91838dc5ccb399f24439d11c0":{"pia_loki_material_h5_manifest":{"available_meta_id":7643655157535834158,"hash_version":""},"life_live_assistant":{"available_meta_id":7640003747359359014,"hash_version":""},"life_crowdsourcing_motivation":{"available_meta_id":7595502011286552602,"hash_version":""}},"2373bbcf94c1b893dad48961d0a2d086":{"fe_lynx_main_search_transfer_commodity_v2":{"available_meta_id":7642546062116323379,"hash_version":""},"roma_schema_config_v2":{"available_meta_id":7643668889133432858,"hash_version":""},"morphling_activity":{"available_meta_id":7642262536582152230,"hash_version":""},"ad_unity_lynx":{"available_meta_id":7540555215917809705,"hash_version":""},"morphling_life":{"available_meta_id":7643721519851454515,"hash_version":""},"sfw_strategies":{"available_meta_id":7549080947811942440,"hash_version":""},"fe_lynx_main_search_card":{"available_meta_id":516139485,"hash_version":""},"pns_ruler":{"available_meta_id":7552844069903269938,"hash_version":""},"morphling_medical":{"available_meta_id":7633688256080642098,"hash_version":""},"fe_ad_aweme_search":{"available_meta_id":7642229934219345929,"hash_version":""},"gecko_hybrid_prefetch_config":{"available_meta_id":474904252,"hash_version":""},"morphling_high":{"available_meta_id":7643708608991051786,"hash_version":""},"morphling_ecom_v1":{"available_meta_id":7643656410386939950,"hash_version":""},"fe_lynx_main_resource":{"available_meta_id":7641108582334840883,"hash_version":""},"morphling_normal":{"available_meta_id":7643709492072333362,"hash_version":""},"aweme_poi_lynx_poi_detail_cell":{"available_meta_id":7642195019817943091,"hash_version":""},"search_web_optimization_novel":{"available_meta_id":7535079708266856474,"hash_version":""},"fe_lynx_playlet_bar":{"available_meta_id":7516382645404565539,"hash_version":""},"morphling_edu":{"available_meta_id":7642224472165990450,"hash_version":""},"fe_lynx_yellow_bar":{"available_meta_id":448627346,"hash_version":""},"fe_lynx_main_v2_high":{"available_meta_id":7529790207118278708,"hash_version":""},"tabbar_background_images":{"available_meta_id":7543828039759560754,"hash_version":""},"search_web_optimization_common":{"available_meta_id":7478951307902976019,"hash_version":""},"fe_lynx_main_v2_normal":{"available_meta_id":7637040395347558438,"hash_version":""},"ad_lynx_feed_button":{"available_meta_id":7629242604516818970,"hash_version":""},"fe_lynx_main_search_card_v2":{"available_meta_id":516139481,"hash_version":""},"morphling_ecom_marketing_high":{"available_meta_id":7642223553210744841,"hash_version":""},"roma_schema_config":{"available_meta_id":7643669025305673779,"hash_version":""},"fe_lynx_main_search_card_v1":{"available_meta_id":516139486,"hash_version":""},"morphling_hotspot":{"available_meta_id":7642609572263313446,"hash_version":""},"fe_lynx_main_search_transfer_v2":{"available_meta_id":7643728848588193830,"hash_version":""},"ad-search-brand-v2":{"available_meta_id":7642223953863376906,"hash_version":""}},"6ab2d53193ebc9581a793d930d60a7e3":{"life_marketing_industry_access_dito_cards":{"available_meta_id":7629204483062415386,"hash_version":""}}},"auth":{"random":"1779700264","sign":"273d9b03498f863faa364f0d0c2b8408"},"common":{"app_id":1128,"app_version":"38.9.0","device_id":"2825063062062503","device_model":"SM-G780G","os_version":"33","platform":"ANDROID","sdk_env":"ONLINE","sdk_version":"5.4.2.2-bugfix"},"custom":{"cd5438d4740ea556f5051898ee32fe39":{"business_version":"38.9.0"},"4b23d2f9cfcf36f3fca6d5e78f3b7f98":{"business_version":"38.9.0"},"c44290b03bbed4667c65bfd9f38d5b6c":{"business_version":"38.9.0"},"cb39c3118caac9283f496b7789ec2be4":{"business_version":"38.9.0"},"37913fa91838dc5ccb399f24439d11c0":{"business_version":"38.9.0"},"9e2428abb7ab4f51d21b87e69d485141":{"business_version":"38.9.0"},"4ab312f7094810afa84659d3dc6cf0fe":{"business_version":"38.9.0"},"d1bdd63e84e24442ce489a6b015ec925":{"business_version":"38.9.0"},"5732db7721bbec6f51a3dde6714837a2":{"business_version":"38.9.0","lucky_sdk_version":"8.89.0","lucky_app_id":"1128","is_build_32":"0"},"e97672c63a30502c38cbb1825cb0b410":{"business_version":"38.9.0"},"7f35ba5e229e7adad9f9181311bf2d22":{"business_version":"38.9.0"},"6e5ea4687a1ae236f7677bed242a0bdd":{"business_version":"10.4.0"},"5f9b53de0fe2c2204e38dad97cd75bf6":{"business_version":"38.9.0"},"9fa4d79a4d7f0bdd91840b3a9fef3225":{"business_version":"38.9.0"},"11f41d655db1c7dd83e5c59c5122ca5e":{"business_version":"4.3.0"},"5194cf52a842a932b45e2da53553c014":{"business_version":"38.9.0"},"6ab2d53193ebc9581a793d930d60a7e3":{"business_version":"38.9.0"},"e1fd62accaf5f17fd911f0d0c9b9cfed":{"business_version":"38.9.0"},"d8feacce0eae150c8140e5c435ccbbda":{"business_version":"38.9.0"},"491404b69300c14a41ed45abda53bdd9":{"business_version":"38.9.0"},"5fb33cde3ebff01c8433ddc22aac0816":{"business_version":"38.9.0"},"8a0ee82df6a1920586bd051e978e9a6f":{"business_version":"38.9.0"},"2373bbcf94c1b893dad48961d0a2d086":{"business_version":"38.9.0"},"569b2926bf66d0d3b1d1b2014406e80b":{"business_version":"38.9.0"},"f8fad550a9d458ffac846dc5d6f2151a":{"business_version":"38.9.0"},"64bdb1f77217dba033ded35032b4a60c":{"business_version":"38.9.0"},"a631f961d63a20c50b08b35916af51c3":{"business_version":"38.9.0"},"3833ce7618cdcf6cfab56ec66c3e0bce":{"business_version":"38.9.0"},"07e1c41529457d672e15bb336ce7dbde":{"business_version":"38.9.0"},"17a48564684763017123883363cbd387":{"business_version":"38.9.0"},"b1280020d644faa959393e87db0e3740":{"business_version":"38.9.0"},"2240075df776751327a0f078f51a39e6":{"business_version":"38.9.0"},"44ba76a3d552a688f4ba51e9a5c6f17d":{"business_version":"38.9.0"},"1de58f02169bef5abeb85e5bc7294239":{"business_version":"38.9.0"},"d7d217b992c716256f2ef0a7fadfb73f":{"business_version":"38.9.0"},"4b3b54b83ea38ab421bd2ad868917d9d":{"business_version":"38.9.0"},"4ae8418fbdf2fcc16079fed2fe43d848":{"business_version":"38.9.0"},"2e00ab79b254b2f09ca94ea913ac333c":{"business_version":"38.9.0"},"05d8b4b1c89608061107a9a135fdff9a":{"business_version":"38.9.0"},"3694b5882f2a91c694ef018988fe713f":{"business_version":"38.9.0"},"c6310b2deefbde2ee90b75a8d08a58f1":{"business_version":"38.9.0"},"d2178a711ca3a1966794ddfe5246f320":{"business_version":"38.9.0"},"d232c45c76efd1601acd851990af3683":{"business_version":"38.9.0"},"e70b6ee36e8460d8d70640be5c3f6cdc":{"business_version":"38.9.0"},"33da512c64616e681002b9f3cd27e3ee":{"business_version":"38.9.0"},"5a7fbd59a5def381d34b2666ea7d2455":{"business_version":"38.9.0"},"bcdd42d938cedc2f1ecff19aa408854b":{"business_version":"38.9.0"},"5c7ee26b59edea148ed605d013fd23bb":{"business_version":"38.9.0"},"ddbf1ed8ac706066a27f42ca4aa198d3":{"business_version":"38.9.0"},"1f6c1e80c37bd65f1e769c3987660853":{"business_version":"38.9.0"},"7f1bcc65f5982d90add0bc3a3f73eda6":{"business_version":"38.9.0"},"e7f93aba36d7d196c56dac8d081eff66":{"business_version":"38.9.0"},"efe4f9e0f8680bf2fc3e41f0d11f0db4":{"business_version":"38.9.0"},"c0493580c3e3829043cb33227b6e2d80":{"business_version":"8.0.7"},"597b1f285953f5dd41f171cc6f782c26":{"business_version":"38.9.0"},"f0422741984b436c95f7d24f92f34a97":{"business_version":"38.9.0"},"78f5724a79af085362ee795964410533":{"business_version":"38.9.0"}},"req_info":{"is_retry":false,"req_type":"QUEUE","sync_task_id":0,"business_tag":"gecko_backup"}}'
#response = requests.post(
#    'https://aggr5-normal-s7.amemv.com/gkx/api/resource/v7/coldstart?iid=7643646863656601137&device_id=2825063062062503&ac=wifi&channel=gray_38900200&aid=1128&app_name=aweme&version_code=380900&version_name=38.9.0&device_platform=android&os=android&ssmix=a&device_type=SM-G780G&device_brand=samsung&language=zh&os_api=33&os_version=13&manifest_version_code=380900&resolution=1080*2267&dpi=480&update_version_code=38900200&_rticket=1779700264886&package=com.ss.android.ugc.aweme&first_launch_timestamp=1779700100&last_deeplink_update_version_code=0&cpu_support64=true&host_abi=arm64-v8a&is_guest_mode=0&app_type=normal&minor_status=0&appTheme=light&is_preinstall=0&need_personal_recommend=1&is_android_pad=0&is_android_fold=0&ts=1779700264&cdid=a28bc609-aa08-4579-9e4b-4ecb7ba2f336',
#    cookies=cookies,
#    headers=headers,
#    data=data,
#)
print(response.text)