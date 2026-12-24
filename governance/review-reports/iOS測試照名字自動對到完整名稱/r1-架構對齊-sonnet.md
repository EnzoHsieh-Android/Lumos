severity: major

## F1 讀結果檔判有沒有通過,另做了一套,跟 C# 那條的位置與判定詞彙都不同

severity: major
blocking: 是,因為同一件事(打開結果檔看綁的那支有沒有跑過且通過)會有兩套做法與兩種判定詞,之後接手的人要在兩套之間猜。

引句:「合約測試閘照舊判紅並印原因,殺傷力驗證的基準不是綠就中止——兩邊都不用改。」

1. C# 的做法:合約測試閘自己讀結果檔,走唯一的判定入口 `_bound_cs_judge`。結果分 green、red、unproven;「比不中」「被跳過」「讀不到結果檔」都判 unproven,並帶原因碼寫進治理帳(`cs_reasons`)。
2. 這份設計:讀結果檔與判定放在轉接指令裡,結果壓成一個結束碼 2。合約測試閘看到結束碼非 0 就判紅,沒有原因碼。「停用」在 C# 是證不出,在 Swift 是紅。
3. 殺傷力驗證同樣受影響。壞法讓綁定測試變成跳過時,轉接指令回 2,非 C# 這一路把任何非 0 當成 `killed` 或 `killed_unattributed`。選擇點的 C# 跑法則讀結果檔、有「沒有結果」這個判定。
4. 名字對應放在轉接指令有理由,因為各道閘只認一條測試指令。但計劃的依據來源只拿兩支 SARIF 轉接當先例。它們是新增告警閘的整專案命令,不判測試通過與否。計劃沒有提 C# 這條,也沒寫為什麼不沿用。
5. 要對齊,二選一:
   - 讓閘認得轉接指令的「沒跑成」,照 `_BOUND_CS_TAG`、`_MODULE_CMDS_TAG` 的既有寫法判 unproven,不判紅。
   - 在計劃寫明為什麼 Swift 不走判定表,以及兩套的分界。

file: `scripts/lumos:98833` `_bound_cs_judge`,C# 綁定唯一的判定入口。
file: `scripts/lumos:99614` 合約測試閘對 C# 直接走判定表。
file: `scripts/lumos:36721` 非 C# 的壞法結束碼非 0 一律走 `_kill_attribute`,判成 killed 類。

## F2 「指令沒跑起來」已有共用判法,設計改塞進「環境沒跑起來」那張表

severity: major
blocking: 是,因為鄰居已有同功能的入口,照字面實作會多出第二條路,而且兩條路對推送前記帳的效果相反。

引句:「`_ENV_MISSING_EVIDENCE` 加 `swift-xctest` 一列,樣式就是那個固定開頭(錨在行首)。」

