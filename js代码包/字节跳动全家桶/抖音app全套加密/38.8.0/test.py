import requests
import json


headers = {
    "x-tt-request-tag": "t=0;n=0;s=0;p=0",
    "x-tt-dt": "AAAZCORQDQPWP6PKUU47CTXCGWVYIXPUPTKVILOPMPRE426EB7CNXWKGWEG27V2T4AFC466JYHFFBURBRFNOCZLGQJ67HQNZG3ATJNURUVVXGS2ZL3MULOZJV6W4OZJQH4DHODYLQLXC36CHPRBIYSA",
    "activity_now_client": "1779853487859",
    "bd-ticket-guard-display-os-version": "TP1A.220624.014.G780GXXSFEYC1",
    "bd-ticket-guard-version": "3",
    "bd-ticket-guard-ree-public-key": "BNlKWhXOHsTxZmkc6iPdMDdQLIVoTjh3wmLVoURBToUKG6/cHMclg/dvMOAipBDYhN1KixVY05OBcai3x1YwrAM=",
    "x-tt-passport-mfa-token": "CjboDq+iGg2sikwIN1AonIx70IW9VPWYs3fLTSdX9GvLS1jDcsB3m5tbngHqVpC+K8Rjn2j87EcaSgo8AAAAAAAAAAAAAFB3zm9lHYKPXZVS+sH3HmQcc+XbzZDCAIbbjdc3s/xlm4mci4GOQ9LUQij2xLFmnwHNEJS8kg4Y9rHRbCACIgED/Dh1Ng==",
    "passport-sdk-settings": "device_transfer_s_0,device_transfer_ab_0",
    "token-tlb-tag": "sttt|6|LsEeq4MTVtu2CoESeK0TuP_________wq1QgcrILD8LQ-H-QCryQHcnIQf1KzOgGP6wx7k9gsJQ=",
    "bd-ticket-guard-client-data": "eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc3OTg1MzQ4NywidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoiIiwicmVxX3NpZ24iOiIiLCJyZXFfc2lnbl9yZWUiOiJNRU1DSHdaWlVyOEZ0b2hFU043UC94YW94QjBLcXJtZVNHOGxrMHFNSjlWK0hoSUNJQ3pCTlJLdVIwU2l3enVQRFBPN3NwOEl4RjdZNnNrRW5zWW84Vjd6cWhMRyJ9",
    "sdk-version": "2",
    "session-tlb-tag": "sttt|2|AdpgdM7FH_-0-MJzrNZCef_________2bBGaPf6dw9dyaPuzoRrYGJz-B-LDSprAClxWyzoV_aI=",
    "bd-ticket-guard-iteration-version": "2",
    "bd-ticket-guard-client-cert": "cHViLkJBTXo2ZlY0ODZ0ZGtCbjUxT3VEZzlHckV4aFFQdlY5dTdIMXkyU2tOTlhwYzdpcUxiTjhIa3FGZjRHSGtqVS9pM3oycXl3RkZSZWt3dVErWEdPSm9ZWT0=",
    "bd-ticket-guard-static-sign": "MEQCIH8OsOMOzCvhfbkOYa6nnt9UkwiYLjzdHy1OxPNEfG92AiAjGJdDh3G8GeWI0oCQD3snjs/EPvem8zzwzYSjrfGQcQ==",
    "x-tt-token": "0001da6074cec51fffb4f8c273acd6427905a9c2c034af9eefd4f3fc2134862b77377da39b88d2d7bbb10a2ab0e62ed62406a76768945f202bc10010ee2ea2aeb3a41db6297b18db455c301456ffe93c1406509842617bcc6e29149df7be07e289645--0a490a2043498dd4b51a4783565eb7344af691bfb6e039ea14c921ada0cbfeb9daae30b91220d19089cfad932f9f07fa102a80eb76a2c06b1d838cfb5fff5cff1d8334514da918f6b4d309-3.0.2",
    "bd-ticket-guard-sec-ts": "#B/r4mF+wJ+e2YxjBGe/2WzgQLU/+ZhHJlbpxufNJ72uplSo+KgR/BFSy1YGq",
    "passport-sdk-version": "60570",
    "x-vc-bdturing-sdk-version": "4.1.2.cn",
    "content-type": "application/json",
    "x-ss-stub": "B6ECF968EAC6CB4B769B36764FB9A452",
    # "x-bd-content-encoding": "zstd",
    "content-length": "3413",
    "x-tt-ttnet-origin-host": "api5-normal-m-zjg.amemv.com",
    "x-ss-dp": "1128",
    "x-tt-trace-id": "01-6788efe40da0961404845a7d1a420468-6788efe40da09614-00",
    "user-agent": "",
    "com.ss.android.ugc.aweme/380801 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion": "48a1986e 2026-04-20 QuicVersion:e59b5c10 2026-02-05)",
    # "accept-encoding": "gzip, deflate, br",
    # "X-Perseus": "eaeeewlE1aJkKnE7rSmgUl1BWll85rxezHs1IcSq8ISya+IYwWxT6tTyypKuXY/Q3AtEGYT4rGus9htwWZoXoiAAa9vHFkLxg/pynASkuQOu33L5jYENND2DyMd3K2pwk2tBQjLDcHF4z4Buzsc1sDTIIIn5Tgh5iyd36jHS+qgNgMnh5/rL0QmZxLOjFRbI51GFrnnBxebaDJ0tORxsl18v9JYbqv//k9xbOwPSAo5AThWoiFDXmzy1l+yjpRMlbyAgD/JeB9I4bq2QBMcms86VLfrzVKLJe/eoTubcbKBBjMMnsctHLzFdPJO5CCEfeBwJnWhwiYGaVhAim/OYSaKEy+oDFnku8JO9YKzK80OnROexrvXiYSi16HGgnMXEIQj4TgCQomqa/PC6RMnoWVYUPVxgwR8iviNycIlTqlVLOEIyhic5JMURRkAZn+ZEGHrwSjT8QrkXakxruL01rmgAJ6ifZCO+dM+7f6HzERe+2oGCb8kUOsMwVpAnVVt5I8z8Is3YSiEpXhJkcqdtmSD7Vap5LlemCwqElzqmYPVfGEb4PK3AX6i6IHLjo+Vgg+TOiLyZHYBhLJ5DROcCXNxpM7zfV4uTmJr8RSYM9jJLIFoJiabSLJYKMMXeeVUgh6uR8Qenra8FSB41pE0+H3ja6X7jj1K1rkVd7t/xlHVwp0QT30YRl6zE92RjXrphiXd7lhM0Ox7lK2J4MIGoYIhg98LtwyQ9ktD/45McFQefm0J1QMiKAMjqGvvN/G3AFXMLPgZddyWqxOYWX9u8W2Mr1DUWZ4VZCOp4zzX31cs3FVMmLAqd3TjII8XQGnJ8Nz/psqUw1ZIYTChWRxmu+gm8acPy25Kt6uJ38s==",
    # "X-Medusa": "qGgWasTyPUDt87n7LqIUAG1espTJLwANe/RLtp33OcIh4DXIVTVWaBYDAUEQmLYJ5H4c2jlLvCLapRoZnohzzbskN5PzORdXaUL1rpQ+4MlMHaDngG9/cD1zpmbBR/BPZUrhFVUjTEDRscp/Ve8hkpyy8rCRCG7otpVgCFUerOS9bsrXwm8iLUqPp6dDm7UJ9cq6mpodCn6avqPGkVOVLCrnF3ScFv5ZK364wKMyuzzhBwM0aJgi9+Vb6vE2je+auHOxaQZrE/IvaBYt+mmaEdrXEXRnVNNNRKk8BzjSWTay6P3LigUoKAuutHeAaUrBJSBLFSHW3apvMS9TuHfAZFVQnY30WRAITwX/+U8F//nWKg==",
    # "X-Argus": "r2gWag==",
    # "X-Gorgon": "8404807600008d7fe2e2dd6c74c895011f78fd2edce8f7c8a14b",
    # "X-Helios": "fxbeJ4aWwDGeFwpxCIPyGzOtJJhvImfsp7npIqoLLDSobI6e",
    # "X-Ladon": "r0sotQ==",
    # "X-Khronos": "1779853487"
}
cookies = {
    "odin_tt": "4002af9fda3669d5e301c22278e22b4c7516733f6bae04223ac0b1bedccc9d5f57a45345d34895837c2bfcf0af0d9797c496c3d1463206906a1a1b9ebcb6f9f788ede2c18f590a97b7dfbb72d2493982",
    "store-region": "cn-gd",
    "store-region-src": "did",
    "passport_csrf_token": "7ed3e9dc75a8430e253297b6e66e50be",
    "passport_csrf_token_default": "7ed3e9dc75a8430e253297b6e66e50be",
    "install_id": "2134570039314312",
    "ttreq": "1$e756119859cfdc54886acd40cb9ae4b25705adf8"
}
url = "https://aggr5-normal-s7.amemv.com/gkx/api/resource/v7/coldstart"
params = {
    "iid": "2134570039314312",
    "device_id": "2825063062062503",
    "ac": "wifi",
    "channel": "huawei_1128_64",
    "aid": "1128",
    "app_name": "aweme",
    "version_code": "380800",
    "version_name": "38.8.0",
    "device_platform": "android",
    "os": "android",
    "ssmix": "a",
    "device_type": "SM-G780G",
    "device_brand": "samsung",
    "language": "zh",
    "os_api": "33",
    "os_version": "13",
    "manifest_version_code": "380801",
    "resolution": "1080*2267",
    "dpi": "480",
    "update_version_code": "38809900",
    "_rticket": "1779853487654",
    "package": "com.ss.android.ugc.aweme",
    "first_launch_timestamp": "1779765169",
    "last_deeplink_update_version_code": "0",
    "cpu_support64": "true",
    "host_abi": "arm64-v8a",
    "is_guest_mode": "0",
    "app_type": "normal",
    "minor_status": "0",
    "appTheme": "light",
    "is_preinstall": "0",
    "need_personal_recommend": "1",
    "is_android_pad": "0",
    "is_android_fold": "0",
    "ts": "1779853487",
    "cdid": "36ab312d-abb9-46c5-8429-2d5aff26b2a0"
}
data = {
    "deployments": {},
    "local": {
        "5fb33cde3ebff01c8433ddc22aac0816": {
            "etag_template": {
                "available_meta_id": 7534629320363343881,
                "hash_version": ""
            },
            "ecom_sku_pannel_template": {
                "available_meta_id": 7642267153793597478,
                "hash_version": ""
            },
            "novel_center": {
                "available_meta_id": 510980130,
                "hash_version": ""
            },
            "game_promote_tools_lynx_douyin": {
                "available_meta_id": 7644036254488625161,
                "hash_version": ""
            },
            "ecommerce_market_ug_channel": {
                "available_meta_id": 7639237070216511539,
                "hash_version": ""
            },
            "ecom_mall_cards": {
                "available_meta_id": 7643675356372697138,
                "hash_version": ""
            },
            "live_im_push_compress_zstd_dict": {
                "available_meta_id": 7505987315643187226,
                "hash_version": ""
            },
            "ecom_buynow_card_template": {
                "available_meta_id": 7644077285951275017,
                "hash_version": ""
            },
            "pay_dynamic_lynx_douyin": {
                "available_meta_id": 7642236968411103270,
                "hash_version": ""
            },
            "dance_player_v2_lynx": {
                "available_meta_id": 7622946178476359731,
                "hash_version": ""
            },
            "mix_page": {
                "available_meta_id": 7644102246157844518,
                "hash_version": ""
            },
            "ecommerce_marketing_order_together": {
                "available_meta_id": 7637033084101181491,
                "hash_version": ""
            },
            "webcast_native_resource_douyin": {
                "available_meta_id": 485467713,
                "hash_version": ""
            },
            "bcm_config": {
                "available_meta_id": 7623324657009066010,
                "hash_version": ""
            },
            "fe_lynx_cashdesk_dynamic": {
                "available_meta_id": 7642366935836950566,
                "hash_version": ""
            },
            "ecommerce_order_detail_aweme": {
                "available_meta_id": 7641485120561479718,
                "hash_version": ""
            },
            "ecom_mall_cards_ad": {
                "available_meta_id": 7535365607097630739,
                "hash_version": ""
            },
            "ecom_cart_card_template": {
                "available_meta_id": 7642189331251183662,
                "hash_version": ""
            },
            "bcm_check": {
                "available_meta_id": 7597980504255692851,
                "hash_version": ""
            },
            "ecommerce_subsidy_douyin": {
                "available_meta_id": 7629339489185431602,
                "hash_version": ""
            }
        },
        "8a0ee82df6a1920586bd051e978e9a6f": {
            "local_service_bcm_config": {
                "available_meta_id": 7598024234807476270,
                "hash_version": ""
            },
            "btm_scope_config": {
                "available_meta_id": 7589939482510622771,
                "hash_version": ""
            }
        },
        "37913fa91838dc5ccb399f24439d11c0": {
            "pia_loki_material_h5_manifest": {
                "available_meta_id": 7644096078203109414,
                "hash_version": ""
            },
            "life_live_assistant": {
                "available_meta_id": 7644088455491780646,
                "hash_version": ""
            },
            "life_crowdsourcing_motivation": {
                "available_meta_id": 7595502011286552602,
                "hash_version": ""
            }
        },
        "2373bbcf94c1b893dad48961d0a2d086": {
            "fe_lynx_main_search_transfer_commodity_v2": {
                "available_meta_id": 7642546062116323379,
                "hash_version": ""
            },
            "roma_schema_config_v2": {
                "available_meta_id": 7643668889133432858,
                "hash_version": ""
            },
            "morphling_activity": {
                "available_meta_id": 7644084504604196891,
                "hash_version": ""
            },
            "ad_unity_lynx": {
                "available_meta_id": 7540555215917809705,
                "hash_version": ""
            },
            "social_story25_resource": {
                "available_meta_id": 516380575,
                "hash_version": ""
            },
            "morphling_life": {
                "available_meta_id": 7644078960199958578,
                "hash_version": ""
            },
            "luna_ug_lynx": {
                "available_meta_id": 7628454952150646830,
                "hash_version": ""
            },
            "sfw_strategies": {
                "available_meta_id": 7549080947811942440,
                "hash_version": ""
            },
            "fe_lynx_main_search_card": {
                "available_meta_id": 516139485,
                "hash_version": ""
            },
            "morphling_medical": {
                "available_meta_id": 7633688256080642098,
                "hash_version": ""
            },
            "pns_ruler": {
                "available_meta_id": 7552844069903269938,
                "hash_version": ""
            },
            "fe_ad_aweme_search": {
                "available_meta_id": 7644099770629357614,
                "hash_version": ""
            },
            "gecko_hybrid_prefetch_config": {
                "available_meta_id": 474904252,
                "hash_version": ""
            },
            "live_local_life_shelf_components": {
                "available_meta_id": 7644045852243132462,
                "hash_version": ""
            },
            "morphling_high": {
                "available_meta_id": 7644076744550498330,
                "hash_version": ""
            },
            "morphling_ecom_v1": {
                "available_meta_id": 7643656410386939950,
                "hash_version": ""
            },
            "morphling_normal": {
                "available_meta_id": 7644076844236521481,
                "hash_version": ""
            },
            "fe_lynx_main_resource": {
                "available_meta_id": 7644076978689081394,
                "hash_version": ""
            },
            "aweme_poi_lynx_poi_detail_cell": {
                "available_meta_id": 7644086117385371698,
                "hash_version": ""
            },
            "search_web_optimization_novel": {
                "available_meta_id": 7535079708266856474,
                "hash_version": ""
            },
            "fe_lynx_playlet_bar": {
                "available_meta_id": 7516382645404565539,
                "hash_version": ""
            },
            "morphling_edu": {
                "available_meta_id": 7644078726522650633,
                "hash_version": ""
            },
            "fe_lynx_yellow_bar": {
                "available_meta_id": 448627346,
                "hash_version": ""
            },
            "fe_lynx_main_v2_high": {
                "available_meta_id": 7529790207118278708,
                "hash_version": ""
            },
            "tabbar_background_images": {
                "available_meta_id": 7543828039759560754,
                "hash_version": ""
            },
            "search_web_optimization_common": {
                "available_meta_id": 7478951307902976019,
                "hash_version": ""
            },
            "fe_lynx_main_v2_normal": {
                "available_meta_id": 7637040395347558438,
                "hash_version": ""
            },
            "ad_lynx_feed_button": {
                "available_meta_id": 7629242604516818970,
                "hash_version": ""
            },
            "fe_lynx_main_search_card_v2": {
                "available_meta_id": 516139481,
                "hash_version": ""
            },
            "morphling_ecom_marketing_high": {
                "available_meta_id": 7642223553210744841,
                "hash_version": ""
            },
            "adblock": {
                "available_meta_id": 7644002410372857883,
                "hash_version": ""
            },
            "roma_schema_config": {
                "available_meta_id": 7643669025305673779,
                "hash_version": ""
            },
            "fe_lynx_main_search_card_v1": {
                "available_meta_id": 516139486,
                "hash_version": ""
            },
            "yumme_debar_rank_guide": {
                "available_meta_id": 7612547294449156146,
                "hash_version": ""
            },
            "morphling_hotspot": {
                "available_meta_id": 7642609572263313446,
                "hash_version": ""
            },
            "fe_lynx_main_search_transfer_v2": {
                "available_meta_id": 7644082839285153802,
                "hash_version": ""
            },
            "poi_rlynx_ugc_mark": {
                "available_meta_id": 7644038720965853210,
                "hash_version": ""
            },
            "fe_lynx_cashdesk": {
                "available_meta_id": 7642289314302394377,
                "hash_version": ""
            },
            "ad-search-brand-v2": {
                "available_meta_id": 7644118744263819302,
                "hash_version": ""
            },
            "ucenter_bytedance_jsb": {
                "available_meta_id": 7599977646918729774,
                "hash_version": ""
            }
        },
        "33da512c64616e681002b9f3cd27e3ee": {
            "aweme_ug_popups": {
                "available_meta_id": 354839773,
                "hash_version": ""
            }
        },
        "1de58f02169bef5abeb85e5bc7294239": {
            "address": {
                "available_meta_id": 7581311321241632787,
                "hash_version": ""
            },
            "teareplay": {
                "available_meta_id": 7599595197470670858,
                "hash_version": ""
            },
            "cjzf": {
                "available_meta_id": 7581310916919132170,
                "hash_version": ""
            },
            "xgplayer": {
                "available_meta_id": 7581311050931339306,
                "hash_version": ""
            },
            "pay-wallet": {
                "available_meta_id": 7581311827867385862,
                "hash_version": ""
            }
        },
        "bcdd42d938cedc2f1ecff19aa408854b": {
            "exciting_template_douyin": {
                "available_meta_id": 7559872011531517991,
                "hash_version": ""
            }
        },
        "6e5ea4687a1ae236f7677bed242a0bdd": {
            "anniex_client_optimizer": {
                "available_meta_id": 515996453,
                "hash_version": ""
            }
        },
        "9fa4d79a4d7f0bdd91840b3a9fef3225": {
            "profile_qrcode": {
                "available_meta_id": 322081443,
                "hash_version": ""
            },
            "comment": {
                "available_meta_id": 322081444,
                "hash_version": ""
            }
        },
        "64bdb1f77217dba033ded35032b4a60c": {
            "im_resource_3x": {
                "available_meta_id": 7438454310020579366,
                "hash_version": ""
            },
            "im_x_interactive_animation": {
                "available_meta_id": 7431167080361099291,
                "hash_version": ""
            },
            "im_resource_2x": {
                "available_meta_id": 7430736031915180069,
                "hash_version": ""
            }
        },
        "c0493580c3e3829043cb33227b6e2d80": {
            "amap": {
                "available_meta_id": 517093948,
                "hash_version": ""
            }
        },
        "f0422741984b436c95f7d24f92f34a97": {
            "z_live_lynx_template": {
                "available_meta_id": 7605970668206751782,
                "hash_version": ""
            }
        },
        "6ab2d53193ebc9581a793d930d60a7e3": {
            "life_mc_dy_rlynx_marketing": {
                "available_meta_id": 7642180536378654730,
                "hash_version": ""
            },
            "life_marketing_industry_access_dito_cards": {
                "available_meta_id": 7629204483062415386,
                "hash_version": ""
            },
            "poi_star_shelf_card_comprehensive": {
                "available_meta_id": 7644041501726572554,
                "hash_version": ""
            },
            "life_mc_dy_lynx_marketing": {
                "available_meta_id": 7644067762305810459,
                "hash_version": ""
            },
            "poi_star_shelf_card_travel": {
                "available_meta_id": 7644041545229844489,
                "hash_version": ""
            },
            "poi_star_shelf_card_food": {
                "available_meta_id": 7644041529576734746,
                "hash_version": ""
            }
        },
        "d8feacce0eae150c8140e5c435ccbbda": {
            "global_config": {
                "available_meta_id": 7629542266746568742,
                "hash_version": ""
            },
            "container_config": {
                "available_meta_id": 7629542415556214830,
                "hash_version": ""
            }
        }
    },
    "auth": {
        "random": "1779853487",
        "sign": "46a2b5ca70e2e74e6288245e9d48bd2b"
    },
    "common": {
        "app_id": 1128,
        "app_version": "38.8.0",
        "device_id": "2825063062062503",
        "device_model": "SM-G780G",
        "os_version": "33",
        "platform": "ANDROID",
        "sdk_env": "ONLINE",
        "sdk_version": "5.4.2.2-bugfix"
    },
    "custom": {
        "cd5438d4740ea556f5051898ee32fe39": {
            "business_version": "38.8.0"
        },
        "4b23d2f9cfcf36f3fca6d5e78f3b7f98": {
            "business_version": "38.8.0"
        },
        "c44290b03bbed4667c65bfd9f38d5b6c": {
            "business_version": "38.8.0"
        },
        "cb39c3118caac9283f496b7789ec2be4": {
            "business_version": "38.8.0"
        },
        "37913fa91838dc5ccb399f24439d11c0": {
            "business_version": "38.8.0"
        },
        "9e2428abb7ab4f51d21b87e69d485141": {
            "business_version": "38.8.0"
        },
        "4ab312f7094810afa84659d3dc6cf0fe": {
            "business_version": "38.8.0"
        },
        "d1bdd63e84e24442ce489a6b015ec925": {
            "business_version": "38.8.0"
        },
        "e97672c63a30502c38cbb1825cb0b410": {
            "business_version": "38.8.0"
        },
        "7f35ba5e229e7adad9f9181311bf2d22": {
            "business_version": "38.8.0"
        },
        "6e5ea4687a1ae236f7677bed242a0bdd": {
            "business_version": "10.4.0"
        },
        "5f9b53de0fe2c2204e38dad97cd75bf6": {
            "business_version": "38.8.0"
        },
        "9fa4d79a4d7f0bdd91840b3a9fef3225": {
            "business_version": "38.8.0"
        },
        "11f41d655db1c7dd83e5c59c5122ca5e": {
            "business_version": "4.2.9"
        },
        "5194cf52a842a932b45e2da53553c014": {
            "business_version": "38.8.0"
        },
        "6ab2d53193ebc9581a793d930d60a7e3": {
            "business_version": "38.8.0"
        },
        "e1fd62accaf5f17fd911f0d0c9b9cfed": {
            "business_version": "38.8.0"
        },
        "d8feacce0eae150c8140e5c435ccbbda": {
            "business_version": "38.8.0"
        },
        "491404b69300c14a41ed45abda53bdd9": {
            "business_version": "38.8.0"
        },
        "5fb33cde3ebff01c8433ddc22aac0816": {
            "business_version": "38.8.0"
        },
        "8a0ee82df6a1920586bd051e978e9a6f": {
            "business_version": "38.8.0"
        },
        "2373bbcf94c1b893dad48961d0a2d086": {
            "business_version": "38.8.0"
        },
        "569b2926bf66d0d3b1d1b2014406e80b": {
            "business_version": "38.8.0"
        },
        "f8fad550a9d458ffac846dc5d6f2151a": {
            "business_version": "38.8.0"
        },
        "64bdb1f77217dba033ded35032b4a60c": {
            "business_version": "38.8.0"
        },
        "a631f961d63a20c50b08b35916af51c3": {
            "business_version": "38.8.0"
        },
        "3833ce7618cdcf6cfab56ec66c3e0bce": {
            "business_version": "38.8.0"
        },
        "07e1c41529457d672e15bb336ce7dbde": {
            "business_version": "38.8.0"
        },
        "17a48564684763017123883363cbd387": {
            "business_version": "38.8.0"
        },
        "b1280020d644faa959393e87db0e3740": {
            "business_version": "38.8.0"
        },
        "2240075df776751327a0f078f51a39e6": {
            "business_version": "38.8.0"
        },
        "44ba76a3d552a688f4ba51e9a5c6f17d": {
            "business_version": "38.8.0"
        },
        "1de58f02169bef5abeb85e5bc7294239": {
            "business_version": "38.8.0"
        },
        "d7d217b992c716256f2ef0a7fadfb73f": {
            "business_version": "38.8.0"
        },
        "4b3b54b83ea38ab421bd2ad868917d9d": {
            "business_version": "38.8.0"
        },
        "4ae8418fbdf2fcc16079fed2fe43d848": {
            "business_version": "38.8.0"
        },
        "2e00ab79b254b2f09ca94ea913ac333c": {
            "business_version": "38.8.0"
        },
        "05d8b4b1c89608061107a9a135fdff9a": {
            "business_version": "38.8.0"
        },
        "3694b5882f2a91c694ef018988fe713f": {
            "business_version": "38.8.0"
        },
        "c6310b2deefbde2ee90b75a8d08a58f1": {
            "business_version": "38.8.0"
        },
        "d2178a711ca3a1966794ddfe5246f320": {
            "business_version": "38.8.0"
        },
        "d232c45c76efd1601acd851990af3683": {
            "business_version": "38.8.0"
        },
        "e70b6ee36e8460d8d70640be5c3f6cdc": {
            "business_version": "38.8.0"
        },
        "33da512c64616e681002b9f3cd27e3ee": {
            "business_version": "38.8.0"
        },
        "5a7fbd59a5def381d34b2666ea7d2455": {
            "business_version": "38.8.0"
        },
        "bcdd42d938cedc2f1ecff19aa408854b": {
            "business_version": "38.8.0"
        },
        "5c7ee26b59edea148ed605d013fd23bb": {
            "business_version": "38.8.0"
        },
        "ddbf1ed8ac706066a27f42ca4aa198d3": {
            "business_version": "38.8.0"
        },
        "1f6c1e80c37bd65f1e769c3987660853": {
            "business_version": "38.8.0"
        },
        "7f1bcc65f5982d90add0bc3a3f73eda6": {
            "business_version": "38.8.0"
        },
        "e7f93aba36d7d196c56dac8d081eff66": {
            "business_version": "38.8.0"
        },
        "efe4f9e0f8680bf2fc3e41f0d11f0db4": {
            "business_version": "38.8.0"
        },
        "c0493580c3e3829043cb33227b6e2d80": {
            "business_version": "8.0.6"
        },
        "597b1f285953f5dd41f171cc6f782c26": {
            "business_version": "38.8.0"
        },
        "f0422741984b436c95f7d24f92f34a97": {
            "business_version": "38.8.0"
        },
        "78f5724a79af085362ee795964410533": {
            "business_version": "38.8.0"
        }
    },
    "req_info": {
        "is_retry": False,
        "req_type": "QUEUE",
        "sync_task_id": 0,
        "business_tag": "gecko_backup"
    }
}
data = json.dumps(data, separators=(',', ':'))
response = requests.post(url, headers=headers, cookies=cookies, params=params, data=data)
print(response.text)
print(response)
