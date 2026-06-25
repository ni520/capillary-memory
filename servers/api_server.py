# servers/api_server.py - REST API 服务器
# 让 DeepSeek、豆包、普通脚本能通过 HTTP 调用

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, request, jsonify
from flask_cors import CORS
import json

from core.memory import MemorySystem
from config.settings import CONFIG

app = Flask(__name__)
CORS(app)

# 初始化记忆系统
ms = MemorySystem()

# ===== 健康检查 =====

@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "name": "血管状记忆系统 API",
        "version": "3.2.2",
        "status": "running",
        "endpoints": [
            "/remember", "/recall", "/list_tags", "/delete_tag", "/auto_extract",
            "/verify_inference", "/check_conflict", "/inference_stats",
            "/new_session", "/set_session",
            "/create_project", "/add_node", "/complete_node", "/project_summary",
            "/list_projects",
            "/auto_forget"
        ]
    })

# ===== 点状记忆 =====

@app.route("/remember", methods=["POST"])
def api_remember():
    data = request.json
    tag = data.get("tag")
    context = data.get("context")
    mem_type = data.get("type", "fact")
    importance = data.get("importance", 0.5)
    source = data.get("source", "fact")
    confidence = data.get("confidence")
    if not tag or not context:
        return jsonify({"error": "tag 和 context 不能为空"}), 400
    if confidence is None and source == 'inference':
        confidence = CONFIG.get('inference_confidence_default', 0.3)
    elif confidence is None:
        confidence = CONFIG.get('fact_confidence_default', 1.0)
    return jsonify(ms.remember_tag(tag, context, mem_type, importance, None, source, confidence))

@app.route("/recall", methods=["POST"])
def api_recall():
    data = request.json
    keyword = data.get("keyword")
    if not keyword:
        return jsonify({"error": "keyword 不能为空"}), 400
    return jsonify(ms.recall(keyword))

@app.route("/list_tags", methods=["GET"])
def api_list_tags():
    return jsonify(ms.list_tags())

@app.route("/delete_tag", methods=["POST"])
def api_delete_tag():
    data = request.json
    tag = data.get("tag")
    if not tag:
        return jsonify({"error": "tag 不能为空"}), 400
    return jsonify(ms.delete_tag(tag))

@app.route("/auto_extract", methods=["POST"])
def api_auto_extract():
    data = request.json
    text = data.get("text")
    if not text:
        return jsonify({"error": "text 不能为空"}), 400
    return jsonify(ms.auto_extract(text))

# ===== 推理验证 =====

@app.route("/verify_inference", methods=["POST"])
def api_verify_inference():
    data = request.json
    tag = data.get("tag")
    session_id = data.get("session_id", "api_user")
    if not tag:
        return jsonify({"error": "tag 不能为空"}), 400
    return jsonify(ms.verify_inference(tag, session_id))

@app.route("/check_conflict", methods=["POST"])
def api_check_conflict():
    data = request.json
    tag = data.get("tag")
    context = data.get("context")
    if not tag or not context:
        return jsonify({"error": "tag 和 context 不能为空"}), 400
    return jsonify(ms.check_conflict(tag, context))

@app.route("/inference_stats", methods=["GET"])
def api_inference_stats():
    return jsonify(ms.get_inference_stats())

# ===== 会话组 =====

@app.route("/new_session", methods=["POST"])
def api_new_session():
    return jsonify(ms.new_session())

@app.route("/set_session", methods=["POST"])
def api_set_session():
    data = request.json
    group_id = data.get("group_id")
    if not group_id:
        return jsonify({"error": "group_id 不能为空"}), 400
    return jsonify(ms.set_session_group(group_id))

# ===== 项目层 =====

@app.route("/create_project", methods=["POST"])
def api_create_project():
    data = request.json
    name = data.get("name")
    if not name:
        return jsonify({"error": "name 不能为空"}), 400
    return jsonify(ms.create_project(name))

@app.route("/add_node", methods=["POST"])
def api_add_node():
    data = request.json
    project_id = data.get("project_id")
    name = data.get("name")
    parent_id = data.get("parent_id")
    if project_id is None or not name:
        return jsonify({"error": "project_id 和 name 不能为空"}), 400
    return jsonify(ms.add_node(int(project_id), name, parent_id))

@app.route("/complete_node", methods=["POST"])
def api_complete_node():
    data = request.json
    node_id = data.get("node_id")
    summary = data.get("summary")
    if node_id is None or not summary:
        return jsonify({"error": "node_id 和 summary 不能为空"}), 400
    return jsonify(ms.complete_node(int(node_id), summary))

@app.route("/project_summary", methods=["POST"])
def api_project_summary():
    data = request.json
    project_id = data.get("project_id")
    if project_id is None:
        return jsonify({"error": "project_id 不能为空"}), 400
    return jsonify(ms.project_summary(int(project_id)))

@app.route("/list_projects", methods=["GET"])
def api_list_projects():
    return jsonify(ms.list_projects())

# ===== 自动遗忘 =====

@app.route("/auto_forget", methods=["POST"])
def api_auto_forget():
    return jsonify(ms.auto_forget())


if __name__ == "__main__":
    host = CONFIG.get("api_host", "127.0.0.1")
    port = CONFIG.get("api_port", 5000)
    print(f"🩸 血管状记忆系统 API 服务器启动中...")
    print(f"   版本: 3.2.2")
    print(f"   数据库: memory.db")
    print(f"   http://{host}:{port}")
    print("   按 Ctrl+C 停止")
    app.run(host=host, port=port, debug=False)