1. 規格閘分辨「測試真的紅」與「指令自己沒跑起來」,現在走 `_run_no_result(profile, tail, res)`,按測試格式分支(C#、python、Gradle)。它的說明明寫「篩選對不到」屬於這一類。轉接指令的「沒對到、通過 0 支」正是這一類,應該在這裡加 swift 分支。
2. `_ENV_MISSING_EVIDENCE` 目前只收「沒接裝置」這種機器環境問題,`why` 是固定整句。它會併進 `_ENV_MISSING_WHYS`,推送前碰到這類只擋、不記逃逸。
3. 照設計做,方法名打錯、清單關掉、整支被停用都會被當成環境問題。例:風險低計劃留痕之後,綁定測試被標停用,推送被擋但不記逃逸。C# 同樣情況帶「結果檔:」標記,不在排除名單裡,會記逃逸。
4. 固定一句 `why` 也講不出是哪一種沒跑成;`_run_no_result_why` 會帶指令與輸出最後幾行,轉接指令印的原因會直接露出來。
5. 計劃寫「Android 沒接裝置已是同一條路」,只對「找不到 Xcode、找不到目的地」成立,對名字或停用不成立。

file: `scripts/lumos:98986` `_run_no_result`,按格式判「確定沒有測試結果」。
file: `scripts/lumos:98777` `_ENV_MISSING_EVIDENCE` 目前只有 Gradle 沒接裝置一種。
file: `scripts/lumos:19595` 推送前用 `_ENV_MISSING_WHYS` 決定記不記逃逸。

## F3 轉接指令的暫存資料夾沒沿用固定前綴與殘骸清掃

severity: minor
blocking: 否,結構對,只是收尾慣例跟鄰居不一致。

引句:「用 `test-without-building` 跑選到的完整名稱,結果檔寫進暫存資料夾。」

1. C# 那批的結果夾用專用前綴 `lumos-bttrx-`,開跑前用 `_isolated_worktree_sweep` 清超過一天的殘骸。原因是逾時時整個程序群組被強殺,`finally` 不會跑。
2. 這支轉接指令正是由 `_kill_run` 開的子程序,逾時時清單與 `.xcresult` 會留下。
3. 要對齊:計劃寫明前綴,並在開跑前照同一支清掃。

file: `scripts/lumos:99554` C# 綁定開跑前清同前綴殘骸。
file: `scripts/lumos:35599` `_isolated_worktree_sweep`。

## F4 落點三篇都沒有收「跑 Xcode 測試並判定」這件事的職責

severity: minor
blocking: 否,是筆記歸屬問題,不影響程式行為。

引句:「以及 `lands_in` 三篇筆記 應 都講到轉接指令」

1. `test-profile-multiplatform` 的職責寫明「不負責拿查到的指令去跑或判定」。轉接指令正是跑加判定。這篇適合收 `SWIFT_TEST_RE` 與 `{LUMOS}`。
2. `bound-tests-gate` 寫「不負責各道閘自己的判定」。若照 F1 由閘認得「沒跑成」,那段判定放這篇合理;轉接指令本體不屬於它。
3. `lumos-cli-lifecycle` 只該收初始化預設指令。
4. 既有 SARIF 轉接的家是 `pitfalls-lint-adapter`,但它只管新增告警閘,也不該收。
5. 建議另開一篇 Systems 管 `xcodebuild-test`(列測試、對名、跑、判)。規格閘的認法有改時,`Systems/規格閘` 也要列進 `lands_in`。

file: `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:8` 職責排除跑與判定。
file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:8` 職責行。
file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:7` 五支 SARIF 轉接的家。

## 四問逐答

1. **分層與依賴方向:對齊。** 轉接指令放在 `cmd_xcodebuild_sarif` 旁,由使用者設定的測試指令經殼層叫起,它只叫 Xcode,沒有跨層直呼閘的函式。叫 Xcode 用 `_git_foreign_env()`,跟 `_xcb_build` 一致。對照 file: `scripts/lumos:89853`、`scripts/lumos:89879`。判定放在哪一層的問題見 F1。
2. **命名與錯誤處理:大致對齊。** `xcodebuild-test` 對 `xcodebuild-sarif`;回 2 並以「擋下:」開頭,跟 `cmd_xcodebuild_sarif`、`cmd_dotnet_sarif` 一致(file: `scripts/lumos:89879`、`scripts/lumos:89990`)。`{LUMOS}` 沿用整專案命令的同名同義佔位符,抽共用函式(file: `scripts/lumos:59804`)。它不走 `_run_cmd_expand` 的引號狀態跳脫(file: `scripts/lumos:35456`),但沿用了 lint 那邊既有的寫法並寫明理由,我不另列 finding。不一致處見 F3。
3. **第二種做法:不對齊。** 見 F1(讀結果檔判通過)與 F2(沒跑起來的分類)。「先列測試再跑」在專案裡沒有既有同功能,不算第二套。
4. **落點:不完全對齊。** 見 F4。

圖譜節點:`bound-tests-gate` 的合約(任一紅、懸空或證不出就擋)不會被破壞,因為沒跑成仍是非 0、仍會擋;改變的是擋下時的分類,見 F1。`pitfalls-lint-adapter` 不受影響,新指令不碰新增告警閘。

最嚴重是 major,blocking 共 2 條(F1、F2)。我只做了唯讀查閱,沒有跑實驗,也沒有建立實驗目錄。`python-idioms` 技能被審查席的工具限制擋下,沒有讀到;`swift-idioms` 也沒有讀。
