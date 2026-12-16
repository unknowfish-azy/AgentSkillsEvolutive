# 部署手册

> 从本地构建到云服务器。四套配置：Docker（单机）、docker-compose（含后端）、K8s（生产）、Nginx（裸机）。

---

## 一、四条必须做对的部署规则

| # | 规则 | 不做会怎样 |
| --- | --- | --- |
| 1 | SPA 路由回退 | 刷新 `/detail/1` 返回 404 |
| 2 | `index.html` 永不缓存 | 部署后用户拿到旧 HTML 指向已删除的 hash 文件 → **白屏** |
| 3 | 带 hash 资源长缓存 | 每次访问都重新下载全部 JS |
| 4 | 反向代理覆写 `X-Forwarded-For` | 后端拿到的 IP 全是网关，IP 限流失效 |

第 2 条是「部署后白屏」的头号原因， Worth 单独强调：

```nginx
location /assets/ {
    expires 1y;
    add_header Cache-Control "public, immutable";
}

location = /index.html {
    add_header Cache-Control "no-store, no-cache, must-revalidate";
}
```

`immutable` 让浏览器连 revalidation 都不做。代价是 hash 变了文件名也变，所以安全。

---

## 二、Docker 单机

### 构建

```bash
docker build -t my-app:1.0.0 -f templates/deploy/Dockerfile .
```

三阶段：

```text
deps    → 只 COPY package*.json，npm ci（源码变了不重装依赖）
build   → COPY 全部源码，npm run build
runtime → nginx:alpine + dist，无 node_modules、无源码、无 .env
```

最终镜像 ≤ 60MB 是合理的。超过说明把构建产物之外的东西带进去了。

### 运行

```bash
docker run -d -p 80:80 --name web --restart unless-stopped my-app:1.0.0
```

### 验证

```bash
curl -I http://127.0.0.1/
# 应看到 Cache-Control: no-store（index.html）

curl -I http://127.0.0.1/assets/index-xxx.js
# 应看到 Cache-Control: public, immutable

curl -I http://127.0.0.1/detail/1
# 应返回 200（SPA 回退生效），不是 404
```

---

## 三、docker-compose（前端 + 后端 + 数据库）

```bash
cp templates/deploy/docker-compose.yml .
cp .env.example .env      # 填 DB_ROOT_PASSWORD / DB_PASSWORD / JWT_SECRET
docker compose up -d
```

`.env` 最小内容：

```dotenv
DB_ROOT_PASSWORD=ChangeMe_Root_2026
DB_NAME=app_db
DB_USERNAME=app_user
DB_PASSWORD=ChangeMe_App_2026
JWT_SECRET=please-generate-32-bytes-random-string
SPRING_PROFILES_ACTIVE=prod
WEB_PORT=80
DB_VOLUME=app-db-data
```

三条约定：

1. 密码一律从 `.env` 读，不写在 compose 里。
2. 数据库必须挂 named volume，否则容器重建数据全丢。
3. 后端 `depends_on: condition: service_healthy`，不能只写 `depends_on: db`。

**数据库不要映射到宿主端口。** 只 `expose: 3306` 让同网络容器访问。

---

## 四、K8s 生产

```bash
kubectl apply -f templates/deploy/k8s/
```

五个文件：

| 文件 | 内容 |
| --- | --- |
| `00-namespace-configmap.yaml` | 命名空间 + Nginx 配置（ConfigMap） |
| `01-secret.example.yaml` | 密钥模板（**填好的版本不要提交**） |
| `02-web-deployment.yaml` | Deployment + HPA + PDB |
| `03-service-ingress.yaml` | Service + Ingress + 可选 Certificate |

### 探针分工

| 探针 | 作用 | 配置 |
| --- | --- | --- |
| `startupProbe` | 给慢启动应用足够时间，期间其他探针不生效 | `failureThreshold: 10, periodSeconds: 1` |
| `readinessProbe` | 决定要不要收流量 | `periodSeconds: 5, failureThreshold: 3` |
| `livenessProbe` | 只在真的卡死时重启 | `periodSeconds: 20, failureThreshold: 5` |

**liveness 不要设太敏感** —— 一次误判就会引发滚动重启风暴。

### 滚动更新不中断

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1
    maxUnavailable: 0        # 关键：任何时刻都不减少可用副本
```

### preStop 摘流量

```yaml
lifecycle:
  preStop:
    exec:
      command: ["sh", "-c", "sleep 8"]
```

不给这 8 秒，负载均衡还在往正在关闭的 Pod 发请求 → 502。

### 安全上下文

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 101
  readOnlyRootFilesystem: true
  allowPrivilegeEscalation: false
  capabilities:
    drop: ["ALL"]
```

`readOnlyRootFilesystem: true` 时，nginx 需要可写的临时目录，必须挂 `emptyDir`：

```yaml
volumeMounts:
  - { name: tmp, mountPath: /tmp }
  - { name: tmp, mountPath: /var/cache/nginx }
  - { name: tmp, mountPath: /var/run }
```

### 只暴露 web

