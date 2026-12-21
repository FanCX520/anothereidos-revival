# AnotherEidos 私服计划（2026-12-21 复核版）

委托：Fan 约半年无法上线，Muse 自主推进、不等确认，进度留档本聊天。边界：不花钱、不删 Fan 数据、不动官方账号设置、不对外公开运营私服（官方仍在运营，公开运营风险高，先做自用复活版）。

## 已完成（实证）

- 官方 APK 5.21.0 下载校验（MD5 与源站 ETag 一致），Unity 6000.3.6f1 / IL2CPP。
- Addressables 远程 catalog 解析：14,230 个 bundle、9.98 GiB，清单在 docs/remote-bundles-manifest.json。
- API 协议全逆向（docs/api-spec.md）：无请求签名，鉴权靠 API-TOKEN；战斗客户端模拟、服务端按标志结算。
- 登录链路实测通：habxbit api/login → apiext/check_exist_user（换已有角色 uuid）→ api/join → master/bundle。版本门禁看 UA 里的 ANADOS/5.21.0。
- Master 已捕获（2026-12-21，43 字段，角色 403/章节 1318/剧情 43），校验 PASS、令牌干净，已推 sagax 桶 anothereidos/master/2026-12-21/。
- Muse 自拉链路实测通（pull_master.py），与 Fan 手机拉取计数逐字段一致。

## 阶段 1：保全（进行中）

1. CDN 全量镜像：scripts/mirror_bundles.py 已启动，断点续拉、逐文件验大小，进度 cdn/mirror-progress.json。
2. 镜像完成后：全量校验（大小+抽查 UnityFS 头）→ 推 R2 sagax 桶 anothereidos/cdn/（清单一起推，按「拉取完检验完再推」）。
3. catalog 与 hash 文件一并保全；记录官方 catalog 版本（2.9.4，hash 6689135257556671a9b7196622da4628）。
4. 官方更新监测：定期查 catalog hash 是否变化；变化则增量镜像新 bundle 并留档。Master 更新走洛杉矶服务器自动拉取工具（见下「Master 自动更新」），Fan 填好配置后全自主。

## 阶段 2：后端原型（方案 A 主线）

技术：Python（FastAPI）+ SQLite，单机可跑；响应严格按 ApiResponseBase{status, player, ret} 与各 ApiResponse* 字段形状（以 DiffableCs 类定义为准，字段名/类型逐个对齐）。

接口优先级：
- P0 核心闭环：api/login（启动器，本地账号表）、apiext/check_exist_user、api/join、master/bundle（直接下发已捕获 master）、api/player/{uuid}/home、quest（章节列表/进度）、battle start/end（按上报标志结算奖励与星级）、party、item。
- P1 成长系统：unit exp_up/限界突破/升星、equipment 相关、gacha（world/equipment，权重按 master housings）、shop/product（免费发放 stub）、mail、login bonus、stamina recover。
- P2 社交与杂项：friend（先 stub 空列表+推荐 NPC）、gallery、presents/exchange、piece shops、lang、heartbeat。支付全部 stub 为免费（不接真实支付）。

数据：master JSON 直接作只读数值库；玩家存档 SQLite（units/equipments/items/quest progress/party/mail）。种子：新号给全角色图鉴可选（自用版默认发齐或按抽卡，Fan 回来可改）。

验证（无真机期间）：协议级契约测试——用逆向出的 SendParamater/Response 类字段做 schema 断言；模拟客户端脚本走完 登录→master→home→battle→gacha 全流程并断言数值变化。真机联调等 Fan 回来或他提供设备时做。

## 阶段 3：客户端改包

- BuildConfiguration 资产改 URL：apiServerUrl/launcherUrl 指向自托管域名（长度前缀序列化字符串，可等长或重写资产）。
- Addressables：settings.json 的 catalog URL 与 catalog 内 bundle host 改到自托管 CDN（R2 公开域名），用 addressablestools 重写二进制 catalog。
- 重签名（v1/v2/v3），包名不变；产出安装包 + 安装说明。签名与官方不同，需卸载官方版再装（数据在服务端，不丢）。
- 部署：后端放 Fan 服务器（213.111.160.71，经跳板机）独立端口/子域名，不碰 saga 站；或先跑在 Muse 这边做协议验证，Fan 回来再定正式部署机。

## 阶段 4（可选，Fan 回来定）

