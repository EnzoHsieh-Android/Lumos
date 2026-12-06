severity: major

這是 r3 的資源與併發席報告。我讀完整份 spec,逐條核對它引用的函式和常數(都存在),並在本機用 .NET 9.0.117 和 `scripts/lumos` 實跑了幾個最壞時序。我的暫存目錄已刪。

**實測結果**
- 四個環境變數有效:`dotnet test` 正常結束後沒有留下新的 VBCSCompiler、MSBuild 節點或 testhost。
- 英文輸出變數有效:`LANG=zh_TW` 下不加它會印「失敗 …」和「失敗!  - 失敗:…」,加了就是 `Failed …` 和 `Failed!  - Failed:…`。
- 逾時整組殺有效:用 `_kill_run` 跑掛住的測試,25 秒後 rc=None、timed_out=True,檢查不到 testhost 或 vstest 殘留。
- 增量編譯沒有吃舊檔:連續四次 `a > b` 與 `a < b`(大小相同)互換、不等待就建置,結果每次都正確翻轉。原因是原始檔每次都比 dll 新,所以 spec 沒寫 `_kill_wait_new_second` 也不影響。

## finding 1
severity: major
blocking: 是。照字面實作,〈預期值表〉有近十列的輸入會得到跟預期相反的判定,實作者得自己猜哪邊對。
引句:「判的順序:逾時(照現有規則)先於壞法編不過(範圍 6;編不過的輸出本來就沒有總結行,原因要寫編不過),再來才是數不到測試,最後才看歸因。」
- 位置:範圍 3「數不到測試就記跑不出結果」與 S15、S12 兩處預期值列。
- 範圍 3 規定「一條總結行都找不到」就記跑不出結果,而且這道檢查排在歸因之前。
- 但 S15 有多列的輸入明寫「輸出只有…」且沒有總結行:
  - 「綁定 `Total`,…輸出只有 `Failed TestsB.PaymentTests.Total [3 ms]` 一行結果行」預期「殺掉」。
  - 「綁定 `Total`;輸出只有 `Failed OrderTests.Total_Negative [1 ms]`」預期「弱證據」。
  - 「綁定 `OrderTests.Total`;輸出只有 `Failed TestsB.PaymentTests.Total [3 ms]`」預期「弱證據」。
  - 「輸出只有 `Error Message:`、…堆疊行」預期「弱證據」。
- 這些輸入照範圍 3 的順序,全部會先落到「數不到任何測試」的跑不出結果,永遠到不了歸因。
- S12 的 `error MSB3027` 與 `error NETSDK1004` 兩列(沒有結果行也沒有總結行)預期「照歸因規則是弱證據」。範圍 6 也這樣寫。但範圍 3 的順序下,它們會是跑不出結果,「數不到」的原因文字還會誤導成篩選對不到。
- 真實輸出裡有結果行時一定有總結行,所以現實不會踩到。但 `t_cs_choice_attribution` 若照表的最小輸入寫,測試和範圍 3 必有一邊紅。
- 建議二選一:把「數不到」改成「結果行與總結行都沒有」才觸發,或把表裡的輸入補上總結行。同時把 MSB、NETSDK 兩列的預期改成跑不出結果。