```text
公网 → Ingress → web-service:80  → 前端静态资源
                → api-service:8080 → 后端（/backend 前缀）

数据库、缓存、对象存储：全部 ClusterIP 或不建 Service
Worker：不建 Service（不需要被访问）
```

---

## 五、Nginx 裸机部署

### 站点配置

```nginx
server {
    listen 80;
    server_name app.example.com;
    root /var/www/app/dist;
    index index.html;

    location / { try_files $uri $uri/ /index.html; }
    location /assets/ { expires 1y; add_header Cache-Control "public, immutable"; }
    location = /index.html { add_header Cache-Control "no-store"; }

    location /backend/ {
        proxy_pass http://127.0.0.1:8080/;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        proxy_read_timeout 1h;
    }
}
```

### 发布流程（避免白屏）

```bash
# 1. 构建到新目录（不是覆盖）
npm run build
rsync -a --delete dist/ /var/www/app/releases/$(date +%s)/

# 2. 切换软链（原子操作）
ln -sfn /var/www/app/releases/$(date +%s) /var/www/app/current

# 3. 重载 nginx（不中断连接）
nginx -t && nginx -s reload

# 4. 保留最近 5 个版本
ls -1dt /var/www/app/releases/* | tail -n +6 | xargs rm -rf
```

**不要用 `rm -rf dist && cp -r`**：中间有几秒目录不存在，这期间所有请求 404。

### HTTPS

```bash
certbot --nginx -d app.example.com
```

证书续期：

```bash
systemctl list-timers | grep certbot   # 应有 certbot.timer
```

---

## 六、云服务器检查清单

### 安全

- [ ] 安全组只开 80/443，22 端口限制来源 IP
- [ ] 全站 HTTPS，HTTP 301 跳转
- [ ] `X-Content-Type-Options: nosniff`
- [ ] `X-Frame-Options: SAMEORIGIN`（或 `DENY`）
- [ ] `Referrer-Policy: strict-origin-when-cross-origin`
- [ ] CSP 至少 `default-src 'self'`
- [ ] 服务器版本号已隐藏（`server_tokens off`）
- [ ] 容器以非 root 运行

### 缓存

- [ ] `/assets/*` 一年强缓存 + `immutable`
- [ ] `/index.html` `no-store`
- [ ] 图片 7 天缓存
- [ ] API 响应按业务设置，不要全局缓存

### 可用性

- [ ] 至少 2 个副本（或 2 台机器）
- [ ] 健康检查路径 `/healthz` 可用
- [ ] 滚动更新 `maxUnavailable: 0`
- [ ] `preStop` 摘流量
- [ ] 数据库有定时备份，且**验证过恢复**
- [ ] 证书自动续期

### 可观测

- [ ] 访问日志带 `$request_time` 与 `$upstream_response_time`
- [ ] 错误日志接入日志平台
- [ ] 前端错误上报（Sentry / 自建）
- [ ] 关键指标有面板：PV、错误率、P95 加载耗时

---

## 七、常见故障

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 部署后白屏，F12 报 `index-xxx.js` 404 | `index.html` 被缓存 | 加 `no-store`，并让用户强刷一次 |
| 刷新子路由 404 | 没有 SPA 回退 | `try_files $uri $uri/ /index.html` |
| 接口 502 | 后端未就绪就收流量 | 加 `readinessProbe` + `preStop` |
| 长连接（SSE）几秒就断 | Nginx 默认 60s 超时 | `proxy_read_timeout 1h; proxy_buffering off;` |
| 上传大文件 413 | 默认 1MB | `client_max_body_size 20m;` |
| 后端拿到的 IP 都是内网 | 没覆写 `X-Forwarded-For` | `proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;` |
| 静态资源 403 | 文件属主不是 nginx 用户 | `chown -R nginx:nginx /var/www/app` |
| 容器启动即退出 | 非 root + `readOnlyRootFilesystem` 但没挂 tmp | 挂 `emptyDir` 到 `/tmp`、`/var/cache/nginx`、`/var/run` |

---

## 八、验证脚本

```bash
# 一键验证部署是否符合四条规则
BASE=http://127.0.0.1

echo "== index.html 缓存 =="
curl -sI $BASE/ | grep -i "cache-control"

echo "== 静态资源缓存 =="
ASSET=$(curl -s $BASE/ | grep -oE '/assets/[^"]+\.js' | head -1)
curl -sI "$BASE$ASSET" | grep -i "cache-control"

echo "== SPA 回退 =="
curl -s -o /dev/null -w "%{http_code}\n" $BASE/some/deep/route

echo "== 安全头 =="
curl -sI $BASE/ | grep -iE "x-content-type|x-frame|referrer-policy|content-security"

echo "== 健康检查 =="
curl -s $BASE/healthz
```

预期输出：

```text
== index.html 缓存 ==
cache-control: no-store, no-cache, must-revalidate
== 静态资源缓存 ==
cache-control: public, immutable
== SPA 回退 ==
200
== 安全头 ==
x-content-type-options: nosniff
x-frame-options: SAMEORIGIN
referrer-policy: strict-origin-when-cross-origin
content-security-policy: default-src 'self'; ...
== 健康检查 ==
ok
```