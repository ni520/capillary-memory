# 血管状记忆系统 - 使用示例集

本文档提供常见使用场景的完整代码示例。

## 目录

- [基础记忆操作](#基础记忆操作)
- [事实与推理分离](#事实与推理分离)
- [推理验证闭环](#推理验证闭环)
- [会话管理](#会话管理)
- [项目管理](#项目管理)
- [场景推理](#场景推理)
- [REST API 调用](#rest-api-调用)

---

## 基础记忆操作

### 示例 1: 记住和回忆

```python
from core.memory import MemorySystem

ms = MemorySystem()

# 记住事实
ms.remember_tag(
    tag="客户张三",
    context="做服装生意,年采购额50万",
    source="fact",
    confidence=1.0
)

# 记住推理
ms.remember_tag(
    tag="推测客户类型",
    context="可能偏好快速发货",
    source="inference",
    confidence=0.3
)

# 回忆
result = ms.recall("客户")
print(f"事实: {len(result['results']['facts'])} 条")
print(f"推理: {len(result['results']['inferences'])} 条")