## finding 2
severity: minor
blocking: 否。不改也不會做出壞系統,只是少一道上限,最多多超出一個壞法的逾時值。
引句:「再跟剩餘總時限取小(至少 1 秒,同合併快篩現有的 `_choice_merge_screen_cap` 寫法)。」
- 位置:範圍 6「壞法的逾時」與「基準跑兩次」的取小規則。
- file: `scripts/lumos:29467`、`scripts/lumos:29514`:`cmd_guard_kill` 目前沒有任何總時限參數,基準寫死 `max(600.0, floor)`,壞法逾時是 `max(b_elapsed * 5, floor)`。
- file: `scripts/lumos:84464`:總時限期限只存在 `_KillMerge`(`self.merge = _KillMerge(self.t0 + self.max_seconds…)`),而且只在 `merge_on` 時才建。
- 所以 `--no-merge`、`LUMOS_SKIP_CHOICE_MERGE=1`、人裁補條款那條路(`scripts/lumos:81282` 的 `cmd_guard_kill(env, prel, recipes_override=[recipe], result_out=out)`)都拿不到剩餘時限。
- spec 沒說要新增哪個參數。照 S17 用合併物件實作,測試會綠,但這些路徑沒有上限。
- 另外 `scripts/lumos:81272` 起印的「壞法最長基準耗時的 5 倍、至少 N 秒」對 C# 會變成不實。
- 另一個時序後果:剩餘時限很短時,暖身被「取小」截成逾時。那會被記成「基準不綠」寫進治理帳,但真正原因是時限到。建議明寫要新增的參數,並給這種情形一個「時限到、未跑」的記法。

## finding 3
severity: minor
blocking: 否。spec 自己承認「看不到選項就照跑」,屬已承認的缺口,但〈實務隱患〉的「由開跑前檢查擋」說得太滿。
引句:「一段都不是(專案自訂的包裝腳本)就不檢查、照跑(看不到選項;對不到測試或跑不起來時有「數不到測試」那一道接著)。」
- 位置:範圍 3「開跑前檢查」與〈實務隱患〉的外部呼叫。
- file: `scripts/lumos:44309`:`_SHELL_WRAPPERS` 只有 `env, nice, time, command, nohup, exec`,不含 `timeout`、`gtimeout`、`sudo`、`caffeinate`。
- 我實跑 `_detekt_walk_segments`:`timeout 600 dotnet test --no-build` 回 `['timeout','600','dotnet','test','--no-build']`,指令頭是 `timeout`,所以整段不檢查。`(dotnet test …)` 括號子殼也回 `['(dotnet','test','--no-build)']`,同樣不檢查。
- 對 `--no-build` 與 `--no-restore`:隔離工作樹沒有 bin 與 obj,暖身必紅,會安全地落成基準不綠。
- 對掛住傾印不是:`timeout 600 dotnet test --blame-hang-timeout 60s`(沒設 `--blame-hang-dump-type none`)繞過檢查,每個掛住的壞法照樣寫 5.7GB。這正是為了不讓掛住的測試拖死而最常見的寫法。
- 時序:壞法掛住,60 秒後 blame 開始寫傾印約 14 秒,再撞上壞法逾時,傾印留在隔離工作樹,收尾前一直占磁碟。
- 建議在文件註明限制,並加一道不靠切詞的事後保險:每次跑完掃隔離工作樹的 `*.dmp` 與 `TestResults` 大小,超過門檻就刪掉並記一筆。

## finding 4
severity: minor
blocking: 否。這是承接自 Kotlin 路徑的既有行為,不是這一層新造的;但 C# 的掛住壞法更常見,spec 的〈併發〉沒有講強殺。
引句:「沿用現有的逾時、程序群組收尾與輸出上限。」
- 位置:〈實務隱患〉的外部呼叫、併發,與範圍 8 的 `--blame-hang-timeout` 建議(只是建議)。
- file: `scripts/lumos:29168`:測試子程序用 `start_new_session=True` 開在自己的 session。
- 我實測:對 `_kill_run` 的 Python 父程序 `kill -9` 後,`dotnet test`、vstest.console、testhost 三個程序 ppid 變 1、仍在跑。測試是迴圈條件換成 `true` 那種,沒有加 blame-hang 時永遠不會結束,100% 燒 CPU,直到人手動去殺。我用明確編號收掉了它們。
- `_isolated_worktree_sweep` 只刪超過一天的暫存資料夾,不碰程序。
- 建議:在隔離工作樹的 scratch 記下程序群組編號,下次啟動時核對後收掉;或在 skill 與開跑前檢查把 `--blame-hang-timeout` 從建議升為必備(缺了就擋)。

總結:最嚴重是 major,blocking 共 1 條(finding 1),另有 3 條 minor。

