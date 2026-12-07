severity: major

圖譜鏡頭:`Systems/bound-tests-gate` 的 ★INVARIANT★(紅、懸空、偽證據、方法名不合法、unfilterable 都擋,沒 run_cmd 與沒綁定不擋但寫帳)不受影響。本設計只換「跑過的證據」來源,證不出仍判 unfilterable 並擋,`no-reader` 是 fail-closed。唯一牽動的是該節點的三行 KEY(尾巴、`_RAN_EVIDENCE`、不比對測試名),計劃範圍 2 已列要同步改。

各節已讀。摘要、白話、為什麼、現況、落地順序、到期重看、不做、用詞、依據來源、舊否決比對、回退、對不上、條款對照、審計修正紀錄都已讀,與總綱〈要人裁〉七、十二、十三、十七、十八核對過,無 finding(要人裁各項描述與本篇引用對得上)。以下 finding 集中在範圍 1、〈實務隱患〉、S5–S7 與預期值表。

1. 「借 `_ChoiceCsRun.run`」與本篇其他寫法互相打架:前綴、`_BtProcs` 登記、S7 都做不出來
severity: major
blocking: 是 — 照字面實作會丟掉併發收尾登記、讓殘骸清理永遠對不上真目錄,S7 的「不讀結果夾」也做不出來。
引句:「`_run_bound_tests` 的 `_one` 工作者建結果夾(整套借選擇點那批的 `_ChoiceCsRun.run`),跑完在刪夾之前用 `_choice_trx_read` 讀一次」

選擇點那批的 `run` 有四處與本篇不合。

- `run` 自己 `mkdtemp(prefix="lumos-trx-")`,前綴寫死。本篇卻要求 `_BOUND_CS_RESULT_PREFIX`「不得是別的既有前綴的開頭」,而 `lumos-trx-` 正是選擇點那批已用的前綴。
- 若沿用 `run`,真實結果夾都叫 `lumos-trx-*`。清理呼叫 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 要嘛撞到選擇點的前綴,要嘛永遠對不到真目錄。S6 的殘骸測試是自己造假目錄,會照綠。
- `run` 呼叫 `_kill_run` 時只帶 `keep_re` 與 `extra_env`,沒有轉 `started=procs`。合約測試閘的 `_BtProcs.reap` 靠它收同批還在跑的子程序。
- 因此 `bound_tests.parallel` 大於等於 2 時,一支丟例外或收到 Ctrl-C,C# 的 dotnet 與 testhost 會變孤兒。這是高風險代碼審併發席那條既有修補的倒退。
- `run` 內部無條件讀結果夾再刪夾,只回已解析結果。範圍 1 的「讀取配套沒部署:不讀結果夾」、S7 的「不讀結果夾」做不到,`run` 一定會讀。
- `run` 的 `keep_re` 是語言表的 `\): error `。範圍 1 說「`re` 鍵保留給 `_ran_evidence_re` 當保尾巴的樣式」,借用後就不成立。
- 〈審計修正紀錄〉③5 把這題升成正式題 O1 留給第一輪,但範圍 1 正文已經照借用寫死。

file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:29810-29821`(`_ChoiceCsRun.run`:`mkdtemp(prefix="lumos-trx-"…)`、`_kill_run(cmd, cwd, timeout, keep_re=self.row["keep_re"], extra_env=env)`、無 `started`、`_choice_trx_read(d)` 後 `rmtree`)
file: `/Users/enzo/harness/lumos-csharp-l3/scripts/lumos:78734`(主線 `_one` 用 `started=procs`)

2. 結果元組加第 7 欄,規格閘 `_spec_gate_judge_items` 的 6 元組拆解沒列入要改的處所
severity: minor
blocking: 否 — 會當場丟 ValueError、既有測試會紅,不會悄悄壞;但規格漏列,實作者得自己發現。
引句:「加在最後成為第 7 欄(非 C# 或判綠的列放 None;`_bound_tests_check` 拆元組的幾處一起改)」

計劃只點名 `_bound_tests_check`。同篇讀者清單寫了 `_run_bound_tests` 的呼叫端還有 `_spec_gate_judge_items`,它直接拆 6 欄。每一列(含 no-cmd 與非 C#)都變 7 欄,所以規格閘與相依回歸、修正關卡第 4 項會對所有語言的專案崩潰。`rc, tail, secs, to = seen[key]` 那處也要隨「新的欄位」改,同樣沒列。

file: `/Users/enzo/harness/lumos-csharp-l3/scripts/lumos:16648`(`for node_id, plat, method, verdict, detail, _secs in results:`)
file: `/Users/enzo/harness/lumos-csharp-l3/scripts/lumos:78764`

3. 「有結果檔但零筆」是最常見的沒證據情況,四個原因碼都沒明確收它
severity: minor
blocking: 否 — 判定(沒證據)不受影響,錯的是帳上原因碼與 RETIRE-IF 的度量。
引句:「四個原因:`no-trx`(一份可讀的結果檔都沒有)、`over-limit`(碰到上限)、`not-executed`(有結果但綁的那支沒被執行)、`no-reader`(讀取配套沒部署)」

w17 案例 04(篩選對不到)是離開碼 0、兩份 trx 都 0 筆。S3 的 `#if` 排除案例走同一條路。此時 `files>0`、`rows==0`:

