# AnotherEidos 客户端新手流程只读分析（2026-12-21）

范围：只读对照 `cpp2il_out/cs/DiffableCs/Assembly-CSharp/`、`cpp2il_out/isil/IsilDump/` 与 `server/app.py`（含反馈时版本 `server/app.py.pre-bugscan-20261221`）。未改代码、未部署。
真实反馈序列：applist → login/check/join → master/bundle×7 → item → quest → unit(GET) → equipment(POST) → party → quest/start → quest/finish → POST /api/player/{uuid} → 无后续请求；玩家过完 0-1 后点不动。

## 1. POST /api/player/{uuid} 根路径 = ApiPlayer UPDATE

- 类 `ApiPlayer`，URL 常量 `api/player/{0}`，`Mode { GET_ALL=0, UPDATE=1 }`，`IsPost()` 返回 `is_post`（Init 时按 mode 设置，UPDATE 为 POST）。
- `SendParamater` 字段：`name:string, hero_name:string, partner_id:int, partner_rank:int, supporter_id:int, supporter_equipment_id:int, players_comment:string, bg_image:int`。
- 入口 `ConnectManager.ConnectUpdatePlayerInfo(player_name, hero_name, partner_id, partner_rank, supporter_id, supporter_equipment_id, message, bg_image, callback)`；读侧 `ConnectGetUserInfo`。
- 这不是生日/用户名注册接口，也没有生日字段——生日是客户端本地年龄确认，不上服务器。用户名注册是另一个类 `ApiCreate`（`api/player/create`，`{name, habbit_token}` → `ApiResponseCreate{units:ApiResponseUnitData[], parties:ApiResponsePartyData[]}`）。
- 响应：无专用 ApiResponse 类，靠信封 `ApiResponseBase{status, player:ApiResponsePlayer, ret}` 里的 `player` 对象回读更新后的资料；`ret` 给 `{}` 可接受，前提是 `player` 字段齐全且已落库（name/hero_name/partner_id 等）。反馈时版本直接 `resp({}, p)` 且不落库：客户端本地以为已更新，重启后回退；若 partner_id 仍为 0，主界面伙伴位为空（见 §4）。

## 2. quest/start、quest/finish（battle/start、battle/end）

- 请求类 `ApiBattleStart` / `ApiBattleEnd`，SendParamater 均包装为 `{data:{...}}`：
  - start data：`chapter_id:int, party_num:int, supporter_player_uuid:string, supporter_unit_id:int, star4_challenge:int`
  - end data：`chapter_id:int, win_flag:int, damage_flag:int, dead_flag:int, party_num:int, item_id:int, count:int`
- 实际 URL 字面量为 `/quest/start`、`/quest/finish`（il2cpp literals），即 `api/player/{uuid}/quest/start|finish`；`battle/*` 不是客户端真实路径，只能作别名。
- 响应：
  - start → `ApiResponseBattleStart{quest: ApiResponseBattleStartData[]}`（数组！）元素 `{id, chapter_id, status, supporter_player_uuid:string, supporter_unit_id, unit_list:string}`。
  - finish → `ApiResponseBattleEnd{quest: ApiResponseBattleEndData(对象), units:ApiResponseUnitData[], items:ApiResponseItemData[], reward_details:ApiResponseReward{normal,rare,anyone,s2,s3,first,first_s3,first_s4,lottery_ticket: ApiResponseRewardData[]{item_id,qty}}, new_units:ApiResponseUnitData[]}`。
  - quest 列表 → `ApiResponseQuest{quests: ApiResponseQuestData[]}`，注意此处 `supporter_player_uuid` 是 **int**（与 battle 的 string 不同，客户端类定义不一致，服务端须分别给 0 与 ""）。
- 客户端拿到 finish 响应后更新关卡状态与奖励展示，再回主界面/下一引导；关卡解锁由 master 章节表 `clear_open_stage_id` + 已通关状态推导（例：1000001 剧情关 → 1001001 战斗关 clear_open_stage_id=1000001 → 1001101 clear_open_stage_id=1001001）。
- **反馈时版本致命缺失**：`quest/finish` 不在路由表（只有 `quest/end`/`battle/end`），请求落入默认 `resp({}, p)`：不记录通关、不发奖励、响应无 `quest/reward_details`。客户端结算流程等不到预期字段 → 界面停在不可点状态，且之后只剩一次 ApiPlayer 更新再无请求，与日志完全吻合。当前 app.py 已补 `quest/finish` 路由。

## 3. GET unit、POST equipment

