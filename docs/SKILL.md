---
name: capillary-memory
description: 血管状记忆系统 - AI 长期记忆解决方案，支持推理优先、场景链、透明度遗忘
type: reference
version: 3.2.2
author: 人才
tags: [memory, ai-agent, long-term-memory, reasoning, mcp]
---

# 🩸 血管状记忆系统 (Capillary Memory)

> **让 AI 像人一样记忆、推理和遗忘 —— 推理优先，向量后置。**

## 核心能力

血管状记忆系统是一个本地部署的 AI 长期记忆解决方案。它不靠堆上下文窗口，而是通过 **"标签索引(L0) + 精炼包(L1) + 原始记录(L2)"** 三层结构，配合 **场景推理链** 和 **透明度遗忘机制**，让 AI 真正做到"记得住、想得起、忘得掉"。

### 三大核心优势

| 特性 | 传统方案痛点 | 血管状记忆方案 |
|------|-------------|---------------|
| **推理优先** | 纯向量检索只有语义联想，没有逻辑链条 | 用户说"西湖"，AI 自动推理出"拍照→找角度→调参数→存图"完整场景链 |
| **向量后置** | 向量搜索容易"联想飞了"，召回无关内容 | 语义联想只作为补充，不参与逻辑判断 |
| **做减法** | 堆上下文导致 Token 爆炸、成本高 | 不存原文，只存精炼包+标签，需细节时按需调取 L2 |
| **透明度遗忘** | 要么全删要么全留，无法模拟人脑遗忘 | 记忆随使用频率自动淡出，不是删除，是"淡出" |
| **触发恢复** | 删除后无法恢复 | 老同学提一句，全部记忆瞬间回来 |

## 架构设计

```
┌─────────────────────────────────────────────────┐
│              用户输入 / AI 查询                   │
└──────────────┬──────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────┐
│         场景推理引擎 (Scene Reasoning)            │
│  • 178个预定义场景包（打车/约会/电商/内容创作等）   │
│  • 自动推导 forward/backward/emotion/variants    │
└──────────────┬──────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────┐
│          L0 标签索引 (核心记忆层)                  │
│  • 高频关键词 → 快速召回                          │
│  • 自动淘汰低频词（上限500个）                     │
│  • 透明度衰减（90天归零）                         │
└──────────────┬──────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────┐
│          L1 精炼包 (项目树层)                      │
│  • 长期项目的阶段性总结                            │
│  • 节点化存储，支持层级关系                        │
│  • 自动生成摘要，越用越聪明                        │
└──────────────┬──────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────┐
│          L2 原始记录 (冷数据层)                    │
│  • 完整对话日志存档                                │
│  • 按会话组(session_group)组织                   │
│  • 支持关键词检索和标签回溯                        │
└──────────────┬──────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────┐
│       可选：向量搜索 (Semantic Supplement)        │
│  • sentence-transformers 轻量模型(30MB)          │
│  • 仅作为语义补充，不参与核心逻辑                  │
└─────────────────────────────────────────────────┘
```

## 快速开始

### 1. 环境准备

```bash
# 安装 Python 3.8+
# 确保已添加到 PATH

# 克隆项目
git clone https://github.com/ni520/capillary-memory.git
cd capillary-memory

# 安装基础依赖
pip install -r requirements.txt

# （可选）启用向量搜索功能
pip install -r requirements-vector.txt
```

### 2. 配置调整

编辑 `config.py` 文件，根据需求调整参数：

```python
CONFIG = {
    "max_tags": 500,                # 总标签数上限
    "forget_days": 90,              # 完全遗忘天数
    "transparency_threshold": 0.1,  # 透明度低于此值降级为"归档"
    "enable_vector": False,         # 是否启用向量搜索
    "db_path": "memory.db",         # 数据库文件名
}
```

### 3. 启动服务

#### 方式一：MCP 服务器（推荐，供 Claude/Cursor/Qoder 使用）

```bash
python mcp_server.py
```

在 Claude Desktop / Cursor 中配置 MCP：

```json
{
  "mcpServers": {
    "vascular-memory": {
      "command": "python",
      "args": ["C:\\path\\to\\capillary-memory\\mcp_server.py"]
    }
  }
}
```

#### 方式二：REST API 服务器（供 DeepSeek/豆包/自定义脚本使用）

```bash
python api_server.py
```

访问 `http://127.0.0.1:5000` 查看 API 文档。

## 核心功能演示

