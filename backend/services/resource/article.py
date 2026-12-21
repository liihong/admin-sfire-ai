"""
文章 Service
文章管理服务层
"""
from typing import List, Tuple, Optional, Dict
from datetime import datetime
from sqlalchemy import select, func, and_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from models.article import Article, ARTICLE_CATEGORY_LABELS
from schemas.article import (
    ArticleCreate,
    ArticleUpdate,
    ArticleQueryParams,
)
from utils.exceptions import BadRequestException, NotFoundException
from services.base import BaseService

VALID_CATEGORY_CODES = frozenset({"01", "02", "03", "04", "05"})


class ArticleService(BaseService):
    """文章管理服务类"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(db, Article, "文章", check_soft_delete=False)

    async def _get_article_scoped(
        self, article_id: int, scoped_tenant_id: Optional[int]
    ) -> Article:
        article = await super().get_by_id(article_id, error_msg="文章不存在")
        if scoped_tenant_id is not None and article.tenant_id != scoped_tenant_id:
            raise NotFoundException(msg="文章不存在")
        return article

    async def get_article_category_label_map(self) -> Dict[str, str]:
        """article_category 的 item_value -> item_label；与字典同步，缺项时用 ARTICLE_CATEGORY_LABELS 兜底"""
        from services.system.dictionary import DictionaryService

        out = dict(ARTICLE_CATEGORY_LABELS)
        try:
            ds = DictionaryService(self.db)
            items = await ds.get_items_by_code("article_category", enabled_only=True)
            for it in items:
                out[it.value] = it.label
        except Exception as e:
            logger.warning(f"加载 article_category 字典失败，使用本地兜底: {e}")
        return out

    def _format_response(
        self,
        article: Article,
        *,
        category_labels: Optional[Dict[str, str]] = None,
    ) -> dict:
        """格式化文章响应"""
        # 处理标签：如果是字符串则解析为列表，如果是列表则直接使用
        tags = article.tags
        if isinstance(tags, str):
            import json
            try:
                tags = json.loads(tags)
            except Exception:
                tags = []
        elif tags is None:
            tags = []

        labels = category_labels if category_labels is not None else ARTICLE_CATEGORY_LABELS
        category_name = labels.get(article.category) or ARTICLE_CATEGORY_LABELS.get(
            article.category, article.category
        )

        return {
            "id": article.id,
            "category": article.category,
            "category_name": category_name,
            "author": article.author,
            "title": article.title,
            "content": article.content,
            "summary": article.summary,
            "cover_image": article.cover_image,
            "tags": tags if isinstance(tags, list) else [],
            "sort_order": article.sort_order,
            "publish_time": article.publish_time.isoformat() if article.publish_time else None,
            "view_count": article.view_count,
            "is_published": article.is_published,
            "is_enabled": article.is_enabled,
            "created_at": article.created_at.isoformat() if article.created_at else None,
            "updated_at": article.updated_at.isoformat() if article.updated_at else None,
        }
    
    async def get_articles(
        self,
        params: ArticleQueryParams,
        only_published: bool = False,
        *,
        scoped_tenant_id: Optional[int] = None,
        sort_by_views: bool = False,
    ) -> Tuple[List[dict], int]:
        """
        获取文章列表
        
        Args:
            params: 查询参数
            only_published: 是否只返回已发布的文章（用于小程序端）
        
        Returns:
            (文章列表, 总数量)
        """
        # 构建查询条件
        conditions = []
        if scoped_tenant_id is not None:
            conditions.append(Article.tenant_id == scoped_tenant_id)

        if params.category:
            if params.category not in VALID_CATEGORY_CODES:
                raise BadRequestException(
                    msg="无效的文章类型，请使用字典 article_category 的 item_value：01、02、03、04、05",
                )
            conditions.append(Article.category == params.category)
        
        if params.title:
            conditions.append(Article.title.like(f"%{params.title}%"))
        
        if params.tag:
            # 标签筛选：JSON数组包含指定标签
            conditions.append(
                Article.tags.contains([params.tag])
            )
        
        if params.is_published is not None:
            conditions.append(Article.is_published == params.is_published)
        elif only_published:
            # 小程序端默认只返回已发布的
            conditions.append(Article.is_published == True)
        
        if params.is_enabled is not None:
            conditions.append(Article.is_enabled == params.is_enabled)
        elif only_published:
            # 小程序端默认只返回启用的
            conditions.append(Article.is_enabled == True)
        
        # 查询总数
        count_query = select(func.count(Article.id))
        if conditions:
            count_query = count_query.where(and_(*conditions))
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0
        
        # 查询数据
        query = select(Article)
        if conditions:
            query = query.where(and_(*conditions))
        
        # 最热按浏览量；默认仍按发布时间倒序，相同时间按排序顺序
        if sort_by_views:
            query = query.order_by(
                desc(Article.view_count),
                desc(Article.publish_time),
                desc(Article.created_at),
            )
        else:
            query = query.order_by(
                desc(Article.publish_time),
                desc(Article.created_at),
                asc(Article.sort_order)
            )
        
        query = query.offset(params.offset).limit(params.pageSize)
        
        result = await self.db.execute(query)
        articles = result.scalars().all()

        category_labels = await self.get_article_category_label_map()
        article_list = [
            self._format_response(article, category_labels=category_labels)
            for article in articles
        ]

        return article_list, total
    
    async def get_article_by_id(
        self,
        article_id: int,
        increment_view: bool = False,
        *,
        scoped_tenant_id: Optional[int] = None,
    ) -> dict:
        """
        根据ID获取文章
        
        Args:
            article_id: 文章ID
            increment_view: 是否增加浏览量（小程序端查看详情时使用）
        
        Returns:
            文章信息
        """
        article = await self._get_article_scoped(article_id, scoped_tenant_id)
        
        # 增加浏览量
        if increment_view:
            article.view_count += 1
            await self.db.flush()
            await self.db.refresh(article)

        category_labels = await self.get_article_category_label_map()
        return self._format_response(article, category_labels=category_labels)
    
    async def create_article(
        self,
        article_data: ArticleCreate,
        *,
        scoped_tenant_id: Optional[int] = None,
    ) -> dict:
        """
        创建文章
        
        Args:
            article_data: 文章创建数据
        
        Returns:
            新文章信息
        """
        def before_create(article: Article, data: ArticleCreate):
            """创建前的钩子函数"""
            if scoped_tenant_id is not None:
                article.tenant_id = scoped_tenant_id
            # 处理标签：确保是列表格式
            if data.tags:
                article.tags = data.tags if isinstance(data.tags, list) else []
            else:
                article.tags = []
        
        article = await super().create(
            data=article_data,
            before_create=before_create,
        )
        
        await self.db.flush()
        await self.db.refresh(article)

        category_labels = await self.get_article_category_label_map()
        return self._format_response(article, category_labels=category_labels)

    async def update_article(
        self,
        article_id: int,
        article_data: ArticleUpdate,
        *,
        scoped_tenant_id: Optional[int] = None,
    ) -> dict:
        """
        更新文章
        
        Args:
            article_id: 文章ID
            article_data: 文章更新数据
        
        Returns:
            更新后的文章信息
        """
        await self._get_article_scoped(article_id, scoped_tenant_id)

        def before_update(article: Article, data: ArticleUpdate):
            """更新前的钩子函数"""
            update_data = data.model_dump(exclude_unset=True)
            if "category" in update_data and update_data["category"] is not None:
                if update_data["category"] not in VALID_CATEGORY_CODES:
                    raise BadRequestException(msg="无效的文章类型")
                article.category = update_data["category"]
            
            # 处理标签
            if "tags" in update_data:
                tags = update_data["tags"]
                if isinstance(tags, list):
                    article.tags = tags
                elif tags is None:
                    article.tags = []
        
        article = await super().update(
            obj_id=article_id,
            data=article_data,
            before_update=before_update,
        )
        
        await self.db.flush()
        await self.db.refresh(article)

        category_labels = await self.get_article_category_label_map()
        return self._format_response(article, category_labels=category_labels)

    async def delete_article(
        self, article_id: int, *, scoped_tenant_id: Optional[int] = None
    ) -> None:
        """
        删除文章
        
        Args:
            article_id: 文章ID
        """
        await self._get_article_scoped(article_id, scoped_tenant_id)
        await super().delete(article_id, hard_delete=True)
        await self.db.flush()
    
    async def update_article_status(
        self,
        article_id: int,
        is_published: Optional[bool] = None,
        is_enabled: Optional[bool] = None,
        *,
        scoped_tenant_id: Optional[int] = None,
    ) -> dict:
        """
        更新文章状态
        
        Args:
            article_id: 文章ID
            is_published: 是否已发布
            is_enabled: 是否启用
        
        Returns:
            更新后的文章信息
        """
        article = await self._get_article_scoped(article_id, scoped_tenant_id)
        
        if is_published is not None:
            article.is_published = is_published
        if is_enabled is not None:
            article.is_enabled = is_enabled
        
        await self.db.flush()
        await self.db.refresh(article)

        category_labels = await self.get_article_category_label_map()
        return self._format_response(article, category_labels=category_labels)
