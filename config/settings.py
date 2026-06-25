# config/settings.py - 血管状记忆系统配置文件

CONFIG = {
    # L0/L1 标签索引
    "max_tags": 500,
    "forget_days": 90,
    "transparency_threshold": 0.1,
    "auto_inject_tokens": 1500,

    # 向量搜索
    "enable_vector": False,
    "embedding_model": "all-MiniLM-L6-v2",
    "vector_top_k": 3,

    # 遗忘定时
    "auto_forget_interval": 86400,

    # 路径
    "db_path": "memory.db",
    "backup_dir": "backups",

    # API 服务器配置
    "api_host": "127.0.0.1",
    "api_port": 5000,
    "mcp_host": "127.0.0.1",
    "mcp_port": 5001,

    # 推理与事实分离
    "inference_confidence_default": 0.3,
    "fact_confidence_default": 1.0,
}