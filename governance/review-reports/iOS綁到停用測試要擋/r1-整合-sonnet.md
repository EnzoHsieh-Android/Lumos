severity: major

**1. 已知問題的複數寫法會漏判**

severity: major
blocking: 是
引句:「結尾有 `known issue` 的算標成已知問題」
- **輸入**:綁一支參數化測試 `stArgKnown`,兩組輸入都包在 `withKnownIssue` 裡。
- **實跑**(Swift 6.4.4,自造套件):結果行是 `━ Test stArgKnown(n:) with 2 test cases passed after 0.001 seconds with 2 known issues.`,結束碼 0。
- **走到哪**:照字面寫成「結尾是 `known issue`」的比法,行尾的 `known issues.` 對不上(單數版行尾也有句點)。這行含 `passed`,落到第 4 列,合約判綠。
- **測試抓不到**:S2 與預期值表只有單數 `with 1 known issue.`。

**2. 參數化與多組輸入的通過行不合 spec 給的行格式**

severity: major
blocking: 是
引句:「Swift Testing 的 `Test <名字> <結果>`,行首只准符號與空白,上限 12 個」
- **輸入**:單支跑一支通過的參數化測試。實際行是 `✔ Test stArg(n:) with 2 test cases passed after 0.001 seconds.`。
- **走到哪**:名字後面接的是 `with 2 test cases`,不是結果詞。照「名字後接結果」寫樣式,這行認不得。
- **壞在哪**:若沒有其他可認的行,落第 3 列照舊。若同時有 `known issue` 或別支的行,就找不到綁的那支通過,落第 6 列,真的通過的測試被擋。帶已知問題的參數化行(第 1 條)也因此整行漏掉。
- **現況**:〈實測〉列過這個長相,但〈做法〉的格式沒收。S6 寫了「參數化」,預期值表沒有對應的輸入列。

**3. `swift test --parallel` 完全不印 XCTest 的逐支結果行**

severity: major
blocking: 是
引句:「四種跑法都印;xcbeautify 認同一組」
- **實跑**:`swift test --parallel` 對 XCTest 只印 `[1/3] Testing PayTests.PayX/testSkip`。沒有 `Test Case` 行、沒有 `skipped`、沒有 `Executed`。`--xunit-output` 裡跳過的測試也沒有記號。
- **輸入**:整套跑指令 `swift test --parallel`,合約綁丟 `XCTSkip` 的 `testSkip`,套件裡另有任一支 Swift Testing 測試通過。
- **走到哪**:總結行 `Test run with N tests` 成立;綁的那支沒有任何行,整套跑落第 6 列的照舊,判綠。
- **壞在哪**:〈看不到的〉沒列這個洞。落地時照〈舊否決比對〉把 RULE 改成「逐支結果行分得出來」,筆記就寫錯了。問題單也會被當成解掉而結案。S14 的實跑沒有 `--parallel`,抓不到。

**4. 印訊息的地方不只標題,照 spec 改完仍會印錯話,也可能被掛鉤濾掉**

severity: major
blocking: 是
引句:「兩個印訊息的地方(`cmd_bound_tests` 與推送前的 `_cl_say_bound`)的標題寫」
- **輸入**:合約綁到停用的測試。spec 只叫改標題和「設定檔在」那句,下列文字照舊印出:
  - 說明字串的固定開頭「無法確認測試真的跑過:」。file: `scripts/lumos:102996`
  - `cmd_bound_tests` 的「實際上一支都沒跑」。file: `scripts/lumos:103251`
  - 低風險推送的「證不出跑過的還是去修測試指令」,把人帶去改指令。file: `scripts/lumos:117945`
- **過濾問題**:`_cl_say_bound` 沒有獨立的標題行,只有 `受波及合約測試:{reason}` 與擋下時的「其實一支都沒跑」。實作者若照「標題改成」把 `受波及合約測試:` 這個開頭換掉,低風險放行(rc 0)時掛鉤只轉印含「提醒|受波及合約測試|…」的行,那段原因整行消失。
- **file**: `scripts/hooks/pre-push:36`
- **缺口**:S15 沒有任何一項驗推送前掛鉤的轉印。

**5. 有顯示名稱的停用測試,給的修法是錯的**

severity: minor
blocking: 否
引句:「第 6 列:核對綁的名字有沒有被編進這個測試目標」
- **輸入**:綁 `named`,它是 `@Test("自訂名字", .disabled())`,單支跑。
- **走到哪**:輸出只有 `➜ Test "自訂名字" skipped.`,認不出是綁的那支,第 5 列不成立,落第 6 列。
- **壞在哪**:擋得對,但說明講篩選和編譯目標,沒提「把停用拿掉」。第 6 列也沒有「那一行」可附,輸出裡看得到的跳過行沒有規定要帶出來。

**6. 截斷樣式漏了 XCTest 的預期失敗行**

