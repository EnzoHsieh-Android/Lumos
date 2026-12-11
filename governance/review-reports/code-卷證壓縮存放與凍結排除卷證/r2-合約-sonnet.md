severity: minor

## 總評
我讀完了修補差異(程式 680 行、測試、計劃、筆記、技能文件),也在臨時複本上逐道改壞程式,看測試會不會紅。沒找到會做出錯的行為、破壞合約或損壞資料的問題,只有三條措辭或舊名稱的小問題。

## 已驗主張
- 在 repo 實跑 `-k evidence_xz`,165 項全過。另外跑了 `-k gov_stats`(116 項)和 `-k loop_next`(153 項),也都全過。
- 計劃、系統筆記裡的 `[test:]` 方法名,逐一核對過,全都存在於 `scripts/test_lumos.py`。`lumos lint` 對計劃筆記是 0 問題。
- 技能文件與程式的凍結指令一致。`SKILL.md` 與 `reference.md` 的凍結行,和 `_EVIDENCE_FREEZE_DIFF_CMD` 逐字相同:`git -c core.quotePath=false diff <merge-base>..HEAD -U10 -- ':/' ':(top,exclude)governance/review-reports/'`。把常數的 `-U10` 改成 `-U5`,`t_code_loop_freeze_cmd_excludes_evidence_dir` 會翻紅。
- 技能文件〈舊輪快照怎麼壓〉的 ①到⑥,順序跟程式的拒絕條件對得上。
  - 最新一輪的快照,程式會拒壓,文件也寫「開出下一輪之後才壓」。
  - 判定輪就是要壓的那一輪,程式會要求先重凍,文件的第 ② 步就是 `loop replay --freeze --spec … --repo … --note`。
  - 壓完用 `git add -- <p> <p>.xz` 暫存,凍結取的是已提交的 `.xz` blob,這點跟 `_replay_git_blob` 一致。
  - 這條流程由 S19 的測試照做了一遍,我沒另外手動重現。
- 錯誤訊息教的指令能照貼。`canary record` 大檔提醒的 `lumos loop evidence-xz <路徑>` 和〈收尾順序〉旁的〈舊輪快照怎麼壓〉都存在。「判定輪引用它」的拒絕訊息所指的節名也存在。
- 改壞程式後,測試都會紅:

| 改壞的地方 | 結果 |
|---|---|
| `LOOP_NOT_CLOSE_EVENTS` 拿掉 evidence-xz | 紅 |
| `gov --stats` 的過濾拿掉 | 紅 |
| `_replay_blob_is_xz` 恆回 False | 紅 |
| `loop next` 的 `exists` 不認 `.xz` | 紅 |
| 資安席與引句檢查的提示各自恆不印 | 紅(由 `t_evidence_xz_loop_replay_archived_verdict_hint` 抓到,見下方 C1) |
| rows 解析不攔 RecursionError | 紅 |
| 進度提示(壓縮中)拿掉 | 紅 |
| rc1 訊息前綴換回「擋下:」 | 8 項紅 |
| `_evidence_xz_sibling` 改用 `os.path.exists` | 紅 |
| 壓縮片段不釋放 | 紅 |
| 解壓不檢查尾端多餘資料 | 紅 |
| 失敗時連旁邊既有的 `.xz` 也刪 | 紅 |
| 壓縮時原檔整份留在記憶體 | 紅 |
| 指紋版解壓改成累積整份 | 紅 |

- 資源與記憶體、配對案例的 preserve 項:`lumos pitfalls --diff` 的 `pitfalls-builtin` 只有一條「檔案 handle 有沒有 with/確定 close」,命中的是 `_evidence_xz_fsync` 附近的 `os.open`。那裡是 `try/finally: os.close`,判誤報。其餘 4324 條是 `lint:ruff` 的既有風格噪音。

## 發現

### C1 資安席提示的測試把「提示有印」和「提示不該印」分開守
引句:「if any(_evidence_xz_compressed_hint(prov_path, sp) for sp in junread):」
severity: minor
blocking: 否

- 我把資安席與引句檢查這兩處提示各自改成恆不印,`-k hint_only_when_compressed` 仍是 2 項全過。
- 這支只守「沒壓縮時不印」,守不住「該印時有印」。
- 「該印時有印」靠 `t_evidence_xz_loop_replay_archived_verdict_hint` 抓到(兩處各 1 項紅)。所以沒有漏洞,只是測試名稱跟實際守的方向不對應,三個月後接手的人會以為它守了兩個方向。
- 歸因:未判定。修前沒有這個提示,也沒有這支測試,兩版沒有可比的行為。

