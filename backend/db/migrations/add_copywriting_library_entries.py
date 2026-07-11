"""
数据库迁移：创建文案库表 copywriting_library_entries

原因：文案库接口已上线，但数据库尚未建表，导致列表查询报
Table 'sfire_admin.copywriting_library_entries' doesn't exist

执行方式：
    cd backend && python -m db.migrations.add_copywriting_library_entries
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from sqlalchemy import text
from loguru import logger

from db.session import init_db, close_db


async def upgrade():
    """创建 copywriting_library_entries 表（若不存在）"""
    from db.session import engine

    if engine is None:
        raise RuntimeError("Database not initialized")

    async with engine.begin() as conn:
        # 检查表是否已存在（MySQL）
        result = await conn.execute(
            text("""
                SELECT COUNT(*) FROM information_schema.TABLES
                WHERE TABLE_SCHEMA = DATABASE()
                AND TABLE_NAME = 'copywriting_library_entries'
            """)
        )
        exists = result.scalar() > 0

        if exists:
            logger.info("copywriting_library_entries 表已存在，跳过迁移")
            return

        logger.info("正在创建 copywriting_library_entries 表...")
        await conn.execute(
            text("""
                CREATE TABLE copywriting_library_entries (
                    id BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
                    tenant_id BIGINT NOT NULL DEFAULT 1 COMMENT '租户ID',
                    user_id BIGINT NOT NULL COMMENT '用户ID',
                    -- projects.id 为 bigint unsigned，外键类型必须一致
                    project_id BIGINT UNSIGNED NOT NULL COMMENT '项目/IP ID',
                    content TEXT NOT NULL COMMENT '文案正文',
                    tags JSON NULL COMMENT '标签数组（JSON格式）',
                    status VARCHAR(20) NOT NULL DEFAULT 'todo' COMMENT '状态：draft/todo/published/archived',
                    views INT NULL COMMENT '播放/曝光量（可选）',
                    likes INT NULL COMMENT '点赞数（可选）',
                    comments INT NULL COMMENT '评论数（可选）',
                    shares INT NULL COMMENT '转发/分享数（可选）',
                    published_at DATETIME NULL COMMENT '发布时间（可选）',
                    created_at DATETIME NULL COMMENT '创建时间',
                    updated_at DATETIME NULL COMMENT '更新时间',
                    PRIMARY KEY (id),
                    CONSTRAINT fk_cle_tenant_id FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE RESTRICT,
                    CONSTRAINT fk_cle_user_id FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    CONSTRAINT fk_cle_project_id FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                    INDEX ix_cle_tenant_id (tenant_id),
                    INDEX ix_cle_user_id (user_id),
                    INDEX ix_cle_project_id (project_id),
                    INDEX ix_cle_user_project (user_id, project_id),
                    INDEX ix_cle_status (status),
                    INDEX ix_cle_created_at (created_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文案库条目表（按用户+项目隔离）'
            """)
        )
        logger.info("迁移完成：copywriting_library_entries 表已创建")


async def main():
    await init_db()
    try:
        await upgrade()
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
