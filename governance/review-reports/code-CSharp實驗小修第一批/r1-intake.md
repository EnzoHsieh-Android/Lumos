# code-CSharp實驗小修第一批 r1 收貨紀錄

兩席(正確性-sonnet、架構對齊-sonnet)同輪收齊後才寫進卷證;報告從逐字稿原樣存檔。正確性席最後一行原寫「max severity: major」被收貨工具當成格式錯的嚴重度行,請該席原樣重交、只改那一行(內容未改);記帳前正確性席第 3 條引句出自 diff 外的 reference.md、錨不到凍結快照,當不了載體;請該席自己原樣重交、只把那條的引句換成它已給的 diff 內引句,另兩處改寫成行號佐證。架構對齊席報告用 `lumos report-normalize --write` 做純格式搬移(4 處列表式 severity 搬成獨立行)。

## 發現與去向

| id | 席 | 原報 | 去向 | 摘要 |
|---|---|---|---|---|
| c1 | 正確性-sonnet | major | 折入 | engine 寫成 PostgreSQL、postgres、帶空白被歸「沒檢查到」、還叫人別改 |
| c2 | 正確性-sonnet | major | 折入 | 沒有測試擋「非乾淨狀態也記 lint-new passed」;把條件改成 True 測試照綠 |
| c3 | 正確性-sonnet | minor | 折入 | reference.md 與 04-自檢與健康.md 的 perf-assume 結束碼沒提回 3 |
| a1 | 架構對齊-sonnet | minor | 折入 | _lint_stack_advice 自己讀設定檔,繞過既有入口 |
| a2 | 架構對齊-sonnet | minor | 折入 | _dotnet_output_dir 在 _stack_scan_skip 之外另加判斷,沒寫理由 |
| a3 | 架構對齊-sonnet | minor | 折入 | 取今天日期的寫法跟同檔其他處不同 |
| a4 | 架構對齊-sonnet | minor | 折入 | _INIT_ONBOARD_HINT 跟 _CHOICE_LANGS 並列,沒寫為何不併 |

## 機械重現

| id | 重現 | 結果 |
|---|---|---|
| c1 | 新測試 engine 寫 PostgreSQL / postgres / 'postgresql ' / ' Postgres ' 在修前程式跑 | HIT:4 條紅(rc 3、歸 engine-not-checked) |
| c2 | 修前程式把 `if lv.get("status") == "clean":` 改成 `if True:`,跑新補的反向案例 | HIT:「Y 沒檢查到時不記 lint-new passed」紅;還原後綠 |
| c3 | 新測試掃三份說明檔講 perf-assume 回 2 的行有沒有講回 3 | HIT:reference.md、04-自檢與健康.md 兩份紅 |
| a1 | 新測試平台名打錯(csharp-xunt)在修前程式跑 | HIT:舊寫法取開頭 csharp 照 C# 給建議 |

## 分組(依根因)

1. 輸入沒正規化就比對(c1):全 repo grep `postgresql`,只有 `_pa_validate` 一處比對 engine,沒有其他比對點。
2. 守衛缺反向案例(c2):補工具跑不起來(env-unavailable)的反向案例;擋下路徑本來就在更早處 return,測試說明裡「擋下時也記」改成「沒檢查到也記」。
3. 文件同步(c3):grep `perf-assume` 加「回 2」找齊三份(reference.md、04-自檢與健康.md、csharp-idioms SKILL.md),都補回 3 與全小寫寫法;加測試掃這三份。
4. 跟鄰居不一致(a1–a4):a1 改用既有的 `_platform_decl_cfg`(誠實層與選擇點判宣告的同一支),例外種類照 `_platform_declares`;a2、a4 在原處寫明為何不併進共用表;a3 改成同檔多數的寫法。

## 先查世界

- PRIOR-ART:c1 查設定裡資料庫名的慣例——SQLFluff 的 dialect 只認一個小寫標籤 `postgres`,不同寫法要使用者改(https://docs.sqlfluff.com/en/3.4.1/reference/dialects.html)。採用:只認一個寫法,別種拼法判格式錯並教人改;不採自動正規化(其他讀 engine 的地方要跟著改)。
- PRIOR-ART:c2 查「沒跑到不算乾淨」的做法——變異測試文獻把「測試沒失敗」與「沒偵測到」分開看,存活要另外判(https://arxiv.org/pdf/2103.08480 、https://orbilu.uni.lu/bitstream/10993/20289/1/ICSE15.pdf);沒找到針對 lint 帳記錄的現成規範。採用:每個擋或放行的分支都補正反案例,反向案例用改壞實測。
- PRIOR-ART:c3、a1–a4 是文件同步與本 repo 慣例對齊,沒有外部做法可比,照 repo 既有函式與寫法。

## 修補後檢查

- 子集:csharp_lab_fixes 三支 64 條、perf_assume 357 條、doctor_lint 49 條、stack 267 條全綠。
- 大輸入:深層巢狀 20 萬層設定檔 0.008 秒、2 萬個平台 0.013 秒、500 萬字元 engine 0.7 秒,最大記憶體約 123MB。
