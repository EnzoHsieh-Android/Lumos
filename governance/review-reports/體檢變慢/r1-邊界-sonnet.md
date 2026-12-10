severity: minor

整體:我照極端輸入逐項造過,實作大致站得住。批次差異跟逐個問的位元組都一樣,退回路徑也對。只有計劃文字的精度問題。計劃的 `lands_in`、三個節點(規格閘、check-n-recomputable、筆記內容閘)以及前面附的測試執行器、每支檔有家、bound-tests-gate,我只對照了參考資料,沒有逐篇讀。

**我實際造過的輸入**(`_notelines_prefetch` 批次結果,對上 `_ns_git` 逐個問,都是 0 筆不一致):
- 合併提交加改名加側分支,vault 路徑分別給 `notes`、`.`、空字串。空字串時 `--` 後面是空路徑,git 失敗,批次回 None,照舊逐個問。
- 檔名含換行、中文改名加修改、二進位檔、CRLF、結尾沒換行、補丁內容有 `+++ b/` 與 `diff --git` 開頭的行、空提交。
- sha256 物件格式的 repo:因為 40 字元檢查整批不收,退回逐個問,結果一致。
- 第一個提交(沒有上一版):`len(c) > k` 把它排除,走逐個問。
- 三個以上上一版:第三個以後的上一版逐個問。
- 另跑了 `t_doctor_scans_do_not_grow_with_note_count`(14 passed, 0 failed)與 `t_notelines_range_batches_git_calls`(8 passed, 0 failed)。兩支都沒紅,所以沒有 `gctl-run-*` 現場要回報。

**逐節結果:**
- 範圍 2(重算標記的檔案清單)、範圍 3(名字集合)、範圍 4(查門的表):已讀,無 finding。我對照了原本的函式與新寫的,判定語意相同。
  - 範圍 4:`_door_map` 只讓帶風險或門的留痕覆蓋,跟原本「沒帶就保留上一筆」一致。
  - 範圍 3:`findall` 版跟原正則在名字是單一識別字時等價,同名同時頂格與縮排定義時集合結果也一樣。
- 〈基準〉〈名詞〉〈不做〉〈回退〉〈依據來源〉:已讀,無 finding。〈要人裁〉「第 3 項」指得到第三條。
- 預期值表與條款 S1 到 S7:每條的測試名、scope 編號都核對得到,實測數字我不能逐條重現。
- 圖譜節點逐條判:bound-tests-gate 的 INVARIANT 管的是 code-loop check 跑綁定測試,本計劃沒動那段;另兩支體檢測試原樣保留。判「不影響」。其餘兩篇的連結沒有宣稱行為,我也判「不影響」。

**b1**
severity: minor
blocking: 否(實作沒有做錯,但條款字面照做不到,有人信了這句就不會再查合併提交的 git 次數)
引句:「問 git 的次數應不隨提交數增加,而且批次拿到的每一段應跟逐個問的位元組一樣」
這句話對含合併提交的歷史不成立。`_notelines_range_added` 裡每個合併提交仍各自跑一次 `--name-only` 的 diff 和一次 `_nodehome_cat_blobs`,第三個以後的上一版也逐個問改名。
我造了 3 個與 9 個合併的歷史,數整段 `subprocess.run` 次數:3 個合併 11 次、9 個合併 23 次,每個合併多 2 次。
這個 repo 最近 200 個提交裡有 40 個合併(`git rev-list --parents -n 200 HEAD`)。測試的 `linear()` 只造線性歷史,所以不會抓到。
file: `scripts/lumos:55750` 合併分支(`len(parents) <= 1` 之後的 `names = _ns_git(... "--name-only" ...)` 與 `_nodehome_cat_blobs`)沒有被批次涵蓋。
file: `scripts/test_lumos.py` 的 `t_notelines_range_batches_git_calls`:S5 的 `linear(n)` 沒有合併提交。
條款應寫成「改名清單與單一上一版的差異」不隨提交數增加,並註明合併提交仍逐個處理。

**b2**
severity: minor
blocking: 否(措辭精度,不影響實作行為)
引句:「每修一段比一次,四次都逐位元組相同(`cmp`)」
這份計劃的〈範圍〉列了五段要改(範圍 1 到 5),〈基準〉也寫「五段」,〈驗證〉卻寫四次比對。到底少比哪一段、還是「四次」是筆誤,從文字看不出來。

**b3**
severity: minor
blocking: 否(措辭精度)
引句:「判「寫錯」或「設定認不到」掃測試原文的次數應不隨名字個數增加」
條款沒帶條件,但〈範圍〉3 明寫帶點號或空白的名字照舊逐名用正則掃。
`_hay_has_def` 對 `Class.method` 這類名字(C# 平台綁定名就是這形狀)仍逐名掃整份原文。S3 的測試只用單一識別字,所以這條路沒有守衛。
條款應加上「單一識別字的名字」這個前提。

沒有 blocker 或 major。

臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/體檢變慢/邊界-sonnet`)。

最嚴重的是 b1,屬 minor,blocking 共 0 條。
