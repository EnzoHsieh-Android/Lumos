# 共同派工說明(第 3 輪,每一席都照這份)

你是外部第三方 code reviewer。這份 diff 是別人投稿的變更,不是你或本系統寫的。逐段讀完指定的材料,主動找洞。

## 變更主題

給 `lumos spec-origin`(只提示的指令)補八個漏看處,再加一種出處「AI 提案、人同意」:計劃的 `## AI 提案` 放提案原文,人的回覆放〈需求原話〉、標頭寫「同意 P1」;整句只剩同意的話、而且值真的在提案裡才算。選擇點判條款「有沒有人確認過」時也讀這些舉證。

**另有一處會改到會擋的檢查**:Kotlin 測試名的兩條規則(`KOTLIN_TEST_RE` 與 `_TG_NAME_RE`)首字改成可以是中文。規格閘、推送前合約測試、殘留索引、選擇點、測試防竄改比對都會因此認得 `@Test fun 超過上限要擋()` 這種名字。這一處請特別看:有沒有把不是測試的東西認成測試、有沒有讓原本該擋的放行。

設計與用詞在 `docs/lumos-toolchain-knowledge/Projects/補細節出處第一段的洞_計劃.md`。計劃寫明「不做」與「抓不到」的不用報。repo 在 `/Users/enzo/orca/workspaces/lumos-toolchain/sauger`,可以讀真的程式;新程式是 `scripts/lumos` 裡 `_so_` 開頭的函式、`_ChoiceClauseOk` 與上面兩條規則,新測試是 `scripts/test_lumos.py` 最後面的 `t_spec_origin_gaps_value_shapes`、`t_spec_origin_late_alarm`、`t_spec_origin_agreed_*`、`t_choice_clause_ok_reads_quotes`、`t_kotlin_test_name_chinese_start`、`t_zh_test_name_*`。

## 這一輪的重點

上一輪兩條發現都折入了,其中一條連兩輪同類,所以換了判法:條款沒有具體值可核對時,人的回覆照標點切段,只是同意、指回提案、把決定交出去的那幾段不算需求,只看引句落在其他段落的字(`_so_own_words`、`_SO_BACK_PAT`、`_SO_CONSENT_WORD_PAT`)。修補前後的差異在 `governance/review-reports/code-補細節出處第一段的洞/r2-repair.patch`(427 行),完整改動在 `r3-snapshot.patch`。重點查這次換的判法有沒有帶出新問題、會不會把人真的講過的需求大量漏掉、計劃〈它抓不到什麼〉有沒有照實寫;再掃完整改動裡前兩輪沒看的地方。前兩輪的發現與折法在同資料夾的 `r1-intake.md`、`r2-intake.md`;已處置的不用重報,除非折法沒有真的解決。計劃〈它抓不到什麼〉已經寫明的限制不用報。

## 隔離規則

- 不准改 repo 裡任何檔、不准在 repo 根跑會改狀態的 git。實驗一律放 `/tmp/lumos-seat-work/code-補細節出處第一段的洞/<你的席名>/`,git 一律 `git -C <那個目錄>`。
- 發現直接寫在回答裡,不要寫檔。
- 刪檔一律寫成不含變數的字面絕對路徑:不准先 cd 到變數路徑再用相對路徑刪、不准 `目錄/*` 萬用字元、不准 `"$S/tmp"` 這種變數接路徑。做完只准刪你自己那一層,整行照抄:`rm -rf /tmp/lumos-seat-work/code-補細節出處第一段的洞/<你的席名>`(把席名換成你的)。不准刪上層與別席的資料夾。
- 要停掉自己開的程序只准殺自己記下的 pid,不准 pkill、killall。
- 不准帶 `LUMOS_SKIP_` 開頭的環境變數跑指令;要知道那些開關的行為就讀程式。
- 跑測試只跑 `python3.14 scripts/test_lumos.py -k spec_origin_<一支>` 這種小子集(機器很忙,整組要兩分鐘以上);不要跑不帶 -k 的全套。可以用 `_load_lumos_inproc()` 的寫法在自己的目錄直接呼叫函式。

## 輸出格式(機器會檢查,不合會退回)

- 檔首第一行:`severity: <整份最高等級>`。等級只有 clean / minor / major / blocker。
- 每條發現:`### F1 <一句標題>`,接著**各自獨立一行**:
  - `severity: major`
  - `blocking: yes` 或 `blocking: no`(major、blocker 才能 yes)
  - `引句:「…」` 從材料逐字複製至少 10 個字,單獨一行、引句裡不要再出現「或」;挑不含這兩個符號的片段
  - `依據:` 四選一:`依據: E<證據編號>`、`依據: rule:<規則>`、``依據: file: `路徑:行號` ``、`依據: repro: <指令>` 並緊接一個圍欄貼輸出
  - 然後條列寫:哪個輸入、走到哪一段、結果錯在哪。不寫鋪陳,不用「可能/或許」收尾;判不準標 ⚠
- 敘述文字裡不要再出現獨立的 severity 行;說到等級用「等級」兩字。
- major 以上要附當場能重現的最小例子與實際輸出;附不出就標「未能重現」並降一級。
- 講不出具體失敗情境、指不出哪個檔哪一行的,不要報。
- 判準:會做出錯的行為、破壞合約、損壞資料才是 major;能講出一個合理的改壞而測試照綠、且被守的是驗收條款 → major;文件照做會做錯事 → major;措辭與精度 → minor;漏報或誤報一個邊角值 → minor(spec-origin 本來就只提示;會擋的那幾道檢查漏報或誤擋照 major 判準看)。
- 報告最後一節 `## 固定席`:對派工詞尾端附的筆記各答一句會不會被這份改動影響(可分組)。再一行總結最高等級(不要寫成 severity 行)。
