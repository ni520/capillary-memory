# core/inference.py - 推理与验证引擎

import re
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from config.settings import CONFIG
from core.db import Database, synchronized
from core.models import Tag


def _escape_like(keyword: str) -> str:
    """转义 LIKE 通配符：用户输入的百分号、下划线、反斜杠不应被当作通配符"""
    return keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class InferenceEngine:
    """推理引擎：负责推理、验证、事实升级"""

    def __init__(self):
        self.db = Database()
        self.conn = self.db.get_conn()

    def classify_source(self, text: str) -> Tuple[str, float]:
        """
        判断输入是事实还是推理
        返回: (source, confidence)
        """
        # 事实关键词：明确、确定、是、没错、确认
        fact_keywords = ['明确', '确定', '确认', '是', '没错', '事实', '确实', '肯定']
        # 推理关键词：可能、也许、大概、推测、估计
        inference_keywords = ['可能', '也许', '大概', '推测', '估计', '应该', '或许', '好像']

        text_lower = text.lower()
        
        # 先检查推理关键词（优先级更高）
        for kw in inference_keywords:
            if kw in text_lower:
                return 'inference', CONFIG.get('inference_confidence_default', 0.3)
        
        # 再检查事实关键词
        for kw in fact_keywords:
            if kw in text_lower:
                return 'fact', 1.0

        # 默认：如果包含数据或决策信号，作为弱推理
        if re.search(r'\d+', text) or any(w in text_lower for w in ['决定', '选择', '最终']):
            return 'inference', 0.5

        return 'inference', CONFIG.get('inference_confidence_default', 0.3)

    def calculate_confidence(self, text: str, source: str) -> float:
        """计算置信度"""
        if source == 'fact':
            return CONFIG.get('fact_confidence_default', 1.0)

        # 推理的置信度基于多个因素
        confidence = CONFIG.get('inference_confidence_default', 0.3)

        # 包含具体数据，置信度提升
        if re.search(r'\d+', text):
            confidence += 0.2
        # 包含明确因果关系，置信度提升
        if any(w in text for w in ['因为', '所以', '因此']):
            confidence += 0.1
        # 包含决策信号，置信度提升
        if any(w in text for w in ['决定', '选择', '最终']):
            confidence += 0.1

        return min(confidence, 0.9)  # 推理最高不超过0.9

    @synchronized
    def verify_inference(self, tag: str, verified_by: str) -> Dict:
        """
        用户确认推理，升级为事实
        """
        cur = self.conn.cursor()
        now = datetime.now().isoformat()

        cur.execute("""
            UPDATE tags
            SET source = 'fact', confidence = 1.0, verified_by = ?, last_accessed = ?
            WHERE tag = ? AND source = 'inference'
        """, (verified_by, now, tag))

        affected = cur.rowcount
        self.conn.commit()

        if affected > 0:
            return {
                "status": "verified",
                "tag": tag,
                "now_fact": True,
                "confidence": 1.0,
                "verified_by": verified_by
            }
        return {
            "status": "not_found",
            "message": f"未找到推理标签: {tag}，或它已经是事实"
        }

    @synchronized
    def check_conflict(self, new_tag: str, new_context: str) -> Dict:
        """
        检查新信息是否与已有事实冲突
        """
        cur = self.conn.cursor()

        # 查找相似事实（先转义 LIKE 通配符，避免 '%' 匹配全部）
        like_pattern = f"%{_escape_like(new_tag)}%"
        cur.execute("""
            SELECT tag, context, source, confidence
            FROM tags
            WHERE source = 'fact' AND (tag LIKE ? ESCAPE '\\' OR context LIKE ? ESCAPE '\\')
            LIMIT 5
        """, (like_pattern, like_pattern))

        conflicts = []
        for row in cur.fetchall():
            # 简单的冲突检测：如果标签相同但内容不同
            if row[0] == new_tag and row[1] != new_context:
                conflicts.append({
                    "existing_tag": row[0],
                    "existing_context": row[1],
                    "action_needed": "用户确认新旧信息哪个正确"
                })

        return {
            "has_conflict": len(conflicts) > 0,
            "conflicts": conflicts,
            "resolution": "请用户确认: 保留旧事实还是用新信息覆盖"
        }

    @synchronized
    def get_inference_stats(self) -> Dict:
        """获取推理统计"""
        cur = self.conn.cursor()

        cur.execute("SELECT COUNT(*) FROM tags WHERE source = 'fact'")
        fact_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM tags WHERE source = 'inference'")
        inference_count = cur.fetchone()[0]

        # 已验证的推理：曾是推理、后被用户确认为事实（verified_by 非空）
        cur.execute("""
            SELECT COUNT(*) FROM tags
            WHERE source = 'fact' AND verified_by IS NOT NULL AND verified_by != ''
        """)
        verified_count = cur.fetchone()[0]

        cur.execute("""
            SELECT AVG(confidence) FROM tags WHERE source = 'inference'
        """)
        avg_confidence = cur.fetchone()[0] or 0

        # 验证率 = 已验证 /（已验证 + 待验证推理），之前算的是推理占比，是反的
        denominator = verified_count + inference_count
        verified_rate = round(verified_count / denominator * 100, 1) if denominator > 0 else 0

        return {
            "facts": fact_count,
            "inferences": inference_count,
            "avg_inference_confidence": round(avg_confidence, 2),
            "verified_rate": verified_rate
        }