severity: minor
blocking: 否
引句:「截斷:合約測試閘交給 `_kill_cap` 的樣式」
- **漏在哪**:該節只列「跳過、取消、已知問題的逐支結果行」。`T.swift:6: Expected failure in -[…]` 是〈讀行〉的第二種,不在這三類裡,它後面接的是 `passed`。
- **輸入**:整套跑、輸出超過上限,這行落在中段。
- **壞在哪**:行被砍掉,落第 2 列,判綠。S10 只測跳過行。

**7. 第 6 列擋下時會不會記漏網,沒有寫**

severity: minor
blocking: 否
引句:「原樣回這段說明,判弱證據」
- **現況**:推送前規格閘對弱證據預設記一筆 `push-gate` 漏網,只排除環境類整句與「模組指令表:」開頭的。file: `scripts/lumos:19905`
- **輸入**:留痕之後 Xcode 改版讓綁的那支通過行認不得,或 `swift test` 篩選連到別支(第 6 列)。
- **壞在哪**:「逐支結果:」開頭會被記成審查漏掉的洞,而這是設定或工具版本問題。停用與跳過照記是合理的,第 6 列要明寫記不記。

**8. S13 量不到新的截斷樣式**

severity: minor
blocking: 否
引句:「當輸出是 25 萬字的刁鑽內容」
- 25 萬字小於上限 262144,`_kill_cap` 不會截斷。新的 `keep_re` 是逐行套在沒去色碼的中段上,完全沒被這條量到。

**9. 要改的文件漏列**

severity: minor
blocking: 否
引句:「說明文件與筆記跟著改:[[Systems/bound-tests-gate]] 講停用測試的那條 RULE」
- `skills/lumos-project-notes/reference.md:565`「帶參數的測試只有部分輸入被跳過時看不出來,照樣算通過」:S16 之後在合約閘的平行 Xcode 下不成立。問題單 PITFALL 的 `[不適用:]` 也是同一句。
- `Systems/bound-tests-gate` 第 27 行的 KEY 寫「主力證據是逐支看…執行了 N 支」,要補逐支結果行。
- `Systems/規格閘` 在 `lands_in`,但範圍 4 沒說要改它哪一段。
- 總路線第 3 層那一列(第二塊)沒列入要更新。

**10. 問題單結案後,剩下的洞沒有回頭條件**

severity: minor
blocking: 否
引句:「[[Issues/停用的Swift測試會被當成跑過]] 結案並改掉」
- 〈看不到的〉仍有整套跑加顯示名稱、部分取消、第 3 條的 `--parallel`。問題單一結案,它的 `REVISIT` 與 PITFALL 就沒人追。專案鐵則 4 要求承認的風險另寫 `REVISIT:` 行,spec 沒有。

**逐節**
- 白話、名詞、需求原話、PRIOR-ART、RETIRE-IF、不做、依據來源:除上列外已讀,無 finding。
- 範圍、做法、實測、看不到的、驗收條款:見第 1–10 條。
- 預期值表:缺參數化通過與複數已知問題兩列(第 1、2 條),其餘已讀。
- 回退:已讀,無 finding。筆記跟程式在同一個提交,還原會一起退。
- 條款:測試名 `t_swift_bound_*` 跟既有命名一致。S15 一條塞了兩道閘的原因、標題、不印設定句三件事,併在第 4 條看。
- `_run_bound_tests` 呼叫端只有 `_spec_gate_judge_items` 與 `_bound_tests_check` 兩處。修正關卡經前者與後者進來,`guard kill` 不經過,與 spec 相符。
- 規格閘:先紅的新行為測試若自己跳過,會從綠變弱證據;`keeps` 條款遇跳過也判弱證據。兩者方向正確。

**實務隱患**
- **併發**:無。新函式只讀已收完的字串。
- **效能**:每支綁定最多掃 256KB 一次,量級沒有問題;量測缺口見第 8 條。
- **資源**:無。不開程序、不寫檔。
- **回滾**:無。還原提交即可,沒有持久格式改變;已記的漏網帳會留著。
- **遷移**:沒有資料遷移。原本綠的可能變成擋,spec 的〈相容〉有講。

**固定席**
- `Systems/bound-tests-gate`(INVARIANT):不破壞。合約測試照樣真跑,只多了判證不出的情況,沒有放寬任何擋下條件。它的 KEY 說明要跟著補(第 9 條)。
- `Systems/xcodebuild-test轉接指令`:不影響指令本身的結束碼與輸出。合約閘對它的輸出在部分輸入跳過時更嚴,spec 已寫明。
- `Issues/停用的Swift測試會被當成跑過`:會部分解掉;`--parallel` 整套跑仍重現(第 3 條),結案前要寫明。
- `Issues/Swift測試包進Task後斷言沒人等看不到`:不影響,spec 明列不做,新函式只看結果行。

實驗只跑了 `swift test`(序列與 `--parallel`),沒跑 `xcodebuild`。實驗目錄已用指定指令刪掉,repo 沒有改任何檔。

最嚴重 severity:major;blocking 4 條(第 1–4 條)。
