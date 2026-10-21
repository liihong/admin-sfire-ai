"""
PC Web Authentication Endpoints
PC官网认证接口（扫码登录、账号密码登录）
将与小程序无关的登录能力独立出来，避免与小程序授权逻辑混淆
"""
import json
import base64
import hashlib
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from pydantic import BaseModel, Field
from loguru import logger

from db import get_db
from core.security import create_access_token, create_refresh_token, verify_password
from utils.qrcode_scene_store import (
    QRCODE_SCENE_TTL_SECONDS,
    delete_scene_data,
    get_scene_data,
    set_scene_data,
)
from core.config import settings
from models.user import User
from services.user import UserService
from services.tenant_resolver import resolve_wechat_miniprogram_credentials
from utils.response import success
from utils.exceptions import BadRequestException, ServerErrorException

# 复用小程序认证模块的能力，避免重复实现
from .auth import (
    UserInfo,
    build_user_info,
    get_wechat_openid,
    generate_username,
    generate_scene_str,
    generate_miniprogram_qrcode,
)

router = APIRouter()


# ============== Request/Response Models ==============

class AccountLoginRequest(BaseModel):
    """账号密码登录请求（PC端）"""
    phone: str = Field(..., description="手机号")
    password: str = Field(..., description="密码")


class QrcodeGenerateResponse(BaseModel):
    """生成小程序码响应"""
    scene_str: str = Field(..., description="场景值")
    qrcode_url: str = Field(..., description="小程序码图片的base64数据URL")
    expires_in: int = Field(..., description="二维码有效期秒数")


class QrcodeLoginRequest(BaseModel):
    """小程序码登录请求（小程序端调用）"""
    code: str = Field(..., description="微信登录 code，从 uni.login() 获取")
    scene: str = Field(..., description="场景值（scene_str）")
    wechat_app_id: Optional[str] = Field(
        default=None,
        description="小程序 AppID；与登录换票时使用的前端 manifest 小程序一致",
    )


class QrcodeLoginResponse(BaseModel):
    """小程序码登录响应"""
    success: bool = True
    message: str = Field(default="登录成功", description="提示信息")


class QrcodeStatusResponse(BaseModel):
    """检查登录状态响应"""
    status: str = Field(..., description="状态: waiting-等待授权, authorized-已授权, expired-已过期")
    token: Optional[str] = Field(default=None, description="JWT token（仅当status为authorized时返回）")
    refreshToken: Optional[str] = Field(default=None, description="刷新令牌（仅当status为authorized时返回，7天有效）")
    expiresIn: Optional[int] = Field(default=None, description="token有效期秒数（仅当status为authorized时返回，7天=604800）")
    userInfo: Optional[UserInfo] = Field(default=None, description="用户信息（仅当status为authorized时返回）")


# ============== PC端认证接口 ==============

