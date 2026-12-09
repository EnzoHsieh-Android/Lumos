severity: major

## 結論

我沒找到會讓輸出跟改之前不同的程式錯誤。實際跑出來的洞都在新測試:改壞必要行為,測試仍然全綠。

- **等價性:** 逐位元組一致。
- **測試守備:** 兩支新測試守不住三個必要行為。

## 修前與修後的實際比較

- **查門(`_door_for_loop`):**
  - 我把主線版(01ddaf54)與修後版載入同一支腳本,對 12 種審查帳各查 5 個迴圈名,結果全部相同。
  - 這 12 種包含:非 UTF-8 位元組、U+2028、只有 CR 的行尾、BOM、非物件行、`loop` 為整數或缺欄位、沒帶 kind、`door` 與 `plan_risk` 並存、`plan_risk` 為怪型別、空帳。
  - 兩版的退出碼都是 0,都沒丟例外。
- **批次差異:**
  - 我建了一個怪 repo:檔名含換行、檔名與內容行剛好是提交 sha、二進位檔、符號連結、權限變更、空提交、改名加修改、兩個合併、含 NFD 檔名與 CRLF 內容。
  - 對全部 9 個提交呼叫 `_notelines_prefetch`,拿到 10 份改名清單與 6 份補丁,逐一跟逐個問的位元組比,零筆不同。
  - 我另外在 repo 設定裡打開 `diff.mnemonicPrefix`、`diff.noprefix`、`diff.interHunkContext`、`diff.algorithm`、`diff.context`、`diff.orderFile`、`diff.renames=copies`、`color.ui=always` 等,結果仍是零筆不同。
- **`git diff-tree --stdin`:**
  - `提交 上一版` 的輸出方向是上一版到提交,標頭是提交自己的 sha。
  - `-z` 模式標頭後面接 NUL。
  - 沒有差異的提交不印標頭。
  - 上一版不存在時 git 回 fatal、退出碼 128,批次回 None,會退回逐個問。
- **共用的檔案清單與名字集合:**
  - 我走了一遍等價論證,沒找到能讓 `_hay_has_def` 跟原本那條正則不同的輸入。
  - 檔案清單先走完再數上限,結果跟逐標記數一樣,只是多走一次。
- 兩支新測試在複本的原樣程式上通過(14/14 與 16/16)。

## F1 查門表的三個邊界行為,改壞測試仍全綠

severity: major
blocking: 是
引句:「        return doors」
file: `scripts/lumos:22971`

新的 `_door_map` 取代舊 `_door_for_loop` 的讀帳邏輯,新測試只有一種最順的帳。我在複本一次改壞一處、只跑 `t_doctor_scans_do_not_grow_with_note_count`,結果都是 `14 passed, 0 failed`。

- **改壞一:拿掉「審查帳不存在就回空表」那兩行**
  - 輸入:有 `.escape-log.jsonl`、沒有 `.canary-log.jsonl`,逃逸沒寫風險。`_auto_escape` 的註解寫明「迴圈在審查帳 OR 計劃檔存在」就可歸因,所以這個情況會發生。
  - 走到 `_canary_ledger_rows`,`Path.open` 丟 `FileNotFoundError`,體檢在逃逸那段崩掉。修前走 `if not path.exists(): return "unknown"`。
  - 派工詞的 preserve 列了「檔不存在時結果跟修前一樣」。
- **改壞二:`_door_for_loop` 的預設值 `"unknown"` 改成 `"low"`**
  - 輸入:逃逸的迴圈不在審查帳。
  - 結果是風險不明的逃逸全被分進「風險低計劃」,撤除條件分子也跟著錯。
  - 新測試的逃逸迴圈全都在審查帳裡。
  - `scripts/test_lumos.py` 對 `_door_for_loop` 與「風險不明」零引用。
- **改壞三:`_door_map` 改成 `errors="strict"` 讀帳**
  - 輸入:審查帳含非 UTF-8 位元組。
  - 這會在 `_auto_escape` 與體檢路徑上丟 `UnicodeDecodeError`,但測試照綠。
  - 派工詞明列「不是 UTF-8 的位元組、自動記逃逸走到這裡不會丟例外」要維持。
  - 現行 `errors="replace"` 是對的,我跑過了。