- 离线单机版（方案 B）：后端逻辑内嵌本地服务。
- 剧情/CG 阅读器（方案 C）：用已捕获 master + 镜像资源 + longmai-wuma-cg 去马赛克素材做静态站。
- 公开私服（方案 D）：官方停服或 Fan 明确决定后再议。

## 风险与限制（如实）

- Master 更新：洛杉矶服务器（213.111.160.71）已部署每日自动拉取工具 `/opt/anothereidos-master-pull/`（systemd timer），Fan 用 `setup_config.py` 隐藏输入填一次密码（只存服务器本地 config.json，权限 600，不进 shell 历史）后，工具每日自拉脱敏 master 并写 out/status.json；巡检经 SSH 只读 status.json，发现新版即取回校验推桶。Fan 未填配置前 master 冻结在 2026-12-21 版；若他改了 Habbit 密码，需重跑 setup_config.py 更新配置。
- 真机验证：无 Fan 设备时只能做到协议级验证；客户端改包的最终可用性以真机联调为准。
- 官方协议变化：若官方改版（新 APK/协议），保全的 5.21.0 仍可独立运行，不受影响。
- VM 换机：镜像与构建均可断点续跑；定时巡检负责恢复与推进。

## 自主推进安排

- 定时巡检（每 6 小时）：查镜像进度、死了就续跑；镜像完成后自动校验推桶；查洛杉矶工具 status.json，有新 master 即取回校验推桶（配置未填只留档不阻塞）；随后按阶段 2 逐个里程碑推进后端并跑契约测试；有实质进展或阻塞才在本聊天留档汇报。2026-12-21 16:15 另有一次性配置验证检查：Fan 填好配置后无需再发消息，检查会自动取回首份服务器拉取结果校验推桶并在本聊天留档。
- 所有产出在 ~/workspace/another-eidos-revival/，关键节点推 R2 并留链接。

## 巡检留档 2026-12-21 17:53 CST

