severity: minor

審查範圍是修補差異 d9830836b → f85aa4262,連同 r2-snapshot.patch 的上下文。我沒有改 repo,也沒有帶任何 LUMOS_SKIP_* 執行。

## F1 Room 記憶體資料庫那一項拿掉 `have` 之後,有 Room 的專案永遠消不掉建議
severity: minor
blocking: 否
引句:「記憶體資料庫是 Room 本體就有的做法,不用另外裝;room-testing 那個套件是測資料庫升級用的」
file: `docs/lumos-toolchain-knowledge/Projects/寫不出測試時的測試基礎設施工具_調研.md`(r2-repair.patch 第 84 行),`scripts/templates/test-tools.md`(r2-repair.patch 第 756–759 行)

- 失敗場景:Kotlin 的 db 情境由 `@Dao | RoomDatabase | @Entity | SqlDriver` 觸發,表裡排第一的工具是 room-inmemory。拿掉它的 `have` 後,只有 sqldelight 的 `sqlite-driver` 能讓這個情境「專案已經有」。
- 一個已經在用 `inMemoryDatabaseBuilder` 寫 DAO 測試的 Room 專案,每次 DAO 檔有存活行,choice-kill 結尾和 situation-rule 都會再推薦「Room 記憶體資料庫」。這違反計劃寫的「專案已經有就不提」。
- 作者的取捨(room-testing 是測升級的、不能當已經有的證據)有道理,但代價是這個情境變成不可消音。修前只要有 room-testing 就會消音。
- 歸因:有證據的修復回歸,但是取捨的副作用,不是壞掉。
  - 修前:帶 `androidx.room:room-testing` 的 build 檔 → db 情境不印。
  - 修後:同一個專案 → 照印。
  - 查證:我只讀了表與測試,沒有另外做實驗。測試 t_test_tools_data_format 反而斷言 room-inmemory 沒有 have。

## F2 建議表新增 Compose 預覽截圖外掛已停止維護的說法,沒有依據列、也不在修補聲明的範圍裡
severity: minor
blocking: 否
引句:「Google 官方的 Compose 預覽截圖測試外掛已不再維護(外掛要 AGP 9.0 以上,官方建議改用的 AGP 測試套件要 AGP 9.5 以上)」
file: `scripts/templates/test-tools.md`(r2-repair.patch 第 736 行)

- 失敗場景:這是建議表唯一的內容來源,會原樣印給使用者,但:
  - 修補聲明的六項沒提到這項改動;
  - 計劃〈依據來源〉表沒有對應的列;
  - 調研筆記 roborazzi 那一行也沒更新。
- 我查了 developer.android.com 的搜尋結果:AGP 9.5 起有原生測試套件,舊的獨立外掛在官方遷移表標為 deprecated(棄用)。
- 「已不再維護」比官方的「deprecated / 建議改用」說得更強,一年後可能不準。AGP 9.0 和 9.5 兩個版本號我沒逐字核到。
- 歸因:有證據的修復回歸,也就是修補提交夾帶的未聲明內容改動。修前是舊字句「要 AGP 9.0 以上」。這不是 code 行為問題。

## 逐項核對修補範圍

### 問一:原問題的修復效果有何行為證據?
- 已驗(我自己跑了兩條單一 -k):
  - `python3.14 scripts/test_lumos.py -k test_tools_read_limits` 為 17 過 0 敗。
  - `-k test_tools_project_scan` 為 13 過 0 敗。
- 已讀碼的部分:
  - `_test_tools_blobs` 改走 `_nodehome_cat_blobs_capped`,先問大小、超過 512 KiB 不讀進記憶體。
  - 被點名的檔與建置檔各一批、共兩趟 git。
  - 單支與整批上限的 `continue` 語意正確,後面的小檔仍會讀。
- 我沒有自己重現修前的 1.3 GB 記憶體與 34 秒,所以那兩個數字未判定。

### 問二:修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?
- 已核對、未見破壞的路徑:
  - choice-kill 平行主程序拿掉 `if keep:` 後,keep 為空時 `xs=[]`,清單本體不印,既有輸出不多不少。
  - 子程序傳 `tools=False`,單份與主程序才印建議。
  - `_choice_layer_survivors` 在 keep 為空時多跑一次。它跟單份路徑用同一組輸入,沒有新的例外來源;外層 `_test_tools_hint_print` 吞所有 Exception。
  - situation-rule 的 `_TEST_TOOLS_STUCK` 加 `not weak` 判斷,回傳碼仍是 2。
  - `_test_tools_blob`(單數)已刪,全 repo 沒有其他呼叫者。
  - `_test_tools_load` 改走 `_note_template_fill`。根固定為安裝樹,不吃被分析專案的同名檔。`here=parent.parent` 與既有範本載入的版面假設一致,不是新的前提。
  - `_nodehome_cat_sizes` / `_nodehome_cat_blobs` 對含空白、缺檔、樹物件的輸出解析都對得上,不會錯位。
  - `_kill_esc` 只換控制字元、隱形字元與代理字元,不影響中文檔名。
- 未驗範圍:
  - `_nodehome_cat_blobs` 只接 OSError 與 TimeoutExpired,不接 ValueError。含不可編回的代理字元的路徑理論上會丟例外。自動時點被 `_test_tools_hint_print` 吞掉;唯讀指令 `test-tools` 不吞。argv 只產生 DC80–DCFF 的代理字元,這條路走得通,所以我沒列成 finding。
  - git 超時的整批當讀不到,沒有專屬測試。
  - 短建議(brief)不帶「建置檔沒讀全」的提醒,只有完整說明有。計劃已列為已知風險,所以沒列成 finding。

### 問三:新發現的同一案例在修前、修後各是什麼結果?
- F1:修前不印,修後照印(見上)。
- F2:修前沒有這句話,修後有。
- 兩項都沒有跑兩版實際輸出,只有讀碼與讀表。

## 圖譜鏡頭
這次沒附固定席節點,我自己翻 diff 判斷:
- 改到的四篇筆記(test-tool-hints、計劃、調研、驗證)與程式的新行為對得上:512 KiB 整支不讀、200 支加 8 MiB、淺層先讀、整行註解不算、install 與 have 擇一、`--file=` 與控制字元檔名不列。
- 計劃〈範圍〉1 寫「位置照 lumos 這支檔自己的所在目錄找(`templates/` 在它旁邊)」。程式現在是 `parent.parent/scripts/templates/…`。版面相同時結果一樣,只是句子字面不精確。
- 驗證筆記的「53 種每一種都紅」只有 4 種是在修補與刪碼之後重跑的,其餘 49 種是之前那一版跑的。筆記自己已經揭露這一點,所以我不報。
- reference.md 的 109 → 110 與 INDEX 一致。
- 這次改動沒有新增殘留決策。

## 未驗範圍
- 沒跑全套測試(規定不准)。
- 沒有逐道改壞(mutation)重驗作者的 53 種。
- 沒有核對外部事實(網址、版本號)。
