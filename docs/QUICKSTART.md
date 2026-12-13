# 血管状记忆系统 - 5分钟快速开始

## 🎯 目标

在 5 分钟内完成安装、配置和首次使用。

---

## ⚡ 超快速开始（3步）

### 第 1 步：克隆项目

```bash
git clone https://github.com/ni520/capillary-memory.git
cd capillary-memory
```

### 第 2 步：安装依赖

```bash
pip install -r requirements.txt
```

### 第 3 步：运行 Demo

```bash
python examples/demo_quick_start.py
```

✅ 完成！你已经体验了核心功能。

---

## 🔧 详细配置

### 选择服务模式

#### 选项 A: MCP 服务器（推荐用于 AI 助手集成）

适用场景：Claude Desktop、Cursor、Qoder 等支持 MCP 的 AI 工具

**启动：**
```bash
python servers/mcp_server.py
```

**配置 Claude Desktop：**
编辑 `claude_desktop_config.json`：
```json
{
  "mcpServers": {
    "vascular-memory": {
      "command": "python",
      "args": ["C:\\path\\to\\capillary-memory\\servers\\mcp_server.py"]
    }
  }
}
```

重启 Claude Desktop，即可在对话中自动调用记忆功能。

---

#### 选项 B: REST API 服务器（推荐用于自定义应用）

适用场景：DeepSeek、豆包、自建应用、脚本调用

**启动：**
```bash
python servers/api_server.py
```

服务将在 `http://127.0.0.1:5000` 运行。

**测试：**
```bash
curl http://127.0.0.1:5000
```

应返回 JSON 格式的 API 信息。

---

## 📝 第一个记忆

### 方法 1: Python 代码

创建 `test_memory.py`：

```python
from core.memory import MemorySystem

ms = MemorySystem()

# 记住一个事实
ms.remember_tag(
    tag="我的宠物",
    context="养了一只叫小黑的金毛犬,3岁",
    mem_type="fact",
    importance=0.9
)

# 回忆
result = ms.recall("宠物")
print(result)
```

运行：
```bash
python test_memory.py
```

### 方法 2: REST API

```bash
# 记住
curl -X POST http://127.0.0.1:5000/remember \
  -H "Content-Type: application/json" \
  -d '{
    "tag": "我的宠物",
    "context": "养了一只叫小黑的金毛犬,3岁",
    "type": "fact",
    "importance": 0.9
  }'

# 回忆
curl -X POST http://127.0.0.1:5000/recall \
  -H "Content-Type: application/json" \
  -d '{"keyword": "宠物"}'
```

### 方法 3: 在 Claude/Cursor 中直接对话

配置好 MCP 后，直接在聊天中说：

```
请记住：我养了一只叫小黑的金毛犬，3岁
```

Claude 会自动调用 `remember_tag` 工具保存这条记忆。

下次问：

```
我的宠物叫什么名字？
```

Claude 会自动调用 `recall` 工具检索并回答。

---

## 🎨 核心概念速览

### 三层架构

| 层级 | 名称 | 用途 | 示例 |
|------|------|------|------|
| L0 | 标签索引 | 高频关键词，快速召回 | "客户张三"、"偏好蓝色" |
| L1 | 精炼包 | 项目阶段性总结 | "Q1复盘：销售额增长20%" |
| L2 | 原始记录 | 完整对话存档 | 完整的聊天记录 |

### 场景推理链

系统内置 150 个预定义场景，例如：

- **约会**：紧张→提前到→注意穿着→见面→找话题→聊→结束→复盘
- **堵车**：堵在路上→看时间→焦虑→迟到→发消息通知
- **面试**：准备→到现场→自我介绍→回答问题→反问→结束→等通知

当用户提到关键词时，AI 会自动推导整个场景链。

### 透明度遗忘

每条记忆有一个 `visibility` 值（0-1）：

- `>= 0.1`：正常记忆，参与推理
- `< 0.1`：归档状态，不主动召回，但可通过关键词触发恢复

每天自动运行遗忘机制，降低低频记忆的透明度。

---

## 🚀 下一步

1. **阅读完整文档**：查看 [SKILL.md](./SKILL.md)
2. **查看更多示例**：查看 [EXAMPLES.md](../examples/EXAMPLES.md)
3. **自定义场景包**：编辑 `core/scene_packs.py` 中的 `SCENE_PACKS`
4. **调整配置**：编辑 `config/settings.py` 修改参数

---

## ❓ 常见问题

### Q: 需要安装向量数据库吗？

A: 不需要。基础功能使用 SQLite，向量搜索是可选的（需安装 `sentence-transformers`）。

### Q: 数据存在哪里？

A: 默认在当前目录的 `memory.db` 文件中，直接复制即可备份。

### Q: 支持多用户吗？

A: 当前版本为单用户设计。如需多用户隔离，可使用不同的 `session_group`。

### Q: 如何重置所有数据？

A: 删除 `memory.db` 文件即可。

---

## 📞 获取帮助

- 查看 [SKILL.md](./SKILL.md) 获取完整文档
- 查看 [EXAMPLES.md](../examples/EXAMPLES.md) 获取更多代码示例
- 提交 Issue 到 GitHub 仓库

祝你使用愉快！🎉
