"""
User Service
用户管理服务
"""
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Tuple, Optional, Dict, Any
import secrets
import string
import hashlib

from sqlalchemy import select, func, and_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from loguru import logger

from models.user import User
from models.compute import ComputeLog, ComputeType
from schemas.user import (
    UserCreate,
    UserUpdate,
    UserQueryParams,
)
from core.security import hash_password
from utils.exceptions import (
    NotFoundException,
    BadRequestException,
)
from utils.pagination import paginate, build_order_by, PageResult
from services.base import BaseService
from core.tenant_constants import DEFAULT_TENANT_ID
from core.tenant_helpers import tenant_names_by_ids, ensure_tenant_id_exists


class UserService(BaseService):
    """用户管理服务类"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(db, User, "用户", check_soft_delete=True)

    async def require_user_accessible(
        self,
        user_id: int,
        scoped_tenant_id: Optional[int],
    ) -> User:
        """若指定 scoped_tenant_id，仅允许操作该租户下的用户；平台超管（None）不限制租户。"""
        from sqlalchemy import select

        result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_deleted == False)
        )
        user = result.scalar_one_or_none()
        if not user:
            raise NotFoundException(msg="用户不存在")
        if scoped_tenant_id is not None and user.tenant_id != scoped_tenant_id:
            raise NotFoundException(msg="用户不存在")
        return user
    
    
    def _format_response(self, user: User, *, tenant_name: Optional[str] = None, stats: Optional[Dict[str, Any]] = None) -> dict:
        """格式化用户响应数据"""
        level_code = user.level_code or "normal"
        level_name = user.user_level.name if user.user_level else None

        return {
            "id": str(user.id),
            "username": user.username,
            "phone": user.phone,
            "nickname": user.nickname,
            "avatar": user.avatar,
            "levelCode": level_code,
            "levelName": level_name,
            "tenantId": user.tenant_id,
            "tenantName": tenant_name,
            "computePower": {
                "balance": float(user.balance),
                "frozen": float(user.frozen_balance),
                "totalConsumed": float(stats.get("totalConsumed", 0)) if stats else 0,
                "totalRecharged": float(stats.get("totalRecharged", 0)) if stats else 0,
                "lastRechargeTime": stats.get("lastRechargeTime") if stats else None,
            },
            "role": "admin" if level_code in ["svip", "max"] else "user",
            "inviteCode": stats.get("inviteCode") if stats else None,
            "inviterId": str(user.parent_id) if user.parent_id else None,
            "inviterName": user.parent.username if user.parent else None,
            "createTime": user.created_at.isoformat() if user.created_at else None,
            "lastLoginTime": user.updated_at.isoformat() if user.updated_at else None,
            "status": 1 if user.is_active else 0,
        }

    async def get_user_stats(self, user_id: int) -> Dict[str, Any]:
        """计算用户算力统计数据"""
        from sqlalchemy import func as sqlfunc

        # 总消耗（取 consume 类型的绝对值之和）
        consumed_result = await self.db.execute(
            select(sqlfunc.sum(sqlfunc.abs(ComputeLog.amount))).where(
                ComputeLog.user_id == user_id,
                ComputeLog.type == ComputeType.CONSUME
            )
        )
        total_consumed = consumed_result.scalar() or 0

        # 总充值
        recharged_result = await self.db.execute(
            select(sqlfunc.sum(ComputeLog.amount)).where(
                ComputeLog.user_id == user_id,
                ComputeLog.type == ComputeType.RECHARGE
            )
        )
        total_recharged = recharged_result.scalar() or 0

        # 最后充值时间
        last_recharge_result = await self.db.execute(
            select(ComputeLog.created_at).where(
                ComputeLog.user_id == user_id,
                ComputeLog.type == ComputeType.RECHARGE
            ).order_by(ComputeLog.created_at.desc()).limit(1)
        )
        last_recharge_time = last_recharge_result.scalar()

        # 生成邀请码（基于用户 ID 的确定性编码）
        import base64
        raw = str(user_id).encode()
        invite_code = base64.b32encode(raw).decode().rstrip("=").upper()[:8]

        return {
            "totalConsumed": float(total_consumed),
            "totalRecharged": float(total_recharged),
            "lastRechargeTime": last_recharge_time.isoformat() if last_recharge_time else None,
            "inviteCode": invite_code,
        }
    
    async def get_users(
        self,
        params: UserQueryParams,
        *,
        scoped_tenant_id: Optional[int] = None,
    ) -> Tuple[List[dict], int]:
        """
        获取用户列表

        scoped_tenant_id:
          - None（平台超级管理员）不按租户过滤；
          - 非空则仅返回该租户 C 端用户。
        """
        # 构建查询条件
        conditions = [User.is_deleted == False]

        if scoped_tenant_id is not None:
            conditions.append(User.tenant_id == scoped_tenant_id)
        
        if params.username:
            # 使用前缀匹配 LIKE 'xxx%' 以利用 username 索引，避免全表扫描
            # 若需中间匹配，可考虑全文索引或搜索引擎
            conditions.append(User.username.like(f"{params.username}%"))
        
        if params.phone:
            # 使用前缀匹配以利用索引（phone 若有索引）
            conditions.append(User.phone.like(f"{params.phone}%"))
        
        if params.level:
            # 按level_code查询
            conditions.append(User.level_code == params.level)
        
        if params.is_active is not None:
            conditions.append(User.is_active == params.is_active)
        
        if params.minBalance is not None:
            conditions.append(User.balance >= params.minBalance)
        
        if params.maxBalance is not None:
            conditions.append(User.balance <= params.maxBalance)
        
        # 查询总数
        count_query = select(func.count(User.id)).where(and_(*conditions))
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0
        
        # 查询数据 - 使用 selectinload 预加载 parent 和 user_level 关系以避免 N+1 查询
        from sqlalchemy.orm import selectinload
        query = (
            select(User)
            .options(
                selectinload(User.parent),
                selectinload(User.user_level)  # 预加载用户等级配置
            )
            .where(and_(*conditions))
            .order_by(User.created_at.desc())
            .offset(params.offset)
            .limit(params.pageSize)
        )
        
        result = await self.db.execute(query)
        users = result.scalars().all()

        tid_set = {u.tenant_id for u in users if u.tenant_id is not None}
        names_map = await tenant_names_by_ids(self.db, tid_set)

        user_list = [
            self._format_response(u, tenant_name=names_map.get(u.tenant_id)) for u in users
        ]

        return user_list, total
    
    async def get_user_by_id(self, user_id: int, scoped_tenant_id: Optional[int] = None) -> dict:
        """
        根据ID获取用户

        scoped_tenant_id: 非空时若用户不属于该租户则抛 NotFound。
        """
        user = await super().get_by_id(user_id, include_relations=[User.parent])
        if scoped_tenant_id is not None and user.tenant_id != scoped_tenant_id:
            raise NotFoundException(msg="用户不存在")
        tn = None
        if user.tenant_id is not None:
            nm = await tenant_names_by_ids(self.db, {user.tenant_id})
            tn = nm.get(user.tenant_id)
        stats = await self.get_user_stats(user.id)
        return self._format_response(user, tenant_name=tn, stats=stats)

    async def create_user(self, user_data: UserCreate, *, scoped_tenant_id: Optional[int] = None) -> dict:
        """
        创建用户
        
        Args:
            user_data: 用户创建数据
        
        Returns:
            新用户信息
        """
        # 定义唯一性检查字段
        unique_fields = {
            "username": {"error_msg": "用户名已存在"},
        }
        if user_data.phone:
            unique_fields["phone"] = {"error_msg": "手机号已被注册"}

        if scoped_tenant_id is not None:
            target_tid = scoped_tenant_id
        else:
            body_tid = getattr(user_data, "tenant_id", None)
            if body_tid is not None:
                await ensure_tenant_id_exists(self.db, body_tid)
                target_tid = body_tid
            else:
                target_tid = DEFAULT_TENANT_ID

        def before_create(user: User, data: UserCreate):
            """创建前的钩子函数"""
            # 处理密码哈希
            user.password_hash = hash_password(data.password)
            # 设置level_code
            user.level_code = data.level_code or "normal"
            user.tenant_id = target_tid
            # 处理VIP到期时间
            if data.vip_expire_date:
                try:
                    # 解析日期并设置为当天的23:59:59 UTC
                    date_obj = datetime.strptime(data.vip_expire_date, "%Y-%m-%d")
                    user.vip_expire_date = datetime.combine(
                        date_obj.date(),
                        datetime.max.time()
                    ).replace(tzinfo=timezone.utc)
                except ValueError:
                    logger.warning(f"VIP到期时间格式错误: {data.vip_expire_date}")
                    # 格式错误时不设置，保持为None

        user = await super().create(
            data=user_data,
            unique_fields=unique_fields,
            before_create=before_create,
            exclude_fields=["password", "tenant_id", "level", "vip_expire_date"],
        )

        await self.db.flush()
        await self.db.refresh(user)

        tn = None
        if user.tenant_id is not None:
            nm = await tenant_names_by_ids(self.db, {user.tenant_id})
            tn = nm.get(user.tenant_id)
        return self._format_response(user, tenant_name=tn)
    
    async def update_user(
        self,
        user_id: int,
        user_data: UserUpdate,
        *,
        scoped_tenant_id: Optional[int] = None,
    ) -> dict:
        """
        更新用户信息
        """
        await self.require_user_accessible(user_id, scoped_tenant_id)

        update_dict = user_data.model_dump(exclude_unset=True)
        exclude_extra: List[str] = []
        if scoped_tenant_id is not None:
            exclude_extra.append("tenant_id")
        elif update_dict.get("tenant_id") is not None:
            await ensure_tenant_id_exists(self.db, update_dict["tenant_id"])

        def before_update(user: User, data: UserUpdate):
            """更新前的钩子函数"""
            # 特殊处理等级字段 - 优先使用level_code（新系统）
            update_data = data.model_dump(exclude_unset=True)
            
            # 优先使用level_code（新系统）
            if "level_code" in update_data and update_data["level_code"]:
                user.level_code = update_data["level_code"]
            
            # 处理VIP到期时间
            if "vip_expire_date" in update_data and update_data["vip_expire_date"]:
                try:
                    # 解析日期并设置为当天的23:59:59 UTC
                    date_obj = datetime.strptime(update_data["vip_expire_date"], "%Y-%m-%d")
                    user.vip_expire_date = datetime.combine(
                        date_obj.date(),
                        datetime.max.time()
                    ).replace(tzinfo=timezone.utc)
                except ValueError:
                    logger.warning(f"VIP到期时间格式错误: {update_data['vip_expire_date']}")
                    # 格式错误时不更新，保持原值
            elif "vip_expire_date" in update_data and update_data["vip_expire_date"] is None:
                # 如果明确设置为None，则清空到期时间
                user.vip_expire_date = None
        
        user = await super().update(
            obj_id=user_id,
            data=user_data,
            before_update=before_update,
            exclude_fields=exclude_extra if exclude_extra else None,
        )

        await self.db.flush()
        await self.db.refresh(user)

        tn = None
        if user.tenant_id is not None:
            nm = await tenant_names_by_ids(self.db, {user.tenant_id})
            tn = nm.get(user.tenant_id)
        return self._format_response(user, tenant_name=tn)
    
    async def delete_user(self, user_id: int, *, scoped_tenant_id: Optional[int] = None) -> None:
        """
        删除用户（软删除）
        """
        await self.require_user_accessible(user_id, scoped_tenant_id)
        await super().delete(user_id, hard_delete=False)
        await self.db.flush()
    
    async def change_status(self, user_id: int, status: int, *, scoped_tenant_id: Optional[int] = None) -> None:
        """
        修改用户状态
        """
        await self.require_user_accessible(user_id, scoped_tenant_id)
        await super().change_status(user_id, status)
        await self.db.flush()
    
    async def recharge(
        self,
        user_id: int,
        amount: Decimal,
        remark: Optional[str] = None,
        operator_id: Optional[int] = None,
        scoped_tenant_id: Optional[int] = None,
    ) -> None:
        """
        用户充值
        
        Args:
            user_id: 用户ID
            amount: 充值金额
            remark: 备注
            operator_id: 操作人ID（管理员操作时记录）
        """
        await self.require_user_accessible(user_id, scoped_tenant_id)

        from services.coin.account import CoinAccountService
        from services.system.operation_log import OperationLogService, OperationType
        
        # 使用 CoinAccountService 进行充值（会自动记录 ComputeLog）
        coin_service = CoinAccountService(self.db)
        await coin_service.recharge(
            user_id=user_id,
            amount=amount,
            remark=remark,
            operator_id=operator_id,
        )
        
        # 记录操作日志（如果有操作人）
        if operator_id:
            operation_log_service = OperationLogService(self.db)
            operation_detail = {
                "amount": float(amount),
            }
            await operation_log_service.create_log(
                admin_user_id=operator_id,
                user_id=user_id,
                operation_type=OperationType.RECHARGE,
                operation_detail=operation_detail,
                remark=remark,
            )
        
        logger.info(
            f"User recharged: user_id={user_id}, "
            f"amount: {amount}, remark: {remark}, operator_id: {operator_id}"
        )
    
    async def deduct(
        self,
        user_id: int,
        amount: Decimal,
        reason: str,
        scoped_tenant_id: Optional[int] = None,
    ) -> None:
        """
        用户扣费
        """
        await self.require_user_accessible(user_id, scoped_tenant_id)

        user = await super().get_by_id(user_id)
        
        if user.available_balance < amount:
            raise BadRequestException(msg="可用余额不足")
        
        user.balance -= amount
        
        # TODO: 记录算力变动日志
        
        await self.db.flush()
        
        logger.info(
            f"User deducted: {user.username}, "
            f"amount: {amount}, reason: {reason}"
        )
    
    async def change_level(
        self,
        user_id: int,
        level: str,
        vip_expire_date: Optional[datetime] = None,
        remark: Optional[str] = None,
        operator_id: Optional[int] = None,
        scoped_tenant_id: Optional[int] = None,
    ) -> None:
        """
        修改用户等级（集成升级/降级处理）
        """
        await self.require_user_accessible(user_id, scoped_tenant_id)

        from services.system.membership import MembershipService
        from services.system.operation_log import OperationLogService, OperationType
        
        user = await super().get_by_id(user_id)
        
        old_level_code = user.level_code or "normal"
        old_vip_expire_date = user.vip_expire_date
        
        # 更新level_code
        user.level_code = level
        
        # 更新VIP到期时间
        if vip_expire_date is not None:
            user.vip_expire_date = vip_expire_date
        
        await self.db.flush()
        
        # 记录操作日志（如果有操作人）
        if operator_id:
            operation_log_service = OperationLogService(self.db)
            operation_detail = {
                "old_level": old_level_code,
                "new_level": level,
                "old_vip_expire_date": old_vip_expire_date.isoformat() if old_vip_expire_date else None,
                "new_vip_expire_date": vip_expire_date.isoformat() if vip_expire_date else None,
            }
            await operation_log_service.create_log(
                admin_user_id=operator_id,
                user_id=user_id,
                operation_type=OperationType.CHANGE_LEVEL,
                operation_detail=operation_detail,
                remark=remark,
            )
        
        # 处理升级/降级逻辑
        membership_service = MembershipService(self.db)
        
        # 判断是升级、降级还是续费
        level_order = {"normal": 1, "vip": 2, "svip": 3, "max": 4}
        old_order = level_order.get(old_level_code, 1)
        new_order = level_order.get(level, 1)
        
        if new_order > old_order:
            # 升级：立即解冻IP
            logger.info(f"用户升级: user_id={user_id}, {old_level_code} -> {level}")
            upgrade_result = await membership_service.handle_user_upgrade(user_id)
            logger.info(f"升级处理结果: {upgrade_result}")
        elif new_order < old_order:
            # 降级：冻结超出权限的IP
            logger.info(f"用户降级: user_id={user_id}, {old_level_code} -> {level}")
            downgrade_result = await membership_service.handle_user_downgrade(user_id)
            logger.info(f"降级处理结果: {downgrade_result}")
        elif new_order == old_order and vip_expire_date is not None:
            # 同等级续费：如果设置了VIP到期时间，也触发升级处理（解冻IP）
            logger.info(f"用户续费: user_id={user_id}, level={level}, vip_expire_date={vip_expire_date}")
            upgrade_result = await membership_service.handle_user_upgrade(user_id)
            logger.info(f"续费处理结果: {upgrade_result}")
        
        logger.info(
            f"User level changed: {user.username}, "
            f"{old_level_code} -> {level}, remark: {remark}, operator_id: {operator_id}"
        )
    
    async def get_user_by_openid(self, openid: str) -> Optional[User]:
        """
        通过 openid 查找用户（仅返回未删除用户）
        
        Args:
            openid: 微信 openid
        
        Returns:
            用户对象，如果不存在则返回 None
        """
        result = await self.db.execute(
            select(User).where(
                User.openid == openid,
                User.is_deleted == False
            )
        )
        return result.scalar_one_or_none()

    async def get_user_by_openid_raw(self, openid: str) -> Optional[User]:
        """
        通过 openid 查找用户（包含已删除/封禁用户，用于登录时检测异常状态）
        
        Args:
            openid: 微信 openid
        
        Returns:
            用户对象，如果不存在则返回 None
        """
        result = await self.db.execute(
            select(User).where(User.openid == openid)
        )
        return result.scalar_one_or_none()
    
    async def get_user_by_unionid(self, unionid: str) -> Optional[User]:
        """
        通过 unionid 查找用户（仅返回未删除用户）
        
        Args:
            unionid: 微信 unionid（跨平台用户识别）
        
        Returns:
            用户对象，如果不存在则返回 None
        """
        result = await self.db.execute(
            select(User).where(
                User.unionid == unionid,
                User.is_deleted == False
            )
        )
        return result.scalar_one_or_none()

    async def get_user_by_unionid_raw(self, unionid: str) -> Optional[User]:
        """
        通过 unionid 查找用户（包含已删除/封禁用户，用于登录时检测异常状态）
        
        Args:
            unionid: 微信 unionid（跨平台用户识别）
        
        Returns:
            用户对象，如果不存在则返回 None
        """
        result = await self.db.execute(
            select(User).where(User.unionid == unionid)
        )
        return result.scalar_one_or_none()
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """
        通过用户名查找用户
        
        Args:
            username: 用户名
        
        Returns:
            用户对象，如果不存在则返回 None
        """
        result = await self.db.execute(
            select(User).where(
                User.username == username,
                User.is_deleted == False
            )
        )
        return result.scalar_one_or_none()
    
    async def get_user_by_phone(self, phone: str) -> Optional[User]:
        """
        通过手机号查找用户
        
        Args:
            phone: 手机号
        
        Returns:
            用户对象，如果不存在则返回 None
        """
        result = await self.db.execute(
            select(User).where(
                User.phone == phone,
                User.is_deleted == False
            )
        )
        return result.scalar_one_or_none()
    
    async def create_user_from_dict(self, user_data: dict) -> User:
        """
        从字典创建用户（用于小程序登录等场景）
        
        Args:
            user_data: 用户数据字典
        
        Returns:
            创建的用户对象
        """
        # 检查用户名是否已存在
        if user_data.get("username"):
            existing = await self.get_user_by_username(user_data["username"])
            if existing:
                raise BadRequestException(msg="用户名已存在")
        
        # 检查 openid 是否已存在
        if user_data.get("openid"):
            existing = await self.get_user_by_openid(user_data["openid"])
            if existing:
                return existing
        
        # 创建用户
        from core.tenant_constants import DEFAULT_TENANT_ID

        tid = user_data.get("tenant_id") or DEFAULT_TENANT_ID
        user = User(
            username=user_data.get("username") or f"user_{secrets.token_hex(4)}",
            password_hash=user_data.get("password_hash"),
            tenant_id=int(tid),
            openid=user_data.get("openid"),
            unionid=user_data.get("unionid"),
            phone=user_data.get("phone"),
            nickname=user_data.get("nickname"),
            avatar=user_data.get("avatar"),
            level_code=user_data.get("level_code", "normal"),
            parent_id=user_data.get("parent_id"),
            is_active=user_data.get("is_active", True),
        )
        
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        
        logger.info(f"User created from dict: {user.username} (openid: {user.openid})")

        return user

    async def reset_password(self, user_id: int, new_password: str = "123456", *, scoped_tenant_id: Optional[int] = None) -> None:
        """
        重置用户密码

        密码处理流程:
        1. 前端使用 MD5 加密密码 (如 "123456" → "e10adc3949ba59abbe56e057f20f883e")
        2. 后端接收 MD5 密码后，使用 bcrypt 进行哈希存储

        Args:
            user_id: 用户ID
            new_password: 新密码（明文，默认为 "123456"）
        """
        await self.require_user_accessible(user_id, scoped_tenant_id)

        user = await super().get_by_id(user_id)

        # 1. 先对明文密码进行 MD5 加密（模拟前端行为）
        md5_password = hashlib.md5(new_password.encode('utf-8')).hexdigest()

        # 2. 对 MD5 密码进行 bcrypt 哈希存储
        user.password_hash = hash_password(md5_password)

        await self.db.flush()

        logger.info(
            f"User password reset: {user.username}, "
            f"new password (MD5): {md5_password}"
        )
