# AnotherEidos 私服复活 — 交接文档（给 Astra / 后续接手者）

更新：2026-12-21 23:50 CST。原执行者：Muse（Fan 的个人助手）。Fan 要求把工作区搬到 DeepSeek Harness（dph）里用 Astra 继续看，本文是交接与注意事项。

## 1. 一句话现状

官方客户端改包 + 自建后端私服已跑通：登录、建角、master、关卡解锁链、抽卡（284+20 卡池含官方 UP 权重）、GM 邮件发放、资源按需代理均已实现并部署。真机/模拟器实测仍有若干界面级问题（见第 6 节待修清单），剧情与 CG 正常。

## 2. 架构与关键地址

- 游戏服务器：192.255.175.5，`/opt/anothereidos-server/`（Python stdlib 单文件 `app.py` + SQLite `data/ae.db`），systemd `anothereidos-server`，HTTP 2088 / HTTPS 2089。
- 域名：`ae.slayyou.cv`、`dl.slayyou.cv` → 192.255.175.5（DNS-only）。dl 域名：`/cdn/...` 走 bundle 代理缓存，其余 302 跳 R2 公开桶。
- 证书：Let's Encrypt SAN ae+dl，2027-03-21 到期，**无自动续期**，续期手册在 `docs/ops-hardening-2026-12-21.md`，建议 2027-02 下旬续。
- 客户端 APK（改包版）：https://dl.slayyou.cv:2089/anothereidos/client/AnotherEidos-private-test.apk （R2 sagax 桶 `anothereidos/client/`，当前 SHA-256 d2d105f7…03fb）。改包内容：BuildConfiguration 的 API/launcher URL → 192:2088；settings RemoteHash → 咱们服务器；catalog 的 bundle host 段 → `dl.slayyou.cv:2089/cdn/aa`（25 字符段替换）；catalog hash = Unity SpookyHash128 反转算法（公式见 `docs/api-spec.md` 与 bug-scan 记录）。签名为自建 keystore（`server/ae.keystore`，密码在 `server/keystore.pass`，600，勿外传）。
- 资源：官方 CDN 全量镜像 14,230 个 bundle（9.98 GiB）已推 R2 sagax 桶 `anothereidos/cdn/`（14235/14235 完成）；服务器代理缓存 `data/cdn-cache/` 上限 400MB LRU，未命中时回源官方 CDN（官方还活着）。master 数值表在 R2 `anothereidos/master/2026-12-21/` 与服务器 `master-bundle.json`。
- master 自动拉取：洛杉矶服务器 213.111.160.71 `/opt/anothereidos-master-pull/`（systemd timer 每日），配置含 Fan 官方账号凭据，**不要读取或外传 config.json 内容**；产出在 `out/`，巡检从 `status.json` 判断新鲜度。
- GM 后台：http://192.255.175.5:2088/gm ，令牌在服务器 `data/gm_admin_token.txt`（在服务器上 cat 读取，勿写入任何文档/聊天）。
- 测试账号：`test@b.com` / `abcd123456`（用户名 fancxzi，全解锁：1318 关三星、403 角色、126 装备、道具 99、Lv100）；`fan-test@ae.local` / `fan-test-1234`（普通测试号）；`a@b.com`（Fan 的号，密码他自设）。

## 3. 工作区地图（本目录）

- `server/app.py` — 私服全部后端（与 192 部署版一致，改完 scp 部署，部署前备份 `app.py.bak-<时间戳>` 并重启 systemd）。
- `server/tests/` — 契约测试（75/75）+ 全关卡模拟 `test_all_stages.py`（1306 关全过）+ bundle 竞态测试。
- `docs/api-spec.md` — 逆向出的官方协议规格（登录链、master、战斗结算等）。
- `docs/bug-scan-2026-12-21.md` — 全面扫描与历次修复记录（quest/finish 路由、OPEN=2 按钮判定、500 竞态、截断缓存等都在里面）。
- `docs/client-flow-analysis-2026-12-21.md` — 客户端流程与关卡解锁判定分析。
- `docs/preservation-check-2026-12-21.md`、`docs/resource-readiness-2026-12-21.md`、`docs/ops-hardening-2026-12-21.md` — 保全/资源/运维报告。
- `cpp2il_out/cs/DiffableCs/` — 客户端 C# 类定义（查 ApiResponse 形状用）；`cpp2il_out/isil/` — ISIL 反编译（查回调逻辑用）。
- `master/2026-12-21/` — master 抓取原件与校验记录。
- `scripts/` — master 拉取、镜像、推桶脚本。
- 未随包搬运的大文件：`cdn/bundles/`（10.7GB 镜像，在 R2 里有全量）、`.venv`、Android 工具链、SDK；需要时从 R2 拉或重装。