### 场景 1：日常对话记忆

```python
from memory import MemorySystem

ms = MemorySystem()

# AI 自动提取关键信息
result = ms.auto_extract("我明天要去杭州出差，需要订高铁票")
print(result)
# 输出：{"status": "ok", "extracted_tags": [{"tag": "杭州出差", "context": "..."}]}

# 手动记住一个事实
ms.remember_tag("摄影师老王", "西湖拍照时的摄影师，技术很好", mem_type="fact", importance=0.8)

# 回忆并推理
recall_result = ms.recall("西湖")
print(recall_result)
# 输出：包含"西湖拍照"场景链 + 相关标签 + 用户画像
```

### 场景 2：项目管理（L1 精炼包）

```python
# 创建一个新项目
project = ms.create_project("电商运营优化")
project_id = project["project_id"]

# 添加任务节点
node1 = ms.add_node(project_id, "竞品分析")
node2 = ms.add_node(project_id, "标题优化", parent_id=node1["node_id"])

# 完成节点，生成精炼包
ms.complete_node(node2["node_id"], "通过分析10个竞品，发现核心关键词'透气'点击率高30%")

# 查看项目总结
summary = ms.project_summary(project_id)
print(summary)
```

### 场景 3：会话组管理

```python
# 切换到新话题（避免旧记忆干扰）
ms.new_session()

# 或切换到历史会话组
ms.set_session_group("sess_20260625_010000")

# 获取当前会话组的所有标签
session_tags = ms._get_session_tags("sess_20260625_010000")
```

### 场景 4：场景推理链

```python
# 搜索预定义场景
scene = ms.search_scene("约会")
print(scene)
# 输出：{"forward": "紧张→提前到→注意穿着→见面→找话题→聊→结束→复盘", 
#        "backward": "对对方感兴趣→想发展关系", 
#        "emotion": "紧张", 
#        "variants": ["聊得好", "冷场"]}

# 动态生成新场景
new_scene = ms.generate_scene_pack("露营", "和朋友去郊外露营")
```

### 场景 5：自动遗忘

```python
# 手动触发遗忘（降低低频记忆的透明度）
ms.auto_forget()

# 查看哪些记忆被归档
tags = ms.list_tags()
archived = [t for t in tags["tags"] if t["visibility"] < 0.1]
```

### 场景 6：用户画像

```python
# 设置用户偏好
ms.set_profile("职业", "电商运营")
ms.set_profile("目标利润率", "30%")

# 获取画像
profile = ms.get_profile()
print(profile)
```

## REST API 接口列表

所有接口均返回 JSON 格式。

### 点状记忆

- `POST /remember` - 记住一个标签
- `POST /recall` - 回忆并推理
- `GET /list_tags` - 列出所有标签
- `POST /delete_tag` - 删除一个标签
- `POST /auto_extract` - 自动提取记忆
- `POST /set_importance` - 设置标签重要性

### 会话组

- `POST /new_session` - 新建会话组
- `POST /set_session` - 切换会话组

### 项目层（L1）

- `POST /create_project` - 创建项目
- `POST /add_node` - 添加节点
- `POST /complete_node` - 完成节点
- `POST /project_summary` - 项目总结
- `GET /list_projects` - 列出项目
- `POST /active_node` - 活跃节点
- `GET /get_latest_summary` - 最新精炼包

### L2 原始记录

- `POST /save_chat_log` - 保存聊天记录
- `POST /get_chat_log` - 获取聊天记录
- `POST /get_chat_log_by_tag` - 按标签获取记录

### 场景包

- `POST /search_scene` - 搜索场景
- `POST /generate_scene_pack` - 生成场景包

### 用户画像

- `POST /set_profile` - 设置画像
- `POST /get_profile` - 获取画像

### 其他

- `POST /auto_forget` - 触发遗忘
- `POST /inject_context` - 生成自动注入上下文

## MCP Tools 列表

当通过 MCP 协议接入时，可用工具包括：

- `remember_tag` - 记住标签
- `recall` - 回忆推理
- `list_tags` - 列出标签
- `delete_tag` - 删除标签
- `auto_extract` - 自动提取
- `set_importance` - 设置重要性
- `new_session` - 新会话
- `set_session_group` - 切换会话组
- `create_project` - 创建项目
- `add_node` - 添加节点
- `complete_node` - 完成节点
- `project_summary` - 项目总结
- `list_projects` - 列出项目
- `active_node` - 活跃节点
- `get_latest_summary` - 最新精炼包
- `save_chat_log` - 保存聊天记录
- `get_chat_log` - 获取聊天记录
- `get_chat_log_by_tag` - 按标签获取
- `search_scene` - 搜索场景
- `generate_scene_pack` - 生成场景包
- `set_profile` - 设置画像
- `get_profile` - 获取画像
- `auto_forget` - 触发遗忘
- `inject_context` - 注入上下文

