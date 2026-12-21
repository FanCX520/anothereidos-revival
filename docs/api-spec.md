# AnotherEidos API 协议规格（逆向确认版）

来源：官方 APK 5.21.0（Unity 6000.3.6f1 / IL2CPP metadata v39）静态逆向，Cpp2IL ISIL + 自写 ARM64 汇编解析器逐方法确认。日期：2026-12-21。

## 服务器地址（BuildConfiguration 资产序列化值）

| 用途 | 地址 |
|---|---|
| paymentServerUrl | https://prod-dot-anothereidos-319014.an.r.appspot.com/ |
| apiServerUrl | https://api.anothereidos-r.net/ |
| launcherUrl | https://habxbit.com/ |
| userMenuUrl | https://habxbit.com/user/detail |
| registerUrl | https://habxbit.com/register? |

代码内另有字面量 `https://anothereidos-319014.an.r.appspot.com/` 与 `https://stg.anothereidos-r.net/`（疑似默认/测试环境）。

## 登录链路

1. 启动器登录：`POST {launcherUrl}api/login`
   - 请求体 JSON：`{"email": "...", "password": "..."}`（ApiLauncherLogin.SendParamater）
   - 响应：ApiResponseLauncherLoginBase = ApiResponseBase{status, player, ret} + {token, error}；token 即 habbit_token。
2. 游戏登录：`POST {apiServerUrl}api/join`
   - 请求体 JSON：`{"uuid": "...", "lang": "zh", "habbit_token": "..."}`（ApiLogin.SendParamater；GetApi() 返回 "api/join"）
   - uuid 为本地存档中的 player uuid，首次为空字符串亦可（服务端按 habbit_token 识别玩家）。
   - 响应：ApiResponseLoginBase = ApiResponseBase + ret(ApiResponseLogin：登录奖励等)；player 含 uuid 与 token，token 即后续 API-TOKEN。
3. 后续请求头 API-TOKEN = player.token（UserDataManager.GetToken）。

## 通用请求格式

- 方法：IApi.IsPost() 决定 POST/GET；ApiMaster、ApiLogin、ApiLauncherLogin 均为 POST。
- URL：ApiConnect.GetURL() = base_address + api_class.GetApi()（ApiLauncherLogin 有特殊分支按 scheme/host 重组，实际仍为 launcherUrl + "api/login"）。
- 请求体：GetParamAtJsonString() = 对 SendParamater 做 JSON 序列化（JsonUtility/JsonConvert），UTF-8 原始字节上传（UploadHandlerRaw），无信封、无加密。
- 请求头（ApiRequest.SetRequestHeader 逐项确认）：
  - `Accept: application/json`
  - `User-Agent: ANADOS/{Application.version} {SystemInfo.operatingSystem} {SystemInfo.deviceModel}`
  - `Content-Type: application/json`
  - `Accept-Encoding: deflate, gzip`
  - `API-TOKEN: {player.token}`（token 非空时才加）
  - 下载处理器 DownloadHandlerBuffer，超时 300 秒。
- 响应解析：IsUseJsonConvert() 为真时用 Newtonsoft JsonConvert（NullValueHandling.Ignore），否则 JsonUtility.FromJson；响应类型为各 ApiResponse*Base（ApiResponseBase{status, player, ret}，ret 为具体数据或字符串）。

## 签名结论

ApiRequest / ApiPaymentRequest 均有静态字段 privateKey(byte[]) 与 hmac(HMACSHA1)，但静态构造仅 `hmac = new HMACSHA1()`（无密钥）、privateKey 未在 cctor 中赋值；游戏 API 的 Post/Get/SetRequestHeader/addApiConnect 全链路均未调用 ComputeHash 或设置签名头。结论：游戏 API 无请求签名，仅靠 API-TOKEN；HMAC 字段为遗留或支付侧专用（支付走 ApiPaymentRequest，带 token/ott 参数）。私服复刻无需实现签名，客户端改包也不用处理签名校验。

## Master 拉取

- `POST {apiServerUrl}master/bundle`，请求体 `{"groups":[int...]}`（ApiMaster.SendParamater.groups）。
- MASTER_ID：ANNOUNCE=100, STORY_MASTER=1001, EVENT=2001, UNIT_MASTER=3001, INTERACT_MASTER=3101, EQUIPMENT_MASTER=4001, PRODUCT=6001, SHOP_RECOMMEND=7001, GACHA_MASTER=8001, EUIPMENT_GACHA_MASTER=8101, ITEM_MASTER=9001, LOGIN_BONUS=9101。
- 响应 ret 为 ApiResponseMasterData，40 个字段（master_units、master_chapters、master_stories、master_equipments、master_world_gacha_housings 等，详见 ApiResponseMasterData.cs）。

## 战斗（私服结算要点）

- ApiBattleStart.SendParamater：chapter_id, party_num, supporter_player_uuid, supporter_unit_id, star4_challenge。
- ApiBattleEnd.SendParamater：chapter_id, win_flag, damage_flag, dead_flag, party_num, item_id, count 等。
- 战斗在客户端模拟，服务端按上报标志结算奖励与星级——私服后端只需按标志发奖并做合理性校验。

## 端点清单

见 docs/api-endpoints.txt（29 个 api/ 端点 + master/bundle、master/world_gacha_housing）。
