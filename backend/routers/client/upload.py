"""
Client Upload Endpoints
C端文件上传相关接口（小程序 & PC官网）
"""
import re
from fastapi import APIRouter, UploadFile, File, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db import get_db
from utils.exceptions import BadRequestException, ServerErrorException
from utils.response import success
from utils.oss_service import oss_service
from core.deps import get_current_miniprogram_user
from models.user import User

router = APIRouter()

# 允许的图片类型
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
# 最大文件大小 (2MB)
MAX_FILE_SIZE = 2 * 1024 * 1024
# 头像文件大小限制 (1MB)
MAX_AVATAR_SIZE = 1 * 1024 * 1024

# 魔数校验表：前缀字节 → 对应的 MIME 类型集合
_MAGIC_SIGNATURES: list[tuple[bytes, set[str]]] = [
    (b"\xff\xd8\xff", {"image/jpeg"}),
    (b"\x89PNG\r\n\x1a\n", {"image/png"}),
    (b"GIF87a", {"image/gif"}),
    (b"GIF89a", {"image/gif"}),
    # WebP: "RIFF" + 4字节长度 + "WEBP"
]

_SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._\-]")


def _check_magic_bytes(content: bytes, declared_content_type: str) -> None:
    """
    校验文件魔数是否与声明的 Content-Type 一致。
    WebP 单独处理（RIFF....WEBP）。
    """
    if not content:
        raise BadRequestException(msg="文件内容为空")

    # WebP 特殊处理
    if declared_content_type == "image/webp":
        if not (content[:4] == b"RIFF" and content[8:12] == b"WEBP"):
            raise BadRequestException(msg="文件内容与声明格式不符（非合法 WEBP）")
        return

    for magic, valid_types in _MAGIC_SIGNATURES:
        if content[:len(magic)] == magic:
            if declared_content_type not in valid_types:
                raise BadRequestException(msg="文件内容与声明格式不符")
            return

    raise BadRequestException(msg="不支持的文件格式，仅支持 JPG、PNG、GIF、WEBP")


def _sanitize_filename(filename: str) -> str:
    """净化文件名：去除路径穿越、特殊字符，限制长度"""
    import os
    name = os.path.basename(filename or "upload")
    name = _SAFE_FILENAME_RE.sub("_", name)
    name = name[:128] if len(name) > 128 else name
    return name or "upload"


@router.post("/image", summary="上传图片")
async def upload_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_miniprogram_user),
    db: AsyncSession = Depends(get_db),
):
    """
    上传图片文件（C端用户）

    - 支持 JPG、PNG、GIF、WEBP 格式
    - 最大文件大小: 2MB
    - 需要用户登录
    - 使用 OSS 服务存储（支持本地存储、阿里云 OSS、腾讯云 COS、七牛云等）
    """
    # 校验声明的文件类型
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise BadRequestException(msg="不支持的文件格式，仅支持 JPG、PNG、GIF、WEBP")

    # 读取文件内容
    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise BadRequestException(msg="文件大小不能超过 2MB")

    # 魔数校验（防止伪造 Content-Type 上传恶意文件）
    _check_magic_bytes(content, file.content_type)

    safe_filename = _sanitize_filename(file.filename or "image.jpg")

    try:
        result = await oss_service.upload_file(
            file_content=content,
            filename=safe_filename,
            folder="images",
            content_type=file.content_type
        )
        return success(
            data={
                "url": result["url"],
                "path": result["path"],
                "filename": result["filename"],
                "original_name": file.filename,
                "size": result["size"],
                "content_type": file.content_type
            },
            msg="上传成功"
        )
    except (BadRequestException, ServerErrorException):
        raise
    except Exception as e:
        raise ServerErrorException(msg=f"文件上传失败: {str(e)}")


@router.post("/avatar", summary="上传头像")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_miniprogram_user),
    db: AsyncSession = Depends(get_db),
):
    """
    上传头像图片（C端用户）

    - 支持 JPG、PNG、GIF、WEBP 格式
    - 最大文件大小: 1MB
    - 需要用户登录
    - 强制使用本地存储（不使用OSS）
    - 上传成功后返回头像 URL，可用于更新用户信息
    """
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise BadRequestException(msg="不支持的文件格式，仅支持 JPG、PNG、GIF、WEBP")

    content = await file.read()

    if len(content) > MAX_AVATAR_SIZE:
        raise BadRequestException(msg="头像文件大小不能超过 1MB")

    # 魔数校验
    _check_magic_bytes(content, file.content_type)

    safe_filename = _sanitize_filename(file.filename or f"avatar_{current_user.id}.jpg")

    try:
        result = await oss_service.upload_avatar_to_local(
            file_content=content,
            filename=safe_filename,
            content_type=file.content_type
        )
        return success(
            data={
                "url": result["url"],
                "path": result["path"],
                "filename": result["filename"],
                "original_name": file.filename,
                "size": result["size"],
                "content_type": file.content_type
            },
            msg="头像上传成功"
        )
    except (BadRequestException, ServerErrorException):
        raise
    except Exception as e:
        raise ServerErrorException(msg=f"头像上传失败: {str(e)}")
