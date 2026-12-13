# core/db.py - 数据库连接与初始化

import functools
import sqlite3
import threading
import os
from config.settings import CONFIG

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, CONFIG.get("db_path", "memory.db"))
BACKUP_DIR = os.path.join(BASE_DIR, CONFIG.get("backup_dir", "backups"))
os.makedirs(BACKUP_DIR, exist_ok=True)


def synchronized(method):
    """Run a Database-backed method under the shared connection lock.

    The sqlite connection is created once in the main thread, but Flask
    (REST API) and FastMCP serve requests in worker threads. With
    check_same_thread=False the connection may be used from any thread,
    but concurrent use must still be serialized or writes hit
    "database is locked". Every method that touches the connection must
    be wrapped with this. RLock (not Lock): methods call each other and
    helpers (e.g. auto_extract -> remember_tag), so it must re-enter.
    """
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        with self.db.lock:
            return method(self, *args, **kwargs)
    return wrapper


class Database:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            # One process-wide lock for the single shared connection.
            cls._instance.lock = threading.RLock()
            cls._instance.conn = None
            cls._instance.init_db()
        return cls._instance

    def init_db(self):
        # check_same_thread=False: the connection is created in the main
        # thread but used from Flask/FastMCP worker threads. All access
        # is serialized through self.lock (see synchronized), so this
        # is safe.
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()

    def _create_tables(self):
        cur = self.conn.cursor()

        # tags 表：增加 source, confidence, verified_by
        cur.execute('''
            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY,
                tag TEXT,
                timestamp DATETIME,
                context TEXT,
                type TEXT DEFAULT 'fact',
                layer TEXT DEFAULT 'L0',
                visibility REAL DEFAULT 1.0,
                importance REAL DEFAULT 0.5,
                last_accessed DATETIME,
                access_count INTEGER DEFAULT 1,
                trigger_keywords TEXT,
                embedding TEXT,
                session_group TEXT,
                source TEXT DEFAULT 'fact',
                confidence REAL DEFAULT 1.0,
                verified_by TEXT
            )
        ''')

        cur.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY,
                name TEXT,
                status TEXT
            )
        ''')

        cur.execute('''
            CREATE TABLE IF NOT EXISTS nodes (
                id INTEGER PRIMARY KEY,
                project_id INTEGER,
                name TEXT,
                status TEXT,
                summary TEXT,
                parent_id INTEGER,
                created_at DATETIME,
                completed_at DATETIME
            )
        ''')

        cur.execute('''
            CREATE TABLE IF NOT EXISTS blood_flow (
                project_id INTEGER,
                active_node_id INTEGER,
                updated_at DATETIME
            )
        ''')

        cur.execute('''
            CREATE TABLE IF NOT EXISTS scene_packs (
                id INTEGER PRIMARY KEY,
                tag TEXT UNIQUE,
                forward_chain TEXT,
                backward_chain TEXT,
                emotion TEXT,
                variants TEXT,
                is_dynamic INTEGER DEFAULT 0,
                usage_count INTEGER DEFAULT 0
            )
        ''')

        cur.execute('''
            CREATE TABLE IF NOT EXISTS chat_logs (
                id INTEGER PRIMARY KEY,
                session_id TEXT,
                timestamp DATETIME,
                raw_text TEXT,
                tags TEXT,
                embedding TEXT
            )
        ''')

        cur.execute('''
            CREATE TABLE IF NOT EXISTS tag_log_links (
                tag_id INTEGER,
                log_id INTEGER,
                PRIMARY KEY (tag_id, log_id)
            )
        ''')

        cur.execute('''
            CREATE VIRTUAL TABLE IF NOT EXISTS tags_fts USING fts5(
                tag, context, trigger_keywords
            )
        ''')

        cur.execute('''
            CREATE TABLE IF NOT EXISTS user_profile (
                id INTEGER PRIMARY KEY,
                key TEXT UNIQUE,
                value TEXT,
                timestamp DATETIME
            )
        ''')

        cur.execute("CREATE INDEX IF NOT EXISTS idx_tags_layer ON tags(layer)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_tags_visibility ON tags(visibility)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_tags_last ON tags(last_accessed)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_tags_session ON tags(session_group)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_tags_source ON tags(source)")
        self.conn.commit()

    def get_conn(self):
        return self.conn

    def close(self):
        if self.conn:
            self.conn.close()