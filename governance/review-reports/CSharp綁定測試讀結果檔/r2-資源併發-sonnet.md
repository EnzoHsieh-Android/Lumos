severity: minor

我審了 r2 修訂稿,沒找到 blocker 或 major,共 5 條 minor。能量的我都量了:複製片段到臨時目錄,用 python3 單獨跑,沒有跑 dotnet,也沒有 import repo 裡的檔。審完我已照編排者給的整行指令刪掉臨時目錄。

量到的數字:
- **結果檔大小:** w17 的 `03-red-nofilter` 樣本有 54 筆結果、73,008 位元組,換算每筆約 1.35KB。單檔上限 8MB 大約等於 6,200 筆,合計上限 64MB 大約等於 47,000 筆。`_SECEV_FACTS_MAX`(10 萬筆)永遠先被檔案大小上限擋住,實際不會碰到。
- **解析成本:** 我合成了一份 8.37MB、14,487 筆的 `.trx`,用 `_TrxStream` 同形的 XMLParser target 解析,耗時 0.12 秒,RSS 約 69MB。解析的記憶體和時間都不是問題。
- **sweep 與暫存殘骸:** `_ISOLATED_WT_STALE_SEC` 是 86400 秒。`_isolated_worktree_sweep` 只刪「修改時間超過一天」的同前綴夾。兩次推送同時跑,新夾不會被互刪。
- **每次最多留幾個夾:** 同時跑時,每個工作執行緒同一時間只持有一個夾,所以上限等於 `min(parallel, 工作數)`。稿裡「每次最多留同時跑的條數那麼多個夾」成立。

1. 整套跑或大型 Theory 超過約 6,200 筆結果就永遠判 over-limit,稿裡沒有出口
severity: minor
blocking: 否 — 〈到期重看〉已排了量測,實作者不會因此做錯;但「大套件沒量過」其實現在就算得出量級,出口也只有整道閘的 `--skip`。
引句:「上限是選擇點那批沿用的數字(單檔 8MB、合計 64MB),大套件整套跑沒量過」
- 照 w17 的每筆 1.35KB 算,單一測試組件整套跑超過約 6,200 筆,或單一 Theory(`[InlineData]`、`[MemberData]`)展開超過約 6,200 列,就會被判 `over-limit`。
- xunit 的 `ITestOutputHelper` 和 `Console` 輸出會進結果檔的 `<Output>`,每筆更大,實際門檻更低。
- 不能退回看主控台文字(代裁七、十三已定),所以這類綁定每次都證不出,高風險推送被擋。
- 「收窄篩選」對整套跑與單一 Theory 無效,因為篩選本身就只對到那一支。
- 稿裡的出口只有 `--skip --note`(整道閘)。
- 建議把這個量級寫進〈實務隱患〉或 S4 預期值表,說明整套跑的專案很容易碰到。

2. `bound_tests.parallel` 大於 1 時,C# 的同根並行建置會互踩,稿裡沒警告
severity: minor
blocking: 否 — 這是既有行為,稿也聲明不處理,但它把 S6 並行格寫成支援的情境,卻沒講 C# 不適用。
引句:「同一工作樹兩次 `dotnet test` 互踩 `bin/obj` 是現有行為,這份不處理。」
- 去重鍵是 `(root, cmd)`,而 `cmd` 內含方法名。所以 `parallel` 設 2 以上時,同一個 `root` 底下會同時有兩個不同篩選的 `dotnet test`,這是同一次推送內的情況,稿裡講的是兩次推送。
- 兩個程序同時寫同一份 `obj/`、`bin/`,可能因檔案鎖退出碼非 0,綁定被判紅。
- `MSBUILDDISABLENODEREUSE`、`UseSharedCompilation=false` 只管節點和編譯器伺服器,擋不住檔案鎖。
- 圖譜 `Systems/bound-tests-gate` 的 WHY 行已寫「消費專案的測試工具可能互搶建置目錄」,所以預設是循序。
- 照這份稿,C# 專案唯一的提速旋鈕不安全:1000 條綁定循序,以每支約 8 秒估算約 2.2 小時,沒有整體上限。
- ⚠ 我不能跑 dotnet,實際鎖衝突的程度沒驗。

3. `finally` 刪結果夾沒寫 `ignore_errors`,刪檔出錯會蓋掉判定或炸掉整批
severity: minor
blocking: 否 — 實作者可以自己補,但照字面做(`finally` 刪夾,沒指定吞錯)會讓判定丟例外。
引句:「`finally` 刪夾。`keep_re` 是 `_ran_evidence_re` 對 C# 那列回的 `Passed:\s*[1-9]`」
- 選擇點那批的 `_ChoiceCsRun.run` 寫的是 `shutil.rmtree(d, ignore_errors=True)`,稿沒要求同樣寫法。
- 逾時或中斷時 `_kill_proc_group` 剛收完程序,檔案可能還有寫入殘留;`rmtree` 在 `finally` 裡丟例外,會蓋掉已算好的結果。
- 並行時,工作執行緒的例外會被 `_bt_run_workers` 當成出錯,讓整批停掉並往外丟。
- 建議在稿中明寫吞掉刪夾錯誤,並把這點加進 S6 的逾時與例外那格。

