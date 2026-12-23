"""
Client Routers
C端路由聚合（小程序 & PC官网）
统一管理所有C端用户接口，包括小程序和PC官网共用的功能
"""
from fastapi import APIRouter

from . import auth, creation, projects, project_benchmark, project_members, production_tasks, tikhub, coze, web_auth, conversations, coin, security, permission, quick_entries, inspirations, home, article, upload, dictionary, copywriting_library, tenant
from .dingma import chat as dingma_chat
from .dingma import inspirations as dingma_inspirations
from . import tools as client_tools
from . import auto_edit

# 创建C端路由聚合器
client_router = APIRouter()

# 注册各个模块的路由
# 认证模块：支持小程序微信登录、PC官网扫码登录、账号密码登录等
client_router.include_router(auth.router, prefix="/auth", tags=["C端-认证"])
# PC端独立认证模块：扫码登录、账号密码登录
client_router.include_router(web_auth.router, prefix="/auth", tags=["C端-认证-PC"])

# 项目管理模块：小程序和PC官网共用
client_router.include_router(projects.router, prefix="/projects", tags=["C端-项目管理"])
# 项目对标抖音账号（作品列表等）
client_router.include_router(project_benchmark.router, prefix="/projects", tags=["C端-对标账号"])
client_router.include_router(project_members.router, prefix="/projects", tags=["C端-项目成员"])
client_router.include_router(production_tasks.router, prefix="/projects", tags=["C端-排产任务"])

# 内容生成模块：智能体列表、对话生成等
# 注意：creation.router 中的路由（/agents, /chat, /chat/quick）直接暴露在根路径下
client_router.include_router(creation.router, prefix="", tags=["C端-内容生成"])

# 顶妈（dingma）专用对话：独立 /dingma/chat，注入产品知识库，不影响主程序 /chat
client_router.include_router(dingma_chat.router, prefix="/dingma", tags=["C端-dingma"])
# 顶妈专用灵感生成：独立 /dingma/inspirations/{id}/generate
client_router.include_router(
    dingma_inspirations.router,
    prefix="/dingma/inspirations",
    tags=["C端-dingma"],
)

# 抖音分析模块：小程序和PC官网共用
client_router.include_router(tikhub.router, prefix="/tikhub", tags=["C端-抖音分析"])

# Coze 工作流模块：热点榜单等
client_router.include_router(coze.router, prefix="/coze", tags=["C端-Coze工作流"])

# 对话会话管理模块
client_router.include_router(conversations.router, prefix="", tags=["C端-对话会话"])

# 算力管理模块
client_router.include_router(coin.router, prefix="", tags=["C端-算力管理"])

# 安全检测模块：内容安全检测等
client_router.include_router(security.router, prefix="/security", tags=["C端-安全检测"])

# 权限管理模块：用户权限快照查询
client_router.include_router(permission.router, prefix="/permission", tags=["C端-权限管理"])

# 快捷入口模块：今天拍点啥、快捷指令库
client_router.include_router(quick_entries.router, prefix="/quick-entries", tags=["C端-快捷入口"])

# 灵感管理模块：灵感捕获、列表、生成等
client_router.include_router(inspirations.router, prefix="/inspirations", tags=["C端-灵感管理"])

# 文案库模块：独立业务线（按用户+项目隔离）
client_router.include_router(copywriting_library.router, prefix="/copywriting-library", tags=["C端-文案库"])

# 文章模块：小程序首页文章内容
client_router.include_router(article.router, prefix="/articles", tags=["C端-文章"])

# 首页内容模块：聚合首页所需的所有数据（Banner + 文章）
client_router.include_router(home.router, prefix="/home", tags=["C端-首页"])

# 文件上传模块：图片上传、头像上传等
client_router.include_router(upload.router, prefix="/upload", tags=["C端-文件上传"])

# 工具包模块：声音复刻等通用工具
client_router.include_router(client_tools.router, prefix="/tools", tags=["C端-便捷工具包"])

# 数据字典模块：根据 dict_id 获取字典项（下拉选项等）
client_router.include_router(dictionary.router, prefix="/dict", tags=["C端-数据字典"])

# 租户公开配置：上线审查开关等
client_router.include_router(tenant.router, prefix="/tenant", tags=["C端-租户配置"])

# 自动剪辑方案回填：演示任务把外部剪辑结果贴回来显示
client_router.include_router(auto_edit.router, prefix="/auto-edit", tags=["C端-自动剪辑"])
