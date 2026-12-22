# 登录注册上 Cloudflare Pages 评估（2026-12-22）

## 结论
推荐：Pages 静态注册页 + Pages Functions/Worker API + D1 账号表 + capjs-core（TryCap 核心库）同 Worker 内校验。192 不加任何服务，游戏客户端 /api/login 接口不变。

## 架构
- Pages：register.html 静态页（cap-widget，endpoint 指向同域 /cap/）。
- Worker（Pages Functions）：POST /api/register、/cap/challenge、/cap/redeem、POST /api/auth/verify（供 192 服务端登录校验，共享密钥 HMAC 签名）。
- D1：accounts(email PK, pass_hash PBKDF2-SHA256, created_at)，cap_nonces/token_keys（防重放，TTL 清理），rate_limits(ip,window,count)。
- KV 不选：免费写 1000/天且非原子，防重放/限速不可靠；D1 免费 5M 读/100k 写/天足够。
- TryCap：不用 capd Docker（Bun+Valkey，192 内存紧）；用 capjs-core 无状态库跑在 Worker（nodejs_compat），nonce/token 存 D1。capd-on-Workers 实验版也可，但多一个 Worker+D1，不如内嵌 core。
- 密码：Worker WebCrypto PBKDF2（注意免费版 CPU 10ms/请求，迭代数需实测调低或升 Workers Paid $5/月；或用 SHA-256+salt 过渡）。

## 游戏登录不变
客户端仍 POST 192 /api/login {email,password}。192 改为：先本地存量校验，失败/无号时调 Worker /api/auth/verify；Worker 验证通过则 192 建影子号发 habbit_token。未注册仍拒绝并提示网页注册。

## 存量迁移
存量号在 192 SQLite（sha256 无盐）。两种：(1) 懒迁移：存量号登录成功时 192 把 email+本次密码推 Worker 建号；(2) 批量导入 sha256 哈希到 D1 并标记 legacy，Worker 校验 sha256 后升级 PBKDF2。推荐 (1)，零停机、无哈希外泄面扩大。test@b.com 已验证懒迁移模式（PocketBase 版）。

## 限额（免费版）
Worker/Pages Functions 10万请求/天、CPU 10ms/请求；D1 5M 行读/10万行写/天、单库 500MB。注册量级远低于上限；瓶颈是 PBKDF2 CPU 与 Cap redeem。

## 192 现状与回滚
本轮已在 192 加 PocketBase（~22MB RSS）+ Cap capd/Valkey（~137MB），与"不加服务"冲突。Pages 方案上线后应停掉 ae-pocketbase 与 ae-cap 容器、删 auth_config.json，释放约 160MB。迁移前保留可回滚备份 app.py.bak-*-pre-pbcap。

## 落地步骤
1. 建 Pages 项目 + D1，绑域名（如 register.slayyou.cv）。
2. Worker 实现 register/cap/auth-verify，密钥走 CF secret。
3. 192 app.py 登录改调 Worker，注册页跳转 Pages。
4. 真机/网页验证：新号注册→游戏登录送1万石；存量号登录懒迁移；未注册拒绝；无 Cap token 拒绝。
5. 停 192 PB/Cap，同步 GitHub。