- 對 `no-trx` 來說,「可讀的結果檔都沒有」不成立。
- 對 `not-executed` 來說,「有結果」也不成立,因為沒有任何一筆結果。

選擇點那批的 `_choice_cs_no_result` 把它併進 `ran<=0` 的「沒有讀到任何測試結果」分支。實作者若照那個分支把它記成 `no-trx`,每一次打錯名或 `#if` 排除都會算進 RETIRE-IF 的「新測試平台」訊號,同一個 `root` 很快湊滿 4 個日期。S5 預期值表只覆蓋「結果夾空的」,沒有這一格。

file: `/Users/enzo/harness/lumos-csharp-l3/governance/review-reports/CSharp測試守衛/evidence/w17/files/W17-report.md:48`(04 篩不到:兩份 trx、0 筆、離開碼 0)

4. 巢狀類別的綁定名寫法:`外層.內層.方法` 篩選對不到,`外層+內層.方法` 比對永遠不命中
severity: minor
blocking: 否 — 改綁 `內層.方法` 或純方法名可繞過,但訊息教的「改綁 `類別.方法`」對已經這樣綁的人沒用。
引句:「用 `_choice_cs_bound_hit` 與 `_test_ref_method`:綁定名可帶類別段或命名空間」

xunit 巢狀類別的 `className` 與 FullyQualifiedName 用 `+`,w17 案例 11 篩 `PricingTests+Nested` 才選得到。

- 綁 `Outer.Inner.M5`:靜態檢查認為存在。`{method}` 原樣代入成 `FullyQualifiedName~Outer.Inner.M5`,不是 `Outer+Inner.M5` 的子字串,選不到任何測試。離開碼 0、零筆,判沒證據。命中函式雖然會用 `[.+]` 切段,卻根本沒機會比對。
- 綁 `Outer+Inner.M5`:篩選選得到,但 `_choice_cs_bound_hit` 把綁定名只用 `.` 切成 `["Outer+Inner"]`,對上 `[.+]` 切出的段尾 `["Inner"]`,永遠不等,同樣判沒證據。
- 只有 `Inner.M5` 與純方法名走得通。S1 預期值表沒有巢狀類別的綁定列。

file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:29726-29733`(`_choice_cs_bound_hit`)
file: `/Users/enzo/harness/lumos-csharp-l3/governance/review-reports/CSharp測試守衛/evidence/w17/files/W17-report.md:102,147`

5. 整套跑「任一筆執行過就算」沒有條款、預期值格,也沒有原因碼
severity: minor
blocking: 否 — 沿用舊閘的天花板,不是退步;但規格沒把它變成可測的東西,實作者自行決定。
引句:「整套跑(指令沒有 `{method}`)任一筆執行過就算。」

整套跑時,綁的那支被 `[Fact(Skip)]` 跳過或根本不在結果檔裡,只要別支跑了就綠。此時 `not-executed` 原因碼不會出現。

- 計劃已經有逐支結果可比對,卻選擇不比,〈實務隱患〉與〈不做〉都沒交代。
- S1 與預期值表都沒有整套跑那一格。實作者可以做成「任一筆」,也可以做成「綁定那支至少一筆」,兩種都符合條款字面。

file: `/Users/enzo/harness/lumos-csharp-l3/scripts/lumos:78776-78777`(舊註解「誠實邊界」:整套跑證不出綁的那一支)

6. S6 預期值格的「讀檔次數等於不重複 (root, cmd) 數」與同格的逾時、例外、S7 的不讀互相矛盾
severity: minor
blocking: 否 — 只是測試斷言寫不出來,不會做出壞閘。
引句:「`_choice_trx_read` 被呼叫的次數 應 等於不重複的 `(root, cmd)` 數」

同一格的情境含「另一條綁定的工作逾時、另一條丟例外」。逾時時 `run` 回 `res=None`,不呼叫 `_choice_trx_read`。例外路徑沒走到讀檔。S7 的 `no-reader` 又規定不讀。所以實際次數是「不重複 (root, cmd) 數,減去逾時、例外與 no-reader 的那幾個」。條款字面與預期值格照寫會斷言錯。

file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:29819`(逾時不讀)

