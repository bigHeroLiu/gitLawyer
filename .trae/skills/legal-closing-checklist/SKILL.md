---
name: legal-closing-checklist
description: 维护交割检查清单，跟踪状态、关键路径和距离交割的天数。自更新：从尽职调查发现和日程构建中摄取新项目。当用户说"交割检查清单"、"交割还缺什么"、"检查清单状态"、"添加到检查清单"或在计划状态拉取时调用。
---

# 交割检查清单 (Closing Checklist)

## 目的
交易在检查清单完成时交割。上面的一切，完成。没有遗漏。此技能维护列表，在它们浮现时从尽职调查中摄取新项目，并告诉团队什么在阻塞。

## 检查清单结构

```yaml
deal_code: "Project Falcon"
target_close: [DATE]
signing_date: [DATE]
last_updated: [DATE]

conditions_precedent:
  - id: CP-001
    item: "HSR等待期届满"
    category: "监管"
    responsible: "买方律师"
    due: YYYY-MM-DD
    status: "已提交，等待期进行中"
    blocking: true
    source: "购买协议 §7.1(a)"

closing_deliverables:
  - id: CD-001
    item: "良好存续证明——目标公司(DE)"
    category: "公司"
    responsible: "目标律师"
    due: YYYY-MM-DD
    status: "未开始"
    blocking: true
    source: "购买协议 §2.3(b)(iv)"
```

## 模式

### 模式1：从购买协议初始化
阅读签署的（或接近最终的）购买协议。提取：
- 每个先决条件
- 每个交割交付物
- 每个有交割前截止日期的承诺

每个成为带有协议章节来源引用的检查清单项目。

### 模式2：从尽职调查摄取（"自更新"部分）
当上游技能产生有交割前行动的发现时：
- 同意、股东投票、董事会决议、监管申报、释放、托管机制、清偿函
- 检查清单摄取这些并创建新项目

### 模式3：更新项目
用户更新特定项目的状态。

### 模式4：阻塞项目、关键路径、距离交割天数
默认模式。显示：
- 所有blocking=true的项目
- 关键路径分析
- 距离目标交割日期的天数

## 输出
- 当前检查清单状态
- 阻塞项目列表
- 关键路径
- 距离交割天数
- 建议的优先行动
