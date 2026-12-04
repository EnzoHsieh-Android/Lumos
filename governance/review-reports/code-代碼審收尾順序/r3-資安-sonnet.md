severity: clean

資安席 r3 結論:這份 diff 沒有找到可利用的洞。程式、掛鉤、測試和手冊都逐行讀過,卷證與帳本只掃檔名與關鍵字。

**鎖檔**:`/Users/enzo/.cache/lumos/dispatch-lens/7be882f6…json.warming` 不存在,沒有鎖要處理,也沒有刪任何東西。

## 逐類結果

**① 提示注入:已看,無。**
- 新增的輸出(掛鉤的簽出提醒、`_finish_order_hint`、reread-prepare 印的「報告存到」路徑、`carried_from` 的錯誤訊息)只印 ref 名、sha、固定句,或已過 `_esc_clean` 的值。
- 簽出提醒印的 ref 名,在這個單人威脅模型下是作者本人可控的字串,不構成新入口,不列 finding。
- 前兩輪席報告與收貨紀錄只當資料掃,沒有發現指令式注入。

**② 讀寫與執行越界:已看,無。**
- 新傳給 `code-loop check` 的 `--push-old` 只來自 git 的 stdin。它先過 `git cat-file -e`,在 lumos 端再過 `_lens_full_sha`(用 `--end-of-options`),全程都是陣列傳參,沒有 `eval`,也沒有 shell 插值。
- `_cl_next` 只是顯示字串,不會被執行。
- `reread-record` 預設讀「項目檔同資料夾的 `-report.md`」,只讀、不寫。報告開頭四行要和項目檔的材料指紋對得上才算對照,舊報告對不上時 `prov_ok` 為 false,不會誤放行。
- 測試新增部分(約 1000 行)我用 grep 掃過,沒有 `shell=True`、網路、憑證或寫到 repo 外的地方。
- `.lumos/lint-waivers.json` 新增的放行全是 RUF001、RUF002、C901,不涉資安。
- 沒有新密鑰或信箱。

**③ 非刻意、一步繞過的守衛:已走過,無。**
- **一般增量推送改問 `push-range`:** 起點在新舊值都找得到時,走 `_push_pick_base`,結果是舊值或分岔點。分岔點的 `git diff` 是 `base..tip`,仍包含這條分支自己的所有改動,只排除主線帶進來的。所以改動會變寬或持平,不會讓這條分支自己的改動被放過。
- **「頂端已在主線上,沒有新東西」:**
  - 只有頂端是某個主線候選的祖先才成立,此時確實沒有新內容。
  - 推 main 本身時,`_push_mainlines` 會跳過「就是這次被推的那條」。
  - 遠端名與 upstream 不一致時,不會讓未審提交被判成已在主線上。
- **force-push 後舊值找不到:** `pp_block_range_for` 提早 return,維持 `pp_range_for` 的空樹範圍,沒有退成只查最後一個提交。
- **新分支首推與標籤:** 照舊。
- **一次推多個 ref:** `_po` 每個迴圈都重設為空陣列。
- **bash 3.2:** 沒有 `set -e`,`bash -n` 通過,空陣列的 `${_po+…}` 用法與既有寫法一致。
- **`--push-old` 的合併側比對:**
  - 第一個母必須等於遠端舊值。
  - 還要符合第一個母是第二個母的祖先、只差簿記檔,且紀錄包含第一個母。
  - 舊值本機找不到或全零時照舊走原範圍。force-push 讓舊值不是祖先時是不認(多擋),不會變鬆。
  - 我試著用「第一個母放另一條分支遠端舊值」的合併提交繞,但祖先與只差簿記檔兩道條件擋得住。
- **`carried_from` 讓沒人盲判過的材料拿別分支的票:**
  - 段身分 `seg_id` 是 `sha256(檔名, 段原文, 列, 重複序)`,材料不同就是不同段。
  - `_kt_bj_read` 的 fallback 只在目標分支「整段沒有任何票」時才取,而且只跟一層,第一盲判與仲裁一起取,不和目標分支的票混。
  - 寫入時 `_disp_carried_from_apply` 要求來源分支在治理帳有表態紀錄。
  - 手改樣板塞假來源屬刻意偽造,不在範圍內。
- **本機 `code-loop check`/`pass` 的新預設起點:** 會把本機 main/master 當主線,所以本機沒推的提交可能不被本機檢查算進去。這只影響本機的提醒與 `pass` 前的機檢,推送前掛鉤不傳 `extra_mainlines`,擋推送的範圍不受影響。這點是「已看,無」,不列 finding。

## 三問回答

- **①原問題的修復效果:** 修補是 `8ba1065..f346504`,範圍 1 的 F1,也就是合過主線後合併提交比不到第一個母。行為證據:`t_codeloop_check_push_old_merge_side` 通過(3 passed,0 failed),它走 `--push-old` 認合進來那一側的路徑。修前一側的實跑我沒做,所以只能說修後行為成立,「修前確實紅」未判定。
- **②修補處的正常、錯誤與相鄰呼叫路徑:**
  - 不傳 `--push-old`(舊版 lumos、新分支首推)時照原範圍,與修補前一致。
  - 傳了但本機解不出時照原範圍。
  - 在 `merge_range` 的 5 個使用點,審查、表態、留痕過時這三條路都已一致換用。
  - `cmd_code_loop`、`main()` 與 `_codeloop_guard_verdict` 的參數接線我看過了。
- **③新發現的同一案例修前/修後:** 沒有新 finding,不適用。

## 看過的檔

- `scripts/hooks/pre-push`:整份 diff。
- `scripts/lumos`:整份 diff 與周邊函式,包含 `_push_range_start`、`_push_pick_base`、`_push_mainlines`、`cmd_push_range`、`_codeloop_merge_side*`、`_codeloop_review_block`、`_kt_bj_read`、`_dispositions_template`、`cmd_note_audit_reread_record`。
- `scripts/test_lumos.py`:grep 掃過,並跑了 `-k codeloop_check_push_old`。
- 已讀的 patch:`r3-repair-review.patch`、`r3-repair-binding.json`、`.lumos/lint-waivers.json`。
- 只掃檔名與關鍵字,未逐行讀:
  - 筆記:Systems 與 Issues 與 Projects 下的 `bound-tests-gate`、`pitfalls-code-loop`、`存量漂移守衛`、`代碼審修正關卡`、`棧別提問表態閘`、`每輪修補差異派工`、`派工鏡頭`、`筆記內容審`、`代碼審收尾順序_計劃`、Verification 與 Issues 各篇。
  - 手冊:`skills/lumos-code-loop/SKILL.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md`。
  - 卷證:`governance/replay/.../verdict.json`、`governance/review-reports/**` 與 `reread-verdicts/*`,以及三份 jsonl 帳本。

總結:整份最高等級同檔首那一行(clean)
