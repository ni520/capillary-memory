# core/memory.py - 核心记忆引擎（已修复中文搜索 + session_group）

import json
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from config.settings import CONFIG
from core.db import Database, synchronized
from core.models import Tag, Node, Project
from core.inference import InferenceEngine
from utils.text_utils import TextUtils
from core.scene_packs import SCENE_PACKS


def _escape_like(keyword: str) -> str:
    """转义 LIKE 通配符：用户输入的百分号、下划线、反斜杠不应被当作通配符"""
    return keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class MemorySystem:
    """血管状记忆系统核心"""

    def __init__(self):
        self.db = Database()
        self.conn = self.db.get_conn()
        self.inference = InferenceEngine()
        self.text_utils = TextUtils()
        self._force_new_session = False
        self._target_session_group = None
        self._init_scene_packs()

    @synchronized
    def _init_scene_packs(self):
        """初始化场景包到数据库"""
        cur = self.conn.cursor()
        for tag, data in SCENE_PACKS.items():
            cur.execute(
                """INSERT OR IGNORE INTO scene_packs
                   (tag, forward_chain, backward_chain, emotion, variants, is_dynamic)
                   VALUES (?, ?, ?, ?, ?, 0)""",
                (tag, data["forward"], data["backward"], data["emotion"], json.dumps(data["variants"]))
            )
        self.conn.commit()

    # ===== 会话组管理 =====
    @synchronized
    def _get_active_session_group(self) -> str:
        try:
            if self._force_new_session:
                self._force_new_session = False
                return f"sess_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
            if self._target_session_group:
                return self._target_session_group
            cur = self.conn.cursor()
            now = datetime.now()
            cur.execute("""
                SELECT session_group, MAX(timestamp) FROM tags
                WHERE session_group IS NOT NULL
                GROUP BY session_group
                ORDER BY MAX(timestamp) DESC LIMIT 1
            """)
            row = cur.fetchone()
            if row:
                last_time = datetime.fromisoformat(row[1])
                if (now - last_time).total_seconds() < 1800:
                    return row[0]
            return f"sess_{now.strftime('%Y%m%d_%H%M%S_%f')}"
        except Exception:
            return f"sess_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"

    @synchronized
    def _get_session_tags(self, session_group: str) -> Dict:
        try:
            cur = self.conn.cursor()
            result = {"L0": [], "L1": [], "L2": []}
            cur.execute("""
                SELECT tag, context, layer FROM tags
                WHERE session_group = ?
                ORDER BY layer, timestamp DESC
            """, (session_group,))
            rows = cur.fetchall()
            for r in rows:
                layer = r[2] if r[2] in ["L0", "L1"] else "L2"
                result[layer].append({"tag": r[0], "context": r[1]})
            return result
        except Exception:
            return {"L0": [], "L1": [], "L2": []}

    @synchronized
    def new_session(self) -> Dict:
        self._force_new_session = True
        self._target_session_group = None
        return {"status": "✅ 已切换到新话题"}

    @synchronized
    def set_session_group(self, group_id: str) -> Dict:
        if not group_id:
            return {"status": "error", "message": "会话组ID不能为空"}
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT COUNT(*) FROM tags WHERE session_group = ?", (group_id,))
            if cur.fetchone()[0] == 0:
                return {"status": "error", "message": f"会话组 {group_id} 不存在"}
            self._target_session_group = group_id
            self._force_new_session = False
            return {"status": "ok", "session_group": group_id}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    # ===== 记忆操作 =====
    @synchronized
    def remember_tag(self, tag: str, context: str, mem_type: str = 'fact',
                     importance: float = 0.5, session_id: str = None,
                     source: str = 'fact', confidence: float = None) -> Dict:
        if not tag or not context:
            return {"error": "标签和内容不能为空"}

        try:
            cur = self.conn.cursor()
            now = datetime.now().isoformat()
            session_group = self._get_active_session_group()

            if source == 'inference':
                if confidence is None:
                    confidence = CONFIG.get('inference_confidence_default', 0.3)
                elif confidence > 0.9:
                    confidence = 0.9
            else:
                confidence = CONFIG.get('fact_confidence_default', 1.0)

            trigger_words = re.findall(r'[\u4e00-\u9fa5]{2,}', context)[:5]
            trigger_keywords = json.dumps(trigger_words) if trigger_words else '[]'

            # 已存在同名标签则更新，不再重复插入
            cur.execute("SELECT id, layer FROM tags WHERE tag = ?", (tag,))
            existing = cur.fetchone()
            if existing:
                cur.execute(
                    """UPDATE tags SET context = ?, type = ?, importance = ?,
                       last_accessed = ?, access_count = access_count + 1,
                       trigger_keywords = ?, session_group = ?, source = ?,
                       confidence = ? WHERE id = ?""",
                    (context, mem_type, importance, now, trigger_keywords,
                     session_group, source, confidence, existing[0])
                )
                self.conn.commit()
                cur.execute("UPDATE tags_fts SET context = ?, trigger_keywords = ? WHERE tag = ?",
                           (context, trigger_keywords, tag))
                self.conn.commit()
                return {
                    "status": "已更新",
                    "tag": tag,
                    "layer": existing[1],
                    "source": source,
                    "confidence": confidence,
                    "tag_id": existing[0],
                    "session_group": session_group,
                    "updated": True
                }

            cur.execute("SELECT COUNT(*) FROM tags WHERE layer='L0'")
            l0_count = cur.fetchone()[0]
            layer = 'L0' if l0_count < 8 else 'L1'
            visibility = 1.0 if layer == 'L0' else 0.5

            cur.execute(
                """INSERT INTO tags (tag, timestamp, context, type, layer, visibility,
                   importance, last_accessed, access_count, trigger_keywords,
                   session_group, source, confidence, verified_by)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (tag, now, context, mem_type, layer, visibility, importance,
                 now, 1, trigger_keywords, session_group, source, confidence, session_id or '')
            )
            self.conn.commit()
            tag_id = cur.lastrowid

            # 插入 FTS5（保留以备后用，但搜索已改用 LIKE）
            cur.execute("INSERT INTO tags_fts (tag, context, trigger_keywords) VALUES (?, ?, ?)",
                       (tag, context, trigger_keywords))

            cur.execute("UPDATE scene_packs SET usage_count = usage_count + 1 WHERE tag = ?", (tag,))
            self.conn.commit()

            return {
                "status": "记住啦",
                "tag": tag,
                "layer": layer,
                "source": source,
                "confidence": confidence,
                "tag_id": tag_id,
                "session_group": session_group
            }
        except Exception as e:
            return {"error": f"保存记忆失败: {e}"}

    @synchronized
    def recall(self, keyword: str, session_group: str = None) -> Dict:
        if not keyword or keyword.strip() == "":
            return {"status": "error", "message": "关键词不能为空"}

        try:
            cur = self.conn.cursor()
            results = {"facts": [], "inferences": [], "L2": []}
            reasoning_text = ""

            # 使用 LIKE 模糊匹配（支持中文）；先转义用户输入中的 % _ \，
            # 否则 recall('%') 会把整个记忆库拖出来
            like_pattern = f"%{_escape_like(keyword)}%"

            # 查询 L0
            cur.execute("""
                SELECT id, tag, context, timestamp, type, visibility, importance,
                       trigger_keywords, session_group, source, confidence
                FROM tags
                WHERE layer = 'L0' AND (tag LIKE ? ESCAPE '\\' OR context LIKE ? ESCAPE '\\')
                ORDER BY importance DESC, access_count DESC
                LIMIT 20
            """, (like_pattern, like_pattern))
            l0_rows = cur.fetchall()

            # 查询 L1
            cur.execute("""
                SELECT id, tag, context, timestamp, type, visibility, importance,
                       trigger_keywords, session_group, source, confidence
                FROM tags
                WHERE layer = 'L1' AND (tag LIKE ? ESCAPE '\\' OR context LIKE ? ESCAPE '\\')
                ORDER BY visibility DESC, importance DESC
                LIMIT 20
            """, (like_pattern, like_pattern))
            l1_rows = cur.fetchall()

            # 合并结果（L0 优先）
            rows = l0_rows + l1_rows

            for r in rows:
                self._update_access(r[0])

                item = {
                    "tag": r[1],
                    "context": r[2],
                    "visibility": r[5],
                    "importance": r[6],
                    "source": r[9],
                    "confidence": r[10] if len(r) > 10 else 1.0,
                    "session_group": r[8] if len(r) > 8 else None  # 关键修复：加上 session_group
                }

                if r[9] == 'fact':
                    results["facts"].append(item)
                else:
                    results["inferences"].append(item)

            # 只有显式指定会话组时才按会话组过滤，不再静默丢弃其他会话的匹配
            if session_group:
                results["facts"] = [f for f in results["facts"] if f.get("session_group") == session_group]
                results["inferences"] = [i for i in results["inferences"] if i.get("session_group") == session_group]

            # 场景推理
            scene = self._trigger_scene_reasoning(keyword)
            if scene:
                reasoning_text += f"【场景推理】标签「{keyword}」触发：\n"
                reasoning_text += f"  正向链：{scene['forward']}\n"
                reasoning_text += f"  反向链：{scene['backward']}\n"
                reasoning_text += f"  情绪：{scene['emotion']}\n"

            # L2 兜底
            if not results["facts"] and not results["inferences"]:
                cur.execute("""
                    SELECT raw_text, timestamp, tags FROM chat_logs
                    WHERE raw_text LIKE ? ESCAPE '\\'
                    ORDER BY timestamp DESC LIMIT 5
                """, ('%' + _escape_like(keyword) + '%',))
                l2_rows = cur.fetchall()
                for r in l2_rows:
                    results["L2"].append({"text": r[0], "timestamp": r[1], "tags": r[2]})

            message = ""
            if results["facts"]:
                message += f"✅ 事实 ({len(results['facts'])}条): 用户确认过的信息\n"
            if results["inferences"]:
                message += f"⚠️ 推理 ({len(results['inferences'])}条): 系统推测，需用户确认\n"
            if results["L2"]:
                message += f"📁 原始记录 ({len(results['L2'])}条): 完整对话存档\n"

            return {
                "status": "recall_complete",
                "results": results,
                "reasoning": reasoning_text,
                "message": message,
                "total": len(results["facts"]) + len(results["inferences"]) + len(results["L2"])
            }
        except Exception as e:
            return {"status": "error", "message": f"搜索失败: {e}"}

    @synchronized
    def _update_access(self, tag_id: int):
        try:
            cur = self.conn.cursor()
            cur.execute("""
                UPDATE tags SET last_accessed = ?, access_count = access_count + 1
                WHERE id = ?
            """, (datetime.now().isoformat(), tag_id))
            self.conn.commit()
        except Exception:
            pass

    @synchronized
    def _trigger_scene_reasoning(self, keyword: str):
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT tag, forward_chain, backward_chain, emotion, variants FROM scene_packs WHERE ? LIKE '%' || tag || '%'", (keyword,))
            scene = cur.fetchone()
            if scene:
                return {
                    "tag": scene[0],
                    "forward": scene[1],
                    "backward": scene[2],
                    "emotion": scene[3],
                    "variants": json.loads(scene[4]) if scene[4] else []
                }
            return None
        except Exception:
            return None

    # ===== 自动提取记忆 =====
    @synchronized
    def auto_extract(self, text: str) -> Dict:
        if not text or len(text.strip()) < 2:
            return {"status": "skipped", "reason": "文本太短"}

        should_save, importance = self.text_utils.should_remember(text)
        if not should_save:
            return {"status": "skipped", "reason": "日常信息，不存入记忆"}

        try:
            keywords = self.text_utils.extract_keywords(text)
            if not keywords:
                return {"status": "skipped", "reason": "未提取到有效关键词"}

            results = []
            for tag in keywords[:3]:
                cur = self.conn.cursor()
                cur.execute("SELECT id FROM tags WHERE tag = ?", (tag,))
                if not cur.fetchone():
                    result = self.remember_tag(
                        tag, text, mem_type='auto',
                        importance=importance, source='inference',
                        confidence=CONFIG.get('inference_confidence_default', 0.3)
                    )
                    results.append(result)

            return {
                "status": "extract_complete",
                "extracted": results,
                "source": "inference",
                "confidence": CONFIG.get('inference_confidence_default', 0.3),
                "importance": importance
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}

    # ===== 推理验证接口 =====
    @synchronized
    def verify_inference(self, tag: str, session_id: str) -> Dict:
        return self.inference.verify_inference(tag, session_id)

    @synchronized
    def check_conflict(self, tag: str, context: str) -> Dict:
        return self.inference.check_conflict(tag, context)

    @synchronized
    def get_inference_stats(self) -> Dict:
        return self.inference.get_inference_stats()

    # ===== 自动遗忘 =====
    @synchronized
    def auto_forget(self) -> Dict:
        try:
            cur = self.conn.cursor()
            now = datetime.now()

            # 分批处理，避免大数据量时 OOM
            batch_size = 1000
            offset = 0
            while True:
                cur.execute("SELECT id, last_accessed, access_count, layer FROM tags LIMIT ? OFFSET ?", 
                           (batch_size, offset))
                rows = cur.fetchall()
                if not rows:
                    break
                    
                for r in rows:
                    if r[1]:
                        last = datetime.fromisoformat(r[1])
                        days = (now - last).days
                        visibility = max(0, 1 - (days / CONFIG["forget_days"]))
                        cur.execute("UPDATE tags SET visibility = ? WHERE id = ?", (visibility, r[0]))
                
                offset += batch_size

            cur.execute("UPDATE tags SET layer='L1' WHERE layer='L0' AND visibility < 0.1 AND type != 'preference'")

            # 先归档并删除已彻底遗忘的标签（visibility = 0），再给 L0 补位。
            # 顺序反了会导致死亡标签被提回 L0 且 visibility 被重置为 1.0，
            # 等于把已经忘掉的记忆复活。
            cur.execute("""
                INSERT INTO chat_logs (session_id, timestamp, raw_text, tags)
                SELECT 'archived_' || id, timestamp, context, '["' || tag || '"]'
                FROM tags
                WHERE visibility = 0 AND type != 'preference'
            """)
            archived = cur.rowcount
            cur.execute("DELETE FROM tags WHERE visibility = 0 AND type != 'preference'")

            cur.execute("SELECT COUNT(*) FROM tags WHERE layer='L0'")
            l0_count = cur.fetchone()[0]
            promoted = 0
            if l0_count < 8:
                needed = 8 - l0_count
                cur.execute("""
                    SELECT id FROM tags
                    WHERE layer='L1' AND type != 'preference' AND visibility > 0
                    ORDER BY visibility DESC, access_count DESC
                    LIMIT ?
                """, (needed,))
                for r in cur.fetchall():
                    # 只提升层级，不重置透明度：保留衰减后的值
                    cur.execute("UPDATE tags SET layer='L0' WHERE id=?", (r[0],))
                    promoted += 1

            self.conn.commit()
            return {
                "status": "forget_complete",
                "archived": archived,
                "promoted": promoted,
                "current_l0": cur.execute("SELECT COUNT(*) FROM tags WHERE layer='L0'").fetchone()[0]
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}

    # ===== 用户画像 =====
    @synchronized
    def set_user_profile(self, key: str, value: str) -> Dict:
        try:
            cur = self.conn.cursor()
            cur.execute("INSERT OR REPLACE INTO user_profile (key, value, timestamp) VALUES (?, ?, ?)",
                       (key, value, datetime.now().isoformat()))
            self.conn.commit()
            return {"status": "画像已更新", "key": key, "value": value}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    @synchronized
    def get_user_profile(self, key: str = None) -> Dict:
        try:
            cur = self.conn.cursor()
            if key:
                cur.execute("SELECT key, value FROM user_profile WHERE key = ?", (key,))
            else:
                cur.execute("SELECT key, value FROM user_profile ORDER BY timestamp DESC")
            rows = cur.fetchall()
            return {r[0]: r[1] for r in rows}
        except Exception as e:
            return {}

    # ===== 自动注入上下文 =====
    @synchronized
    def inject_context(self, user_input: str = None) -> str:
        """生成自动注入的上下文（L0+L1+画像+场景推理）"""
        try:
            current_session = self._get_active_session_group()
            context_parts = []
            cur = self.conn.cursor()

            cur.execute("""
                SELECT DISTINCT tag, context FROM tags
                WHERE layer='L0' AND session_group = ?
                ORDER BY importance DESC, visibility DESC
                LIMIT 8
            """, (current_session,))
            l0_tags = cur.fetchall()
            if l0_tags:
                context_parts.append("【L0核心记忆】\n" + "\n".join([f"- {t[0]}: {t[1]}" for t in l0_tags]))

            cur.execute("""
                SELECT DISTINCT tag, context FROM tags
                WHERE layer='L1' AND session_group = ?
                ORDER BY visibility DESC, importance DESC
                LIMIT 10
            """, (current_session,))
            l1_tags = cur.fetchall()
            if l1_tags:
                context_parts.append("【L1辅助记忆】\n" + "\n".join([f"- {t[0]}: {t[1]}" for t in l1_tags]))

            profile = self.get_user_profile()
            if profile:
                context_parts.append("【用户画像】\n" + "\n".join([f"- {k}: {v}" for k, v in list(profile.items())[:3]]))

            if user_input:
                keywords = re.findall(r'[\u4e00-\u9fa5]{2,}', user_input)
                for kw in keywords[:3]:
                    scene = self._trigger_scene_reasoning(kw)
                    if scene:
                        context_parts.append(f"【场景推理】检测到“{kw}”\n  正向：{scene['forward']}\n  反向：{scene['backward']}\n  情绪：{scene['emotion']}")
                        break

            context_parts.append("【提示】需要更详细的原始记录？输入「调取原始记录 关键词」")
            return "\n\n".join(context_parts)
        except Exception as e:
            return f"⚠️ 生成上下文失败: {e}"

    # ===== 其他 =====
    @synchronized
    def list_tags(self) -> Dict:
        try:
            cur = self.conn.cursor()
            cur.execute("""
                SELECT tag, context, layer, visibility, importance, access_count, session_group, source, confidence
                FROM tags ORDER BY layer, visibility DESC
            """)
            rows = cur.fetchall()
            return {
                "tags": [{
                    "tag": r[0],
                    "context": r[1],
                    "layer": r[2],
                    "visibility": r[3],
                    "importance": r[4],
                    "access_count": r[5],
                    "session_group": r[6],
                    "source": r[7],
                    "confidence": r[8]
                } for r in rows]
            }
        except Exception as e:
            return {"error": str(e)}

    @synchronized
    def delete_tag(self, tag: str) -> Dict:
        if not tag:
            return {"error": "标签名不能为空"}
        try:
            cur = self.conn.cursor()
            cur.execute("DELETE FROM tags WHERE tag = ?", (tag,))
            cur.execute("DELETE FROM tags_fts WHERE tag = ?", (tag,))
            self.conn.commit()
            return {"status": f"已删除标签: {tag}"}
        except Exception as e:
            return {"error": str(e)}

    # ===== 项目层 =====
    @synchronized
    def create_project(self, name: str) -> Dict:
        if not name:
            return {"error": "项目名称不能为空"}
        try:
            cur = self.conn.cursor()
            cur.execute("INSERT INTO projects (name, status) VALUES (?, ?)", (name, 'active'))
            self.conn.commit()
            project_id = cur.lastrowid
            cur.execute("INSERT INTO nodes (project_id, name, status, created_at) VALUES (?, ?, ?, ?)",
                       (project_id, '根节点', 'active', datetime.now().isoformat()))
            self.conn.commit()
            root_id = cur.lastrowid
            cur.execute("INSERT INTO blood_flow (project_id, active_node_id, updated_at) VALUES (?, ?, ?)",
                       (project_id, root_id, datetime.now().isoformat()))
            self.conn.commit()
            return {"project_id": project_id, "root_node_id": root_id}
        except Exception as e:
            return {"error": str(e)}

    @synchronized
    def add_node(self, project_id: int, name: str, parent_id: int = None) -> Dict:
        if not name:
            return {"error": "节点名称不能为空"}
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT id FROM projects WHERE id = ?", (project_id,))
            if not cur.fetchone():
                return {"error": f"项目 ID {project_id} 不存在"}
            cur.execute("INSERT INTO nodes (project_id, name, status, parent_id, created_at) VALUES (?, ?, ?, ?, ?)",
                       (project_id, name, 'active', parent_id, datetime.now().isoformat()))
            self.conn.commit()
            node_id = cur.lastrowid
            cur.execute("UPDATE blood_flow SET active_node_id = ?, updated_at = ? WHERE project_id = ?",
                       (node_id, datetime.now().isoformat(), project_id))
            if cur.rowcount == 0:
                cur.execute("INSERT INTO blood_flow (project_id, active_node_id, updated_at) VALUES (?, ?, ?)",
                           (project_id, node_id, datetime.now().isoformat()))
            self.conn.commit()
            return {"node_id": node_id}
        except Exception as e:
            return {"error": str(e)}

    @synchronized
    def complete_node(self, node_id: int, summary: str) -> Dict:
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT id FROM nodes WHERE id = ?", (node_id,))
            if not cur.fetchone():
                return {"error": f"节点 ID {node_id} 不存在"}
            cur.execute("UPDATE nodes SET status = 'completed', summary = ?, completed_at = ? WHERE id = ?",
                       (summary, datetime.now().isoformat(), node_id))
            self.conn.commit()
            return {"status": "✅ 节点已完成", "node_id": node_id}
        except Exception as e:
            return {"error": str(e)}

    @synchronized
    def project_summary(self, project_id: int) -> Dict:
        try:
            cur = self.conn.cursor()
            cur.execute("""
                SELECT id, name, summary, status, completed_at
                FROM nodes WHERE project_id = ? AND status = 'completed'
                ORDER BY completed_at
            """, (project_id,))
            rows = cur.fetchall()
            return {
                "project_id": project_id,
                "nodes": [{
                    "node_id": r[0],
                    "name": r[1],
                    "summary": r[2],
                    "status": r[3],
                    "completed_at": r[4]
                } for r in rows]
            }
        except Exception as e:
            return {"error": str(e)}

    @synchronized
    def list_projects(self) -> Dict:
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT id, name, status FROM projects")
            return {"projects": [{"id": r[0], "name": r[1], "status": r[2]} for r in cur.fetchall()]}
        except Exception as e:
            return {"error": str(e)}

    @synchronized
    def get_active_node(self, project_id: int) -> Dict:
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT active_node_id FROM blood_flow WHERE project_id = ?", (project_id,))
            row = cur.fetchone()
            if not row:
                return {"error": f"项目 {project_id} 没有活跃节点"}
            cur.execute("SELECT id, name, status FROM nodes WHERE id = ?", (row[0],))
            node = cur.fetchone()
            return {"active_node_id": node[0], "name": node[1], "status": node[2]}
        except Exception as e:
            return {"error": str(e)}