## 4. 已修复的关键问题（不要回退）

1. catalog hash 必须用 SpookyHash128 反转，MD5 会卡 disclaimer。
2. bundle URL 不能三斜杠；host 段替换必须等长 25 字符。
3. applist 必须返回官方裸形状（带 apps 数组），包装形状会弹「系统维修中」。
4. 登录链必须先 `apiext/check_exist_user` 拿 uuid 再 join；check 对已注册账号直接分配 uuid。
5. `quest/finish` 是真实结算路径（不是 battle/end）；关卡状态枚举：CLOSE=0 OPEN_NEW=1 OPEN=2 STAR1=3 STAR2=4 STAR3=5，选关按钮要求 status≥2，列表已解锁行返回 OPEN=2。
6. master 响应 gzip（11MB→0.56MB）+ HTTP/1.1 长连接；bundle 代理已修淘汰竞态与上游截断校验、Range/206。
7. 抽卡：`gacha_up.json` 304 池官方权重（248 官方精确 / 26 近似 / 30 推断），服务端已集成。

## 5. 注意事项（边界）

- 不花钱、不删 Fan 数据、不动官方账号设置；官方服务还活着，私服只作测试/保全，不公开运营。
- 任何密码/令牌不写进文件、文档、聊天；GM 令牌、keystore 密码、洛杉矶 config 只在服务器原地使用。
- 192 磁盘紧张（20G，约 87% 已用）：cdn-cache 有 400MB 上限；大文件先想 R2。dph（DeepSeek Harness）数据 4.4G 已备份到洛杉矶 `/opt/backups/dph-deepseek-harness-20261221.tar.zst`（991M，排除了 .cache/.npm/chrome/tmp/pwlibs 等可再生缓存），dph 已恢复运行、数据未删。
- 192 上还有其他业务（csxr-server、saga 相关、alienchat、grist、openresty），不要动。
- 数据库每日备份在 `/opt/anothereidos-server/ops/`（保留 14 份，已演练恢复）。
- 巡检 cron `anothereidos-revival-patrol` 每 6 小时跑（镜像/推桶/master 新鲜度/官方 catalog 基线 6689135257556671a9b7196622da4628）。
- Fan 的偏好：资源「拉取完检验完再推」；给他主机指令时给一条可复制粘贴的命令；中文简体口语化交流。
- Fan 官方 Habbit 密码曾在聊天中出现，他说会改；提醒过一次，勿复述密码值。

## 6. 待修清单（2026-12-21 晚真机/模拟器反馈，Fan 睡前汇总）

1. **打任何关卡都黑屏（已修复待真机复测）**（Fan 23:47 报告）：服务端 quest start/finish 模拟全过、真机曾进第二关准备界面；黑屏疑似战斗场景 bundle 加载失败或 finish 后界面状态问题。排查入口：服务器 `data/quest-debug.log`（已加请求/响应日志）、`data/access.log`、客户端 logcat 对照 bundle 请求是否 200。
2. **点开队伍直接黑屏且东西也没有（已修复待真机复测）**：party/unit/equipment 列表接口已实现并有数据（test 号 403 角色），疑似队伍界面所需 bundle（角色图/动画）加载失败或 unit 响应字段形状问题。对照 `ApiResponseUnitData` 逐字段查。
3. **交换所没有东西（已修复）**：piece_shops 真实列表与购买、以太碎片币体系已实现部署（167 商品）。
4. **礼物送不出去（已修复）**：赠礼好感度已实现部署；画廊解锁、活动兑换亦已实现。
5. **抽卡界面白色、点一下卡住（已修复待真机复测）**：根因 banner 名拼错（284/284 拼不出资源）+ 每池缺十连 detail；已修正 banner 基名、每池发 x1/x10 两条 detail、未知 group 直接 400。
6. 首次进入 75% 黑屏（Load KeepStoryData 循环）：500 修复后应缓解，待复测确认。
7. 支付/商店为免费桩（Fan 未定最终行为）；好友系统为桩。

## 7. 验证方法

- 服务端：`server/tests/` 契约测试 + `test_all_stages.py` 全关卡模拟；curl 复现客户端顺序（login→check→join→master→quest 列表→start→finish）。
- 客户端：Fan 朋友有雷电模拟器（AnaDos-Test 分身）可回传 logcat；192 有 /dev/kvm 但磁盘需先腾 ≥6G 才能装模拟器；Windows 客户端 Wine 线未完成。
- 部署：改 `server/app.py` → 本地跑测试 → scp 到 192 `/opt/anothereidos-server/app.py`（先备份）→ `systemctl restart anothereidos-server` → curl 实测 applist/master gzip/quest 链路。
