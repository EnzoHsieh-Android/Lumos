severity: minor

這次修補的三條主張,預設 git 設定下在跑過的案例裡成立。但只要使用者把 git 的衝突樣式設成 diff3 或 zdiff3(常見設定),材料就會少印現在檔案裡的內容,而且沒有任何一行說明(F1)。這是這次修補帶進來的回歸。

## F1
severity: minor
blocking: 是
引句:「撞到的檔也一樣,左邊是合出來的那一版,衝突記號裡有兩邊的內容,各丟掉什麼都看得到。」
依據:
- `_REVIEW_COVER_GIT`(`scripts/lumos`)沒有固定 `merge.conflictStyle`。
- diff3 下,合出來的那一版多帶一段共同祖先(base)的原文。
- 解衝突時若改回原本的程式,那段原文在差異裡只是沒變的上下文,`-U10` 之外整段看不到。
- 撞到的檔因為有衝突記號,被 `_merged` 判成不用整份印,所以也沒有 `#` 說明行。

攻擊路徑:
- **誰**:使用者本人或照常操作的 AI,全域 git 設定有 `merge.conflictStyle=diff3` 或 `zdiff3`。
- **從哪**:接主線後解衝突。
- **送什麼**:兩邊各改了同一段 60 行,解的時候改回原本那 60 行。
- **拿到什麼**:補看材料只印出 60 行裡的 20 行,`+` 行是 0,中間 40 行沒人看到。補看記通過之後,工具就當成看過。

重現(自造的臨時 repo,同一套指令只換設定):

| 版本 | merge | diff3 | zdiff3 |
|---|---|---|---|
| 修前 93584c16 | 60/60 | 60/60 | 60/60 |
| 修後 c3cbc3a5 | 60/60 | 20/60 | 20/60 |

- **同一個 repo、同一組參數**,只換全域設定凍兩次:材料指紋 `fa2105f551f1` 對 `3bb210785dc6`。「同樣輸入一定產出同樣位元組」因此不成立。
  - 推論(沒有實跑記帳):換機器或改設定後,重產比對會不符。
- **新測試本身也抓得到**:`GIT_CONFIG_GLOBAL` 指到 diff3 設定時,`t_cover_freeze_against_auto_merge` 是 14 passed、1 failed;預設設定是 15 passed。
- **修法已驗**:在複本的 `_REVIEW_COVER_GIT` 加 `"-c", "merge.conflictStyle=merge"`。之後兩種設定的指紋都是 `fa2105f551f1`、`+` 行 60,diff3 設定下該測試 15 passed。
- **定為 minor 的理由**:兩邊被丟掉的行都看得到,看不到的是改回來的舊主線程式,塞不進全新的程式碼。

歸因:有證據的修復回歸(上表修前、修後)。

## F2
severity: minor
blocking: 否
引句:「return "media" if raw.startswith(_MEDIA) else "video" if _is_video(raw) else "bin"」
依據:
- 不在程式副檔名清單的文字檔(如 `Dockerfile`),新版開頭放壓縮檔記號(`PK\x03\x04`),再加一個解不開的位元組和一個空字元,就會被判成 `media`。
- 這樣它不適用「舊版看得懂、新版解不開也照印」那條(只認 `bin`)。
- `plain` 又讓那行「沒有印在這裡」不寫。

攻擊路徑:
- **誰**:改檔的人。
- **從哪**:`Dockerfile` 這類檔的一次編輯。
- **送什麼**:`b"PK\x03\x04\xff\0\nrun_evil\n"`。
- **拿到什麼**:材料只有 `Binary files … differ` 加舊內容被刪,看不到 `run_evil`。

這要刻意放記號才會發生,屬範圍外的刻意偽造,所以不擋。另外新加的 `.jar`、`.zip`、`.gz` 也一樣不寫「打開看」,只有 `Binary files` 那一行。

