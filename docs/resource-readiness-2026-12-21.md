# AnotherEidos 私服资源侧保障报告（2026-12-21）

## 1. R2 推桶收尾：已完成

- `cdn/push-progress.json`：**14235/14235，failed=[]**，共 10,735,856,784 字节（10.0 GiB），推桶进程已正常结束（日志 `SUMMARY done=14235/14235 failed=0`），无需续推。
- 公开域名抽查（R2 公开域名 `pub-38dbe19f8ef54ca9a1c509ed3497afec.r2.dev`，前缀 `anothereidos/cdn/`）：
  - catalog bin（10,390,018 B）、catalog hash（32 B，内容与本地一致）、remote-bundles-manifest.json（7,693,861 B）、mirror-progress.json、verify-report.json：全部 200 且大小与本地一致。
  - 随机抽 12 个 bundle：全部 200 且 Content-Length 与 manifest 记录一致。
  - 合计 **17/17 通过**。
- 结论：官方 CDN 全量镜像已完整保存在 R2，官方停服后可切换 R2 分发。

## 2. 关卡资源预热：前三章已全部进缓存

预热清单的构建方法（可复现）：

1. 从 `master_chapters` 取主线第 1–3 章（story_id 100/101/102）全部战斗关（`resource_reference` 非 0）：**58 关**（33 + 16 + 9）。
2. 每关经 catalog 定位 4 个数据资产（Stage / EnemyWave / Map / VisualSetting）所在 bundle。
3. 解析 EnemyWave 资产的 `mEnemyNameId` 得到参战敌人（第 1 章 39 种、第 2 章 22 种、第 3 章 18 种），定位其 CharacterAnimationData 与 CharacterAnimationImages bundle。
4. 参战角色：新手初始角色 1–5 + 前三章用到的助战编队（GuestPartyMaster：party 1 = 90001/98001/3002，party 2 = 1/3011/7001），按 `battle_params.file_name` 定位动画数据与图片 bundle。
5. VisualSetting 的 `mVisualMapName`（CastleOfDragonKing、Forest、Seashore、Deck、UrbanArea、PaysBlancTown、WhiteMaze、CastleOfDevil、DevilForest）定位 VisualMap 与 HexChip bundle。
6. BGM：各关 `bgm_id`（ae_01–ae_06、ae_10–ae_12）对应 bundle；另加全部 141 个 BattleSE 音效包（7.86 MB）。

预热执行（经 `https://dl.slayyou.cv:2089/cdn/aa/...` 逐个请求，逐个校验状态码 200 且字节数与 manifest 一致）：

- 首轮 228/228 成功，共 306.89 MB。
- 发现 LRU 淘汰问题：按第 1→3 章顺序预热时，先入的第 1 章核心包（关卡数据、133 MB 的角色动画图片包等 63 个）被后入的挤出。已补热被挤出的 63 个，再补热第 2/3 章被挤出的 23 个。
- 最终核查（192 上逐个文件存在性）：**第 1 章 52/52、第 2 章 33/33、第 3 章 22/22，前三章战斗资源 87/87 全部在缓存**；BattleSE 73/141 在缓存（其余为小文件，被 LRU 挤出后按需回源只需亚秒级，可接受）。
- 缓存现状：`data/cdn-cache/` 共 400M（恰在 400 MB 上限，LRU 淘汰正常工作，无 `.part` 残留）。

注意：400 MB 上限装不下「前三章全套 307 MB + 玩家日常流量工作集」，LRU 会持续淘汰最久未用的文件。若想让前三章常驻，可考虑把上限提到 600 MB（磁盘余量见下）或给预热文件做定期 touch；本次未改服务器代码与配置。

## 3. 192 磁盘余量复查

- 整机：20G 总量，已用 17G（**87%**），可用 2.6G。较此前 94% 已有改善。
- 本服务占用：`/opt/anothereidos-server/` 共 430M，其中 cdn-cache 400M（有上限，不会无限增长）。
- 未删除任何数据。整机余量仍偏紧，大头不在本服务（1Panel/Docker 等），建议 Fan 回来后清理旧镜像；巡检继续盯磁盘。

## 附：关键数字速览

| 项目 | 结果 |
|---|---|
| R2 推桶 | 14235/14235，0 失败，10.0 GiB |
| 公开域名抽查 | 17/17（200 + 大小一致） |
| 预热关卡 | 主线前 3 章 58 关 |
| 预热请求 | 228 个 bundle / 306.89 MB，全部 200 且大小一致 |
| 缓存命中核查 | 前三章 87/87 在缓存；SE 73/141 |
| cdn-cache | 400M / 上限 400MB，LRU 正常 |
| 192 磁盘 | 87% 已用，可用 2.6G（未删数据） |
