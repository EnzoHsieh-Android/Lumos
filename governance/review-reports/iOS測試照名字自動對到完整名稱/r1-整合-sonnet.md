severity: major

## F1 「沒跑成」併進環境沒跑起來那張表,停用或對不到的測試會被說成環境問題,也不記漏網
severity: major
blocking: 是,照字面做會改掉推送閘的記帳與原因說明

引句:「`_ENV_MISSING_EVIDENCE` 加 `swift-xctest` 一列,樣式就是那個固定開頭(錨在行首)。」

1. 這張表的每個 `why` 都會自動併進 `_ENV_MISSING_WHYS`。
2. 輸入:風險低、已完成的計劃,留痕裡的 Swift 測試事後被加上 `@Test(.disabled("…"))`,或整支被 Xcode 測試計劃關掉。
3. 轉接指令回 2 並印固定開頭,規格閘把紅改成 weak,原因換成表裡那句常數。
4. 推送閘判 `why not in _ENV_MISSING_WHYS` 為否,於是 `real=False`:照擋,但不呼叫 `_auto_escape`。
5. 這不是環境問題,是測試或程式變了。程式註解自己寫「留痕之後才冒出撞名或結果檔問題,是程式或測試變了,那些照舊會記」。
6. 同一條路上,名字打錯、全部跳過、結果檔讀不懂也被歸成環境。Android 沒接裝置的類比只適用於「找不到 Xcode」。
7. spec 也沒寫這一列的 `why` 要填什麼。範圍 2 要「講原因」,表裡的 `why` 卻只能是一句不帶變數的常數。
8. 修法方向:這一類在 `_spec_gate_judge_items` 判 weak,但不併進 `_ENV_MISSING_WHYS`;或只讓「找不到 Xcode」這類進表。S5 要加一條「推送閘照記漏網」的斷言。

佐證:
- file: `scripts/lumos:98799` `_ENV_MISSING_WHYS` 由整張 `_ENV_MISSING_EVIDENCE` 組成。
- file: `scripts/lumos:19590` 到 `scripts/lumos:19597`:排除名單的理由,以及 `real` 為假時直接回傳、不記逃逸。

## F2 沒有任何一步或條款要求把 Xcode 的輸出原樣印出來
severity: minor
blocking: 否,S10 的實跑抓得到,屬於合約漏寫

引句:「用 `test-without-building` 跑選到的完整名稱,結果檔寫進暫存資料夾。結束碼非 0 就原樣回。」

1. 合約測試閘靠輸出裡的「Executed N tests」或「Test run with N tests」認定測試跑過。
2. 殺傷力驗證靠輸出裡的測試名加 FAIL 做歸因。我用 `xcodebuild test -scheme P -destination 'platform=macOS'` 實跑一支帶顯示名的 `@Test("…")`:主控台行印的是顯示名,歸因是靠結尾的 `Failing tests:` 加函式名才成立(`_kill_attribute` 回 True)。
3. 實作者若擷取輸出(例如為了自己判讀),合約測試閘整批判「證不出」,`guard kill` 一律變弱證據。
4. S1 到 S4 用假的 Xcode 測,全部照樣綠。spec 只在解釋為何禁 `-quiet` 時間接暗示輸出要放行。
5. 補法:步驟 3 寫明兩次呼叫的輸出都原樣放行,S4 或 S2 加斷言:假 Xcode 印的支數行要出現在轉接指令的輸出裡。

## F3 S9 清單漏掉新增子命令必須同步的地方,也漏掉要收掉的筆記
severity: minor
blocking: 否,大多有既有測試會紅,屬文件完整性

引句:「`commands/07-安裝維運.md`,以及 `lands_in` 三篇筆記 應 都講到轉接指令」

S9 與〈範圍〉6 沒列到的:
1. `HELP_WHEN` 要加一條,argparse 的 `help` 與 `description` 照 `xcodebuild-sarif` 的寫法。
2. `ARCHITECTURE.md` 與 `reference.md` 的「115 個頂層命令」要改成 116;`ARCHITECTURE.md:131` 那串轉接指令名單也要補。
3. `commands/INDEX.md` 現在是 4498 字,測試上限 4500。實作者照 `*-sarif` 那列的習慣順手加名字就會紅。指令只寫在 07 即可滿足 `t_command_index_complete`,spec 要講明不動 INDEX,或講明要先縮字。
4. `Issues/Swift測試有兩成多認不出來` 沒寫要結案。它帶 `REVISIT:2027-01-31`,不收掉健檢到期會唸。
5. `Projects/iOS多模組依模組選測試指令_計劃` 的同日 REVISIT、`Projects/iOS平移總路線_計劃` 第 91 行的進度,同樣沒列。
6. `scripts/lumos:8034` 的註解仍寫「跑單支:xcodebuild -only-testing:Target/Class/method」。

