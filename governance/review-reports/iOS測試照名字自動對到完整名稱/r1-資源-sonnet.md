severity: major

## F1 列測試和跑測試分成兩次呼叫,中間被別人重建就會跑到別份原始碼的二進位(可假綠)
severity: major
blocking: 是,照字面實作會讓壞掉的原始碼判綠,而文件宣稱同時建置只會判紅、不會假綠。
引句:「用 `test-without-building` 跑選到的完整名稱,結果檔寫進暫存資料夾」
引句:「判紅、不會假綠;說明文件寫明不要調大平行數」

1. 同一個工作目錄、同一個建置資料夾。甲(推送閘或合約測試閘)的原始碼是壞的,`val()` 回 2。
2. 甲跑 `test -enumerate-tests`,建出壞版。
3. 乙在兩次呼叫之間把原始碼改回好版並建置。乙可以是另一個會談、開著的 Xcode IDE,或另一條同專案的指令。
4. 甲跑 `test-without-building`。它不建置、不檢查新舊,直接跑磁碟上的乙版。
5. 實跑(macOS 套件、同一個 `-derivedDataPath`):甲列完後乙跑 `build-for-testing`,再把原始碼改回壞版,甲的執行階段回 `rc=0`。此時甲手上的原始碼是壞的,卻判綠。
6. 「database is locked」只擋同時建置。乙在甲的兩次呼叫之間建完,不會撞到任何鎖。
7. 反方向也成立:乙建的是壞版時,甲的好版會判紅。殺傷力驗證那邊則可能把壞法判成存活。
8. 直接寫 `xcodebuild test` 是建完接著跑,理論上也有窗口,我沒有量。拆成兩個行程是這份設計多開的窗口。

修的方向:第二次改用 `xcodebuild test -only-testing:…`,讓它自己先做增量建置。或每次呼叫用自己的建置資料夾。至少要把「不會假綠」那句改掉。

另外已實跑確認:沒有別人插入時,「改壞 → 列 → 跑 → 還原 → 列 → 跑」連做三輪、檔案大小相同,每次結果都正確。單一行程序列下沒有沿用舊二進位的問題。

## F2 殺傷力驗證跑壞法時,轉接指令回 2「沒跑成」會被記成抓到了
severity: major
blocking: 是,守不住東西的測試會從存活變成抓到,且文件明說這條路不用改。
引句:「殺傷力驗證的基準不是綠就中止——兩邊都不用改」

1. 綁定測試寫 `try XCTSkipUnless(val() == 1)`,或 `.enabled(if:)` 依賴正式碼。
2. 基準:通過 1,綠。
3. 套上壞法 `val()` 回 2:測試被跳過,Xcode 回 0,通過 0、跳過 1。
4. 轉接指令照 S4 回 2。
5. `cmd_guard_kill` 只看 `m_rc != 0`,進 `_kill_attribute`。歸因不到就記 `killed_unattributed`,歸因到就記 `killed`。兩種都不是 `survived`。
6. 現在直接寫 `xcodebuild` 時,同一情況回 0,會判 `survived`。換成轉接指令後反而算抓到。
7. 同一條路也吃掉壞法階段的其他「沒跑成」:結果檔讀不懂、`xcrun` 一時失敗。這些環境故障都會記成抓到(弱)。
8. 實跑:XCTSkip 的輸出接上固定開頭那一行,丟進 `_kill_attribute` 回 `(False, '')`,所以這個例子落在 `killed_unattributed`。

修的方向:壞法那一次,輸出有行首的 `擋下:xcodebuild-test 沒跑成:` 就記 `error`,不記 killed。S5 或 S10 要加一支對應測試。

佐證:
file: `scripts/lumos:36720` `elif m_rc != 0:` 之後只分 `killed` 與 `killed_unattributed`,沒有「沒跑成」的分支。
file: `scripts/lumos:36807` `killed_unattributed` 只印 ⚠。

## F3 外層逾時或中斷時,暫存資料夾與結果檔一定留下,沒有人清
severity: minor
blocking: 否,只是殘留磁碟空間,不影響判定。
引句:「清單與結果檔放暫存資料夾,跑完刪」

