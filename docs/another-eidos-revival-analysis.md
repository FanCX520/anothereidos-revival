# AnotherEidos 复活/私服实现分析

日期：2026-12-21（Asia/Shanghai）
范围：官方启动器 APK 实测 + CDN Addressables 目录实测 + 客户端元数据审计 + longmai 桶盘点。估算均标注「估算」。

## 1. 实测证据

### 客户端本体
- 来源：`https://habxbit.com/download/launcher/AnotherEidos.apk`，用指定 UA `UnityPlayer/6000.3.6f1 (UnityWebRequest/1.0, libcurl/8.10.1-DEV)` 下载，MD5 `691473b3702bc789c1c6e65b7acfc016` 与源站 ETag 一致，大小 177,325,428 字节。
- 包名 `com.Habbit.AnaDos`，版本 5.21.0（versionCode 1），minSdk 25 / targetSdk 34，权限仅 VIBRATE、INTERNET、ACCESS_NETWORK_STATE，v1/v2/v3 签名齐全。
- Unity 6000.3.6f1，IL2CPP，仅 arm64-v8a。APK 内置 Unity 数据 874 项、约 397 MB（未压缩），场景与共享资源在包内；Addressables 包不在 APK 内，全部走远程 CDN。
- 内置 Addressables 设置：远程目录哈希 `https://api-cf.anothereidos-r.net/download/addressable/au/Android/catalog_2.9.4.hash`，Addressables 2.8.0，`m_DisableCatalogUpdateOnStart=true`（目录更新由游戏代码手动触发，客户端有 `ApiResponseAddressableVersion` 与 AddressableManager）。

### CDN 资源（已实拉验证）
- 远程目录 `catalog_2.9.4.bin` 已下载并解析：75,265 个资源键、14,230 个唯一 bundle、总计 10,717,772,408 字节（9.98 GiB）。
- 远程目录与 APK 内置目录不同（远程更新），以远程为准。
- CDN 有 UA 门禁：指定 UA 返回 200，普通 UA 与泛 Unity UA 返回 403（Cloudflare 拦截）。拉取时必须带指定 UA，建议同时带 `X-Unity-Version: 6000.3.6f1`。
- 抽样 bundle 已下载验证：文件大小与目录一致，文件头为 UnityFS / 6000.3.6f1。
- 资源构成（按目录类型）：贴图 26,814、Sprite 21,552、音频 6,115、Mesh 5,632、GameObject 3,548、StageData / EnemyWave / LogicMapData / VisualMapSetting 各 2,748、CharacterAnimationData 2,032、VideoClip 1,122、EnemyData 636、LocalizeMasterV2 126。体积大头是 Utage 剧情资源（utagespr 约 2.24 GiB、utagebg 约 2.19 GiB、utagechr 约 1.12 GiB、utagebgm 约 0.94 GiB，估算为目录 bundle_size 合计）。
- 结论：关卡、敌人波次、地图逻辑、角色动画、剧情演出资源都在 bundle 里，战斗模拟在客户端，服务器只做开局/结算/发奖类校验。

### 服务器接口面（元数据审计）
- API 域名：`https://anothereidos-319014.an.r.appspot.com/`（Google App Engine），另有 staging 域名 `stg.anothereidos-r.net`。
- 请求头含 `X-HABBIT-APP-ID`、`X-HABBIT-TOKEN`、`X-HABBIT-PAYMENT-OTT`；未发现请求体加密或签名机制的证据（AES 类为 .NET 通用类与 ES3 存档相关），接口大概率为 HTTPS + JSON + Habbit 头鉴权，仿真难度低。请求方法与字段细节待 Il2Cpp 转储确认。
- 端点（字面量实测）：`api/applist`、`api/join`、`api/login`、`api/player/create`、`api/player/{0}`、`api/player/{0}/home`、`.../quest`、`.../party`、`.../item`、`.../lang`、`.../wgacha`、`.../wgacha/list`、`.../wgacha/execute`、`.../equipment_gacha/execute`、`.../unit/exp_up`、`.../unit/exstills`、`.../equipment/exp_up`、`.../equipment/exstills`、`.../mail/list`、`.../mail/recieve`、`.../mail/delete`、`.../friend`、`.../friend/find`、`.../friend/update_status`、`.../product`、`.../purchases/{1}/start`、`.../stamina_recover`、`.../habxbit_token`、`ext/check_exist_user` 等。
- 操作类约 80 个（Connect* 方法），响应类型含 41 类 Master 数据（单位、装备、技能、剧情章节、活动、卡池、商店、登录奖励等）。Master 数据由服务器下发，是复活最关键、且停服后最难重建的一块。
- 无 WebSocket 证据：好友为异步系统（好友单位助战、推荐玩家），无实时对战，私服不需要长连接服务。
- 支付接口很多（GMO、PayPal、AmazonPay、BitCash、UnionPay），私服应全部桩化为免费发放，不接真实支付。
- 官方仍在运营：APK 与目录均更新于 2026-12-18。现阶段适合做保全与个人/邀请制复活，不适合公开开服。

