#!/bin/bash

# SFire 更新部署脚本
# 使用方法: bash deploy/deploy.sh [backend|frontend|admin|all] [--no-pull]
# 功能：拉取最新代码、更新依赖、重新构建、重启服务
#
# 站点：
#   管理后台  https://sourcefire.cn/sfire-admin/#/login  ← admin-frontend
#   C 端工作台 https://ai.sourcefire.cn/                  ← frontend

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 脚本目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${SCRIPT_DIR}/config.sh"

# 日志函数
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_step() {
    echo -e "\n${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}\n"
}

print_usage() {
    echo "使用方法: $0 [backend|frontend|admin|all] [--no-pull]"
    echo ""
    echo "参数说明:"
    echo "  backend    - 仅部署后端"
    echo "  frontend   - 仅部署 C 端工作台（https://ai.sourcefire.cn/）"
    echo "  admin      - 仅部署管理后台（https://sourcefire.cn/sfire-admin/#/login）"
    echo "  all        - 部署后端 + 管理后台 + C 端（默认）"
    echo "  --no-pull  - 不拉取最新代码"
}

# 加载配置文件
load_config() {
    if [ ! -f "${CONFIG_FILE}" ]; then
        log_error "配置文件不存在: ${CONFIG_FILE}"
        log_info "请先创建并配置 ${CONFIG_FILE}"
        exit 1
    fi

    log_info "加载配置文件: ${CONFIG_FILE}"
    # shellcheck source=/dev/null
    source "${CONFIG_FILE}"

    PROJECT_DIR="${PROJECT_DIR:-/var/www/sfire-admin}"
    BACKEND_DIR="${BACKEND_DIR:-${PROJECT_DIR}/backend}"
    FRONTEND_DIR="${FRONTEND_DIR:-${PROJECT_DIR}/frontend}"
    ADMIN_FRONTEND_DIR="${ADMIN_FRONTEND_DIR:-${PROJECT_DIR}/admin-frontend}"
    FRONTEND_DIST_DIR="${FRONTEND_DIST_DIR:-/var/www/html/ai}"
    ADMIN_FRONTEND_DIST_DIR="${ADMIN_FRONTEND_DIST_DIR:-/var/www/html/sfire-admin}"
    SERVICE_NAME="sfire-admin-api"
    GIT_BRANCH="${GIT_BRANCH:-main}"
    DOMAIN="${DOMAIN:-sourcefire.cn}"
    CLIENT_DOMAIN="${CLIENT_DOMAIN:-ai.sourcefire.cn}"
}

# 拉取最新代码
pull_code() {
    log_step "拉取最新代码"

    if [ ! -d "${PROJECT_DIR}" ]; then
        log_error "项目目录不存在: ${PROJECT_DIR}"
        exit 1
    fi

    cd "${PROJECT_DIR}"

    if [ ! -d ".git" ]; then
        log_error "不是 Git 仓库，无法拉取代码"
        exit 1
    fi

    log_info "当前分支: $(git branch --show-current)"
    log_info "拉取最新代码..."

    if ! git diff-index --quiet HEAD --; then
        log_warn "检测到未提交的更改，正在暂存..."
        git stash
    fi

    git fetch origin
    git checkout "${GIT_BRANCH}"
    git pull origin "${GIT_BRANCH}" || {
        log_error "拉取代码失败"
        exit 1
    }

    log_info "代码更新完成"
}

# 部署后端
deploy_backend() {
    log_step "部署后端服务"

    cd "${BACKEND_DIR}"

    if [ ! -d "venv" ]; then
        log_warn "虚拟环境不存在，正在创建..."
        python3.12 -m venv venv
    fi

    log_info "更新依赖..."
    # shellcheck source=/dev/null
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt

    if [ ! -f ".env" ]; then
        log_error ".env 文件不存在，请先配置环境变量"
        exit 1
    fi

    log_info "重启服务..."
    systemctl daemon-reload
    systemctl restart "${SERVICE_NAME}"

    sleep 2

    if systemctl is-active --quiet "${SERVICE_NAME}"; then
        log_info "后端服务启动成功"
    else
        log_error "后端服务启动失败"
        log_info "查看日志: journalctl -u ${SERVICE_NAME} -f"
        exit 1
    fi
}

