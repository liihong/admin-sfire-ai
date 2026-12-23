"""
数据库迁移：项目协作与排产相关表

创建表（若不存在）：
- project_members
- production_tasks
- production_task_assignees

执行方式：
    cd backend && python -m db.migrations.add_project_collaboration_tables
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from sqlalchemy import text
from loguru import logger

from db.session import init_db, close_db


async def _table_exists(conn, table_name: str) -> bool:
    result = await conn.execute(
        text("""
            SELECT COUNT(*) FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = DATABASE()
            AND TABLE_NAME = :table_name
        """),
        {"table_name": table_name},
    )
    return (result.scalar() or 0) > 0


async def upgrade():
    """创建协作与排产表（若不存在）"""
    from db.session import engine

    if engine is None:
        raise RuntimeError("Database not initialized")

    async with engine.begin() as conn:
        if not await _table_exists(conn, "project_members"):
            logger.info("正在创建 project_members 表...")
            await conn.execute(
                text("""
                    CREATE TABLE project_members (
                        id BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
                        tenant_id BIGINT NOT NULL DEFAULT 1 COMMENT '租户ID',
                        project_id BIGINT UNSIGNED NOT NULL COMMENT '项目ID',
                        user_id BIGINT NOT NULL COMMENT '成员用户ID',
                        role VARCHAR(20) NOT NULL DEFAULT 'editor' COMMENT '角色：editor/operator',
                        status VARCHAR(20) NOT NULL DEFAULT 'active' COMMENT '状态：active/removed',
                        invited_by BIGINT NULL COMMENT '邀请人用户ID',
                        created_at DATETIME NULL COMMENT '创建时间',
                        updated_at DATETIME NULL COMMENT '更新时间',
                        PRIMARY KEY (id),
                        CONSTRAINT fk_pm_tenant_id FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE RESTRICT,
                        CONSTRAINT fk_pm_project_id FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                        CONSTRAINT fk_pm_user_id FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                        CONSTRAINT fk_pm_invited_by FOREIGN KEY (invited_by) REFERENCES users(id) ON DELETE SET NULL,
                        UNIQUE KEY uq_project_members_project_user (project_id, user_id),
                        INDEX ix_project_members_tenant_id (tenant_id),
                        INDEX ix_project_members_project_id (project_id),
                        INDEX ix_project_members_user_id (user_id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目协作成员表'
                """)
            )
        else:
            logger.info("project_members 表已存在，跳过")

        if not await _table_exists(conn, "production_tasks"):
            logger.info("正在创建 production_tasks 表...")
            await conn.execute(
                text("""
                    CREATE TABLE production_tasks (
                        id BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
                        tenant_id BIGINT NOT NULL DEFAULT 1 COMMENT '租户ID',
                        project_id BIGINT UNSIGNED NOT NULL COMMENT '项目ID',
                        created_by BIGINT NOT NULL COMMENT '创建人用户ID',
                        publish_title VARCHAR(500) NOT NULL DEFAULT '' COMMENT '发布标题',
                        topics JSON NULL COMMENT '话题标签',
                        script_content TEXT NOT NULL COMMENT '脚本文案',
                        publish_at DATETIME NULL COMMENT '计划发布时间',
                        pipeline_status VARCHAR(32) NOT NULL DEFAULT 'shooting' COMMENT '流水线状态',
                        created_at DATETIME NULL COMMENT '创建时间',
                        updated_at DATETIME NULL COMMENT '更新时间',
                        PRIMARY KEY (id),
                        CONSTRAINT fk_pt_tenant_id FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE RESTRICT,
                        CONSTRAINT fk_pt_project_id FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                        CONSTRAINT fk_pt_created_by FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE,
                        INDEX ix_production_tasks_tenant_id (tenant_id),
                        INDEX ix_production_tasks_project_id (project_id),
                        INDEX ix_production_tasks_project_updated (project_id, updated_at)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='排产任务表'
                """)
            )
        else:
            logger.info("production_tasks 表已存在，跳过")

        if not await _table_exists(conn, "production_task_assignees"):
            logger.info("正在创建 production_task_assignees 表...")
            await conn.execute(
                text("""
                    CREATE TABLE production_task_assignees (
                        id BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
                        task_id BIGINT NOT NULL COMMENT '排产任务ID',
                        user_id BIGINT NOT NULL COMMENT '负责人用户ID',
                        created_at DATETIME NULL COMMENT '创建时间',
                        updated_at DATETIME NULL COMMENT '更新时间',
                        PRIMARY KEY (id),
                        CONSTRAINT fk_pta_task_id FOREIGN KEY (task_id) REFERENCES production_tasks(id) ON DELETE CASCADE,
                        CONSTRAINT fk_pta_user_id FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                        UNIQUE KEY uq_pta_task_user (task_id, user_id),
                        INDEX ix_pta_task_id (task_id),
                        INDEX ix_pta_user_id (user_id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='排产任务负责人表'
                """)
            )
        else:
            logger.info("production_task_assignees 表已存在，跳过")

        logger.info("迁移完成：项目协作与排产表就绪")


async def main():
    await init_db()
    try:
        await upgrade()
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())