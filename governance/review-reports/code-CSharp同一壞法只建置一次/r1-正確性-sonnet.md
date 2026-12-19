severity: minor

## c1 記號裡「檔路徑」那一半沒有測試釘住
severity: minor
blocking: 否 記號比對少看路徑只會在「兩支不同的檔、寫進去的壞版全文逐字相同」時出錯,實務上罕見;只是少一個案例。
引句:「prev = self.built」
- 輸入:在臨時複本(`/tmp/lumos-seat-work/code-CSharp同一壞法只建置一次/r1-正確性`,已刪)把 `run_mut` 裡的 `prev == mark` 改成 `prev[1] == mark[1]`,也就是只比壞版全文、不比路徑。跑 `python3.14 scripts/test_lumos.py -k t_cs_choice_reuse_build`(前綴比對,九支新測試加其他相關測試),結果 54 passed、0 failed,沒有任何一支變紅。
- 後果:如果有人日後把路徑那半拿掉,兩支內容相同的檔(例如兩個專案各放一份相同的原始檔)先後被改成同一份壞版時,後一支會沿用「另一支檔被改壞」的建置輸出,把該殺掉的壞法判成存活。目前程式兩半都比,行為是對的,只是沒有測試守著。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34816`(`prev == mark` 在 34818);測試在 `/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:186766` 之後的 `t_cs_choice_reuse_build*`,每支的壞版都落在同一支 `Vm.cs`。

## 已查過、無發現

- **記號會不會留著卻不是這份壞版**:
  - 程式裡所有 dotnet 呼叫都走 `_ChoiceCsRun.run`(基準、暖身、壞法、沿用失敗後的重跑),每次先清記號。迴圈裡壞法之後沒有別的 dotnet 呼叫,歸因與摘錄不開子程序。
  - C# 從不走合併快篩(`_kill_merge_ready` 對 C# 一律回「指令形狀不支援」),所以沒有繞過 `run` 的第二條跑法。
  - 換組會新建 `_ChoiceCsRun`,記號從空開始。
  - 還原失敗(`rv is None`)會中斷整組;還原沒錯開(`rv` 為假)會讓 `mt_ok` 變假、不沿用。
  - 其他配方(換檔、換壞版)不走沿用,只會用自己的壞版覆蓋記號。
  - 中途被打斷或丟例外時,整個平台迴圈結束,物件不再用。
- **三條失敗路各自回的七格**:
  - 逾時:不重跑、記號清空、第六格照 `cut` 回。
  - 沒結果:記號清空後重跑,回的是重跑那一次的;逾時秒數取 `cr.mut_timeout`,也就是重跑重算的那一個。
  - 要停:檔還是壞版,第七格回真,迴圈在 `_kill_revert` 之後才呼叫 `_choice_cs_halt`。`rv is None` 時先 `break`,不會漏還原。
  - 我把「沿用成功」的 `res["ran"] > 0` 改成 `res is not None`,`t_cs_choice_reuse_build_falls_back` 變紅。把 `rem <= 0` 那一半拿掉,同一支變紅。把重設記號時的 `compile_err_re` 條件拿掉,`t_cs_choice_reuse_build_not_after_bad_run` 變紅。這三處有測試守住。
- **插了旗標的字串有沒有外漏**:`run_mut` 只把它交給 `_mut_once` 去執行。基準快取的鍵、`cr.info[cmd]`、`_choice_cs_judge`、`_choice_cs_no_result` 與帳,用的都是迴圈手上的原指令。
- **`dotnet test` 認法**:
  - `_DOTNET_CMD_RE` 加 `[ \t]+test(?=[ \t]|\Z)`;`/usr/bin/dotnet test`、`dotnet.exe test`、`dotnet test -- 參數` 都會正確插在 `test` 後面。
  - `dotnet test` 後面接換行、接 `;` 時不插,方向是少省。
  - 兩處 `dotnet test`(`&&` 串兩支)不插。
  - 單一 `dotnet build && dotnet test` 照插也不會判錯:`dotnet build` 看到壞版檔比輸出新,會重建同一份壞版。
- **資料狀態五問**:
  - 衍生資料:建置輸出只有在「壞法那一次、沒逾時、有結果且至少一筆執行、沒有 `.cs(行,列): error` 編譯錯誤行、`mt_ok`」都成立時才記。
  - 時間:沿用那一次不看修改時間,但要求 `mt_ok`,所以只在上一次建置確定吃到壞版時才沿用。
  - 不可逆與寫到一半:沒有新的寫檔動作,還原路徑沒動。
  - 殘留疑慮:`compile_err_re` 只認帶 `.cs(行,列)` 的錯誤行。若某個建置錯誤沒有檔案位置(例如 `.csproj` 層級的 NU 或 MSB 錯誤),而另一個測試專案照樣寫出結果檔,記號會被設起來,下一次沿用可能跑到舊 dll。這是原本判定函式就有的盲點,新程式讓它多影響到下一支測試;壞法本身造成這種錯誤的機率極低,所以不列為發現。
- **資源與總時限**:沿用失敗重跑前,先查要停與剩餘時限;重跑的逾時上限重算。一處壞法最多兩次 dotnet,每次都被剩下的總時限截斷。
- **測試的假 dotnet**:`CSR_BUILD_STATE=1` 才記建置狀態。不帶旗標時存下當下原始檔,帶 `--no-build` 時只讀存下的那一份,行為與真 dotnet 一致(帶旗標只看上一次建置的輸出)。九支新測試每支都用 `_csrb_gk`,它會打開這個開關,沒有空過的。
- **其他語言與路徑**:
  - 沒開選擇點跑法時 `cr is None`,走原本的 `_kill_run`;`m_halt` 預設假,`m_timeout`、`m_cut` 的賦值與原本一致。
  - Kotlin 與一般殺傷力驗證、使用者自己寫 `--no-build`(開跑前檢查照擋)都沒被動到。
  - 人裁指定選擇點那條路(單一配方)走同一個執行核心,每個 `run_mut` 都帶 `(target, mutated)`。
- **圖譜固定席節點**:這次沒有附。我另外確認 `Systems/guard-kill` 與兩份計劃的新增句子跟程式行為對得上,沒有發現不一致。
