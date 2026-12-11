severity: clean

我逐句核對了這輪改過的文件句子,也在自己的臨時複本上把程式改壞,看新測試會不會紅。沒有發現任何會讓人做錯事或讓測試誤判的地方。複本是 `git clone --shared` 到我自己的臨時目錄、檢出修後版本 e2d248934,已用字面絕對路徑刪掉。被審 repo 沒有動過。

## 逐句核對

- **回頭條件改指 `_evidence_xz_stream`**:計劃筆記的 REVISIT 行寫 `[when-symbol:scripts/lumos::_evidence_xz_stream]`,程式裡該函式存在(`scripts/lumos:41700`)。
- **兩道上限放哪裡**:`_evidence_xz_decompress` 與 `_evidence_xz_sha256` 兩個出口都只叫那支核心,跟筆記寫的一致。docs 與 skills 裡沒有殘留說上限在 `_evidence_xz_decompress` 的舊句。
- **凍結指令跟常數逐字相同**:`scripts/lumos:41695` 的 `_EVIDENCE_FREEZE_DIFF_CMD` 與 `skills/lumos-code-loop/SKILL.md:44`、`skills/lumos-code-loop/reference.md:608`、`Systems/pitfalls-code-loop.md:132` 的指令逐字相同。`reference.md:48` 的 /tmp 工作副本指令刻意用簡化形,不在測試比對範圍,沒有矛盾。
- **`loop next` 查材料的描述**:筆記寫「讀得出來且指紋等於帳上快照指紋才講已壓縮存放;帳上沒記指紋只講旁邊有 `.xz`;讀不出來或不符判不在」。程式裡 `xz` 四種狀態(ok、unverified、unreadable、mismatch)和 `exists` 的判法與這句完全對得上,JSON 與文字輸出的措辭也一致。
- **新 REVISIT 行**:`REVISIT:2027-06-30` 那行格式合法,`lumos lint` 對計劃、`loop-convergence-recording`、`pitfalls-code-loop` 三篇都是 0 問題。行裡「讀側解開後整份解碼成文字再切行、峰值約 4.5 倍」這個數字是引用 r2 資源席的實量,我沒有重量。它只是回頭條件的說明,不影響行為。

## 改壞測試(在臨時複本上)

跑 `-k` 子集,修後版本五支相關測試全綠:`t_evidence_xz_loop_next_broken_xz_not_compressed`(8 條)、`t_evidence_xz_blob_is_xz_timeout`(4 條)、`t_code_loop_freeze_cmd_excludes_evidence_dir`(13 條)、`t_evidence_xz_loop_replay_archived_verdict_hint`(5 條)、`t_evidence_xz_cmd_progress_hint`(5 條)。

每次只改一處、清了 `__pycache__`、改完還原。以下 8 種改壞全部讓對應測試翻紅:

| 改壞方式 | 紅的斷言 |
|---|---|
| 指紋不符也標 ok | ④ |
| 拿掉讀檔頭的逾時 | blob 測試 ①(卡了 15 秒才回) |
| 拿掉 kill 與 wait | blob 測試 ①② |
| 帳上有兩種指紋時隨便挑一個比 | ⑦ |
| 拿掉「同一路徑」的帳列篩選 | ①④ |
| 把 Systems 筆記的凍結指令改成簡化形 | S13 |
| 沒記指紋也標 ok | ⑥⑦ |
| 把 unreadable 的訊息清空 | ② |

## 回答三問

1. **原問題的修復效果**:
   - `.xz` 是 0 位元組、同名資料夾、內容與帳上指紋不符,三種情形都不再被講成「已壓縮存放」。這是 ②③④ 實跑出來的行為。
   - 回放讀 blob 檔頭在 git 卡住時會逾時,逾時、讀夠、讀到檔尾三條路徑子程序都被砍掉收掉(`t_evidence_xz_blob_is_xz_timeout` ①②③,pid 檢查確認不留)。
2. **相鄰路徑**:`.xz` 解得開但帳上沒記指紋,以及同一份快照記了兩種指紋,都落在「沒驗內容」那一格,不會被誤判成已驗(⑥⑦)。原檔在時只讀原檔。`_replay_blob_is_xz` 的 OSError 與 ValueError 都當不是,只影響訊息措辭。
3. **新案例的修前修後差異**:我只看了修後的行為與改壞後的紅綠,沒有另外跑修前版本。這輪沒有新增缺陷,所以沒有要歸因的項目。

未驗範圍:沒跑不帶 `-k` 的全套,沒重量 100 MiB 的 0.42 秒與 4.5 倍峰值那兩個數字,也沒讀前兩輪的席報告。

最高等級:clean
