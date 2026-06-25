# core/models.py - 数据模型定义

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Dict, Any


@dataclass
class Tag:
    """标签模型"""
    id: Optional[int] = None
    tag: str = ""
    context: str = ""
    timestamp: datetime = None
    type: str = "fact"          # fact / preference / auto
    layer: str = "L0"           # L0 / L1
    visibility: float = 1.0
    importance: float = 0.5
    access_count: int = 1
    session_group: str = ""
    source: str = "fact"        # fact / inference
    confidence: float = 1.0     # 0-1
    verified_by: str = ""       # session_id

    def to_dict(self):
        return {
            "id": self.id,
            "tag": self.tag,
            "context": self.context,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "type": self.type,
            "layer": self.layer,
            "visibility": self.visibility,
            "importance": self.importance,
            "access_count": self.access_count,
            "session_group": self.session_group,
            "source": self.source,
            "confidence": self.confidence,
            "verified_by": self.verified_by
        }


@dataclass
class Node:
    """项目节点模型"""
    id: Optional[int] = None
    project_id: int = 0
    name: str = ""
    status: str = "active"
    summary: str = ""
    parent_id: Optional[int] = None
    created_at: datetime = None
    completed_at: Optional[datetime] = None


@dataclass
class Project:
    """项目模型"""
    id: Optional[int] = None
    name: str = ""
    status: str = "active"
    nodes: List[Node] = None


@dataclass
class ScenePack:
    """场景包模型"""
    tag: str = ""
    forward_chain: str = ""
    backward_chain: str = ""
    emotion: str = "中性"
    variants: List[str] = None
    is_dynamic: bool = False
    usage_count: int = 0