# 同步 dist 到 Nginx 目录（先清空旧产物，避免残留 hash 文件）
sync_dist() {
    local dist_dir="$1"

    mkdir -p "${dist_dir}"
    rm -rf "${dist_dir:?}/"*
    cp -r dist/. "${dist_dir}/"
    chown -R www-data:www-data "${dist_dir}"
}

# 构建并同步静态前端
# 参数: 名称 源码目录 部署目录 构建命令...
deploy_static_frontend() {
    local name="$1"
    local src_dir="$2"
    local dist_dir="$3"
    shift 3

    log_step "部署${name}"

    if [ ! -d "${src_dir}" ]; then
        log_error "${name} 目录不存在: ${src_dir}"
        exit 1
    fi

    cd "${src_dir}"

    if [ ! -d "node_modules" ]; then
        log_warn "node_modules 不存在，正在安装依赖..."
        pnpm install
    else
        log_info "更新依赖..."
        pnpm install
    fi

    if [ ! -f ".env.production" ]; then
        log_error "${src_dir}/.env.production 不存在，请先配置"
        exit 1
    fi

    log_info "构建 ${name}: $*"
    if ! "$@"; then
        log_error "${name} 构建失败"
        exit 1
    fi

    if [ ! -d "dist" ]; then
        log_error "构建产物 dist 不存在: ${src_dir}/dist"
        exit 1
    fi

    log_info "部署前端文件到 ${dist_dir} ..."
    sync_dist "${dist_dir}"
    log_info "${name} 文件已同步"
}

deploy_admin_frontend() {
    deploy_static_frontend \
        "管理后台（${DOMAIN}/sfire-admin）" \
        "${ADMIN_FRONTEND_DIR}" \
        "${ADMIN_FRONTEND_DIST_DIR}" \
        pnpm build:pro
}

deploy_client_frontend() {
    deploy_static_frontend \
        "C 端工作台（${CLIENT_DOMAIN}）" \
        "${FRONTEND_DIR}" \
        "${FRONTEND_DIST_DIR}" \
        pnpm build
}

reload_nginx() {
    log_info "重新加载 Nginx..."
    if nginx -t; then
        systemctl reload nginx
        log_info "Nginx 已重新加载"
    else
        log_error "Nginx 配置有误，请检查"
        exit 1
    fi
}

# 主函数
main() {
    local target="all"
    local do_pull=1
    local reload_web=0

    while [ $# -gt 0 ]; do
        case "$1" in
            --no-pull)
                do_pull=0
                shift
                ;;
            backend|frontend|client|admin|admin-frontend|all)
                target="$1"
                shift
                ;;
            *)
                log_error "未知参数: $1"
                print_usage
                exit 1
                ;;
        esac
    done

    case "${target}" in
        client) target="frontend" ;;
        admin-frontend) target="admin" ;;
    esac

    log_step "SFire 更新部署"

    load_config

    if [ "${do_pull}" -eq 1 ]; then
        pull_code
    else
        log_info "跳过代码拉取（使用 --no-pull 参数）"
    fi

    case "${target}" in
        backend)
            deploy_backend
            ;;
        frontend)
            deploy_client_frontend
            reload_web=1
            ;;
        admin)
            deploy_admin_frontend
            reload_web=1
            ;;
        all)
            deploy_backend
            deploy_admin_frontend
            deploy_client_frontend
            reload_web=1
            ;;
        *)
            log_error "未知部署目标: ${target}"
            print_usage
            exit 1
            ;;
    esac

    if [ "${reload_web}" -eq 1 ]; then
        reload_nginx
    fi

    log_step "部署完成"
    echo ""
    log_info "访问地址:"
    echo "  管理后台: https://${DOMAIN}/sfire-admin/#/login"
    echo "  C 端工作台: https://${CLIENT_DOMAIN}/"
    echo ""
    log_info "服务状态:"
    echo "  后端服务: systemctl status ${SERVICE_NAME}"
    echo "  Nginx: systemctl status nginx"
    echo ""
    log_info "查看日志:"
    echo "  后端日志: journalctl -u ${SERVICE_NAME} -f"
    echo "  Nginx 日志: tail -f /var/log/nginx/sfire-admin-error.log"
    echo ""
}

main "$@"
