# syntax=docker/dockerfile:1
# ============================================================================
# 前端单页应用 + Nginx 的一体化镜像
# ----------------------------------------------------------------------------
# 用法：
#   docker build -t my-app:1.0.0 -f Dockerfile .
#
# 构建参数：
#   VITE_API_BASE   前端打包时读取的接口前缀，默认 /backend
#   NODE_VERSION    默认 20
#
# 多阶段的意义：最终镜像里没有 node_modules、没有源码、没有 .env。
# 前端镜像做到 ≤ 60MB 是合理的，超过说明把构建产物之外的东西带进去了。
# ============================================================================

# ---------- 1. 依赖层（单独缓存，源码变了不用重装） ----------
FROM node:20-alpine AS deps
WORKDIR /app

# 只拷贝清单文件：这一层的缓存在 package.json 不变时永远命中
COPY package.json package-lock.json* ./
RUN npm ci --no-audit --no-fund

# ---------- 2. 构建层 ----------
FROM node:20-alpine AS build
WORKDIR /app

ARG VITE_API_BASE=/backend
ENV VITE_API_BASE=${VITE_API_BASE}

COPY --from=deps /app/node_modules ./node_modules
COPY . .

# 构建产物落到 /app/dist
RUN npm run build

# ---------- 3. 运行层 ----------
FROM nginx:1.27-alpine AS runtime

# 安全响应头与 gzip 放在 conf.d 里，避免污染 nginx 默认配置
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY deploy/security-headers.conf /etc/nginx/conf.d/security-headers.conf

COPY --from=build /app/dist /usr/share/nginx/html

# nginx 官方镜像以 root 启动再降权；这里显式声明，便于审计
USER nginx

EXPOSE 80

# 健康检查：Nginx 起来且能返回首页
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1/healthz >/dev/null 2>&1 || exit 1

# 用 exec 形式，让 nginx 成为 PID 1，能正确接收 SIGTERM
CMD ["nginx", "-g", "daemon off;"]