severity: major

以下逐條 finding。每條的引句都取自凍結的 r1-snapshot.md,審材外的查證用 file 行。

1. 〈範圍〉第 1、7 項:誠實層改傳 `_tg_seen_exts()` 後,所有 `.cs` 都不再被標「沒比過」,但 C# 正式碼與認不到屬性的 `.cs` 其實沒有被比。
   - 引句:「正式碼不比,進抓不到」
   - 問題:規格自己寫 C# 正式碼不比(〈不做〉也排除 `tq/test-env-sniff`)。〈用詞〉規定兩版都沒有測試屬性的 `.cs` 不比也不列,自訂屬性的測試也不比。
   - 佐證:file: `scripts/lumos:106235-106262`。`_unseen_files` 只看「副檔名在宣告語言、且不在 seen_exts」。`.cs` 整個進 seen_exts 後,下面這幾種檔都不會再出現在提醒裡:
     - 改到的 C# 正式碼。
     - 不含 `[Fact]` 等屬性的測試輔助檔。
     - 用自訂屬性的測試檔。
   - 這些原本都會被印成「提醒:這次改到 N 支 .cs 正式碼…沒比過它們」。
   - 〈天花板〉只列「C# 正式碼偵測測試環境」,沒有這幾種檔。結果是 `lint-new` 乾淨出口回到「連測試竄改都查過」的假印象,而那正是 Issues/CSharp測試被動手腳新增告警閘回乾淨也不講沒比過 要修的事。
   - 判準:沒檢查要講的保證被這份設計靜默收回。
severity: major
   - blocking: 是(誠實層回退成會誤導的靜默)