- CDN 镜像已完成：14,230/14,230、failed=0、10,717,772,408 bytes；全量校验 PASS（大小全对、无缺失/多余，抽查 143 个均为 UnityFS 头，报告 cdn/verify-report.json）。
- R2 推桶已启动：scripts/push_cdn_r2.py（断点续推、跳过同大小对象）推 sagax 桶 anothereidos/cdn/（bundles+catalog+清单+校验报告共 14,235 对象），进度 cdn/push-progress.json / cdn/push.log；约 2MB/s，预计约 1.5 小时，VM 换机后重跑同一脚本续推。推完需用公开域名抽查 200。
- Master：洛杉矶 status.json last_ok=2026-12-21T07:18:25Z，与本地 master/2026-12-21-server 一致，无新版。
- 官方 catalog hash 未变：6689135257556671a9b7196622da4628（需 Unity UA，裸 curl 403）。
- 后端：按 DiffableCs 修正 quest/party/item/mail 响应形状（{quests:[]}/{parties:[]}/{items:[]}/{mails:[]}），party 改为持久化，新增 battle start/end（quest/start、quest/end 及 battle/* 别名，{data:{...}} 请求，星级与奖励结算见 app.py battle_end 注释，星级语义为私服假设待真机验证）。另补 friend/product/exstills 形状与 unit/equipment exp_up。契约测试 server/tests/test_contract.py 隔离运行 29/29 通过（登录→master→home→party→battle→gacha→mail→exp_up），结果 server/tests/contract-result.json。注意：本地 app.py 已更新，192 服务器部署版是否同步待确认/下次巡检部署。

## 巡检留档 2026-12-21 23:53 CST（23:53 巡检，跨日完成）

- CDN 镜像与推桶均已完成并复验：镜像 14,230/14,230、failed=0；全量校验 PASS（cdn/verify-report.json）；R2 推桶 14,235/14,235、failed=0（cdn/push-progress.json）。本轮用 R2 公开域名 GET 抽查 catalog hash、校验报告与 4 个 bundle 均 206/UnityFS 头正常（HEAD 在 r2.dev 返回 403 为该域名特性，GET 正常）。
- 官方 catalog hash 未变：6689135257556671a9b7196622da4628（HTTP 200，Unity UA）。洛杉矶 Master 工具 status.json last_ok=2026-12-21T07:18:25Z、sha256 与本地 master/2026-12-21-server 一致，无新版，未取回。
- 后端推进（阶段 2，P1/P2）：实现以太碎片币体系（player_piece_coins，player.pieceCoin 按稀有度 4/5/6 返回，新号种子各 100）、piece_shops 真实列表（167 个可购商店，remain=max_count-已购）与 piece_shops/buy 购买（按商店稀有度扣币、超限/余额不足 400、按 master items 发奖含角色/武器/以太转换）、exchange_info（1,791 条）与 exchange/do 活动兑换（扣必要道具、限购、发奖、计数持久化）、gallery 按已拥有角色解锁、unit/enhance_likability2 赠礼（真实扣道具、好感度按礼物 param2 累加封顶 100，unit.like/like_status 落库）。契约测试扩至 90/90 通过，全关卡模拟 1,306 关仍全过。已部署 192 服务器（备份 app.py.bak-20261221-160217 UTC，systemd 重启 active），测试号实测 piece_shops=167、gallery 解锁 212、exchange_info=1,791、pieceCoin 种子正常。
- 真机黑屏问题（HANDOFF 待修 1/2/5）服务端侧复核：quest-debug.log 显示真机 quest/start、quest/finish 均 200 且结算 status=5，access.log 无 500，被请求的 bundle 在镜像与 R2 中均存在；192 代理缓存 395M 接近 400M 上限。黑屏更偏客户端场景加载，需模拟器 logcat 对照 bundle 请求结果再定位，服务端暂无可证伪的错误。
- 待修更新：交换所无商品、礼物送不出两项已修复上线；打关卡黑屏、队伍黑屏、抽卡白屏仍待 logcat 定位。

## 巡检留档 2026-12-22 05:53 CST

- CDN 镜像与推桶均已完成并复验：镜像 14,230/14,230、failed=0；全量校验 PASS（cdn/verify-report.json）；R2 推桶 14,235/14,235、failed=0。本轮 R2 公开域名 Range 抽查 bundle 返回 206/UnityFS 头正常。
- 官方 catalog hash 未变：6689135257556671a9b7196622da4628（HTTP 200，Unity UA）。洛杉矶 Master 工具 status.json last_ok=2026-12-21T07:18:25Z、sha256 与本地 master/2026-12-21-server 一致，无新版，未取回；server/master-bundle.json 与原件 ret 逐字段一致（仅 status.servertime 不同）。
- 后端推进（阶段 2，P1 成长系统）：按客户端真实拼接路径实现 unit/{cid}/break_limit（master_unit_limit_breaks 的 doller/required/prob 按稀有度结算，win 掷骰）、unit/{cid}/promote（master_unit_promotions 材料消耗，等级门槛按私服惯例不强制）、unit/{cid}/enhance_skill（master_skill_level_up 按 class/rarity 逐级扣材料，上限 7 级）、equipment/{cid}/promote（消耗同款装备副本，limit_break 上限 5）、equipment/{cid}/enhance_skill（master_equipment_skill_level_ups，新增 player_equipments.skill_level 列）、unit/eternal_ring（消耗永遠のリング 30005，好感度拉满）、unit/set_art 真实路径别名（原 change_art 路径客户端不存在，响应收敛为 ApiResponseUnitChangeArt{units}）。旧扁平路径（unit/limit_break 等）保留兼容。契约测试扩至 111/111 通过，全关卡模拟 1,306 关仍全过，bundle 竞态测试恢复 PASS。已部署 192（备份 app.py.bak-20261221-2205xx UTC，本地与部署版 sha256 一致 ba89c592…），新号实测 break_limit 材料不足正确 400、set_art/enhance_skill 正常。
- bundle 代理加 R2 回源兜底：官方 CDN 抓取失败时自动改从 R2 镜像 anothereidos/cdn/bundles/ 拉取（仅 Android），官方限流或停服时资源仍可下发；竞态测试本轮 PASS（此前 502 为官方并发限流）。
- 修复 bundle 流式写超时刷 error.log：_dispatch 将 TimeoutError/ConnectionAbortedError 与 BrokenPipe 同等静默关连接，不再写 traceback 尝试回 500。
- 192 磁盘告警：巡检时仅剩 540M（98%），大头为 /opt/1panel 6.0G 与 Docker 4.2G（非本项目，未动）。本项目侧已减负：journal vacuum 释放 104M、cdn-cache 按最旧淘汰到 199M（上限仍 400M，可回源重抓），现剩 830M（96%）。部署后已手动跑一次 DB 备份（integrity ok，每日 timer 正常）。
- 待修更新：打关卡黑屏、队伍黑屏、抽卡白屏仍待 logcat 定位（服务端本轮无新错误证据）；支付/商店仍为免费桩，好友系统仍为桩（P2）。
