severity: major
model: claude-sonnet-5-6

## Findings

### F1　「只提醒不擋」跟實作會留下的測試互相矛盾
severity: major
blocking: 是
引句:「不擋提交、不擋推送、不寫治理帳:先看準不準。」
- 位置:〈不做〉、〈需求原話〉第一條。預期值表 S3 只講「體檢離開碼不變」。
- 實作裡有一條讀真 repo 的斷言 `check("這個 repo 的技能檔沒有超標、填值說法一致", lines == [])`。
- 輸入:任何人把一支入口頁寫超過上限,或在兩份手冊寫出兩種填法。體檢只提醒,`t_skill_health_doctor_section` 卻翻紅。
- `skills/` 不在 `_DOCS_ONLY_PATHS`,改手冊的 PR 在 CI 跑全套。專案規定 CI 綠才合併,等於擋下合併。
- 下一行斷言還要求 `sorted(limits) == sorted(bigger)`。手冊縮到 5,000 以下而沒刪 `_SKILL_TOKEN_LIMITS` 那一列,也翻紅。
- spec 沒交代這支測試該不該斷言真 repo 乾淨。實作者照 S3 寫,就做出一道擋人的閘,違反使用者要的「先只提醒不擋」。
- REVISIT 寫「再評估要不要改成會擋」,實際上已經會擋。
- file: `scripts/test_lumos.py:12442`
- file: `scripts/test_lumos.py:12445`

### F2　填值說明沒定義;加引號的填值整類比不到
severity: major
blocking: 是
引句:「當同一支技能的兩支檔對同一指令的同一旗標寫了不同的填值說明時」
- 位置:S4、S5、預期值表。spec 全文沒講「填值說明」是什麼形狀:加引號的 `--note "<…>"`、沒角括號的 `--p light|high` 算不算,都沒寫。〈不做〉也沒列引號。
- 程式在比對前把引號整塊吃掉(`_SKILL_TOK_RE` 第一個分支)。
- 實跑:SKILL.md 寫 `--why "<為什麼>"`,附檔寫 `--why "<完全不同的填法>"`,`_skill_flag_value_conflicts` 回 `[]`。
- 這是手冊的常見寫法:`skills/` 裡扣掉 history.md,`--旗標 "<…"` 這種形狀用 grep 數到 87 處。
- 我把引號內的 `<…>` 放進比對,對現在的 repo 跑出 7 處寫法不同,例如:
  - `lumos-project-notes` 的 `stale --match`,有 4 種寫法。
  - `code-loop skip --note`,一邊寫 `<為什麼不審>`、一邊寫 `<理由>`。
  - `signoff --note`,一邊寫 `<為什麼>`、一邊寫 `<確認了什麼>`。
- 這 7 處是不是真矛盾,我沒逐一對程式。
- 所以「這個 repo 填值說法一致」的乾淨結果,有一大塊是沒比到。
- file: `scripts/lumos:5474`

### F3　「同一支檔裡的不同寫法不比」有兩種讀法
severity: minor
blocking: 否
引句:「不比同一支檔裡的不同寫法:同一份手冊裡常是分情況寫,讀的人看得到上下文。」
- 輸入:SKILL.md 分兩種情況寫 `--p <甲>` 和 `--p <乙>`,附檔只引用 `--p <甲>`。
- 讀法一:附檔的說法在入口頁裡有,不算矛盾。讀法二:跨了檔又有兩種值,要報。
- 實跑走讀法二,列出「2 種填法說明」。預期值表沒有這一列。
- 搭配 F1,這種提醒會讓測試翻紅。

### F4　「中日韓字」跟實際計數範圍不符
severity: minor
blocking: 否
引句:「中日韓字與全形標點每個約 1.326 token」
- 程式的範圍是 `\u3000-\u9fff` 和 `\uff00-\uffef`,韓文音節和擴充 B 區漢字都不在內。
- 實跑:9,000 個韓文字估 4,221,9,000 個擴充 B 漢字也估 4,221,都不提醒。
- 本專案只顧中英文,後果只是少一條提醒。改 spec 的字面(寫明範圍)即可。
- file: `scripts/lumos:5455`

## 逐節結果
- 開頭、PRIOR-ART、RETIRE-IF、REVISIT:已讀,無 finding(REVISIT 與現況的落差併在 F1)。
- 需求原話、範圍:已讀,見 F1。
- 條款:
  - S1、S2、S3:已讀,無獨立 finding。邊界實跑 3,770 字加換行估 4,999、3,771 字估 5,001,跟表不衝突。
  - S4、S5:見 F2、F3。
  - S6:已讀,無 finding。五種狀態與手冊章檔對得上。
- 預期值表:缺引號填值(F2)、同檔兩值加他檔引用(F3)、真 repo 超標時測試該不該紅(F1)。
- 上限怎麼定:已讀,見 F4。
- 不做:見 F1、F3。
- 手冊改字的獨立比對、審計修正紀錄:已讀,無 finding。我沒有重驗那次比對。
- 依據來源:已讀,無 finding。Verification 目標檔存在;官方網址和實測數字我沒重驗。
- 交叉引用:`Systems/lumos-cli-read`、`Systems/loop-convergence-recording` 與 Verification 那篇都存在。
- 回退:已讀,無 finding。

## 實務隱患
- **併發:**無。兩道檢查只讀檔、只印字,不寫任何東西。
- **大輸入:**沒發現問題。既有測試有 20 萬層壞括號的案例,我沒另跑更大的輸入。
- **回退:**無。還原合併提交就回到原狀,沒有資料要收。
- **誤報:**見 F3。
- **守衛面:**見 F1,提醒透過測試變成了擋合併。`chapter` 欄不影響放行判定。

暫存目錄 `/tmp/lumos-seat-work/技能檔機械檢查/邊界-sonnet` 已刪。

最嚴重等級:major;blocking 2 條(F1、F2)。
