"""PostgreSQL persistence layer for Snake.

Connection settings are read from environment variables:
DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD.
The game remains playable if PostgreSQL is temporarily unavailable.
"""
import os
from datetime import datetime

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:
    psycopg2 = None
    RealDictCursor = None


class Database:
    def __init__(self):
        self.connection = None
        self.error = None
        self.connect()

    def connect(self):
        if psycopg2 is None:
            self.error = "psycopg2 is not installed"
            return False
        try:
            self.connection = psycopg2.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=os.getenv("DB_PORT", "5432"),
                dbname=os.getenv("DB_NAME", "snake_game"),
                user=os.getenv("DB_USER", "postgres"),
                password=os.getenv("DB_PASSWORD", ""),
                connect_timeout=3,
            )
            self.connection.autocommit = True
            self.create_tables()
            self.error = None
            return True
        except Exception as exc:
            self.connection = None
            self.error = str(exc)
            return False

    def create_tables(self):
        with self.connection.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL
                );
                CREATE TABLE IF NOT EXISTS game_sessions (
                    id SERIAL PRIMARY KEY,
                    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
                    score INTEGER NOT NULL,
                    level_reached INTEGER NOT NULL,
                    played_at TIMESTAMP DEFAULT NOW()
                );
                CREATE INDEX IF NOT EXISTS idx_sessions_score
                    ON game_sessions(score DESC);
            """)

    def ensure_connection(self):
        if self.connection is None or self.connection.closed:
            return self.connect()
        return True

    def get_or_create_player(self, username):
        username = username.strip()[:50]
        if not username or not self.ensure_connection():
            return None
        try:
            with self.connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO players(username) VALUES (%s)
                       ON CONFLICT(username) DO UPDATE SET username=EXCLUDED.username
                       RETURNING id""",
                    (username,),
                )
                return cur.fetchone()[0]
        except Exception as exc:
            self.error = str(exc)
            return None

    def save_result(self, username, score, level):
        player_id = self.get_or_create_player(username)
        if player_id is None:
            return False
        try:
            with self.connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO game_sessions(player_id, score, level_reached)
                       VALUES (%s, %s, %s)""",
                    (player_id, int(score), int(level)),
                )
            return True
        except Exception as exc:
            self.error = str(exc)
            return False

    def personal_best(self, username):
        if not self.ensure_connection():
            return 0
        try:
            with self.connection.cursor() as cur:
                cur.execute("""
                    SELECT COALESCE(MAX(gs.score), 0)
                    FROM game_sessions gs
                    JOIN players p ON p.id = gs.player_id
                    WHERE p.username = %s
                """, (username,))
                return cur.fetchone()[0]
        except Exception as exc:
            self.error = str(exc)
            return 0

    def leaderboard(self, limit=10):
        if not self.ensure_connection():
            return []
        try:
            with self.connection.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT p.username, gs.score, gs.level_reached, gs.played_at
                    FROM game_sessions gs
                    JOIN players p ON p.id = gs.player_id
                    ORDER BY gs.score DESC, gs.played_at ASC
                    LIMIT %s
                """, (limit,))
                return cur.fetchall()
        except Exception as exc:
            self.error = str(exc)
            return []

    def close(self):
        if self.connection and not self.connection.closed:
            self.connection.close()