4. 沒有暖身,冷建置的單支逾時只靠出口,和同批的選擇點 C# 列做法不一致
severity: minor
blocking: 否 — 稿已列出「建置變慢撞逾時」並排了量測,但缺保護機制,第一次推送可能直接判紅。
引句:「修正關卡在新建的隔離工作樹裡跑,每次都是冷建置,更容易撞到。」
- 選擇點那批語言表的 C# 列有 `"warmup": True`,而且逾時會取暖身耗時的最大值(`_choice_cs_mut_timeout`)。
- 本篇的 `_one` 沒有暖身,冷建置也算進單支 180 秒的逾時。
- 大型方案在修正關卡的新工作樹跑,第一支綁定可能超時判紅;`_kill_run` 殺掉後,`obj/` 留著半成品,下一支才能繼續。結果是第一次推送被擋、再推才過。
- 稿只給 `--skip --note` 當出口。
- 建議說明為什麼不比照選擇點那批的暖身,或把第一支的逾時放寬。
- ⚠ 冷建置慢多少沒辦法在這裡量(不能跑 dotnet)。

5. SIGTERM 與 SIGKILL 時 dotnet 子程序的下場沒寫,只寫了結果夾
severity: minor
blocking: 否 — 結果夾由 sweep 收是對的,但「資源」那節看起來把程序收尾也講完了。
引句:「SIGTERM、SIGKILL、休眠判死,以及同時跑時 Ctrl-C 或某支出錯」
- `_kill_run` 只在 `KeyboardInterrupt` 時收程序群組。
- `_run_bound_tests` 這條路沒有裝 SIGTERM 處理(`signal.signal` 只在 lint 工作樹模式與 situation-rule 裡有)。
- 子程序開在自己的 session。lumos 被 SIGTERM 或 SIGKILL 殺掉後,`dotnet` 與 testhost 繼續跑到結束,卡住的就永遠留著,並且持有 `bin/obj`。下一次推送的 `dotnet test` 會撞鎖,判紅。
- 圖譜 `Systems/bound-tests-gate` 的 PITFALL 說,在推送前掛鉤裡 SIGINT 被忽略,收不到。所以掛鉤被工具逾時殺掉的實際路徑就是 SIGTERM。
- 這是既有行為,不是本篇新增,但稿宣稱涵蓋 SIGTERM 和 SIGKILL,應補一句「子程序留著、不處理」,或把它列入〈實務隱患〉。

⚠ 判不準,交編排者(不編號):
- MSTest 的 deployment 是否會把測試組件或相依檔複製進 `VSTestResultsDirectory`,我沒查證。若會,每次跑的結果夾可能是 MB 到數百 MB 級,殘骸最多放一天。這也會讓 `_choice_trx_read` 的 `rglob` 掃過整個複製樹。稿的 DeploymentItem 夾具那條沒提到體積。我只能引微軟文件,沒時間核對。

各節:
- 摘要、白話、為什麼、PRIOR-ART、RETIRE-IF、現況、落地順序、到期重看、不做、用詞與出處、依據來源、舊否決比對、原計劃條款對照、對不上:已讀,無資源類 finding。
- 驗收條款 S1–S10、預期值表、回退、審計修正紀錄:已讀,除上面五條外無 finding。
- 交叉引用:〈審計修正紀錄〉r1 組一、組七、〈回退〉單一平台出口、`_isolated_worktree_sweep(rr, "lumos-ckshard-")` 先例(`scripts/lumos:86568`)都對得上。〈要人裁〉各項不在本席範圍,沒核。
- 選擇點那批各項:`run_env`(`l2b:84295`)、`_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`、`_choice_trx_limit_note`、`_CHOICE_TRX_NOT_FAILED`、`_kill_run` 的 `extra_env` 都存在。

實務隱患類別:
- 金流、對外送出、不可逆:無。稿的排除理由成立,新增的只是本機讀結果檔與寫暫存夾。
- 併發:兩次推送同時跑的前綴與清理不會互刪,一天門檻加 `mkdtemp` 唯一就夠。同一次推送內的並行建置問題見第 2 條。
- 資源:解析成本、記憶體都不是問題。上限量級見第 1 條,刪夾見第 3 條,程序收尾見第 5 條。
- 逾時:見第 4 條。

圖譜鏡頭:
- `Systems/bound-tests-gate`:
  - ★INVARIANT★ 是「任一紅、懸空、偽證據、證不出跑過 → 擋」。本篇判定表的沒證據走 `unproven` 到 `unfilterable`,Failed 判紅,兩者仍擋,契約不破壞。
  - 沒 `run_cmd`、沒綁的情況本篇未改,仍不擋。
- `Systems/guard-kill`:
  - 兩條 ★INVARIANT★(`rc` 優先序、`--json` 純度)本篇都不碰,不影響。
  - 「拿掉 `TreatNoTestsAsError` 會讓 `guard kill` 基準判存活」稿自己已寫在〈不做〉並排了 REVISIT。

最嚴重 severity:minor,blocking 共 0 條。
