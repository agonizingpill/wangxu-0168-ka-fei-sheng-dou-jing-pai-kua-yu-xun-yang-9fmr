# 咖啡生豆竞拍跨语寻样接口字段

`POST /login` 接收 role 和 password，取返回的 token 写入 `Authorization: Bearer <token>`。默认会话一小时。`GET /catalog` 列出请求字段。输入不接受多余字段。`list` 是非空字符串的数组，可为空数组。`dict` 是 JSON 对象。时间值由上游提供，示例按同一业务时间基准重放。

`POST /actions/<命令>` 支持可选的 `Idempotency-Key` 与十进制版本头 `If-Match`。同一角色的请求号不可更换内容，重试返回首次提交的回执。读取最新值请查 `GET /records/<表名>?id=<主键>`。省略 id 返回分页结果，支持 limit、after 偏移和 URL 编码的 where 等值过滤 JSON。`GET /history/<表名>?id=<主键>&after=0` 返回版本序列。`GET /changes?after=0` 返回字段差异，后续传入 cursor。viewer 可查当前记录、历史和变更。

### 庄园溯源

`POST /actions/enroll`

请求字段为 farm (str)，country (str)，altitude (int)，certified (bool)。首字段 `farm` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注原始字段。

常见拒绝代码包括 `elevation_range`、`country_format`、`estate_relocation`。

```json
{
  "farm": "Sol",
  "country": "BR",
  "altitude": 1430,
  "certified": true
}
```

### 目录译名

`POST /actions/translate`

请求字段为 translation (str)，locale (str)，spelling (str)，farm (str)，approved (bool)。首字段 `translation` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注folded。

常见拒绝代码包括 `unknown_estate`、`alias_reassigned`、`language_unsupported`、`empty_alias`、`duplicate_alias`。

```json
{
  "translation": "PT",
  "locale": "pt",
  "spelling": "Fazenda São Sol",
  "farm": "Sol",
  "approved": true
}
```

### 竞拍留样额度

`POST /actions/offer_lot`

请求字段为 lot (str)，farm (str)，process (str)，grade (int)，packs (int)。首字段 `lot` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注sent。

常见拒绝代码包括 `farm_unknown`、`certification_pending`、`unlisted_process`、`lot_range`、`below_committed`。

```json
{
  "lot": "L4",
  "farm": "Sol",
  "process": "washed",
  "grade": 91,
  "packs": 1
}
```

### 跨语寻样

`POST /actions/seek`

请求字段为 search (str)，locale (str)，term (str)，process (str)，meters (int)。首字段 `search` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注choices、proofs。

常见拒绝代码包括 `altitude_target`、`catalog_untranslated`、`unlisted_process`、`empty_query`。

```json
{
  "search": "Q",
  "locale": "pt",
  "term": "sao sol",
  "process": "washed",
  "meters": 1500
}
```

### 样包寄发

`POST /actions/reserve`

请求字段为 parcel (str)，search (str)，lot (str)，buyer (str)。首字段 `parcel` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注remaining。

常见拒绝代码包括 `already_shipped`、`not_shortlisted`、`translation_changed`、`estate_changed`。

```json
{
  "parcel": "P",
  "search": "Q",
  "lot": "L4",
  "buyer": "Lin"
}
```

## 关联写入

`GET /effects/<表名>?id=<主键>&rev=<版本>` 查询同一命令写入的全部行。`before` 为 0 时代表新记录，`superseded` 表示查询时该版本已被后续业务覆盖。
