import httpx
from datetime import datetime

webhook_url = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=4a3edf00-c60b-4f3c-b64c-e47b0b321d59"

test_content = """## 📢 法务台账系统 - 测试消息

这是一条测试消息，用于验证企业微信提醒功能是否正常。

**发送时间：** {now}
**系统状态：** 正常运行

> 如果您收到此消息，说明企业微信提醒功能已配置成功！""".format(
    now=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
)

data = {
    "msgtype": "markdown",
    "markdown": {
        "content": test_content
    }
}

with httpx.Client() as client:
    response = client.post(webhook_url, json=data)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
