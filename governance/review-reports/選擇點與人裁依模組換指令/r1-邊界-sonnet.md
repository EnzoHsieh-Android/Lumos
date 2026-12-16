severity: major

附加段判讀:固定席節點 `Systems/guard-kill` 的兩條 ★INVARIANT★(rc 優先序、`--json` 成功路徑 stdout 恰一行 JSON)。這份設計不影響它們。沒有改 rc 優先序,也沒有新增 stdout 輸出。分組說明那一行印到標準輸出,屬 `choice-kill`,不在 `guard kill --json` 路徑上。

## F1 〈加速路徑推形狀〉與預期值表 S1 第 5 列把純 Kotlin 模組的 `test` 任務當成不會合併快篩
severity: major
blocking: 是——照字面寫出的預期值測試,在現行引擎上不會綠。
- spec 位置:〈選擇點端〉加速路徑推形狀,與預期值表 S1「並開覆蓋與合批編譯;行 M 被 `moneyOnly`、`moneyTwo` 守著」那一列。
引句:「合批編譯不做、逐測試覆蓋接不起來(沒有覆蓋資料檔)、感染觀測不觀測,壞法逐支跑」
引句:「兩支測試各自逐支跑過壞法;感染觀測結果是不觀測」
- 輸入:例設定的 `core/money` 指令是 `:core:money:test`,該組有 `moneyOnly` 與 `moneyTwo` 兩支不同名的守衛測試,壞法存活。
- 走到設計哪一步:spec 說「任務不是 `test<變體>UnitTest` 就退回逐支跑」,又說合併快篩只有「至少兩支」這道既有門檻。
- 錯在哪:現行 `_GRADLE_UNIT_TASK_RE` 是 `test(?:...UnitTest)?`,所以單純的 `test` 任務也算單元測試任務。`_choice_merge_shape(":core:money:test ...")` 因此回的是有效形狀,不是 None。`_kill_merge_ready` 除了「至少兩支」之外,沒有別的任務形狀門檻。這一組因此會啟動合併快篩,把兩支測試合成一次 `--tests` 呼叫。壞法存活時,快篩一次判完全部存活,不會逐支跑壞法。S1 這一列的「各自逐支跑過」寫不出會先紅後綠的測試。
- 連帶漏掉:純 Kotlin 模組組會產生 `merge_kind` 為 `pass` 之類的快篩種類。這些會進 `module_merge_kind`。S4、S2 的快篩期望沒有涵蓋這個情況。
- 佐證:file: `scripts/lumos:34166` 的 `_GRADLE_UNIT_TASK_RE` 接受單純的 `test`。file: `scripts/lumos:35569` 起的 `_kill_merge_ready` 只有「合併道不足 2 支」這道門檻。

## F2 〈只有治理帳改過〉要比對的路徑,在現行程式裡已被 `.strip()` 吃掉開頭的空白
severity: major
blocking: 是——照字面實作,最常見的狀態(治理帳已追蹤、改了但沒暫存)濾不掉。
- spec 位置:〈問題單 13 點處置〉只有治理帳改過。
引句:「印的路徑是相對 repo 最上層的,直接比這個值」
- 輸入:治理帳 `docs/.governance-log.jsonl` 已追蹤、工作目錄裡改過但沒暫存。`git status --porcelain` 的輸出是 ` M docs/.governance-log.jsonl`,它通常排在第一行(依路徑字母序)。
- 走到設計哪一步:現行碼用 `.stdout.strip()` 取 `dirty`,第一行開頭的空白被吃掉,變成 `M docs/...`。spec 只說「把路徑正好是治理帳的行濾掉」,沒提這個前處理。照 `line[3:]` 或 `line.split(maxsplit=1)[1]` 的慣例去解析,第一行會得到 `ocs/...`,比不上。濾不掉就照印警告,S9 的第一列(只有治理帳髒)紅。
- 第二個邊界:spec 自己承認知識庫可放在 repo 子資料夾(`sub/docs/`,S3 有一列)。這個佈局下 porcelain 印的是 `sub/docs/.governance-log.jsonl`,不等於 `GOV_LOG_REL`,「直接比這個值」濾不掉。另外,平台根所在的 repo 可能跟治理帳所在的 repo 不同,spec 沒講這種情況。
- 佐證:file: `scripts/lumos:33802` 的 `status --porcelain` 結果直接 `.stdout.strip()`。file: `scripts/lumos:28528` 的治理帳路徑是 `Path(root) / GOV_LOG_REL`,`root` 是知識庫根,不一定是 git 最上層。

## F3 〈成本〉說「組的順序依 `_kill_gkey_sort`」,設計裡沒有任何一步讓引擎照這個序跑
severity: minor
blocking: 否——只影響時限到的時候誰先輪到,不會讓判定錯。
- spec 位置:〈成本〉與〈實務隱患〉「組多時跑不完」。
引句:「組的順序依 `_kill_gkey_sort`;時限到的時候排在後面的組還沒跑」
- 問題:這個固定序是 spec 判斷「多跑幾次會往後推進」的依據,但〈做法〉和〈狀態逐項去向〉沒有任何一步要求引擎的分組字典排序。現行引擎用 `for (plat, gmod), plist in groups.items()`,是依配方出現順序(插入序)。實際的組序由第一條配方決定。
- 重現(20 個模組):兩種情況會讓前面的組每次重跑都吃掉預算,後面的組輪不到。一是前面的組基準不綠,帳上記為跑不出結果。二是前面的組一行跨兩組、後一組沒跑到,這一行因此沒到齊。「跑不出結果下次一律重跑」是 spec 自己定的規則。
- 成本缺口:〈成本〉只估四組(約 137 到 208 秒)。照同一組數字,20 組光是每組第一次建置就要 686 到 1042 秒,佔 1800 秒的 38% 到 58%,而且逐支基準與逐支壞法還沒算。純 Kotlin 的 `test` 任務沒有覆蓋資料檔,也就沒有續跑快取可以靠(spec 只說前面的組靠快取會變快)。spec 對這個情況沒有估算。
- 佐證:file: `scripts/lumos:33759` 是無排序的 `groups.items()` 迴圈。

## F4 〈續跑快取檔名〉改收組鍵,但現行 `_cache_path` 用 `(plat, name)` 查指紋表
severity: minor
blocking: 否——寫測試時會發現,屬於漏講的一步。
- spec 位置:〈狀態逐項去向〉續跑快取那一列。
引句:「第一個參數改收組鍵:無模組組的雜湊輸入不變(檔名逐字相同);模組組在輸入尾端多接一格模組資料夾」
- 問題:`_KillPrep._cache_path(plat, name)` 先用 `self.blob_of.get((plat, name))` 取測試內容指紋。`blob_of` 的鍵是測試鍵(平台名, 測試名),而且 spec 明說「測試鍵不改」。照字面把第一個參數換成組鍵 `(平台, 資料夾)`,模組組取到的指紋是 None,函式直接回 None,模組組的續跑快取悄悄全關。雜湊字串裡的 `{plat}` 也會印成 tuple 的 repr。
- 後果:S2 那一列「兩個模組組的檔名不同」會變成兩個 None。模組組沒有續跑快取,F3 的重跑成本更大。
- 佐證:file: `scripts/lumos:34536` 的 `_cache_path` 以 `(plat, name)` 查 `blob_of`。

最嚴重等級 major,blocking 共 2 條(F1、F2)。