7. ⚠ NUnit、MSTest 的 TRX 語意只靠 S3 手驗,而 S3 的手驗清單沒有碰到判法吃的欄位
severity: minor
blocking: 否 — 判不準,標 ⚠ 交編排者;計劃已承認只驗過 xunit。
引句:「NUnit、MSTest 的結果檔沒看過。處理:條款 S3 手動驗一次。」

判法依賴三件事,S3 的兩種手驗(綁存在判綠、`#if` 判沒證據)都不覆蓋:

- NUnit 的 `[TestCase]` 與 MSTest 的 `[DataRow]` 在 TRX 的 `TestMethod@name` 是純方法名還是帶參數。若帶參數,`_choice_cs_bound_hit` 的 `name == bound` 永遠不等,參數化測試一律假紅。
- NUnit、MSTest 的略過與 Inconclusive 在 TRX 的 outcome 字串。`ran` 把「不是 NotExecuted」的 outcome 全算作已執行,離開碼又是 0。若某框架的略過寫成 `Inconclusive` 之類,綁定那支被略過卻判綠。w17 只有 xunit 的 `NotExecuted`。
- MSTest 資料列的 `InnerResults` 巢狀 `UnitTestResult` 會讓同一支的筆數翻倍,影響 `ran`。

建議 S3 的手驗至少各加「參數化綁定」與「略過綁定」兩次。

file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:29577,29672-29673`(`ran = 全部筆數 − NotExecuted`)

8. 綁方法名而同名的另一個類別被 `#if` 或專案排除時,仍會判綠
severity: minor
blocking: 否 — 同名跨類別本來就是已知含糊,計劃教人改綁 `類別.方法`;但 S3 與 S1 宣稱的保證在這個情境不成立。
引句:「只綁方法名而結果檔對到兩個以上同名類別、其中有被跳過的時 應 判沒證據」

這條規則只看結果檔裡看得到的類別。`A.M5` 被 `#if` 排除或所在專案沒建出來,結果檔只有 `B.M5` Passed。`ncls=1` 走 `any`,判綠。靜態檢查看得到兩個同名方法,綁的意圖多半是 A。S3 把「被 `#if` 排除就判沒證據」列為條款,但此情境不成立。

file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:29691-29695`

風險類逐類:

- 金流、對外送出:無。只讀本機結果檔、寫本機結果夾。〈實務隱患〉的排除理由成立,還原套件連網是既有行為。
- 不可逆:排除理由偏窄,但沒有具體失敗情境。`_isolated_worktree_sweep` 對系統暫存區做「前綴加萬用字元」的遞迴刪除。清理只動超過一天且沒有保留標記的同前綴目錄,目前沒找到會誤刪的路徑。唯一實質問題是 finding 1 的前綴對不上。
- 併發:finding 1 的 `_BtProcs` 登記遺失屬此類。同機兩次推送各用各的結果夾,一天的門檻也擋得住誤刪對方的活目錄。
- 資源:結果檔大小與筆數上限沿用選擇點那批(單檔 8MB、合計 64MB、10 萬筆),可行。finding 1 的前綴問題是殘骸會長期留在暫存區。

總結:最嚴重 severity 為 major,共 1 條 blocking(finding 1);另有 7 條 minor 不阻擋(其中 7 為 ⚠ 判不準)。
