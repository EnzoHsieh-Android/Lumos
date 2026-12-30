severity: minor

兩條都是筆記說法比程式講得滿,沒有找到可利用的注入、越界,或會放鬆檢查的改動。

## F1
severity: minor
blocking: 否
引句:「唯一例外是產審查材料的隔離環境:在自己的空專案裡跑,外面的 GIT_ 設定全拿掉」
依據:file: `scripts/lumos:104750`

- **位置:** `docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md:16`,同一句話在第 43 行附近也出現。
- **不符處:** 「全拿掉」不成立。程式特意保留 `GIT_ALTERNATE_OBJECT_DIRECTORIES`(`k == "GIT_ALTERNATE_OBJECT_DIRECTORIES"` 那個條件)。
- **失敗情境:** 之後的人照筆記以為隔離環境不受任何外部 GIT_ 變數影響,排查「物件從哪讀來」時會漏掉這一個。
- **攻擊面(推論):** 這個變數只能多給按內容編號的物件,我沒找到能改變材料的路徑。
- **建議:** 句子補上「物件庫的替代位置那一個除外」。

## F2
severity: minor
blocking: 否
引句:「人裁接受之後又改、輕量記滿兩筆後又改,擋的是另外兩道、原因碼不同」
依據:file: `scripts/lumos:32732`

- **位置:** `docs/lumos-toolchain-knowledge/Systems/loop-convergence-recording.md:35`
- **不符處:** 「人裁接受之後又改」那一道是跑滿回顧的 `cap-accept-risk`,它只在迴圈有卷證資料夾時才成立(`_cap_retro_status` 找不到資料夾就回「不適用」)。沒有資料夾時,`canary record` 照收。本材料裡的重讀判定紀錄 `483b0fb6…json` 自己就寫了「沒有卷證資料夾就照收」,改句子時這個條件漏掉了。
- **失敗情境:** 讀筆記的人以為接受風險之後一定記不進新的一輪。實際上沒有卷證資料夾的迴圈記得進去。
- **影響範圍:** 我只讀了程式、沒有實跑。記通過另有內容判定,這裡沒看到放行路徑,所以只算筆記精度問題。
- **建議:** 補上「有卷證資料夾時」。

## 四個必答

**① 推送前該跑的測試會不會無聲變少**

這次材料沒有發現。

- `_class_source` 找不到類別時丟 `OSError`,`_helper_sources_in` 會接住並當成空字串,這一步確實沒有提示。修正前讀不到原始碼也是同樣處理。
- 新測試 `t_docs_suite_class_source` 會逐一核對現有類別,切錯或找不到會紅。
- 我另外掃了目前所有欄首是 `@` 或 `class` 的行,取程式區塊沒有一處丟例外。
- 我沒有重跑「修前修後名單比對」,那份紀錄的數字我沒有獨立驗證。它自己寫明只抽了 60 個版本中的 20 個。

**② 新測試複製資料夾、開子程序**

- `scripts/` 底下沒有捷徑,寫入只落在複本,子程序只做 `--list`。
- 環境沿用測試執行器已隔離的家目錄與暫存目錄。
- 轉紅時複本留在該輪的暫存根目錄,內容是 `scripts/` 的程式(略過快取與測試假資料)。
- 子程序沒有設逾時,但我沒看到它會卡住的路徑。

**③ 主線三處手解**

- `_nodehome_cat_sizes` 與 `_nodehome_cat_blobs` 都走 `_run_fed`,也都帶 `env`。
- 隔離環境的 `sizes`、`blobs` 和簿記檔判定都有傳 `box.env`。
- `_lens_git` 帶輸入時,環境經 `kw` 傳進 `_run_fed`。
- 沒有回到邊餵邊收的寫法。
- 一處不在本材料裡:`pick_base`(`scripts/lumos:104832`)在隔離目錄跑 git,但沒帶 `box.env`。它只在分岔點超過一個時做 `rev-list --count`,我沒找到會改變結果的路徑,所以不列為發現。
- 沒看到放鬆檢查的改動。四支測試檔的簽章雜湊與實際檔案一致,新增的一筆漂移放行理由與程式相符。

**④ 筆記與卷證**

沒看到照做就能繞過守衛的步驟,也沒看到像在指揮後續 AI 的句子。

## 實跑紀錄與其他

- 以下五支用 `python3.14 scripts/test_lumos.py -k <名字>` 單獨跑,全部通過:
  - `t_docs_suite_class_source`:4 項
  - `t_docs_suite_list_survives_line_shift`:3 項
  - `t_git_fed_input_one_entry`:22 項
  - `t_cover_freeze_ignores_git_settings`:26 項
  - `t_cover_freeze_any_clone`:14 項
- 跑完 `git status` 是乾淨的。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/資安-sonnet` 已刪除。同層的 `正確性-sonnet` 不是我的,沒有動。
- 證據包各筆(含密鑰放行與棧別題)和固定席節點:前輪已答,本材料沒有看到會破壞那些合約的改動。