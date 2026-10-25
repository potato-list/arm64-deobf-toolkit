from telethon.sync import TelegramClient
from telethon.tl.functions.contacts import ImportContactsRequest
from telethon.tl.functions.contacts import DeleteContactsRequest
# 替换为你的APIID和APIHash
api_id = ''
api_hash = ''

# 替换为你的电话号码
phone_number = ''

# 初始化客户端
with TelegramClient('', api_id, api_hash) as client:
    # 检查目标电话号码是否注册
    target_phone = '39'  # 替换为目标电话号码
    result = client(ImportContactsRequest([{'': target_phone}]))

    if result.users:
        print(f"{target_phone}")
    else:
        print(f"{target_phone}")

    # 清理导入的联系人
    client(DeleteContactsRequest(result.users))

