### longmai 桶盘点（已实查）
- 名为「龙脉」的 Cloudflare 账号未启用 R2；实际桶是主账号的 `longmai-wuma-cg`。
- 该桶共 20,823 个对象、13.91 GiB：根目录 4 个压缩包 + `handoff/` 20,819 个文件（webp 16,463、png 3,767、mp4 521 等），是 2026-12-15 的 R18 去马赛克 CG 交接资产库，零个 `.bundle` 文件。桶未开启公开域名（r2.dev 关闭、无自定义域名）。
- 结论：longmai 里是加工后的 CG 资产，不是 CDN bundle 镜像。它对「剧情/CG 阅读器」和「可选的贴图替换」有直接价值，但不能替代 9.98 GiB 的 bundle 镜像。

## 2. 方案

### 方案 0（先做）：保全镜像 + Master 捕获
趁官方存活，把不可再生部分先拿到手：
1. 用指定 UA 并发拉取 14,230 个 bundle 到新桶（建议新建专用桶或 longmai-wuma-cg 下独立前缀），按目录 size/CRC 校验，目录文件一并保存。
2. 用自己的 Habbit 账号登录一次，捕获 `ApiMaster` 等关键响应（仅自己的账号数据），落盘为私服的数值底座。
3. Il2Cpp 转储出全部 Api 响应字段与请求格式，作为后端实现的规格。
- 成本：拉取 9.98 GiB，估算数小时内完成（取决于 CDN 限速）；Master 捕获需要你完成一次账号登录步骤。
- 价值：停服后所有方案的地基。没有 Master，方案 A 会卡在主页数据；没有 bundle 镜像，任何方案都缺资源。

### 方案 A（推荐主线）：原客户端 + 自有后端仿真
- 客户端改包三处：`settings.json` 的远程目录地址改自有域名（明文 JSON，易改）；`catalog.bin` 用 AddressablesTools 重写 bundle 地址域名（bin v2 可写）；IL2CPP 元数据里 API 基址字面量等长替换为自有 API 域名。改后重签名（需卸载原版再装，个人使用无碍）。
- 后端：轻量服务（Python/Go + SQLite）实现核心循环接口：登录/建号、Master、主页、玩家、单位、队伍、关卡（BattleStart/End 结算）、抽卡（wgacha/equipment_gacha）、道具、邮件、礼物、交换、图鉴、语言、心跳、Addressables 版本。好友与支付先桩化（NPC 助战、免费发放）。
- 资源：bundle 放 R2 自有域名直供，文件原样不改，CRC 保持有效。
- 部署：可复用你现有的双机模式（入口转发 + 后端机器），后端内存占用低，SQLite 足够个人与小圈子。
- 还原度：最高，复用原战斗、Utage 剧情、Live2D 与全部 UI。难度：中（主要工作量在接口字段对齐与 Master 数据整理）。风险：低（个人/邀请制）。

### 方案 B：离线单机化
- 在方案 A 的接口规格之上，把后端逻辑做成本地桩：拦截中央 `ApiCall` 通道，Master 数据打包进 APK，存档走本地 ES3/文件，bundle 预置到本地缓存或扩包。
- 还原度高且零运维，但 IL2CPP 二进制补丁与调试成本高于 A，且每次改数值要重打包。适合在 A 跑通后做最终封装，不适合作为第一步。

### 方案 C：剧情/CG 阅读器（快速可见成果）
- 解包 Utage 剧情 bundle（章节资产 + 场景脚本），结合 longmai 的去马赛克 CG 库与 bundle 内的语音/BGM，做网页阅读器（类似 saga 阅读器的做法）。
- 难度低、出活快，保全剧情与 CG 内容；但没有战斗、养成与抽卡玩法。适合与 A 并行，先给一个能看的东西。

### 方案 D：真私服多人在线
- 在 A 之上加真实账号体系、好友、排行榜、活动排期、防作弊与长期运营。官方存活期间公开开服风险最高（投诉下架），且运营成本大。建议推迟到官方停服后，或只做邀请制小圈子（本质仍是 A 的部署形态）。

## 3. 推荐顺序

1. 方案 0：镜像 bundle + 捕获 Master + 转储接口规格（先保全，后开发）。
2. 方案 A 原型：登录 → Master → 主页 → 打一关 → 抽一次卡，跑通即验证九成不确定性。
3. 方案 C 并行：阅读器先行交付。
4. 方案 A 扩全接口（装备、交换、活动、图鉴），再视需要做 B 离线封装或 D 小圈子在线。

## 4. 待确认事项

- Master 捕获需要你的 Habbit 账号登录（你完成登录步骤，我只处理你自己账号的响应数据）。
- 接口请求方法/字段以 Il2Cpp 转储为准，转储工具链需先装好（dotnet/mono），这是方案 0 的一步。
- 资源桶落点：新建专用桶，还是用 longmai-wuma-cg 的独立前缀；公开域名用哪个自有域名。
- 部署落点：后端放哪台机器、入口域名用哪个。
- 去马赛克贴图是否要替换进 bundle（会改变 CRC，需同步改目录 CRC；可作为 A 跑通后的可选增强）。