@router.post("/account/login")
async def account_login(
    request: AccountLoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    PC端手机号+密码登录(C端用户)

    登录流程:
    1. 密码在前端使用MD5加密后传输
    2. 后端验证MD5密码与bcrypt哈希
    3. 检查账号是否激活(is_active)
    4. 检查会员是否过期(vip_expire_date)
    5. 返回token和用户信息(包含updated_at)
    """
    try:
        # 1. 通过手机号查找用户
        user_service = UserService(db)
        user = await user_service.get_user_by_phone(request.phone)

        if not user:
            raise BadRequestException("账号或密码错误")

        # 2. 检查用户是否激活
        if not user.is_active:
            raise BadRequestException("账号已被封禁，请联系管理员")

        # 3. 验证密码(前端已MD5加密，后端验证MD5密码与bcrypt哈希)
        if not user.password_hash:
            raise BadRequestException("该账号未设置密码，请使用微信扫码登录")

        # 将前端传来的MD5密码与数据库中的bcrypt哈希进行验证
        if not verify_password(request.password, user.password_hash):
            raise BadRequestException("账号或密码错误")

        # 4. 检查会员是否过期
        if user.vip_expire_date:
            now = datetime.now()
            if user.vip_expire_date < now:
                logger.warning(f"用户 {user.phone} 会员已过期: {user.vip_expire_date}")
                # 会员已过期，可以允许登录但需要提示续费
                # 这里我们选择在响应中添加提示信息
                pass

        # 5. 重新查询用户并加载等级关系（确保获取最新数据和等级信息）
        query = select(User).where(
            User.id == user.id,
            User.is_deleted == False
        ).options(selectinload(User.user_level))
        
        result = await db.execute(query)
        user_with_level = result.scalar_one_or_none()
        
        if not user_with_level:
            raise ServerErrorException("用户数据异常")

        # 6. 生成 JWT token（PC 端 7 天有效期，与 refresh_token 一致）
        access_token = create_access_token(data={"sub": str(user_with_level.id)}, client_long_session=True)
        refresh_token = create_refresh_token(data={"sub": str(user_with_level.id), "client_type": "pc"})

        # 7. 构建用户信息（使用公共函数，包含完整的等级信息）
        user_info = build_user_info(user_with_level)

        # 8. 构建响应数据
        response_data = {
            "success": True,
            "token": access_token,
            "refreshToken": refresh_token,
            "expiresIn": settings.JWT_CLIENT_ACCESS_TOKEN_EXPIRE_DAYS * 24 * 3600,  # 秒数（7天）
            "userInfo": user_info.model_dump(),
        }

        # 添加 updated_at 字段
        if user_with_level.updated_at:
            response_data["updated_at"] = user_with_level.updated_at.strftime("%Y-%m-%d %H:%M:%S")

        # 添加会员过期提示
        if user_with_level.vip_expire_date:
            now = datetime.now()
            if user_with_level.vip_expire_date < now:
                response_data["vip_expired"] = True
                response_data["vip_expire_date"] = user_with_level.vip_expire_date.strftime("%Y-%m-%d")
            else:
                response_data["vip_expired"] = False
                response_data["vip_expire_date"] = user_with_level.vip_expire_date.strftime("%Y-%m-%d")

        return success(
            data=response_data,
            msg="登录成功"
        )

    except (BadRequestException, ServerErrorException):
        raise
    except Exception as e:
        # 记录详细异常，对外只返回友好提示，避免泄露内部错误信息
        logger.error(f"账号登录失败: {str(e)}", exc_info=True)
        raise ServerErrorException("账号或密码错误")


@router.post("/qrcode/generate")
async def generate_qrcode():
    """
    生成小程序码用于PC端扫码登录
    """
    try:
        # 1. 生成场景值
        scene_str = generate_scene_str()

        # 2. 生成小程序码
        qrcode_bytes = await generate_miniprogram_qrcode(
            scene=scene_str,
            page="pages/qrcode-login/index"  # 指定扫码登录页面
        )

        # 3. 将图片转换为base64数据URL
        qrcode_base64 = base64.b64encode(qrcode_bytes).decode("utf-8")
        qrcode_url = f"data:image/png;base64,{qrcode_base64}"

        # 4. 将场景值写入 Redis（失败则回退进程内存），状态为 waiting
        saved = await set_scene_data(
            scene_str,
            json.dumps({"status": "waiting"}),
            expire=QRCODE_SCENE_TTL_SECONDS,
        )
        if not saved:
            raise ServerErrorException("登录二维码状态保存失败，请稍后重试")

        logger.info(f"Generated QR code with scene: {scene_str}, ttl={QRCODE_SCENE_TTL_SECONDS}s")

        return success(
            data={
                "scene_str": scene_str,
                "qrcode_url": qrcode_url,
                "expires_in": QRCODE_SCENE_TTL_SECONDS,
            },
            msg="生成成功"
        )

    except (BadRequestException, ServerErrorException):
        raise
    except Exception as e:
        logger.error(f"生成小程序码失败: {str(e)}", exc_info=True)
        raise ServerErrorException(f"生成小程序码失败: {str(e)}")


@router.post("/qrcode/login")
async def qrcode_login(
    request: QrcodeLoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    小程序端扫码登录接口（为PC端提供授权结果）
    """
    try:
        # 0. 验证 scene 是否仍在有效期内（安全检查）
        scene_data_str = await get_scene_data(request.scene)

        if not scene_data_str:
            logger.warning(f"Invalid or expired scene: {request.scene}")
            raise BadRequestException("二维码已过期或无效")
        
        # 解析scene数据，检查状态
        try:
            scene_data = json.loads(scene_data_str)
            scene_status = scene_data.get("status", "waiting")
            
            if scene_status != "waiting":
                logger.warning(f"Scene already used or expired: scene={request.scene}, status={scene_status}")
                raise BadRequestException("二维码已被使用或已过期")
        except json.JSONDecodeError:
            logger.error(f"Failed to parse scene data: scene={request.scene}")
            raise BadRequestException("二维码数据异常，请重新扫描")
        
        # 1. 按租户解析 AppID/AppSecret，并调用微信 API 获取 openid 和 unionid
        login_tenant_id, wx_app_id, wx_secret = await resolve_wechat_miniprogram_credentials(
            db, request.wechat_app_id
        )
        openid, unionid = await get_wechat_openid(
            request.code, app_id=wx_app_id, app_secret=wx_secret
        )

        # 2. 查找或创建用户
        user_service = UserService(db)

        # 优先通过 unionid 查找用户（跨平台识别）
        user = None
        if unionid:
            user = await user_service.get_user_by_unionid(unionid)

        # 如果没有 unionid 或通过 unionid 没找到，通过 openid 查找
        if not user:
            user = await user_service.get_user_by_openid(openid)

        # 检查已找到的用户是否被删除或封禁
        if user and (user.is_deleted or not user.is_active):
            raise BadRequestException(msg="该用户信息异常，请联系管理员")

        # 如果用户不存在，自动创建新用户
        if not user:
            # 创建前检查 openid/unionid 是否属于已删除或封禁用户
            if openid:
                existing_raw = await user_service.get_user_by_openid_raw(openid)
                if existing_raw and (existing_raw.is_deleted or not existing_raw.is_active):
                    raise BadRequestException(msg="该用户信息异常，请联系管理员")
            if unionid:
                existing_raw = await user_service.get_user_by_unionid_raw(unionid)
                if existing_raw and (existing_raw.is_deleted or not existing_raw.is_active):
                    raise BadRequestException(msg="该用户信息异常，请联系管理员")
            username = generate_username()
            while await user_service.get_user_by_username(username):
                username = generate_username()

            user_data = {
                "username": username,
                "openid": openid,
                "unionid": unionid,
                "nickname": "微信用户",
                "is_active": True,
                "tenant_id": login_tenant_id,
            }
            logger.info(f"Creating new user for QR code login: openid={openid}, unionid={unionid}")
            user = await user_service.create_user_from_dict(user_data)
            await db.commit()
            await db.refresh(user)
            logger.info(f"User created: id={user.id}, openid={user.openid}")
        else:
            logger.info(f"User exists for QR code login: id={user.id}, openid={user.openid}")

        # 3. 重新查询用户并加载等级关系（确保获取最新数据和等级信息）
        query = select(User).where(
            User.id == user.id,
            User.is_deleted == False
        ).options(selectinload(User.user_level))
        
        result = await db.execute(query)
        user_with_level = result.scalar_one_or_none()
        
        if not user_with_level:
            raise ServerErrorException("用户数据异常")

        # 4. 生成 JWT token（PC 扫码登录 7 天有效期）
        access_token = create_access_token(data={"sub": str(user_with_level.id)}, client_long_session=True)
        refresh_token = create_refresh_token(data={"sub": str(user_with_level.id), "client_type": "pc"})

        # 5. 构建用户信息（使用公共函数，包含完整的等级信息）
        user_info = build_user_info(user_with_level)

        # 6. 将登录状态和 token 写入 scene 存储，供 PC 端轮询
        login_data = {
            "status": "authorized",
            "token": access_token,
            "refreshToken": refresh_token,
            "expiresIn": settings.JWT_CLIENT_ACCESS_TOKEN_EXPIRE_DAYS * 24 * 3600,  # 秒数（7天）
            "userInfo": user_info.model_dump()
        }
        await set_scene_data(
            request.scene,
            json.dumps(login_data),
            expire=QRCODE_SCENE_TTL_SECONDS,
        )

        logger.info(f"QR code login successful: scene={request.scene}, user_id={user_with_level.id}")

        return success(
            data=QrcodeLoginResponse(success=True, message="登录成功").model_dump(),
            msg="登录成功"
        )

    except (BadRequestException, ServerErrorException):
        raise
    except Exception as e:
        logger.error(f"小程序码登录失败: {str(e)}", exc_info=True)
        raise ServerErrorException(f"登录失败: {str(e)}")


@router.get("/qrcode/status")
async def check_qrcode_status(
    scene_str: str = Query(..., description="场景值")
):
    """
    检查小程序码登录状态（PC端轮询）
    返回统一格式：{code, data, msg}
    """
    try:
        data_str = await get_scene_data(scene_str)

        if not data_str:
            # 无数据说明已过期或不存在
            payload = QrcodeStatusResponse(
                status="expired",
                token=None,
                userInfo=None
            )
            return success(data=payload.model_dump(), msg="二维码已失效")

        data = json.loads(data_str)
        status = data.get("status", "waiting")

        if status == "authorized":
            # 已授权，返回token、refreshToken、expiresIn和用户信息（PC端7天免登录）
            token = data.get("token")
            refresh_token = data.get("refreshToken")
            expires_in = data.get("expiresIn")
            user_info_dict = data.get("userInfo", {})
            user_info = UserInfo(**user_info_dict)

            # 清除临时 scene，避免重复领取 token
            await delete_scene_data(scene_str)

            payload = QrcodeStatusResponse(
                status="authorized",
                token=token,
                refreshToken=refresh_token,
                expiresIn=expires_in,
                userInfo=user_info
            )
            return success(data=payload.model_dump(), msg="已授权")
        else:
            # 等待授权
            payload = QrcodeStatusResponse(
                status="waiting",
                token=None,
                userInfo=None
            )
            return success(data=payload.model_dump(), msg="等待授权")

    except json.JSONDecodeError:
        logger.error(f"解析Redis数据失败: scene_str={scene_str}")
        payload = QrcodeStatusResponse(
            status="expired",
            token=None,
            userInfo=None
        )
        return success(data=payload.model_dump(), msg="二维码已失效")
    except Exception as e:
        logger.error(f"检查登录状态失败: {str(e)}", exc_info=True)
        raise ServerErrorException(f"检查登录状态失败: {str(e)}")