### C2 筆記還把兩道上限寫在 `_evidence_xz_decompress` 名下
引句:「WHY:共用解壓 _evidence_xz_decompress 有兩道上限:輸出超過 512 MiB 立刻丟掉已累積的、解碼器記憶體 64 MiB 由 lzma 自己拒絕」
severity: minor
blocking: 否

- 本輪修補把判法全搬到 `_evidence_xz_stream`,`_evidence_xz_decompress` 現在只剩一行轉呼叫。
- 這條 WHY 在 `docs/lumos-toolchain-knowledge/Systems/loop-convergence-recording.md:66`,仍把上限記在舊名上。
- 計劃第 91 行的 REVISIT 也以 `when-symbol:scripts/lumos::_evidence_xz_decompress` 為觸發。之後有人改 `_evidence_xz_stream` 的判法,不會被點名要回頭對〈回退〉腳本。
- 歸因:有證據的修復回歸。修前 `_evidence_xz_decompress` 本體就是判法,修後搬走。查證:`git -C <repo> show bb3fa69b8:scripts/lumos | grep -n "def _evidence_xz_"` 只有 `_evidence_xz_decompress`;現行版本多了 `_evidence_xz_stream`。

### C3 計劃與筆記的凍結指令寫法與實際指令不完全相同
引句:「`git diff <merge-base>..HEAD -- ':/' ':(top,exclude)governance/review-reports/'`」
severity: minor
blocking: 否

- 這是 `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md` 新修補那條 WHY 裡的寫法,沒有 `-c core.quotePath=false`,也沒有 `-U10`。
- 技能文件與 `_EVIDENCE_FREEZE_DIFF_CMD` 帶了這兩個旗標。
- 筆記與計劃寫的是簡化形,同一條 WHY 又說「手冊引用不了常數,由測試斷言」。逐字照抄筆記的人會得到旗標不同的指令。
- 沒有造成錯誤,因為不帶 `-U10` 產出的快照只是上下文行數不同,也只影響人讀。
- 歸因:有證據的原有漏查。這條寫法在修前就是簡化形,本輪修補只是又引用了它。

## 同一問題在修前與修後的結果
- C1:修前沒有該提示和測試;修後 `hint_only_when_compressed` 只守反向(2 項過),`archived_verdict_hint` 守正向(各 1 項紅)。
- C2:修前判法在 `_evidence_xz_decompress`;修後搬到 `_evidence_xz_stream`,筆記與 REVISIT 沒跟上。
- C3:修前修後都是簡化形。

## 回答三問
1. **原問題的修復效果有何行為證據?**
   - G1 事件歸類:改壞 `LOOP_NOT_CLOSE_EVENTS` 或 `gov --stats` 的過濾,測試會紅。
   - G2 `loop next` 認 `.xz`:改壞 `exists`,測試紅。
   - G3 提示與訊息前綴:提示與 blob 提示改壞都紅,前綴換回「擋下:」有 8 項紅。
   - G4 單一來源:`_evidence_xz_sibling` 改用 `os.path.exists` 會翻紅;rows 解析不攔 RecursionError 也會翻紅。
   - G5 記憶體與進度提示:原檔整份留著、指紋版改成累積整份、壓縮片段不釋放、進度提示拿掉,測試各自紅。
   - G6 既有 `.xz` 在失敗時不刪:改壞後測試紅。
   - 修前的行為,我只讀了差異,沒有另外檢出修前版本重跑,所以修前與修後的對比標「未判定」。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
   - 壓縮指令的收與拒、離開碼、多檔總離開碼、讀側原檔優先與 `.xz` 後援,`-k evidence_xz` 全過。
   - `_replay_git_blob`、`loop next`、`gov --stats` 是相鄰路徑,對應測試全過。
3. **新發現的同一案例修前修後各是什麼?** 見上面三條,都只是文件或測試措辭層級的問題。

## 未驗範圍
- 沒有跑 `-k loop_replay` 這一整族,只跑了 `evidence_xz` 底下的回放測試。
- 沒有實測 200 MiB 的記憶體數字(plan 依據來源表的 153.1 MiB、488 MiB),那是編排者量的,我只看了做法合理。
- 沒有另外手動重現〈舊輪快照怎麼壓〉的完整六步,只用 S19 測試代驗。
- 沒有讀第 1 輪的席報告、收貨紀錄與修正紀錄。

## 清理
我的臨時目錄(`/tmp/lumos-seat-work/code-卷證壓縮存放與凍結排除卷證/合約-sonnet`)已用字面絕對路徑刪掉。

最高等級:minor
