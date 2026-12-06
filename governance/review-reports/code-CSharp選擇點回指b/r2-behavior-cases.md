# 第二輪修補鏡頭——配對案例(待驗範圍,不是已驗結論)

修前 07e659930c41401d089db4528c7f85a337d8e7b4 → 修後 beffb40f62228b8a3ee05b8ea4165bbcfa82e26f。組編號沿用 r1-fix.json(G1–G11)。每組列一個「原問題」案例(repair)與至少一個「須維持的既有行為」案例(preserve)。證據欄寫的是作者端的測試名與修補驗證輸出位置(r1-repro.txt),新席要自己查證、可以補案例;作者的修補驗證只跑在修後版本與改壞複本上,**preserve 案例沒有固定修前版本的成功證據,一律視為未判定**,請新席自己用修前提交跑一次。

| 組 | 角色 | 輸入 | 預期 | 出處 | 作者端證據 |
|---|---|---|---|---|---|
| G1 | repair | `run_cmd` 含 `--blame-hang-dump-type "none"`(單、雙引號) | 仍擋;訊息講「值不要加引號」,不說「沒有值」 | 計劃範圍 3 開跑前檢查④ | t_cs_choice_r1fix_quoted_dump_type |
| G1 | preserve | `--blame-hang-dump-type none`(不帶引號)、`--blame-hang-dump-type full` | 前者放行;後者照舊擋、訊息不變 | 同上 | 同上(反例段) |
| G2 | repair | `_cs_strip_spans("@"*200000)`、`"$"*200000` | 1 秒內完成 | 計劃範圍 2 字串剝除 | t_cs_choice_r1fix_strip_linear |
| G2 | preserve | 既有各種 C# 字串(逐字、內插、原始、`$$"""`、字元 `'"'`) | 剝除結果跟修前逐字相同 | 計劃範圍 2 | 同上(3019 份字串對照);t_cs_choice 子集 |
| G3 | repair | `src/MyApp.Tests.Common/B.cs`、`MyApp.TestUtilities/F.cs` | 判成測試檔 | 計劃範圍 1 測試檔額外判法 | t_cs_choice_r1fix_test_helper_dirs |
| G3 | preserve | `MyApp.Testimonials/X.cs`、`src/Shop/Order.cs`;`MyApp.Tests/X.cs` | 前兩個不是測試檔;第三個照舊是 | 同上 | 同上 |
| G4 | repair | 停止旗標已真時呼叫 C# 基準(含暖身) | 不再接著跑第二次 dotnet,走既有收尾 | 計劃範圍 6;[[Systems/guard-kill]] 中斷兩段式 | t_cs_choice_r1fix_stop_between_runs |
| G4 | preserve | 停止旗標一直是假 | 暖身、基準、壞法次數跟修前相同 | 計劃範圍 6 次數那一段 | 既有 t_cs_choice 暖身次數測試 |
| G5 | repair | `Log.Information("x", a);`、`_logger.Information("y");`、`Log.Logger.Error("e");` | 命中 CA-1(乾節點),不挑 CS-15 | 型錄 CA-1 | t_cs_choice_r1fix_serilog_arid |
| G5 | preserve | 非記錄呼叫 `Save(x);`、`logger.BeginScope(...)` | 照舊(前者挑 CS-15,後者照型錄註解不收) | 型錄 CA-1 註解 | 同上(2 個不中樣本) |
| G6 | repair | `Foo(x: out List<int> z);` | 不命中 syntax-error | 規則檔註解 | t_cs_choice_r1fix_named_out_arg |
| G6 | preserve | `Foo(out List<int> z);`;真的剖錯形狀樣本 | 前者照舊不命中;後者照舊命中 | 同上 | 規則包自檢(樣本) |
| G7 | repair | 結果資料夾放一個指向資料夾外檔案的 `x.trx` 符號連結 | 不被讀 | 計劃範圍 3 讀結果檔 | t_cs_choice_r1fix_trx_symlink |
| G7 | preserve | 一般結果檔、子資料夾裡的結果檔 | 照舊讀到 | 同上 | 既有 t_cs_choice trx 測試 |
| G8 | repair | 語言表 C# 列嚴格 UTF-8 為真、Kotlin 列為假;一般 guard kill 讀非 UTF-8 檔 | 讀檔處查表決定;C# 記 drifted、Kotlin 照舊丟例外 | 計劃範圍 1「選擇點這條鏈上所有只看某語言的判斷都查這張表」 | t_cs_choice_r1fix_strict_utf8_table、t_cs_choice_r1fix_lang_table_sites |
| G8 | preserve | 只有 Kotlin 的專案 | 每句訊息與修前逐字相同 | 計劃範圍 1 最後一句 | t_cs_choice_r1fix_old_plans_reminder;t_choice_ 子集 |
| G9 | repair | 一般 guard kill(不開選擇點跑法)對 Kotlin 整檔 CRLF 的檔套壞法 | 寫回仍 CRLF、還原後逐位元組相同;筆記兩條說法一致、舊 PITFALL 已作廢 | 計劃範圍 5 共用寫檔 | t_cs_choice_r1fix_crlf_shared_write |
| G9 | preserve | 混用換行或有落單 CR 的檔 | 照修前寫成 LF | 同上 | 既有 t_cs_choice_newlines |
| G10 | repair | 模組裡 `_RULEPACK_SAMPLE_RE` 的定義數 | 只有一份 | — | t_cs_choice_r1fix_single_defs |
| G10 | preserve | 風險分級與棧別題排除規則包樣本(.kt、.kts、.cs) | 照舊排除 | [[Systems/kotlin規則包]] | 既有 pitfall 子集 |
| G11 | repair | 掃描那行的寫死語言分支 | 不存在 | — | t_cs_choice_r1fix_single_defs |
| G11 | preserve | Kotlin 專案的掃描批次預算 | 照舊 | — | t_choice_scan_batch_budget(這支的假函式被修補連帶改過,見修補差異) |

文件類(i1–i6)沒有產品執行案例:新席請對照修後的計劃預期值表 S15、〈用詞〉「沒有結果」、型錄與 skill 的連結與範例、兩行 REVISIT、Verification 筆記與計劃 S14 的指向,核對跟程式行為是否一致。
