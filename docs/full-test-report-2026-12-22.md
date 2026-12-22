# AnotherEidos 私服全功能真机测试报告（2026-12-22）

环境：Mobilebox 云手机 Android 14 large，APK v1.2（Cloudflare R2 直连资源），test@b.com 全解锁号。截图在 `docs/client-test/mb4-*.png`，日志 `mb4-applogs-1/2/3.txt`。

## 逐项结论

| 功能 | 结论 | 证据 |
|---|---|---|
| 下载/登录/进 Home | ✅ 约5分钟 | mb4-01~06 |
| Party | ✅ 不黑屏，角色卡正常；空队伍2-4挡返回（已修，待复测） | mb4-07,11 |
| Scout 界面 | ✅ banner 正常 | mb4-22 |
| Scout 十连 | ⚠️ 执行时模拟器 Vulkan 崩溃（vulkan.pastel.so，非服务端） | mb4-23,24；applogs-2 |
| Exchange | ✅ 界面正常 | mb4-32 |
| Shop | ✅ 界面正常 | mb4-33 |
| Boost/角色一览 | ✅ 403角色渲染 | mb4-34 |
| Warehouse | ⚠️ 打开时 Vulkan 崩溃（疑似显存） | mb4-35；applogs-3 |
| 主界面数值 | ❌ Lv1/金币0/龙脉石0/体力4994194（字段重排未生效；已改 long 字段字符串形式，待复测） | mb4-06,31 |
| Quests 入口/战斗关 | ❌ 入口未找到，未测出击 | — |
| 空白号新手 | ❌ 未测（余额控制） | — |
| 剧情关 0-1 | ✅（上一轮 mb2）播放+结算 | mb2-63 |

## 日志关键行

- `vulkan.pastel.so vk::Queue::taskLoop` 原生崩溃（applogs-2/3），模拟器显存问题，非服务端。
- 无 catalog/Addressables failure 关键行；无 UIParty NRE（Party 已修）。

## 本轮修复（已部署，待真机验证）

1. player long/ulong 字段（exp/dvs/dvs_payment/recovery_time/partner_id/supporter_id）改字符串形式：JsonUtility 无 long 支持，真机证据为 exp 后字段未应用；字符串对 Newtonsoft（ApiHome）可转换、对 JsonUtility 干净跳过。
2. party 接口只返回有单位的队伍（至少1支），修空队伍挡返回。
3. 契约测试 115/115。

## 待真机验证

- 主界面 Lv/金币/龙脉石/体力；Party 退出不被空队伍挡；Quests 入口与战斗关出击；空白号新手；Scout 十连/Warehouse 崩溃是否复现（换设备/降画质）。

## Limrun 轮追加（2026-12-22 下午，v1.3）

- 主界面数值恢复：Lv.116、金币/龙脉石 9,999,999、体力 999/100、中央伙伴正常（lr-21-home.png）。launcher/api 地址分离 + player 永不为 null 修复生效，无通信错误。
- Party 打开正常不黑屏；空队伍 2-4 仍弹 "You have a party with no units." 挡出击（已知）。
- Scout 十连完整：圣诞 Pickup banner、票十连动画与 10 结果汇总正常（lr-41/45）。
- 战斗关：队伍同名形态键冲突（Barboros/rashooni）+ 90001 无 BSP 资源曾致黑屏；换不同角色编成 7001,6001,6002,6003,6004 后战斗画面正常进入、结算到达（lr3-23/25，本局 LOSE）。
- 空白号新手（mbtest03@ae.local）：注册登录、生日成年、取名 Tester、0-1 剧情可进（SKIP 跳选项）、结算奖励到达（龙脉石+1、Battle Record I×6、Draco 800），数值 100000→100800、30000→30001、体力 120/100（lr4-21/24/31/32）。
- 邮件：GM 发邮件后客户端可见，Receive All 领取成功显示 Received，金币 9,999,999→10,012,344（lr4-39/40）。
- Warehouse 打开正常，物品网格渲染完整（lr4-42）。
- Interaction 送礼：角色列表与送礼页正常，Orange Gift Box 确认后请求到达服务端（POST unit/1/enhance_likability），但亲密度 UI 仍显示 0、礼盒数量未减——待修（lr4-44/45/47）。
- 胜局结算：SW-20 用 Skip Ticket 扫荡，Result 三星胜局到达，奖励 Battle Record II×3、活动道具×25，服务端 quest/finish 到达（lr4-51/52）。注：顶栏体力扫荡后仍显示 939，未见扣减刷新。

## Limrun lr7 轮（2026-12-22 下午，a@b.com 新号到主界面+全功能）

- 登录 a@b.com 自动进 Home（Lv1，金币104200→105000，体力110/100，龙脉石30003，中央伙伴正常）；0-3 剧情 SKIP 快进完成，0-4 解锁。
- Quests ✅ 地图/关卡列表正常。Party ✅ Edit Party 打开、选 Dyne 编入 party1 成功（注：party1 初始仅 Fan，Elaine/Alec 未在编成；第二行同为 Fan 形态）。
- Scout ✅ 单抽（Alec 4★）+十连多次完整结果；龙脉石显示未扣（免费抽，30003 不变）。
- Shop ✅ 渲染正常。Exchange ✅ Ether Exchange 兑换成功（Bronze 100→90）。
- Boost ✅ Overview/详情（Dyne 属性完整）/Level Up 用16本升 Lv1→20，金币显示未扣。
- Warehouse ✅ 物品网格正常。Mail ✅ GM 发邮件可见、Receive All 领取 Received，金币 105000→112777。
- Interaction 送礼：初测失败（服务端 KeyError entries dict + 路径行id误作 unit_id），修复部署后复测 ✅ Yellow Gift Box 亲密度 0→10、礼盒 1→0。
- Friend/个人页 ✅ User Information/Follow/Followers/Friend Search 页正常，Friend Code 显示，角色数66。Settings ✅ 音频滑杆页正常。
- Gallery ⚠️ 未找到独立入口；Interaction 内 CG 缩略图锁定渲染正常，Home 角色调整面板正常。
- logcat：仅已知 @cc InvalidKey（sinbadknight/sinbadthief），无致命异常。截图 lr7-*.png。