- `ApiUnits` → `ApiResponseUnits{units: ApiResponseUnitData[]}`，元素字段：`id, unit_id, art_set_id, like, exp, bonds, possession, promotion_num, limit_break_num, skill_levels:string, favorite, like_status, created_at:string`。
- `ApiEquipments` → `ApiResponseEquipments{equipments: ApiResponseEquipmentData[]}`，元素为完整装备属性块（`id:ulong, master_equipment_id, group_id, rarity, limit_break_num, experience, level, favorite, base_unlock_level, add_hp_fixed/ratio, attack_*, defense_*, speed_*, regist_magic, block_count, cost, sp_ratio, start_sp, add_sp, attack_range, status_*, param1..3, master_equipment_skill_id, skill_level, deleted, created_at` 等约 45 字段，类型 int/float 混合）。
- **反馈时版本两者均无 handler**，落入默认 `resp({}, p)`：客户端拿到空 ret，`units/equipments` 为 null。且新玩家 join 时不发初始角色、party 的 `unit_list` 为空串——主界面无伙伴、无编队，是「点不动」的第二嫌疑。当前 app.py 已补 handler、初始角色（unit 1–5）与完整 equipment_obj。

## 4. 新手流程状态机与卡死字段

- 生日：本地年龄门，不涉及服务器字段。
- 用户名：`ApiCreate{name, habbit_token}` 建角并返回初始 units/parties；私服 join 自动建角绕过了 create，name 为默认值、hero_name 为空——客户端若以 `player.name/hero_name` 是否为空判断是否走建角/命名引导，空 hero_name 可能反复触发或卡引导。建议 join 建角时 hero_name 给非空默认值，或实现 create 并让 check_exist_user 对未建角返回空 uuid 引导客户端走 create。
- 关卡状态：客户端 `UserDataManager.UserStoryData.StageStatus { CLOSE=0, OPEN_NEW=1, OPEN=2, STAR1=3, STAR2=4, STAR3=5, STAR4=6 }`，FieldStatus { CLOSE=0, OPEN_BEFORE=1, OPEN_NEW=2, OPEN=3 }。**服务端当前 battle_end 把 status 写成星数 1–3**；若客户端直接把服务器 status 强转 StageStatus，1 星会被读成 OPEN_NEW、2 星 OPEN、3 星才 STAR1，通关判定与下一关解锁（clear_open_stage_id）可能不成立——这是当前版本最高风险残留项。修复建议：胜利写 `2+stars`（3/4/5），quest/start 写入 OPEN=2（而非 0=CLOSE），quest 列表原样返回；若实测证明客户端自行 +2 转换则保持星数，但须真机验证后定版，不要两边都猜。
- `player.partner_id=0 / supporter_id=0`：主界面伙伴与支援位为空，部分引导步骤（设置伙伴）无目标可点。建议建角/初始角色发放时 partner_id、supporter_id 默认填第一个初始角色的 unit_id，partner_rank=1。
- party：默认行 `number=0, unit_list="", equipment_list=""`。客户端编队通常以 number 从 1 起、unit_list 为逗号分隔的 player_units.id 列表；空编队进战斗/主界面都可能卡。建议默认 party number=1 且 unit_list 填初始角色行 id。
- `login_sheets/acquired_login_bonus` 为空数组：形状合法，一般只影响登录奖励弹窗，不应卡主流程。
- home：`ApiResponseHome{give_delayed_items: ApiResponseItemData[][]}` 是二维数组，服务端给 `[]` 合法；若日后发延迟物品须给 `[[{...}]]`。
- 信封 `ret`：客户端类 `ApiResponseBase.ret` 为 string，但官方实抓 master 响应 ret 为对象且客户端可正常解析（自定义解析），服务端保持对象即可，不要改成字符串。

## 5. 形状差异与卡死原因排序（修复建议）

1. **quest/finish 路由缺失（反馈时版本，已修）**——最可能主因：结算响应为空对象、通关不落库，0-1 后无下一状态。保持 `quest/start|finish` 为主路由，`{data:{...}}` 与扁平两种请求都兼容。
2. **unit/equipment 无 handler + 无初始角色 + 空编队（反馈时版本，已修大半）**——补默认 party（number=1、unit_list 填初始角色行 id）与 partner/supporter 默认值后闭环。
3. **quest status 枚举偏移（当前版本残留）**——胜利 status 改 3/4/5、start 改 2，或真机验证客户端转换逻辑后定版；同时 quest 列表 `supporter_player_uuid` 给 int 0、battle 响应给 string ""（当前已区分）。
4. **ApiPlayer 更新不落库（反馈时版本，已修）**——POST 根路径须保存 name/hero_name/partner_id/partner_rank/supporter_id/supporter_equipment_id/players_comment/bg_image 并在信封 player 中回读；GET 根路径同样返回完整 player。
5. **建角流程绕过 ApiCreate / hero_name 为空**——hero_name 非空默认，或补 create 引导；create 响应 parties 给 number=1 的非空编队。
6. 次要：home give_delayed_items 二维数组形状、login_sheets 空数组可接受、applist 裸对象形状已对齐官方。

验证建议：真机新账号走 登录→生日→用户名→0-1→结算→主界面 全程，抓服务器日志确认 quest/finish 后出现 home/party/unit 等后续请求且主界面可点；再重启客户端确认 quest 列表 status 与解锁状态保持。
