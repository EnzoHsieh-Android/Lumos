severity: minor

上一輪跟本鏡頭有關的 c1、c2、c3 與 a2 都補到了。下游和混合專案沒有找到會算錯或漏擋的情況,只剩兩條文件精度問題。

**逐條驗證**
- **c1(`ReferenceImages` 吃到別種專案)**:草稿要求圖片、尾碼只收數字、上層資料夾以 Test 或 Tests 結尾。`Assets/ReferenceImages/marker.png` 與非圖片檔的反例在 `t_tq_guard_sw_rows_snapshots`,照跑通過。
- **c2(沒有測試守的改動)**:測試檔已補 C# 資料列仍含 `[InlineData]`、放行小結與「判讀沒做完」兩行、新增文字快照不列。
- **c3(四處筆記會過期)**:〈訊息與文件〉已點名四處。
- **a2(共用基底類別檔的跳過)**:用草稿自造混合 repo。只有 `setUpWithError` 的 `Base.swift` 加 `throw XCTSkip()`,列一筆 `tq/skip-added`。新增一支 `CartTests+Setup.swift`,用 `extension` 加同樣的跳過,也列一筆。
- **測試計劃檔走新增告警閘**:只改 `.xctestplan`、沒宣告任何檢查工具時,`lint-new --diff` 照樣擋下並印放行指令。
- **既有斷言**:把草稿放進臨時 clone,跑 `-k t_tq_guard`、`t_honest`、`t_lint_new`、`t_test_signal`、`t_code_loop_ok`。紅的只有計劃點名的三支;`t_tq_guard_cli_contract` 紅是因為 clone 裡沒改文件。

## F1 純 C# 專案看得到的字樣也會變,跟條款寫的不變對不上,會改到的既有斷言理由也只寫了一半
severity: minor
blocking: 否(措辭與清單精度;受影響的函式已在清單裡)
引句:「另外兩句寫死 C# 的一起改:`_cl_say_lint_ok` 的放行小結、誠實層」

- **實跑**:草稿在純 C# repo 上,判讀逾時那行印成 `C#、Swift 測試檔判讀沒做完(逾時),.cs、.swift 全部照列`。
- **既有斷言**:`t_honest_test_guard_names_unseen_cs` 紅 2 條。一條是結尾那句;另一條是 S18 的 `"C# 測試檔判讀沒做完"`。
  - file: `scripts/lumos_tests/test_120_cs_gate.py:146`
  - 計劃〈會跟著改的既有斷言〉只寫「誠實層結尾那句逐字比對」,沒提後面這條。
  - 實作者照那句理解,可能保留舊字樣遷就它,S12 的新斷言就會紅。
- **條款措辭**:S12 寫「訊息 應 是 Swift 的字樣,C# 的訊息 應 不變」。但同一份計劃讓 C# 使用者看到的誠實層結尾、放行小結、判讀沒做完那行,以及 `tq/unparsable` 的共用說明全部改字。
- **建議**:S12 改成「C# 的候選說明(資料列那條)應不變」。既有斷言清單補上 S18「判讀沒做完」那一句。

## F2 `Systems/test-guard` 只點名改負責範圍,同篇幾條 C# 專屬的 WHY 會過期
severity: minor
blocking: 否(筆記同步)
引句:「`Systems/test-guard`(負責範圍加 Swift、測試計劃檔、快照資料夾)」

- **只檢查有值**:該篇第 60、62 行寫 `tq/presence-only` 是「Kotlin/Java 與 C#」走提醒通道、都只提醒不擋。S10 讓 Swift 也走這條。
  - file: `docs/lumos-toolchain-knowledge/Systems/test-guard.md:60`
- **逐檔判**:第 49、56 行只講 C# 逐檔判、有測試屬性才算比過、`.cs` 另開讀取額度。做完後 Swift 同樣如此。
  - file: `docs/lumos-toolchain-knowledge/Systems/test-guard.md:56`
- **建議**:那一項改成「負責範圍與提到 C# 逐檔判、提醒通道的 WHY 一起補 Swift」。

總結:最嚴重等級 minor,blocking 0 條。臨時目錄 `/private/tmp/lumos-seat-work/iOS測試防竄改/整合-sonnet/` 已刪。