1. `_kill_run` 逾時或 Ctrl-C 時,對整個程序群組送 SIGKILL。轉接指令的 Python 在同一群組,`finally` 不會執行。
2. 實跑模擬(shell → Python 建暫存夾 → `test-without-building` 跑一支睡 90 秒的測試,12 秒後 `killpg`):`xcodebuild` 與 `xctest` 測試主機都收掉了,暫存夾 `simxct-*` 留在原地。
3. spec 沒定資料夾前綴,也沒接 `_isolated_worktree_sweep`,所以每次逾時都多一份。C# 那條路有固定前綴加超過一天清掉的做法,應照抄。
4. 列測試那一步沒給 `-resultBundlePath`,每次會在建置資料夾的 `Logs/Test/` 多一份 `.xcresult`。我的小套件每份約 90K。S2 要求兩次參數一致時,可順手把它指到暫存夾。

佐證:
file: `scripts/lumos:35746` `_kill_run` 逾時與中斷都走 `_kill_proc_group`(SIGKILL)。
file: `scripts/lumos:35599` 既有的同前綴殘骸清理函式。

## F4 加進環境沒跑起來那張表,連帶讓推送閘不記漏網
severity: minor
blocking: 否,仍然照擋,只影響漏網帳。
引句:「`_ENV_MISSING_EVIDENCE` 加 `swift-xctest` 一列,樣式就是那個固定開頭(錨在行首)」

1. `_ENV_MISSING_WHYS` 自動收進這張表每一列的 `why`。
2. 規格閘時綁定測試是好的,之後有人把它 `.disabled`。推送閘跑到時轉接指令回 2,被歸為環境沒跑起來。
3. 結果是照擋,但 `_auto_escape` 不記。停用測試其實是下游抓到的洞,不是沒接裝置。
4. 每一列只有一個固定的 `why`,打錯名字、全部跳過、讀不懂結果檔會共用同一句原因。
5. 實作時樣式要帶 `(?m)`,因為 `_env_missing_why` 用 `re.search`、沒帶旗標。

佐證:
file: `scripts/lumos:98799` `_ENV_MISSING_WHYS` 由整張表生出。
file: `scripts/lumos:19595` 推送閘用它決定記不記逃逸。

## 逐節與風險類
- **白話、名詞、需求原話、實測、範圍**:已讀。除上面各條外無 finding。
- **做法的 `{LUMOS}` 與認測試樣式、不做、依據來源、回退**:已讀,我的鏡頭內無 finding。大輸入時限我沒有實跑新樣式,因為還沒有實作。
- **併發**:有,見 F1。`bound_tests.parallel` 大於 1 且同一棵樹同時建置時會判紅,這部分成立。
- **效能**:每支測試多一次列清單。我的小套件含增量建置單次約數秒,180 秒的單支時限在小專案上不受影響。iOS 模擬器上列測試的耗時沒有量過,我也依規定沒開模擬器,交 S10。
- **資源釋放**:測試主機收得掉(已實跑);暫存殘留見 F3。編譯子程序各自一組是既有行為(`_kill_run` 的 `tree` 說明),直接寫 `xcodebuild` 也一樣,這層轉接沒有讓它變差。
- **輸出截斷**:擋下那行在結尾,支數那行有 `keep_re` 保住,`_kill_cap` 留頭尾,無 finding。
- **回滾**:spec 已寫退版要改回設定,無 finding。
- **相容**:既有設定不動就不受影響,無 finding。

## 附加圖譜節點
- **bound-tests-gate 的 INVARIANT**:不破壞。沒跑成回 2,合約測試閘照判紅擋下;F1 的假綠是時序問題,它的殺傷力面見 F2。
- **pitfalls-lint-adapter**:不影響。只沿用 `_git_foreign_env`,`xcodebuild-sarif` 不改。
- **Swift測試有兩成多認不出來**:不破壞,本案就是修它。
- **停用的Swift測試會被當成跑過**:不惡化直接寫指令的路。走轉接指令的路在合約測試閘有堵住,殺傷力驗證那邊見 F2。
- **test-profile-multiplatform、lumos-cli-lifecycle(落點)**:不影響行為合約,只是新增子命令與預設指令。

實驗目錄 `/tmp/lumos-seat-work/iOS測試照名字自動對到完整名稱/資源-sonnet` 已刪,沒有留下我開的程序;repo 沒有改動。

總結:最嚴重的是兩次呼叫之間被重建會假綠(F1),以及殺傷力驗證把「沒跑成」算成抓到(F2);blocking 共 2 條。
