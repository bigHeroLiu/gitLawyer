import httpx
import json
from datetime import datetime

webhook_url = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=c2493116-e4e4-4fa2-8f2d-dceacf9a2a93"

test_content = """## 📢 法务台账系统 - 测试消息

这是一条测试消息，用于验证企业微信提醒功能是否正常。

**发送时间：** {now}
**系统状态：** 正常运行

> 如果您收到此消息，说明企业微信提醒功能已配置成功！""".format(
    now=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
)

# Try text msgtype first
data = {
    "msgtype": "text",
    "text": {
        "content": test_content
    }
}

print(f"发送测试消息到: {webhook_url}")
print(f"Request data: {json.dumps(data, ensure_ascii=False)}")
print()

with httpx.Client() as client:
    response = client.post(webhook_url, json=data)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