2. 〈範圍〉第 7 項與 S18:既有測試會壞的比規格點名的多,而且 `_tg_seen_exts()` 拆成第二個來源,違反誠實層計劃的單一來源規則。
   - 引句:「斷言這句字樣的既有測試一起改(改測試總檔要先簽名)」
   - 問題:規格只點名 `t_honest_test_guard_names_unseen_cs`。實際會被這個改動弄紅的至少有三支:
     - `t_honest_test_guard_names_unseen_cs`:file: `scripts/test_lumos.py:193740-193790`。它斷言印「作弊比對只看 Kotlin/Java」。它的「把 `_TG_SRC_EXTS` 換成含 `.cs` 才不再唸」那段,在新設計下前置條件就不成立(宣告 C# 後本來就不唸)。
     - `t_honest_test_guard_unseen_list_capped`:file: `scripts/test_lumos.py:193792-193806`。它斷言 `.cs` 清單與「N 支 .cs 測試檔」。
     - `t_lint_new_says_cs_tests_not_compared`:file: `scripts/test_lumos.py:216394-216410`。它整支斷言 lint-new 對 `.cs` 印那句。
   - `_codeloop_unseen_step` 那組測試(file: `scripts/test_lumos.py:193940-193995`)用 `.cs` 檔斷言 guard 格,多半也會變。
   - 單一來源:誠實層計劃寫「作弊比對讀 `_TG_SRC_EXTS`,不另抄;常數只在那道真的做出新語言的比對之後才改」,見 `Projects/CSharp誠實層_沒檢查要講_計劃.md` 第 183 行。`scripts/lumos:68906` 的常數註解也這樣寫。新設計刻意不改常數、另開 `_tg_seen_exts()` 加進 C# 副檔名,等於破了這條規定。
   - 這份計劃沒有更新誠實層計劃的 S2、第 183 行,也沒有更新註解。
   - 判準:至少三支既有測試與一條既有合約字面被推翻,而且只點名一支。
severity: major
   - blocking: 是

3. 〈範圍〉第 7 項與〈天花板〉:`_TG_LIMITS` 與標準的「抓不到」只拿掉兩句,其餘句子對 C# 變成假話。
   - 引句:「拿掉「其他語言(例如 .cs)會在提醒裡講沒比過」與「C# 的 conditional-assert 要等」兩句,加一條 C# 抓不到」
   - 問題:file: `scripts/lumos:70748-70760` 與 `skills/lumos-project-notes/commands/test-quality-standard.md:39` 的其他句子沒有標明只指 Kotlin/Java,卻跟 C# 的新行為直接相反。
   - 衝突的句子:
     - 「參數化測試刪資料列」:C# 有 `tq/data-row-removed`。
     - 「catch 裡只印出例外而 try 沒有斷言」:C# 有 `tq/catch-no-fail` 乙/丙。
     - 「在測試本體裡提早 `return`」:C# 的 `tq/skip-added` 抓裸 `return;`。
     - 「同一個 try 有好幾個 catch 時只看第一個」:C# 是「每個 catch」都看。
     - 「修飾詞改動不算測試有變」:規格明寫 C# 的 `annot` 含修飾字、改了算有變。
     - 「`tq/mock-echo` 只認 MockK」:C# 認 NSubstitute 與 Moq。
   - 這份清單同時印在 `lumos test-guard` 輸出與 `--json` 的 `limitations`,會誤導讀的 AI。
   - S19 只釘「兩邊逐字相同」,抓不到「內容對 C# 說謊」。
   - 判準:同步後的清單內部自相矛盾,而且機器釘不到。
severity: major
   - blocking: 是

4. 〈範圍〉第 8 項、〈回退〉與其他計劃:第一版標 `superseded` 會一次觸發別份計劃的事件綁定回頭行,但規格沒列處理。
   - 引句:「第一版計劃標 `superseded` 指到這篇」
   - 觸發點:`Projects/CSharp測試約束式判讀_計劃.md:51` 的 REVISIT 是 `[when-status:Projects/CSharp測試比對_計劃=done|superseded]`。`Projects/CSharp後端平移總路線_計劃.md:95` 與 `Projects/CSharp測試比對_計劃.md:277` 也是同樣的條件。事件發生那次推送會被點名、預設擋下。
   - 約束式判讀計劃的 RETIRE-IF(第 49 行)寫「第一版被撤回或改 superseded 就撤」。但新規格〈範圍〉3 已經自己做了 `Is.EqualTo(5)` 改 `6` 的判讀,與那份計劃範圍重疊。
   - 這份計劃的 `related` 沒列約束式判讀計劃,〈範圍〉8 也沒說它該撤、該併還是該改指。
   - 總路線第 67 行還寫第③份「停在等使用者裁怎麼走」,規格沒要求同步。
   - 判準:標 superseded 的那次推送會被 REVISIT 擋下,而規格沒預排任何一處的處置。
severity: major
   - blocking: 是

5. 〈範圍〉第 8 項:綁 `configs/ast-grep/csharp-test-guard/sgconfig.yml` 的回頭行永遠等不到事件,只剩日期保底。
   - 引句:「第一版計劃標 `superseded` 指到這篇」
   - 問題:新設計不做 ast-grep,那個檔永遠不會出現。
   - 哪些行受影響:
     - `Projects/CSharp測試屬性共用清單_計劃.md:46`:要求改寫 S5 的「比對那半預篩」,但比對那半已不存在。
     - `Projects/CSharp測試比對_計劃.md:55`、`96`、`187`、`302-313`、`324`、`350`、`727` 等十幾行 `[when-file:…sgconfig.yml]`。
   - 後果:
     - 共用清單那條會在 2027-01-31 到期,指揮人去改一個不存在的東西。
     - 共用清單計劃把 `_cs_test_attr_pattern(extra=…)` 的 `extra` 參數寫成給「比對那半找自訂屬性」用。新規格〈不做〉自訂屬性,`extra` 變死參數,它的測試與文字還留著。
   - 規格只說標 superseded,沒說這些行要加 `[closed:]` 或改寫。
   - 判準:知識同步的洞,不處理就留下會誤導接手者的有效 REVISIT。
severity: minor
   - blocking: 否(不擋功能,但三個月後有人會被舊指令帶偏)

6. 〈範圍〉第 1、6 項:`.verified.` 一律判成 `image`,條件與順序沒寫完。
   - 引句:「再對副檔名 `.cs`(轉小寫比)回新的種類 `cs`」
   - 問題:
     - `_tg_kind` 判 `.verified.` 的位置沒說,在 `_RULEPACK_SAMPLE_RE` 排除與 `_TG_IMG_NOT`(排除 `docs/`、`fastlane/` 等)之前或之後都沒寫。
     - 沒有條件限制成只在宣告 C#/Verify 的專案才生效。任何專案裡路徑含 `.verified.` 的檔(例如 Kotlin 專案的 `x.verified.json`)都會變 `tq/snapshot-changed`。
     - `tq/snapshot-changed` 的說明是「截圖基準圖或比對門檻有變」,修法寫「看新舊比較圖」(`scripts/lumos:69611` 的 `_TG_WHY`)。對文字快照不適用,而規格的 `_TG_WHY_CS` 清單沒包含這條。
   - 判準:新規則行為對非 C# 專案也生效,說明文不合用。
severity: minor
   - blocking: 否

7. 〈範圍〉第 8 項:文件同步清單漏了幾處寫死「Kotlin/Java」的現有字樣。
   - 引句:「把那行等 C# 的 REVISIT 收掉」
   - 漏的位置:
     - `scripts/lumos:107716`:放行小結「作弊比對看過 Kotlin/Java 的改動」。
     - `skills/lumos-project-notes/commands/06-代碼審與推送.md:43`:「任何 Kotlin/Java 專案…都會跑」。
     - `06-代碼審與推送.md:31`:沒看提醒「只認 Kotlin/Java」。
     - `scripts/lumos:109912`:`test-guard` 的 HELP 描述(「不合 JUnit 規格」、「斷言全在條件或回呼裡」)。
     - `Systems/test-guard.md:49` 的 WHY 寫「作弊比對只認 `_TG_SRC_EXTS`」,在新設計下變錯。
   - 規格只列了標準、06 的候選種類那格、test-guard 的 WHY 與 REVISIT。
   - 判準:接手的人會讀到過期事實。
severity: minor
   - blocking: 否

8. 〈範圍〉第 8 項與 `lands_in`:`Systems/test-quality-cli` 列了落點,但〈範圍〉8 沒說要寫什麼。
   - 引句:「[[Systems/test-guard]] 加 WHY(為什麼沿用文字判讀、為什麼不做紅燈版)」
   - 問題:
     - 標準文件 `test-quality-standard.md` 歸 `Systems/test-quality-cli`(責任欄寫了這份標準,`about_code` 含 `scripts/lumos`)。改它屬於那一篇的範圍,規格沒寫要在那篇留 WHY 或標示該篇已更新。
     - `lands_in` 與〈範圍〉8 的落點不一致。
   - 判準:按「改了程式要寫說明就寫進改到那支檔的家」規定會漏一篇。
severity: minor
   - blocking: 否

9. 〈範圍〉第 1 項:怪檔名的 `tq/unreadable` 對所有 `.cs` 生效,與「正式碼不列」相衝。
   - 引句:「其餘不列(正式碼不比,進抓不到)」
   - 問題:file: `scripts/lumos:69783-69795` 的 `_tg_sort_changes` 在分流前,對 `not good or "\n" in path` 的檔一律列 `tq/unreadable`。`.cs` 回 `cs` 種類後,任何檔名含換行或非 UTF-8 的 C# 正式碼都會多一條可放行候選。規格只限制「太大或讀不出內容」,沒有涵蓋「路徑不合法」。
   - S17 沒有這種情形。
   - 判準:行為變化沒被規格或條款覆蓋。
severity: minor
   - blocking: 否

10. 〈用詞〉斷言與〈範圍〉第 4 項:`Assert.Pass` 同時算斷言與跳過記號,「排在這支方法所有斷言之前」自指。
    - 引句:「以及排在這支方法所有斷言之前的 `Assert.Pass(`」
    - 問題:〈用詞〉斷言那條與〈範圍〉3 把 `Assert.Pass` 列為由補數小正則數的斷言。若它自己算斷言,「所有斷言之前」對只有一句 `Assert.Pass()` 的測試是自指,結果取決於實作順序。S5 只測兩種有其他斷言的形狀。
    - ⚠ 判不準實作端怎麼取,先標出來。
severity: minor
    - blocking: 否

11. S26:`[keeps]` 條款綁的測試不存在,且找不到「既有 C# 測試」。
    - 引句:「它的既有 C# 測試應照綠 [test:t_so_cs_functions_shared_core] [keeps]」
    - 問題:`t_so_cs_functions_shared_core` 在 `scripts/test_lumos.py` 零命中。整個測試檔也沒有任何直接引用 `_so_cs_functions` 或 `_so_cs_statements` 的測試(grep 零命中)。實際守著細節出處檢查 C# 的只有 `spec-origin` 區那批(file: `scripts/test_lumos.py:217893` 起),規格沒點名。
    - 若 `[keeps]` 的意思是「綁既有測試」,這一格就是懸空綁定,會被綁定測試閘判懸空。
    - 判準:「既有測試照綠」缺指認,也守不住重構。
severity: minor
    - blocking: 否

已讀、無 finding 的部分:
- 白話、需求原話、為什麼、PRIOR-ART、RETIRE-IF、REVISIT:5 個檔案路徑都存在,2027-03-31 到期日合理。
- 〈範圍〉第 2 項的核心抽取:`TEST_METHOD_RE` 不變,`_so_cs_functions` 行為不變,與 `scripts/lumos:19914` 的現況相符。
- 〈範圍〉第 4 項的元組欄位:四個拆元組處(`_tg_test_rules` 兩處、`_tg_renames`、`_tg_rb_compare`)與 `scripts/lumos:69839-69858`、`70663` 相符。
- 〈範圍〉第 7 項的 `check.py`:`tq_wiring_problems` 只查型錄指到的 `tq/` 在 `_TG_WHY` 裡,方向相反,不用改(file: `configs/ast-grep/kotlin-android/check.py:765-779`)。
- 〈實務隱患〉、〈依據來源〉、〈舊否決比對〉、〈驗收條款〉、〈預期值表〉、〈回退〉、〈天花板〉、〈代簽代裁〉:逐項讀過,除上列各條外無其他 finding。
- 附帶節點判讀:
  - `Systems/bound-tests-gate`(★INVARIANT★):這份設計不改它綁的行為,但 S26 懸空綁定會踩它。
  - `Systems/guard-kill`:不影響。這份不碰 guard kill 的 rc 優先序與 `--json` 純度。
  - `Systems/lumos-cli-lifecycle`:不影響。這份不碰 re-inject。
  - `Systems/pitfalls-code-loop`(★RISK★):C# 候選走既有 `lint-new` 判定,範圍 7 只改誠實層字樣,沒有新接線。
  - `Systems/lint-declaration-health`(★RISK★):不影響,但要等 finding 1 修完再確認。

最嚴重 severity:major;blocking:是共 4 條(finding 1、2、3、4)。