重現:
- 修前 93584c16:材料印出 `-mine`、`+PK\xff\x00`、`+run_evil`。
- 修後 c3cbc3a5:只剩 `Binary files a/Dockerfile and b/Dockerfile differ` 和舊內容的刪除。

歸因:有證據的修復回歸(`_MEDIA` 是這次加的)。

## 三類鏡頭
- **①提示注入**:已看,無新面。材料裡新增的兩種 `#` 說明行,檔名都經 `_quoted` 跳脫,換行不能自成一行。
- **②讀寫與執行越界**:已看,無。
  - 暫時索引放在系統暫存目錄。
  - 關掉 `core.protectNTFS` 和 `core.protectHFS` 只作用在不簽出的暫時索引。
  - git 呼叫沒有走 shell,沒有新增密鑰或信箱。
- **③一步走過去的守衛**:F1。

## 修補鏡頭三問
**① 原問題的修復效果有何行為證據?** 把 `scripts/lumos` 和 `scripts/review_cover.py` 換回 93584c16,再跑修後的測試:

| 測試 | 修前程式 | 修後程式 |
|---|---|---|
| `t_cover_freeze_against_auto_merge` | 2 條紅 | 15 passed(預設設定) |
| `t_cover_freeze_no_auto_merge` | 6 條紅 | 15 passed |
| `t_cover_freeze_mixed_sides` | 4 條紅 | 19 passed |
| `t_cover_judge_same_name_clash` | 18 passed | 18 passed |

最後一支修前就綠,只能當「沒弄壞」的證據。結論:預設設定下這幾組症狀已修;diff3、zdiff3 下第一組沒有修完(F1)。

**② 正常、錯誤與相鄰路徑是否仍成立?** 下列修後全綠:
- `t_cover_freeze_odd_index_settings`:8 passed
- `t_cover_freeze_file_becomes_folder`:8 passed
- `t_cover_freeze_increment`:10 passed
- `t_cover_freeze_prints_every_judged_file`:8 passed
- `t_cover_freeze_skips_records`:10 passed

只驗到這幾支涵蓋的範圍,不保證整體沒有回歸。`odd_index_settings` 我沒拿修前程式跑。

**③ 新發現在修前、修後各是什麼結果?** 見 F1、F2 的重現。

**未驗**:
- 多個分岔點時,前一次合併留下衝突記號、後一次又是刪除對修改的組合。
- 舊 git 版本。
- 記通過之後跨設定重產材料的實際判定。
- 整套測試(照規定沒跑)。

## 固定席筆記逐條
這次修補(93584c16 到 c3cbc3a5 的 `scripts/`)只動三支檔,`scripts/lumos` 只改了一行內容指紋。
- **canary-record 未落盤事件、vendored 測試套件假紅**:修補沒碰記帳或消費端路徑,不受影響。
- **loop-convergence-recording、pitfalls-code-loop**:只有指紋行牽連,沒看到影響。
- **design-loop 合約(處置閘第五步)、lumos-cli-read 合約(search 排除 superseded)**:修補沒碰這兩段程式。合約的綁定測試我沒跑。
- **測試執行器**:沒改執行器。
- **測試假綠形態合約(還原翻紅要配現場成立)**:三支新行為測試換回舊程式會紅(見問①)。但 `t_cover_freeze_against_auto_merge` 的結果隨使用者的 git 設定而變。
- **只列名的其餘節點**:沒有逐篇讀。依改動的檔推斷沒有牽連,這一項是推論。

## 表態記錄
`py-external`(外呼有逾時)在修補處仍成立,新的 git 呼叫都走同一支帶截止時間的 `self.git`。效能與記憶體幾題屬別席,我沒驗。

## 清理
我的席目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/資安-sonnet` 已用指定的字面指令刪除。被審工作樹我只讀,沒有改動。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/review_cover.py`(`_merged`、`material`、`_opaque`、`_kind`)
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/lumos`(`_REVIEW_COVER_GIT`)
