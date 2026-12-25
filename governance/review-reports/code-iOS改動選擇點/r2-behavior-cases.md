# 複看輪的配對案例(待驗範圍,不是已修好的證據)

| 組 | 角色 | 輸入 | 要看的行為 | 出處 |
|---|---|---|---|---|
| G1 | repair | `Sources/ABTesting/Variant.swift`、`AB Testing/Variant.swift`、叫 `Package.swift` 的一般程式 | 要被挑 | 計劃預期值表 S3 |
| G1 | preserve | 真的套件清單、`TestingSupport/`、整段 `Testing/`、`…Tests/`、自動產生的檔 | 照舊不挑;清單檔不列進「自動產生」與「沒看過的檔」 | 計劃預期值表 S3 |
| G1 | repair | 編譯錯誤落在叫 `Package.swift` 的檔 | 記成壞法編不過 | 計劃預期值表 S9 |
| G2 | repair | `save(); done()`、`self.init(n: 1)`、鏈接在 `#if` 裡 | 不再產生編不過的刪除 | 計劃預期值表 S6 |
| G2 | preserve | `#if` 裡獨立的呼叫、`self.initialize()`、Kotlin 與 C# 的刪除 | 照舊收、照舊只刪那一句 | 樣本檔、改動前的行為 |
| G3 | repair | 合約測試閘跑 Swift 測試逾時,測試另開群組生子程序 | 子程序被收掉,而且有測試守 | 計劃條款 S10 |
| G4 | preserve | 隔離樹裡與隔離樹外的建置資料夾位置;強制結束時印的路徑;轉接指令認編譯錯誤 | 跟修補前相同 | 計劃條款 S9、S11 |
