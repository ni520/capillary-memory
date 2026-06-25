# 🩸 血管状记忆系统 (Capillary Memory)

> **让 AI 像人一样记忆、推理和遗忘 —— 推理优先，向量后置。**

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Version](https://img.shields.io/badge/version-3.2.2-green.svg)](https://github.com/ni520/capillary-memory/releases)

## 📖 一句话介绍

**血管状记忆系统** 是一个本地部署的 AI 长期记忆解决方案。它不靠堆上下文窗口,而是通过 **"标签索引(L0) + 精炼包(L1) + 原始记录(L2)"** 三层结构,配合 **场景推理链** 和 **透明度遗忘机制**,让 AI 真正做到"记得住、想得起、忘得掉"。

---

## 🎯 为什么需要这个？

现有 AI 记忆方案要么靠堆上下文(贵且低效),要么靠向量检索(有联想无逻辑)。**血管状记忆** 走的是第三条路:

| 你的方案 | 做了什么 | 解决了什么痛点 |
|----------|----------|---------------|
| **推理优先** | 用户说"西湖",AI 自动推理出"拍照→找角度→调参数→存图"完整场景链 | 纯向量检索只有语义联想,没有逻辑链条 |
| **向量后置** | 语义联想只作为补充,不参与逻辑判断 | 避免"联想飞了",召回无关内容 |
| **做减法** | 不存原文,只存精炼包+标签,需细节时按需调取 L2 | Token 爆炸、成本高 |
| **透明度遗忘** | 记忆随使用频率自动淡出,不是删除,是"淡出" | 要么全删要么全留,无法模拟人脑遗忘 |
| **触发恢复** | 老同学提一句,全部记忆瞬间回来 | 删除后无法恢复 |

---

## ✨ 它能做什么？

- ✅ 用户说"西湖",AI 推理出"拍照、老王、晴天、反光板"整条场景链
- ✅ 用户说"湖滨咔嚓",语义联想"西湖拍照",触发推理链
- ✅ 多轮对话中自动记住上下文,不靠长窗口
- ✅ 长期项目自动生成精炼包,越用越聪明
- ✅ 本地部署,数据不出电脑
- ✅ 支持 MCP 协议(Claude/Cursor/Qoder 可直接调用)
- ✅ 提供 REST API(DeepSeek/豆包/自定义脚本可接入)
- ✅ 178 个预定义场景包(出行/餐饮/工作/电商/内容创作等)

---

## 🏗️ 架构设计

```
┌─────────────────────────────────────────────────┐
│              用户输入 / AI 查询                   │
└──────────────┬──────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────┐
│         场景推理引擎 (Scene Reasoning)            │
│  • 178个预定义场景包(打车/约会/电商/内容创作等)   │
│  • 自动推导 forward/backward/emotion/variants    │
└──────────────┬──────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────┐
│          L0 标签索引 (核心记忆层)                  │
│  • 高频关键词 → 快速召回                          │
│  • 自动淘汰低频词(上限500个)                     │
│  • 透明度衰减(90天归零)                         │
└──────────────┬──────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────┐
│          L1 精炼包 (项目树层)                      │
│  • 长期项目的阶段性总结                            │
│  • 节点化存储,支持层级关系                        │
│  • 自动生成摘要,越用越聪明                        │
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
│       可选:向量搜索 (Semantic Supplement)        │
│  • sentence-transformers 轻量模型(30MB)          │
│  • 仅作为语义补充,不参与核心逻辑                  │
└─────────────────────────────────────────────────┘
```

---

## 🚀 快速上手

### 1. 安装 Python(如果没有)

- 去 [python.org](https://python.org) 下载安装 Python 3.8+
- 安装时勾选 **"Add Python to PATH"**

### 2. 下载项目

```bash
git clone https://github.com/ni520/capillary-memory.git
cd capillary-memory
```

### 3. 安装依赖

```bash
# 基础依赖
pip install -r requirements.txt

# (可选)启用向量搜索功能
pip install -r requirements-vector.txt
```

### 4. 配置调整(可选)

编辑 `config.py` 文件:

```python
CONFIG = {
    "max_tags": 500,                # 总标签数上限
    "forget_days": 90,              # 完全遗忘天数
    "enable_vector": False,         # 是否启用向量搜索
    "db_path": "memory.db",         # 数据库文件名
}
```

### 5. 启动服务

#### 方式一:MCP 服务器(推荐,供 Claude/Cursor/Qoder 使用)

```bash
python mcp_server.py
```

在 Claude Desktop / Cursor 中配置 MCP:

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

#### 方式二:REST API 服务器(供 DeepSeek/豆包/自定义脚本使用)

```bash
python api_server.py
```

访问 `http://127.0.0.1:5000` 查看 API 文档。

---

## 💡 核心功能演示

### 场景 1:日常对话记忆

```python
from memory import MemorySystem

ms = MemorySystem()

# AI 自动提取关键信息
result = ms.auto_extract("我明天要去杭州出差,需要订高铁票")
print(result)
# 输出:{"status": "ok", "extracted_tags": [{"tag": "杭州出差", "context": "..."}]}

# 手动记住一个事实
ms.remember_tag("摄影师老王", "西湖拍照时的摄影师,技术很好", mem_type="fact", importance=0.8)

# 回忆并推理
recall_result = ms.recall("西湖")
print(recall_result)
# 输出:包含"西湖拍照"场景链 + 相关标签 + 用户画像
```

### 场景 2:项目管理(L1 精炼包)

```python
# 创建一个新项目
project = ms.create_project("电商运营优化")
project_id = project["project_id"]

# 添加任务节点
node1 = ms.add_node(project_id, "竞品分析")
node2 = ms.add_node(project_id, "标题优化", parent_id=node1["node_id"])

# 完成节点,生成精炼包
ms.complete_node(node2["node_id"], "通过分析10个竞品,发现核心关键词'透气'点击率高30%")

# 查看项目总结
summary = ms.project_summary(project_id)
print(summary)
```

### 场景 3:场景推理链

```python
# 搜索预定义场景
scene = ms.search_scene("约会")
print(scene)
# 输出:{"forward": "紧张→提前到→注意穿着→见面→找话题→聊→结束→复盘", 
#        "backward": "对对方感兴趣→想发展关系", 
#        "emotion": "紧张", 
#        "variants": ["聊得好", "冷场"]}
```

### 场景 4:自动遗忘

```python
# 手动触发遗忘(降低低频记忆的透明度)
ms.auto_forget()

# 查看哪些记忆被归档
tags = ms.list_tags()
archived = [t for t in tags["tags"] if t["visibility"] < 0.1]
```

更多示例请查看 [SKILL.md](./SKILL.md)。

---

## 🔧 REST API 接口列表

所有接口均返回 JSON 格式。

### 点状记忆
- `POST /remember` - 记住一个标签
- `POST /recall` - 回忆并推理
- `GET /list_tags` - 列出所有标签
- `POST /delete_tag` - 删除一个标签
- `POST /auto_extract` - 自动提取记忆

### 项目层(L1)
- `POST /create_project` - 创建项目
- `POST /add_node` - 添加节点
- `POST /complete_node` - 完成节点
- `POST /project_summary` - 项目总结

### L2 原始记录
- `POST /save_chat_log` - 保存聊天记录
- `POST /get_chat_log` - 获取聊天记录

### 场景包
- `POST /search_scene` - 搜索场景
- `POST /generate_scene_pack` - 生成场景包

完整 API 文档请访问 `http://127.0.0.1:5000`。

---

## 📊 性能对比

| 指标 | 传统上下文堆叠 | 纯向量 RAG | 血管状记忆 |
|------|--------------|-----------|-----------|
| Token 消耗 | 高(线性增长) | 中 | 低(只注入精炼包) |
| 逻辑连贯性 | 弱(易被噪音干扰) | 弱(只有语义联想) | 强(场景推理链) |
| 长期记忆容量 | 受窗口限制 | 理论上无限 | 理论上无限 |
| 遗忘可控性 | 无 | 无 | 有(透明度衰减) |
| 部署复杂度 | 低 | 中(需向量库) | 低(SQLite) |

---

## ❓ 常见问题

### Q1:和 claude-mem / Mem0 有什么区别?

**A:** 
- **claude-mem** 专为 Claude Code 设计,侧重代码上下文记忆
- **Mem0** 是通用记忆层,支持多平台但不够垂直
- **血管状记忆** 的核心差异是"推理优先"——通过 178 个预定义场景包实现逻辑链推导,而非单纯依赖向量相似度

### Q2:向量搜索必须安装吗?

**A:** 不是。`enable_vector=False` 时系统仍可正常运行,只是缺少语义补充召回。向量搜索仅作为 L0/L1 的补充,不参与核心逻辑。

### Q3:如何备份数据?

**A:** 数据库文件为 `memory.db`,直接复制即可。系统也会在 `backups/` 目录下自动创建备份。

### Q4:支持多用户吗?

**A:** 当前版本为单用户设计。如需多用户,可通过 `session_group` 隔离不同用户的数据,或在应用层做权限控制。

### Q5:如何自定义场景包?

**A:** 编辑 `memory.py` 中的 `SCENE_PACKS` 字典,按照现有格式添加新场景即可。

---

## 🛠️ 技术栈

- **核心语言**:Python 3.8+
- **数据存储**:SQLite(单文件,无需额外配置)
- **中文分词**:jieba
- **向量搜索**(可选):sentence-transformers(all-MiniLM-L6-v2,30MB)
- **MCP 协议**:fastmcp
- **REST API**:Flask + flask-cors

---

## 📝 许可证

MIT License

---

## 👤 作者

吕梦彦

---

## 📅 更新日志

### v3.2.2 (当前版本)
- ✅ 新增 178 个预定义场景包
- ✅ 优化日常废话过滤逻辑
- ✅ 修复逻辑连词不当标签问题
- ✅ 增强数字数据提取能力
- ✅ 改进 importance 自动分级算法

### v3.0.0
- ✅ 引入三层架构(L0/L1/L2)
- ✅ 新增 MCP 服务器支持
- ✅ 新增 REST API 服务器
- ✅ 新增会话组管理

### v2.0.0
- ✅ 初始版本发布
- ✅ 基础标签记忆功能
- ✅ 透明度遗忘机制
