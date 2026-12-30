severity: major
**架構對齊審查結果:記通過認看過的內容 r1**

我只讀了程式與設計稿,沒跑任何指令實驗,也沒建任何暫存目錄,所以沒有東西要清。

## 1. 分層與依賴方向:對齊

- **判定模組的分層**:新檔不回頭載主程式,git 與略過規則由主程式交進去。這跟審查證據補取一樣,對照 `scripts/lumos:119804`(`_evidence_module` 用內容指紋載入)與 `scripts/lumos:120036`(`_bundle_read`)。
- **決定權**:「要不要再看」仍只收在一支函式,對照 `scripts/lumos:25593`(`_fix_recheck_decide`)。
- **通過紀錄多一格**:沿用 `anchor_tier` 的做法,寫本機記號、治理帳,也能從帳還原。對照 `scripts/lumos:101818`、`scripts/lumos:101617`。
- **統計**:放在統計本體之外,跟每席 token 段同一個位置,對照 `scripts/lumos:25080`。

## 2. 命名與錯誤處理:對齊

- **生效日與環境變數**:`_REVIEW_COVER_SINCE`、`LUMOS_REVIEW_COVER_SINCE`,推遲時印提醒並記一筆,跟高風險審查等級比對一致,對照 `scripts/lumos:101643`。
- **凍結指令的拒絕**:離開碼 2、同名不同內容就拒絕,跟 `spec-freeze` 一致,對照 `scripts/lumos:100848`、`scripts/lumos:100934`。實作可直接共用 `_review_reports_write`(`scripts/lumos:100864`)。
- **記通過擋下**:可直接套 `_codeloop_refusal` 的三段式訊息,對照 `scripts/lumos:101859`。設計沒有寫出相反的形狀。

## 3. 第二種做法:不對齊

**F1. 固定 git 差異設定,另起了一套做法**

- 專案已經有一套「產生差異時不吃使用者設定、不吃工作樹屬性檔」的做法:
  - 差異旗標 `_NOTE_REREAD_DIFF_ARGS`,在 `scripts/lumos:80719`。
  - 全域設定 `_NOTE_REREAD_FP_GIT`,在 `scripts/lumos:80727`,其中用 `attr.tree` 控制屬性檔來源。
  - 共用入口 `_note_reread_git`,在 `scripts/lumos:80947`,用 `--git-dir` 加 `--bare` 讓舊版 git 也讀不到工作樹的屬性檔。
- 設計改用環境變數 `GIT_ATTR_SOURCE`,並另外列一份「蓋掉使用者設定」的清單,沒提到上面任何一支。
- 既有註解已寫明舊版 git 會從目前目錄讀屬性檔。只靠舊 git 會忽略的環境變數,等於把這個已經處理過的問題分成兩套處理。
- 建議:凍結與判定步驟 2 的重生差異都走 `_note_reread_git` 這一支(或把它改名成共用函式)。要「以看過的版本為準」,就讓 `attr.tree` 可以由呼叫端指定。

severity: major
blocking: 是
引句:「屬性檔以看過的那版為準(環境變數 `GIT_ATTR_SOURCE`,舊 git 會忽略它),使用者自己的 git 差異設定一律蓋掉。」

**F2. 分岔點只說沿用候選清單,沒點名共用函式(⚠)**

- 「分支從主線哪裡分出來」已經有共用函式 `_lens_default_base`(`scripts/lumos:97448`)。它含候選清單、`merge-base --all`,以及多個分岔點時挑哪一個。
- 不帶範圍的 `code-loop check` 另走 `_codeloop_default_range`(`scripts/lumos:117035`)。鄰居本身就有兩條路,所以標 ⚠。
- 照「只拿清單自己算」實作,會多出第三種分岔點算法。建議在設計裡點名用哪一支。

severity: minor
blocking: 否
引句:「分岔點用推送檢查找主線的那份候選清單算;算不出來、或 HEAD 就在主線上時要自己給 `--base`。」

**F3. 新指令沒寫要登記審查證據需求表**

- 專案慣例是每支新子指令都要在 `EVIDENCE_NEEDS`(`scripts/lumos:119719`)或 `EVIDENCE_FREE`(`scripts/lumos:119745`)選一張登記。
- `code-loop freeze` 會寫進卷證資料夾,比照 `spec-freeze` 應登記成 `{}`。設計只寫了新模組要進安裝清單與錨點清單。

severity: minor
blocking: 否
引句:「**材料第一行。** 新指令 `lumos code-loop freeze --out <材料檔> [--base <提交>]`:」

以下幾處有現成函式,設計沒有寫出相反做法,所以不列為不對齊,實作時應直接沿用:

| 用途 | 現成函式 | 位置 |
|---|---|---|
| 內容指紋的「舊模式、新模式、舊編號、新編號、路徑」 | `_codeloop_raw_changes` 回傳的正是這一組 | `scripts/lumos:105028` |
| 最後一輪的材料路徑(含輕量迴圈取最後一筆) | `_loop_last_round_spec` | `scripts/lumos:25904` |
| 各席 token 的併筆與有效值判定 | `_seat_tokens_round_seats` | `scripts/lumos:24301` |

## 4. 落點:對齊

- `Systems/pitfalls-code-loop` 與 `Systems/loop-convergence-recording` 都已存在,也已經寫著末輪修補複看與留痕的內容。前身 `[[Projects/末輪修補複看_計劃]]` 的 `lands_in` 就是這兩篇,位置在 `docs/lumos-toolchain-knowledge/Projects/末輪修補複看_計劃.md`。
- `Systems/審過的內容` 是新開的一篇。新檔 `scripts/review_cover.py` 依「每支檔有家」需要一篇管它,現有的審查證據補取(`docs/lumos-toolchain-knowledge/Systems/審查證據補取.md`)職責不同,不適合併入。

不對齊共 3 條,其中 major 1 條
