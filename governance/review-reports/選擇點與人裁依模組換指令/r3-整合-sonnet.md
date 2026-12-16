severity: major

沒有附加段。

我先講結論:〈既有測試要翻的清單〉的主體算得對,但平行父程序彙總那段做不到,另有兩支會自己翻紅的測試沒列。清單的數字我自己重算,56 個函式、要改 35 個都對得上:26 支測試加 6 支輔助函式加 3 支釘舊行為的。

清單沒漏列、而且確實不會翻的:`t_choice_infect_guard_call` 數隔離樹次數,只有單平台單組。`t_cs_choice_run_env`、`t_guard_kill_shares_collision_check`、`t_bound_tests_cs_result_dir_per_run` 用字串釘主程式原文,不碰這批改的位置。S10 的 16 個檢查詞,我逐詞 grep,命中的檔數與行數全部對得上。lands_in、〈依據來源〉28 列、r1(37 條)與 r2(34 條)的條數、blocking 數、放行數也都對得上,正文也找得到折入處。四行綁 `t_choice_kill_module_cmd` 的回頭條件在 `test-profile-multiplatform`、`guard-kill`、`棧別提問表態閘`、`Issues/模組指令表罕見檔案系統狀態的訊息與索引缺口` 各一行,位置都對。

## F1 平行父程序拿不到跨組清單,spec 又寫「彙總不用改」
severity: major
blocking: 是
判準:照 spec 字面實作,平行時父程序印不出提示;補救需要改結果檔格式,而這個格式有一支沒列的測試釘死。

- spec 位置:〈選擇點端〉截斷時點名那段說「父程序把各子程序的清單接起來再叫」。〈治理帳〉平行那段說「父程序唯一多接的是印提示用的那份跨組清單」。〈狀態逐項去向〉卻把「平行子程序的切分與彙總」標「不用改」。
- 問題:子程序交給父程序的只有結果檔 `_choice_shard_write_result`,它只挑七個固定鍵。`_choice_shard_read_result` 要求「恰好七個鍵、前六個是非負整數」,多一個鍵就回 None,父程序會把那一份當異常結束。
- 重現:`facts` 多放一個 `cross_left`,內容是「檔:行」字串清單,寫檔時會被丟掉,父程序拿不到清單。要讓清單過去就得改鍵集合與型別檢查,而這個格式被 `t_choice_kill_parallel_result_file_validity` 逐字釘住(「多一個鍵 → None」)。這支測試不在清單裡,spec 也完全沒提結果檔格式。
- 缺口:S4 的平行那一列只比判定與 `killing_module`,沒有任何預期值釘父程序的提示。這個缺口放行後不會有測試紅。
- 修法(編排者定):spec 要寫明結果檔怎麼帶清單(改成帶「檔:行」清單或另一個旁路),列出要改的 `_CHOICE_SHARD_RESULT_KEYS`、讀寫函式與該測試,並補一列父程序提示的預期值。

引句:「父程序把各子程序的清單接起來再叫」
引句:「依行輪流切,彙總只加計數」
file: `scripts/lumos:99578` 七個固定鍵 `_CHOICE_SHARD_RESULT_KEYS`;`scripts/lumos:99590` 讀檔時 `set(d) != set(...)` 就回 None。
file: `scripts/test_lumos.py:177043` `t_choice_kill_parallel_result_file_validity` 釘「多一個鍵 → None」。

## F2 清單漏列兩支手造假現場的測試,照 spec 實作會自己翻紅
severity: minor
blocking: 否
判準:實作後跑子集就看得到,屬清單漏列。

- `t_choice_kill_survived_ran_n_tests`(`scripts/test_lumos.py:160523`):用 SimpleNamespace 加手寫的 `p = {"x": …}` 直接叫 `_ChoiceKillRun.cov_judge`,`p` 沒有 `rows` 鍵。spec 要在 `cov_judge` 開頭看 `rows` 裡有沒有 `pre` 的列,直接取 `p["rows"]` 就會 KeyError。
- `t_choice_kill_weak_evidence`(`scripts/test_lumos.py:162691`):手造 `_KillHooks(..., [{"ws": False, "flaky": flaky}], ...)`,標記裡沒有 `module` 鍵,會被呼叫約四次 `flush`。spec 說 `module` 從 marks 最後一項取,直接取鍵也會 KeyError。
- 這兩支既不在要改的 35 個,也不在命中但不用改的 24 個,而 spec 另外說「程式不留退路」。
- 修法:要嘛列進去改測試,要嘛明寫這兩處用 `.get`。