- 另外:把 `kind == "spec-gate"` 的篩選拿掉,測試也照綠。因為測試帳裡只有 spec-gate 的列,這條單獨看不算必要行為,我只順帶記下。

要補的是對應的案例:帳不存在、迴圈不在帳裡、帳有壞位元組。

歸因:有證據的原有漏查。這支新測試是新寫的,查門的讀法換掉的同一批提交才引進這三條邊界,修前沒有守衛可比。修前對照:`/tmp/lumos-seat-work/.../cmp_door.py` 載入主線版,12 種帳全部 SAME。改壞命令是 `mut.py noexists` 等,結果見上。

## F2 名字集合只有單一平台的案例,多平台共用快取會被改壞

severity: major
blocking: 是
引句:「        if plat not in dcache:」
file: `scripts/lumos:26684`

`def_names(plat)` 的快取依平台分開記。我把鍵改成固定字串(不分平台),`t_doctor_scans_do_not_grow_with_note_count` 仍然是 14 passed。

- 輸入:多平台設定,甲計劃綁平台 A 的名字、乙計劃綁平台 B 的名字。
- 結果:B 的名字被拿去查 A 的集合,「設定認不到」會被誤判成「寫錯」。這正是派工詞指的「不同篇計劃用到不同平台」。
- 新測試的假專案只有一個預設平台,⑨⑩只在單平台上驗集合與正則一致。
- 現行程式碼本身是對的,問題只在沒有測試守。

歸因:有證據的原有漏查。這是新增的快取,沒有修前行為可比。

## 已驗與未驗

- **已驗:**
  - 查門的 12 種帳,兩版輸出一致。
  - 批次與逐個問在怪 repo 上零筆差異,且不受使用者 diff 設定影響。
  - 六處改壞確實翻紅:`diff-tree` 拿掉 `-r`、不送標準輸入、補丁鍵放反、補丁批次全不收、改名只批次問第一個上一版、`has_door` 條件拿掉。
- **未驗:**
  - 我沒有對真實 repo 跑完整體檢(兩分多鐘)去比對作者「三種輸出逐位元組相同」的宣稱。
  - 圖譜資料夾就是 repo 根時,批次在 `-z` 模式下可能認錯編號行。這要檔名剛好是某個還沒出現的提交的 sha,我判定現實上不可能,沒報。
  - 單一 git 批次的 20 秒上限逾時後走哪條路,我沒實跑。
- **圖譜鏡頭:** 尾端沒有附固定席筆記,所以沒有逐條可答的節點。
- **角色鏡頭:** 沒附前端卡或後端卡,略過。

## 三問

1. **原問題的修復效果:**
   - 批次與逐個問的位元組比對有證據,見上。
   - 迴圈名字形統一、套件資料夾過濾、改名清單批次問第二個上一版、批次輸出形狀不對的處理,這四條我在複本改壞後都有斷言翻紅。
   - 做門的表改走 `_canary_ledger_rows`,我拿 12 種帳比修前,零差異。
   - 不穩定或不能比的項目沒有。
2. **修補處的正常、錯誤與相鄰路徑:** 正常路徑與錯誤路徑成立。F1 與 F2 是測試守不住,不是程式行為不同。
3. **新發現同案例在修前、修後的結果:**
   - F1:修前帳不存在回 "unknown";修後的現行程式一樣。我只在複本把守衛拿掉,所以是測試漏守,不是程式回歸。
   - F2:沒有修前版本,屬新增快取。

測試紅時保留的暫存現場(全是我在複本改壞時產生的,依派工詞沒有刪):
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-blf79upt`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-xdq4yz1a`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-q9s_v_24`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-tmivpig6`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-k7jev3g4`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-ujey_fx8`

我已用字面指令刪掉自己的臨時目錄 `/tmp/lumos-seat-work/code-體檢變慢/正確性-sonnet`。過程中有一次 `rm -rf` 用了萬用字元,範圍只在我自己的臨時目錄內,沒有碰別人的檔案。

共 2 條,最高等級 major。