佐證:
- file: `scripts/test_lumos.py:11615` 寫著 `check("總目錄控制在 4.5k 字元內…", len(idx) <= 4500, …)`。
- file: `scripts/test_lumos.py:140401` 到 `:140402` 守指令總數。

其他已查的文件:`skills/swift-idioms` 只提 `xcodebuild-sarif`,不提測試指令;README 兩份沒有 iOS 測試指令的說法。兩者不構成漏改。

## F4 方案名或目的地寫錯,仍會被規格閘當成新行為的紅
severity: minor
blocking: 否,直接寫 xcodebuild 今天也是如此,沒有變壞

引句:「結束碼非 0 就原樣回那個結束碼——編譯失敗照舊算紅。」

1. 輸入:`--scheme` 打錯。
2. 列測試失敗,照原樣回非 0,沒有固定開頭,規格閘判紅並可放行留痕。
3. 我實跑打錯方案名:結束碼 65,跟編譯失敗同一個碼。
4. 這正是 `Issues/測試指令跑不起來被規格閘當成紅` 的形狀,而〈範圍〉3 的寫法容易讓人以為轉接指令已經擋掉。
5. 至少在〈不做〉寫明這一類仍判紅。⚠ 要不要做區分(例如輸出有 `xcodebuild: error:` 就算沒跑成)交編排者。

## F5 合約測試閘或殺傷力驗證逾時時,暫存的結果資料夾不會被刪
severity: minor
blocking: 否,只留磁碟殘骸,不影響判定

引句:「**資料**:已排除——不寫專案檔案;清單與結果檔放暫存資料夾,跑完刪。」

1. `_kill_run` 逾時時殺整個程序群組,轉接指令的 `finally` 不會跑。
2. 每次逾時留下一份 `.xcresult`。
3. 同類問題在 dotnet-sarif 已處理過(`scripts/lumos:35697` 的註解)。
4. 補法:固定暫存資料夾前綴,併進既有的殘骸清掃。

## 逐節結果
- 白話、名詞、需求原話、PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 實測:已讀。除 F4 外無 finding。
- 範圍、做法:見 F1、F2、F4。
- `{LUMOS}`:已讀,無 finding。
  - 直接讀 `run_cmd` 原文的地方我查過:`{method}` 有無的判斷、gradlew 與佔位字健檢、Kotlin 專用的合併與覆蓋指令、摘要雜湊。它們不執行含 `{LUMOS}` 的 Swift 指令。
  - 真正執行的路徑(殺傷力、合約測試閘、過濾探針、選擇點)都走 `_run_cmd_expand`。
  - `scripts/hooks` 底下沒有讀 `run_cmd`。
- 認測試的樣式:已讀,無 finding。
  - Swift 測試的認法來源是 `SWIFT_TEST_RE` 一處,測試地圖、殘留索引、撞名都經 profile 的 `method_re`。
  - `SWIFT_TEST_IMPORT_RE` 只判檔案是不是測試檔。
  - Swift 的 `name_filter` 是 `ident`,不做撞名檢查。
- 不做、驗收條款、預期值表、依據來源:除 F1 到 F3 外無 finding。同名多支不會被規格閘判「名要唯一」,因為 Swift 這列沒有 `count_re`。
- 回退、審計修正紀錄(空):已讀,無 finding。

## 實務隱患
- 併發:有。同一建置資料夾同時建置會失敗,spec 已寫。
- 效能:有。每支綁定測試多列一次清單,spec 已寫,開源 App 的數字留給 S10。
- 資源釋放:有,見 F5。
- 回滾:有。舊版或舊的內附副本不認 `{LUMOS}`,指令回 127 判紅;〈回退〉已講要改回。
- 相容:有。樣式放寬後同名測試變多,spec 已寫。既有設定不受影響。
- 安全:無新增面。方法名以參數清單傳遞,`{LUMOS}` 兩個詞都加引號。
- 對外呼叫、金流、個資:無,只叫本機 Xcode。

## 附帶圖譜節點
- `Systems/bound-tests-gate`:那條合約不受影響,回 2 仍是非 0、判紅照擋。同節點的逃逸記帳行為受 F1 影響。
- `Systems/pitfalls-lint-adapter`:不破壞。沿用 `_git_foreign_env`;把 `{LUMOS}` 的組字抽成共用函式時,整專案命令的 POSIX 結果不變。
- `Systems/lumos-cli-lifecycle`:改 init 的 Swift 預設指令,不碰純套件「不換成 swift test」的決定,因為仍走 xcodebuild。
- `Issues/停用的Swift測試會被當成跑過`:不牴觸,轉接指令只補自己這條路,直接寫 `xcodebuild` 的照舊。
- `Issues/Swift測試有兩成多認不出來`:本案處理它,結案動作見 F3。

實驗目錄 `/tmp/lumos-seat-work/iOS測試照名字自動對到完整名稱/整合-sonnet` 已刪。repo 沒有改動。

總結:最嚴重的是 F1,停用或對不到的測試被歸成環境問題、推送閘不記漏網;blocking 共 1 條。