引句:「開頭多一道:這一行有被模組指令表拒絕的預先錯誤列就不記存活、改走一般判定」
引句:「所以這一鍵從當前那一組的標記取」

## F3 一篇現況描述會過期的筆記不在同步清單,檢查詞也抓不到
severity: minor
blocking: 否
判準:漏列一篇要同步的筆記;實作後它會變成說謊的現況描述。

- `docs/lumos-toolchain-knowledge/Issues/人裁run_cmd事前檢查漏擋與測試綁定的邊角.md` 第 32 行寫「人裁的這兩道事前檢查與之後的執行仍只看平台的 run_cmd,不看表」,又說「讓人裁依模組換指令…不在這篇修」。
- 這句不在同步清單。S10 的 16 個檢查詞也命不中:「仍只用平台」不等於「仍只看平台」,其餘詞更不相干。實作後這句會直接與程式矛盾,而 S10 的逐詞搜尋抓不到它。
- 修法:加進同步清單,或擴充檢查詞。

引句:「實作時在整個 repo(工具主程式的訊息、skills、兩份 README、圖譜的 Systems 與 Issues)搜下面的檢查詞」
file: `docs/lumos-toolchain-knowledge/Issues/人裁run_cmd事前檢查漏擋與測試綁定的邊角.md:32`

## F4 新治理帳欄位的數目前後不一致
severity: minor
blocking: 否
判準:同一份 spec 對同一組欄位說四個又說五個,S7 的舊版讀端模擬因此漏掉一個欄位。

- 〈治理帳〉型別表加五列:`killing_module`、`modules`、`module_merge_kind`、`module_groups`、`cross_left`。
- 〈實務隱患〉不可逆那條卻說「這次多寫四個欄位」。
- S7 條款與預期值只拿掉「四列」,輸入裡也沒有 `cross_left` 那一筆(整數型別)。「模擬舊版讀端」因此沒涵蓋 `cross_left`。
- 另外 `reversibility-governance-ledger` 的 PITFALL(型別表七本帳共用、新欄位要逐帳核對)我查過,這五個鍵在本 repo 所有帳裡都沒出現,不會撞。

引句:「治理帳是只增不改的檔,這次多寫四個欄位。」
引句:「再把型別表裡這四列暫時拿掉(模擬舊版的讀端)跑一次」
file: `scripts/lumos:22151` `_GOV_FIELD_TYPES` 現有欄位。

## F5 S10「實作後歸零」對 `空窗期提示` 做不到
severity: minor
blocking: 否
判準:S10 的逐詞搜尋實作後仍會命中一處講現況的 Systems 筆記,條款與 spec 自己的例外不一致。

- 檢查詞 `空窗期提示` 在 `docs/lumos-toolchain-knowledge/Systems/規格閘.md:201` 的命中,是引用前半計劃章名〈設定鍵的印法與空窗期提示〉。
- 這是仍存在的 Systems 現況筆記,不是計劃、驗證紀錄或審查卷證,而且 spec 的同步清單沒有要改它。實作後這個詞不會歸零,卻不屬 S10 允許留下的歷史文件。
- 另一個詞 `還沒做到的` 會永遠命中 `Verification/2026-09-12_推筆記認家落地.md:106`。它是歷史驗證紀錄、符合例外,但「歸零」字面不成立。
- 修法:S10 寫明「命中但是在引用前半章名、或屬歷史文件的不算」。

引句:「實作後這些地方要歸零」
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:201`

## F6 截斷提示在「中斷」收尾時不在同一個輸出流
severity: minor
blocking: 否
判準:spec 要求「跟那一句同一個輸出流」,但那一句在中斷時印到標準錯誤,spec 又固定寫成標準輸出。

- `_choice_kill_unrun_hint` 的兩支:中斷時「中斷:…還有 N 個沒跑(rc 2)」印標準錯誤,時限到時「還有 N 個沒跑」印標準輸出。
- spec 的 `cross_left` 觸發條件包含「被時限、中斷或看過停止截斷」,卻一律說印標準輸出。S2 只釘時限到那一案。
- 中斷案的輸出流照 spec 字面沒有定論:要嘛提示跟「中斷:」不在同一流,要嘛違反「同一個輸出流」。
- 修法:分兩案寫明流向,並補一列中斷案的預期值。

引句:「印到跟那一句同一個輸出流(標準輸出;設計審 r2 架構對齊席 F4)」
file: `scripts/lumos:99140` `_choice_kill_unrun_hint`。

最嚴重等級 major,blocking 共 1 條。
