severity: clean

## 對照紀錄(不是發現)

我在資源鏡頭下沒有找到需要交的 finding。以下四項是我實際查過、結論為正常的路徑。

**一、換行讀寫已回到跟 `_kill_merge_apply` 一致**
- 做法:`_KillCompileCore.apply_compile`、`restore`、`_choice_file_text` 全改回文字模式讀寫,不帶 `newline=""`。
- 對照:我在 1e219a35 固定版本讀 `_kill_merge_apply`,它也是 `open(target, encoding="utf-8")` 的讀與寫,兩邊一致。
- 還原比對:`restore` 的內容比對與 `apply_compile` 讀原文用同一種讀法,不會誤判不同。
- 不好之處:`restore` 在 git checkout 失敗後直接寫回 `orig[t]`,CRLF 檔會被寫成 LF。但比對仍會通過,而且那棵樹是拋棄式的,所以我拿不出具體失敗場景,不標。

引句:「文字模式讀(跟 _kill_merge_apply 同一種):身分 old 由換行正規化成 \n 的文字算出(_kt_sit_read_many),CRLF 檔照這樣讀才對得上」

**二、修補效果的行為證據(同一案例,修前行為 vs 修後行為)**
- claim:CRLF 檔、多行 old 時,觀測式與合批編譯兩側都套得上,還原後檔案位元組等於原版。
- 命令:在 1e219a35 的 `--shared` clone 跑 `python3.14 scripts/test_lumos.py -k choice_infect`。
- 修後結果:139 passed、0 failed。
- 變異驗證:把 `apply_compile` 讀原文暫時改回 `newline=""`,再跑 `-k choice_infect_crlf_apply`,結果 2 passed、2 failed。
  - 失敗訊息一:`('unobserved', '跟其他觀測重疊', [])`。
  - 失敗訊息二:`ranges` 為 `{}`。
  - 這正是被撤回的那版修補的行為,所以 `t_choice_infect_crlf_apply` 抓得到這個回歸。
  - 變異後我已用 `git checkout -q scripts/lumos` 還原,工作樹無改動。
- 歸因:有證據的修復效果。修前版本沒有另外抽出重跑,「修前行為」是用變異重現的。

**三、結束路徑的樹、暫存檔與程序**
- 原樹對照組紅(`got[0] != 0`)與圍欄全擋下(`units` 空)都在套任何觀測式之前就回傳。
  - 此時樹上沒寫過檔,測試也驗了「只編原樹一次」與「same」。
- 套用之後的每條路徑都由 `_run` 的 `finally: comp.release()` 收,`apply_compile` 自己也有 `finally`。
- 若例外期間 `release()` 丟 `_KillPrepAbort`,`run()` 會接住並記「還原失敗」,不會漏出。
- 樹與暫存資料夾由 `_isolated_worktree` 的 `finally` 一律收掉(`worktree remove`、`rmtree parent`、`prune`)。
- `_infect_guard` 在訊號時由 `prep.on_signal` 收帶標記的程序群組。
- 邊角:`restore` 在多檔還原時,某一檔丟 `_KillPrepAbort` 後其餘檔不再還原。這是修前就有的寫法,且該樹隨即被丟棄,不構成失敗場景。

**四、HEAD 讀法**
- `_infect_head_moved` 改用 `_lens_full_sha(self.rr, "HEAD")`,失敗回 `None`,再被 `not now or now != str(self.head)` 當成「已變」,這個走向符合預期。
- 同函式在 repo 內有十餘處呼叫,寫法一致。

引句:「還原(照逐支那段:等新的一秒 → git checkout → 讀回修改時間)並比對內容等於原版;git 還原後對不上就直接寫回原文再比一次,還不對丟 _KillPrepAbort。」

## 回答三問
1. **原問題的修復效果**:有行為證據,見對照紀錄二。
2. **修補處的正常、錯誤與相鄰路徑是否仍成立**:成立。本席做了 `choice_infect` 子集 139 條全綠。資源路徑也已逐條讀碼確認(對照紀錄三)。
3. **新發現的同一案例修前修後**:本席沒有新發現。

## 未驗範圍
- 沒有跑 d9f43b1f 的修前版本。
- 沒有做 git checkout 失敗後直接寫回路徑的實跑。
- 沒有跑不帶 `-k` 的全套測試。
- 沒有檢查程序群組在真實訊號下的收尾,只讀了碼。
- 暫存目錄已用派工詞給的那一整行指令刪除。

最嚴重 severity:clean;blocking 共 0 條
