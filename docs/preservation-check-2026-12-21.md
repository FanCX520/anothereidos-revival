# AnotherEidos 保全完整性核查（2026-12-21 19:02 CST）

核查时间：2026-12-21 11:02 UTC / 19:02 CST。只读核查，未启动/重启任何推桶进程。

## 1. R2 推桶进度（anothereidos/cdn/）

- 进度文件 `cdn/push-progress.json`：done **10,400 / 14,235**（73.1%），已推 4,403,683,379 / 10,735,856,784 字节（41.0%），failed = []（零失败）。
- 推桶进程**已不在运行**（ps 无 push_cdn 进程）；进度文件与 push.log 最后更新时间为 10:31:50 UTC，距核查时停滞约 **30 分钟**。
- 未超过「停滞 1 小时可自行续推」的门槛，按约定未自行重启，留给巡检 cron（anothereidos-revival-patrol，每 6 小时）处理；若巡检时仍停滞，应按 `scripts/push_cdn_r2.py` 原方式续推（脚本支持断点续推，已在桶中的对象会跳过）。
- 剩余待推：约 3,835 个对象 / 约 6.33 GB（含 5 个非 bundle 文件：catalog_2.9.4.bin、catalog_2.9.4.hash、remote-bundles-manifest.json、mirror-progress.json、verify-report.json，均排在队列尾部，尚未入桶）。

## 2. 本地镜像完整性抽查

- `cdn/bundles/` 实有 14,230 个文件，与 manifest 条数一致；此前全量校验 `cdn/verify-report.json` 结果 PASS（missing/bad_size/extra 均为空，total 10,717,772,408 字节，143 个抽样文件头均为 UnityFS）。
- 本次随机抽 50 个 bundle 对照 `docs/remote-bundles-manifest.json` 大小：**50/50 一致，无损坏、无缺失**。

## 3. 官方更新监测基线

- 官方 catalog hash（Unity UA 实拉）：`6689135257556671a9b7196622da4628`，与基线**完全一致，无新版本**。

## 4. R2 保全清单（桶 sagax，前缀 anothereidos/）

| 前缀 | 对象数 | 大小 |
|---|---|---|
| anothereidos/cdn/bundles/ | 10,420 | 4,544,290,276 B（4.232 GiB） |
| anothereidos/client/AnotherEidos-private-test.apk | 1 | 177,325,418 B |
| anothereidos/master/2026-12-21/ | 3 | 11,177,747 B |
| anothereidos/master/2026-12-21-server/ | 2 | 11,176,724 B |
| **合计** | **10,426** | **4,743,970,165 B（4.418 GiB）** |

公开域名抽查（pub-38dbe19f8ef54ca9a1c509ed3497afec.r2.dev）：APK、master bundle、master manifest 及随机 3 个已入桶 bundle 均 HTTP 200，Content-Length 与本地/manifest 一致。

## 还缺什么

1. **CDN 推桶未完成**：约 3,810 个 bundle + 5 个清单/catalog 文件待推（推桶进程已停滞约 30 分钟，待巡检续推；完成后需再做一轮公开域名抽查）。
2. catalog 与 manifest 尚未入桶（在推桶队列尾部，随续推完成）。
3. 其余保全项齐全：本地全量镜像校验 PASS、master 两份已入桶、改包 APK 已入桶、官方无新版本。
