# code-CSharp實驗小修第一批 r2 收貨紀錄

兩席(正確性-sonnet、架構對齊-sonnet)同輪收齊後才寫進卷證;報告從逐字稿原樣存檔。正確性席報告用 `lumos report-normalize --write` 做純格式搬移(列表式 severity 搬成獨立行)。架構對齊席 0 條發現,沒有引句。收貨時 `git status` 只看到編排者自己產的第二輪材料,repo 沒被席位動過。

## 發現與去向

| id | 席 | 原報 | 去向 | 摘要 |
|---|---|---|---|---|
| r2c1 | 正確性-sonnet | minor | 放行 | 一個平台合法、另一個打錯時,doctor [F] 整份退回通用說法 |
| r2c2 | 正確性-sonnet | minor | 放行 | engine 寫成 "PostgreSQL 16"、"Postgres SQL" 這類帶版本或空格的拼法仍歸沒檢查到回 3 |

## 機械重現

| id | 重現 | 結果 |
|---|---|---|
| r2c1 | 席位在修後版本跑兩種設定(一合法一打錯、平台值不是物件) | HIT:兩種都得通用說法(行為符合 `_platform_decl_cfg` 的「每個平台都合法才算宣告」) |
| r2c2 | 席位對 "PostgreSQL 16"、"PostgreSQL16"、"Postgres SQL" 去空白轉小寫比對 `_PA_PG_SPELLINGS` | HIT:三者都不在清單、回 3 |

## 放行理由

- r2c1:刻意的語意。讀設定改走 `_platform_decl_cfg`,就是要跟誠實層與選擇點判「有沒有宣告」用同一套規則——設定有一處打錯整份當沒宣告、不猜;其他閘對同一份半壞設定也是這樣判,doctor 的建議若另外挑出合法的那一半,會跟推送前閘的判定不一致。退回的是通用說法、不擋任何事。
- r2c2:原有漏查、不是修補造成(席位歸因:修前所有非 postgresql 都回 3)。版本有專用欄位 `engine_major`,文件寫明 `engine` 只認 `postgresql`;這種寫法印的訊息會照實帶出寫的值(「這份寫的是 PostgreSQL 16」),看得出是 PostgreSQL;結束碼 3 不擋推送。

## 修補因果核對

- r2c1:未判定(修補與重構在同一提交,沒有中間點);行為與修補宣稱的「打錯就不猜」一致。
- r2c2:有證據的原有漏查。
- 兩條都不是有證據的修復回歸,regression-set 填 none。

## 先查世界

- PRIOR-ART:r2c2 同 r1 c1 那一組——SQLFluff 的 dialect 只認一個小寫名、不收帶版本的寫法(https://docs.sqlfluff.com/en/3.4.1/reference/dialects.html),版本另有欄位;不擴大拼法清單去猜帶版本的值。
