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
