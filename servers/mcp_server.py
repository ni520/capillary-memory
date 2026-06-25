# servers/mcp_server.py - MCP 服务器
# 让 Claude Desktop、Cursor、Qoder 等 AI 客户端能接入

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from fastmcp import FastMCP
except ImportError:
    print("⚠️ fastmcp 未安装，运行: pip install fastmcp")
    sys.exit(1)

from core.memory import MemorySystem
from config.settings import CONFIG

# 初始化记忆系统
ms = MemorySystem()

# 创建 MCP 服务器
mcp = FastMCP(name="vascular-memory", version="3.2.2")

# ===== 点状记忆工具 =====

@mcp.tool()
def remember_tag(tag: str, context: str, mem_type: str = "fact", importance: float = 0.5, source: str = "fact", confidence: float = None) -> dict:
    """记住一个标签（支持事实/推理分离）
    Args:
        tag: 标签名，如 "西湖拍照"
        context: 标签内容，如 "摄影师是老王，天气晴朗"
        mem_type: 记忆类型，fact / preference / auto
        importance: 重要性，0-1
        source: 来源，fact / inference
        confidence: 置信度，0-1，推理默认0.3
    """
    if confidence is None and source == 'inference':
        confidence = CONFIG.get('inference_confidence_default', 0.3)
    elif confidence is None:
        confidence = CONFIG.get('fact_confidence_default', 1.0)
    return ms.remember_tag(tag, context, mem_type, importance, None, source, confidence)

@mcp.tool()
def recall(keyword: str) -> dict:
    """回忆并推理（区分事实和推理）
    Args:
        keyword: 关键词，如 "西湖"
    """
    return ms.recall(keyword)

@mcp.tool()
def list_tags() -> dict:
    """列出所有标签"""
    return ms.list_tags()

@mcp.tool()
def delete_tag(tag: str) -> dict:
    """删除一个标签"""
    return ms.delete_tag(tag)

@mcp.tool()
def auto_extract(text: str) -> dict:
    """自动提取记忆（智能判断该记什么）"""
    return ms.auto_extract(text)

@mcp.tool()
def verify_inference(tag: str) -> dict:
    """确认推理为事实"""
    return ms.verify_inference(tag, "mcp_user")

@mcp.tool()
def check_conflict(tag: str, context: str) -> dict:
    """检查新信息是否与已有事实冲突"""
    return ms.check_conflict(tag, context)

@mcp.tool()
def get_inference_stats() -> dict:
    """获取推理统计"""
    return ms.get_inference_stats()

# ===== 会话组工具 =====

@mcp.tool()
def new_session() -> dict:
    """手动切换新话题"""
    return ms.new_session()

@mcp.tool()
def set_session_group(group_id: str) -> dict:
    """切换到指定的会话组"""
    return ms.set_session_group(group_id)

# ===== 血管状记忆（项目树）工具 =====

@mcp.tool()
def create_project(name: str) -> dict:
    """创建一个新项目"""
    return ms.create_project(name)

@mcp.tool()
def add_node(project_id: int, name: str, parent_id: int = None) -> dict:
    """在项目中添加一个节点"""
    return ms.add_node(project_id, name, parent_id)

@mcp.tool()
def complete_node(node_id: int, summary: str) -> dict:
    """完成一个节点，生成精炼包"""
    return ms.complete_node(node_id, summary)

@mcp.tool()
def project_summary(project_id: int) -> dict:
    """查看项目总结"""
    return ms.project_summary(project_id)

@mcp.tool()
def list_projects() -> dict:
    """列出所有项目"""
    return ms.list_projects()

# ===== 自动遗忘 =====

@mcp.tool()
def auto_forget() -> dict:
    """手动触发遗忘"""
    return ms.auto_forget()


if __name__ == "__main__":
    print("🩸 血管状记忆系统 MCP 服务器启动中...")
    print(f"   版本: 3.2.2")
    print(f"   数据库: memory.db")
    print("   按 Ctrl+C 停止")
    mcp.run()