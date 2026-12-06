# 第三輪修補鏡頭——配對案例(待驗範圍,不是已驗結論)

修前 beffb40f62228b8a3ee05b8ea4165bbcfa82e26f → 修後 33024f98e9a0c18cac2c89fcd69ded3d2fb03ac8。組編號沿用 r2-fix.json(G1–G5);文件類另列。每組一個「原問題」案例(repair)與至少一個「須維持的既有行為」案例(preserve)。作者端證據只跑在修後版本與改壞複本上,**preserve 沒有固定修前版本的成功證據,一律視為未判定**,請新席自己用修前提交跑一次。

| 組 | 角色 | 輸入 | 預期 | 出處 | 作者端證據 |
|---|---|---|---|---|---|
| G1 | repair | C# 跑法開子程序,使用者環境沒有 `DOTNET_GCHeapHardLimit` | 子程序看到 `100000000`(十六進位 4GB);一路配置記憶體的測試在上限處失敗,不吃到逾時 | 計劃範圍 3 開跑前環境變數 | t_cs_choice_fix5_gc_heap_limit |
| G1 | preserve | 使用者環境已設 `DOTNET_GCHeapHardLimit=80000000` | 暖身、基準、壞法子程序都看到使用者的值;其他五個環境變數照舊 | 同上 | t_cs_choice_run_env |
| G1 | preserve | 一般能編譯、會過的 C# 測試專案 | 加上限後照常編譯、通過(編譯階段的 MSBuild 也吃到這個上限) | 同上 | 無(作者沒有用真 dotnet 跑大型方案) |
| G2 | repair | 結果資料夾裡一份檔頭 `<?xml version="1.0" encoding="foo"?><TestRun/>` 的 .trx | 回空結果,不丟 LookupError | 計劃範圍 3 讀結果檔 | t_cs_choice_fix5_trx_unknown_encoding |
| G2 | preserve | 同資料夾另有一份正常 .trx | 照讀到正常那份的結果 | 同上 | 同上 |
| G3 | repair | `log.Write(stream);`、`writer.Write("x");` | 不命中 CA-1(照挑 CS-15) | 型錄 CA-1 | t_cs_choice_fix5_serilog_arid_narrow |
| G3 | repair | `Log.ForContext<A>().Information("x");`、`_log.ForContext("k", v).Warning("w");`、`Log.Write(LogEventLevel.Information, "x");` | 命中 CA-1 | 同上 | 同上 |
| G3 | preserve | `Log.Information("x", a);`、`_logger.Information("y");`、`Save(x);`、`logger.BeginScope(s);` | 前兩個照舊命中;後兩個照舊不命中 | 同上 | 規則包自檢樣本 |
| G4 | repair | 宣告 C# 平台、C# 未到生效日,改了 .cs 與 .java | .java 那行只說「只看 Kotlin」 | 計劃範圍 7、S13 | t_cs_choice_fix5_unseen_only_active |
| G4 | preserve | C# 已生效 | 說「只看 Kotlin、C#」;只宣告 Kotlin 的專案訊息與修前逐字相同 | 同上 | t_cs_choice_honest_layer |
| G5 | repair | `_choice_trx_read` 的說明字串 | 講清楚 C# 另外排除符號連結、Kotlin 合併快篩照舊 | — | 無行為改動;符號連結行為由 t_cs_choice_r1fix_trx_symlink 守 |

文件類(n1、n2、n3、d2、d5、d6、d7、d8)沒有產品執行案例:新席請對照修後計劃範圍 2、3、7 與條款 S5、S13、S15、補充 (b)(k)(l)、SKILL〈哪些檔不挑〉與第 4 條、test-guard 與 guard-kill 筆記、型錄錨點那句、兩行新 REVISIT、退版 grep,核對跟程式行為是否一致(例:`_CS_TEST_HELPER_SEGS` 的實際清單、`t_cs_choice_guard_same_lang_judge` 這個新名字在全 repo 有沒有殘留舊名)。
