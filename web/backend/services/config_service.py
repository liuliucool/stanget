"""Configuration management service backed by SQLite."""

from __future__ import annotations

from sqlalchemy.orm import Session

from tradingagents.dataflows.db_models import CollectorConfig


# Default configuration values
DEFAULT_CONFIGS: list[dict] = [
    {"key": "anti_scrape_enabled", "value": "true", "category": "anti_scrape", "description": "启用反爬虫机制"},
    {"key": "anti_scrape_default_delay", "value": "0.5", "category": "anti_scrape", "description": "默认请求间隔(秒)"},
    {"key": "anti_scrape_user_agent", "value": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "category": "anti_scrape", "description": "User-Agent 请求头"},
    {"key": "max_concurrent_collectors", "value": "5", "category": "general", "description": "最大并发采集数"},
    {"key": "auto_backup_before_force", "value": "true", "category": "general", "description": "强制同步前自动备份"},
    {"key": "retry_max_attempts", "value": "3", "category": "general", "description": "最大重试次数"},
    {"key": "retry_delay_min", "value": "2.0", "category": "general", "description": "重试最小延迟(秒)"},
    {"key": "retry_delay_max", "value": "5.0", "category": "general", "description": "重试最大延迟(秒)"},
    {"key": "data_stale_hours", "value": "24", "category": "general", "description": "数据过期阈值(小时)"},
]


class ConfigService:
    """CRUD operations for collector_config table."""

    def seed_defaults(self, db: Session) -> None:
        """Seed default config values if not already present."""
        for cfg in DEFAULT_CONFIGS:
            existing = db.query(CollectorConfig).filter(CollectorConfig.key == cfg["key"]).first()
            if not existing:
                db.add(CollectorConfig(**cfg))
        db.commit()

    def get_all(self, db: Session) -> list[dict]:
        """Return all config entries ordered by category then key."""
        rows = db.query(CollectorConfig).order_by(CollectorConfig.category, CollectorConfig.key).all()
        return [
            {
                "key": r.key,
                "value": r.value,
                "category": r.category,
                "description": r.description,
            }
            for r in rows
        ]

    def get(self, db: Session, key: str) -> str | None:
        """Get a config value by key, or None if not found."""
        row = db.query(CollectorConfig).filter(CollectorConfig.key == key).first()
        return row.value if row else None

    def get_bool(self, db: Session, key: str, default: bool = False) -> bool:
        """Get a config value interpreted as boolean."""
        val = self.get(db, key)
        if val is None:
            return default
        return val.lower() in ("true", "1", "yes")

    def get_float(self, db: Session, key: str, default: float = 0.0) -> float:
        """Get a config value interpreted as float."""
        val = self.get(db, key)
        if val is None:
            return default
        try:
            return float(val)
        except ValueError:
            return default

    def get_int(self, db: Session, key: str, default: int = 0) -> int:
        """Get a config value interpreted as int."""
        val = self.get(db, key)
        if val is None:
            return default
        try:
            return int(val)
        except ValueError:
            return default

    def set(self, db: Session, key: str, value: str) -> None:
        """Create or update a config value."""
        row = db.query(CollectorConfig).filter(CollectorConfig.key == key).first()
        if row:
            row.value = value
        else:
            db.add(CollectorConfig(key=key, value=value))
        db.commit()

    def reset_all(self, db: Session) -> None:
        """Delete all configs and re-seed defaults."""
        db.query(CollectorConfig).delete()
        db.commit()
        self.seed_defaults(db)