## 各風險類
- **資源釋放:程序**:正常逾時整組殺,在 `dotnet` 下沒有殘留(見實測結果)。強殺會留孤兒,見 finding 4。
- **資源釋放:磁碟**:`--blame-hang` 與 `--blame-crash` 的傾印被擋,但包裝腳本繞得過,見 finding 3。工作樹收尾照舊用 `worktree remove --force` 加 `rmtree`;C# 的 bin、obj 在工作樹內,一起收。
- **併發:工具自身**:沒有新增共用可變狀態,核對成立。四個環境變數讓壞法的建置不連到共用編譯伺服器,不會被別的會談殘留的伺服器污染。
- **併發:兩個會談或平行分片**:`choice_kill.parallel` 預設關(`scripts/lumos:85868` 起),spec 沒提。開了就是每份各自冷暖身,CPU 搶用會拉長暖身耗時、進而拉長壞法逾時,只是更慢,不會判錯。⚠ 若專案測試共用外部資源(同一個資料庫或固定連接埠),兩個會談同時跑會讓別人的資料競爭造成測試紅燈,並被歸因記成「殺掉」。這個風險與 Kotlin 同形,但 C# 後端更容易遇到。我沒有專案可重現,建議只在 skill 註明。
- **效能:冷建置**:暖身上限是基準的 600 秒。暖身耗時被當成壞法逾時的下限,而冷建置含還原套件,通常遠大於增量重編,所以每個掛住的壞法會佔掉比必要更長的時間。spec 已承認這個取捨,不另列。
- **效能:輸出上限與截斷**:`_KILL_OUT_CAP` 是 256KB,保留樣式只保「`): error `」行。被截掉的中段若有測試結果行,只會變成弱證據,方向安全,不列。
- **效能:測試主機崩潰**:堆疊溢位時輸出是 `The active test run was aborted. Reason: Test host process crashed : Stack overflow.`,沒有結果行也沒有總結行。按 spec 會記成跑不出結果,原因寫成「數不到任何測試(篩選對不到…)」,方向安全但訊息誤導,而且最強的殺法證據永遠不算殺掉。
- **判讀錯的方向(守衛面)**:逾時先於一切,其次編不過,再來數不到,最後歸因。我實測 `UseSharedCompilation=false` 這個環境變數生效。增量編譯吃舊檔不成立(見實測結果)。「只認結果行」加英文輸出,在 zh_TW 環境也成立。除 finding 1 的順序矛盾外,沒有發現會把沒驗的當成驗過的路徑。
- **回滾路徑**:還原照舊用 try/finally 與 git 取回原檔,沒有新的 C# 專屬破口。

## 圖譜鏡頭(逐節點判:這份設計會不會破壞該節點宣稱的行為或合約)
我只開了派工詞列的節點,節點全文沒讀,判斷依 spec 的字面與上面查到的程式。
- `Systems/guard-kill`:不影響。spec 把四個環境變數、暖身兩次、開跑前檢查限定在選擇點這條路,使用者敲的一般 guard kill 與合約測試閘不帶。這點由 spec 的條款與〈回退〉成立;但「基準跑兩次」是在共用的 `cmd_guard_kill` 裡改,spec 沒寫用什麼旗標區分選擇點路與一般路徑,實作者須自行補(與 finding 2 同根:要新增旗標或參數)。
- `Systems/kotlin規則包`:不影響。Kotlin 那一列的值原樣搬進語言表,spec 與 S1 要求既有 `t_choice_` 測試不改斷言全數通過。
- `Systems/bound-tests-gate`、`Systems/test-guard`:不影響。合約測試閘與誠實層的路徑沒被改,spec 明寫不帶環境變數、不做檢查。
- `Systems/pitfalls-code-loop`、`Systems/test-profile-multiplatform`、`Systems/規格閘`:不影響。我看到的改動只動預判的放行條件與 `compile_check` 的讀法,沒有碰到它們宣稱的合約。

受限於時間,我沒有重跑全套測試,也沒有碰別人的檔案。
