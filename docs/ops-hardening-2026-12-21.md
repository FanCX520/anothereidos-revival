# AnotherEidos 私服运维健壮性与备份（2026-12-21）

## 健康检查（2026-12-21 19:02 CST 实测）

### 192 服务器（fan-jump，游戏服务）
- `anothereidos-server`：active + enabled，`Restart=always`，自启动配置正确（只查未重启）。
- 磁盘：20G 总量已用 94%，仅剩 1.3G。占用大头是 1Panel（5.4G）与 Docker（4.3G），不是本服务；本服务目录共 367M，其中 cdn-cache 345M（953 个文件，上限 400M，LRU 淘汰）、master-bundle.json 11M、catalog 10M、ae.db 76K、access.log 263K（1329 行）。
- 风险提示：整机磁盘只剩 1.3G，若 1Panel/Docker 继续增长可能挤爆；本服务自身有上限（缓存 400M + 日志约 40M + 备份 14×76K），不会成为爆盘源头。建议 Fan 回来后清理 1Panel/Docker 旧镜像（未擅自删除任何数据）。

### 洛杉矶服务器（fan-la，master 自动拉取）
- `anothereidos-master-pull.timer`：active，下次运行 2026-12-22 00:21 UTC。
- `out/status.json`：state=ok，last_ok 2026-12-21T07:18:25Z，units=403、chapters=1318，无错误。（未读 config.json。）
- 磁盘 75%（剩 4.9G），健康。

## 数据库备份（已上线）
- 脚本：192 上 `/opt/anothereidos-server/ops/backup_db.py`（本地副本 `server/ops/backup_db.py`），用 sqlite 在线备份 API 只读源库，不停服、不锁写。
- 调度：systemd `anothereidos-db-backup.timer` 每日运行（随机延迟 30 分钟内，Persistent 补跑），保留最近 14 份，备份目录 `/opt/anothereidos-server/ops/backups/`。
- 每次备份后自动跑 `PRAGMA integrity_check` 并打印各表行数，失败退出码非 0（journal 可查）。
- 首跑已完成：`ae-20261221-110341.db`（76K，integrity=ok）。
- 恢复演练已做：备份拷到 /tmp 打开校验，integrity=ok，12 张表行数与线上库逐项一致（accounts 4、players 2、player_units 21、player_equipments 20 等）。真恢复时停服后把备份覆盖 `data/ae.db` 再启动即可。
- 注意：备份只在 192 本机，防误删/库损坏，不防整机丢失；异地备份（如推 R2）可后续加。

## 日志轮转
- app.py 已内建轮转：access.log 超 10MB 时滚动为 .1/.2/.3（代码实查确认），总量上限约 40MB。
- 因此不再叠加 logrotate（双重轮转会互相打架）；备份脚本顺带清理 30 天以上的 access.log.* 轮转文件作为兜底。

## 证书与续期手册
- 当前证书：`/etc/letsencrypt/live/ae.slayyou.cv/`，SAN = ae.slayyou.cv + dl.slayyou.cv，**2027-03-21 09:58 UTC 到期**，manual DNS-01 签发，**不会自动续期**，须在到期前手动续。
- 续期步骤（在 192 上执行，约 5 分钟）：
  1. 开 tmux 会话跑：`certbot certonly --manual --preferred-challenges dns -d ae.slayyou.cv -d dl.slayyou.cv --cert-name ae.slayyou.cv --agree-tos --register-unsafely-without-email`
     （SSH 直连跑 certbot 容易超时断开，用 tmux 挂着。）
  2. certbot 会逐个域名给出 `_acme-challenge.<域名>` 的 TXT 值；在 Cloudflare 控制台（slayyou.cv 区域）添加对应 TXT 记录（TTL 120），或用 Cloudflare 连接器 API 添加。
  3. 等约 30 秒 DNS 生效后，在 tmux 里按回车继续；两个域名都验完即签发成功，覆盖原证书路径。
  4. 重启游戏服务加载新证书：`systemctl restart anothereidos-server`，再 `curl https://ae.slayyou.cv:2089/addressable/catalog_2.9.4.hash` 验证。
  5. 删除 Cloudflare 上残留的 `_acme-challenge` TXT 记录（不删也不影响使用）。
- 建议 2027-02 下旬续，留足余量；巡检时可把证书到期检查加进例行项。

## 自启动验证
- `anothereidos-server`：enabled + Restart=always，机器重启后自动拉起；备份 timer、master 拉取 timer 均 enabled + Persistent，错过会补跑。