## 高级特性

### 1. 智能过滤日常废话

系统会自动过滤无意义的日常对话，如：
- "刚吃完饭"
- "好困"
- "今天天气还行"

只有包含决策信号、数据、实体的内容才会被记住。

### 2. 透明度遗忘机制

每条记忆都有一个 `visibility` 字段（0-1），随时间衰减：
- `visibility >= 0.1`：正常记忆，参与推理
- `visibility < 0.1`：归档状态，不主动召回，但可通过关键词触发恢复

### 3. 会话组隔离

不同话题的记忆会被归入不同的 `session_group`，避免跨话题干扰。默认 30 分钟内的对话属于同一会话组。

### 4. 178 个预定义场景包

涵盖出行、餐饮、工作、学习、情感、电商、内容创作等领域，每个场景包含：
- `forward`：正向流程链
- `backward`：前置条件链
- `emotion`：典型情绪
- `variants`：常见变体

## 技术栈

- **核心语言**：Python 3.8+
- **数据存储**：SQLite（单文件，无需额外配置）
- **中文分词**：jieba
- **向量搜索**（可选）：sentence-transformers（all-MiniLM-L6-v2，30MB）
- **MCP 协议**：fastmcp
- **REST API**：Flask + flask-cors

## 性能对比

| 指标 | 传统上下文堆叠 | 纯向量 RAG | 血管状记忆 |
|------|--------------|-----------|-----------|
| Token 消耗 | 高（线性增长） | 中 | 低（只注入精炼包） |
| 逻辑连贯性 | 弱（易被噪音干扰） | 弱（只有语义联想） | 强（场景推理链） |
| 长期记忆容量 | 受窗口限制 | 理论上无限 | 理论上无限 |
| 遗忘可控性 | 无 | 无 | 有（透明度衰减） |
| 部署复杂度 | 低 | 中（需向量库） | 低（SQLite） |

## 常见问题

### Q1：和 claude-mem / Mem0 有什么区别？

**A：** 
- **claude-mem** 专为 Claude Code 设计，侧重代码上下文记忆
- **Mem0** 是通用记忆层，支持多平台但不够垂直
- **血管状记忆** 的核心差异是"推理优先"——通过 178 个预定义场景包实现逻辑链推导，而非单纯依赖向量相似度

### Q2：向量搜索必须安装吗？

**A：** 不是。`enable_vector=False` 时系统仍可正常运行，只是缺少语义补充召回。向量搜索仅作为 L0/L1 的补充，不参与核心逻辑。

### Q3：如何备份数据？

**A：** 数据库文件为 `memory.db`，直接复制即可。系统也会在 `backups/` 目录下自动创建备份。

### Q4：支持多用户吗？

**A：** 当前版本为单用户设计。如需多用户，可通过 `session_group` 隔离不同用户的数据，或在应用层做权限控制。

### Q5：如何自定义场景包？

**A：** 编辑 `memory.py` 中的 `SCENE_PACKS` 字典，按照现有格式添加新场景即可。

## 适用场景

✅ **适合：**
- AI Agent 需要长期记忆用户偏好
- 多轮对话中保持上下文连贯
- 项目管理中的阶段性总结
- 本地部署，数据隐私要求高
- 希望减少 Token 消耗

❌ **不适合：**
- 需要实时协作的多用户系统
- 对记忆检索延迟要求极高（<10ms）
- 需要复杂的权限管理和审计日志

## 许可证

MIT License

## 作者

吕梦彦

## 更新日志

### v3.2.2 (当前版本)
- 新增 178 个预定义场景包
- 优化日常废话过滤逻辑
- 修复逻辑连词不当标签问题
- 增强数字数据提取能力
- 改进 importance 自动分级算法

### v3.0.0
- 引入三层架构（L0/L1/L2）
- 新增 MCP 服务器支持
- 新增 REST API 服务器
- 新增会话组管理

### v2.0.0
- 初始版本发布
- 基础标签记忆功能
- 透明度遗忘机制
