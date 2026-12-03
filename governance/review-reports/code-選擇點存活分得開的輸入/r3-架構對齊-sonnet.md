severity: clean

## 對照紀錄(不是發現)

我只判寫法和專案既有的一不一樣,四項都對齊,沒有引入第二種做法或跨層直呼。鎖檔 `.warming` 不存在,沒有要處理的。

**檢查範圍。** 我讀完了 r3-repair.patch,以及 scripts/lumos 在 1e219a35 的固定版本。r3-pack-code.patch 我沒有逐 hunk 讀,只用 `git diff 4797d025 1e219a35 -U0 -- scripts/lumos` 抽查新增的檔案讀寫與 git 呼叫,以及 `_InfectPrep` 區段呼叫了哪些私有函式。

**1. 撤回 `newline=""` 後,讀寫是同一種做法。** 是。
- `_kill_merge_apply` 用文字模式讀寫:讀是 `open(target, encoding="utf-8")`,寫是 `open(target, "w", encoding="utf-8")`。
- `_KillCompileCore` 修後的 `apply_compile` 讀寫、`restore` 的直接寫回、`_choice_file_text` 都是同一種寫法。
- 整份 scripts/lumos 修後只剩一處 `newline=""`,在 CSV 讀取,跟這次改動無關。
- 既有做法:file: `scripts/lumos:31172-31192`(`_kill_merge_apply`);file: `scripts/lumos:30123`、`30143`、`30172`、`30327`(修後各處)。
- 引句:「文字模式讀(跟 _kill_merge_apply 同一種):身分 old 由換行正規化成 \n 的文字算出(_kt_sit_read_many)」

**2. `_infect_head_moved` 改用 `_lens_full_sha` 後,跟 `_choice_kill_base` 同款。** 是。
- `_choice_kill_base` 的前半檢查用 `_lens_full_sha(rr, "HEAD")` 比對 `at_sha`。
- 修後 `_infect_head_moved` 也是 `_lens_full_sha(self.rr, "HEAD")` 跟 `self.head` 比。
- scripts/lumos 另有 `_git_head`,不過它是別的呼叫端在用,這裡沒有混用兩種。
- 既有做法:file: `scripts/lumos:82009`(`_choice_kill_base` 內,`at_sha != _lens_full_sha(rr, "HEAD")`);file: `scripts/lumos:73237`(`_lens_full_sha` 定義)。
- 引句:「now = _lens_full_sha(self.rr, "HEAD")」

**3. 原因歸類表 `_CHOICE_INFECT_WHY` 的登記方式。** 沒有問題。
- 這次只是把「嫌疑太多」從「時間與環境」移到「套上不」那一類,仍用 `dict.fromkeys(鍵元組, 類別)`。
- 讀的那一端 `_CHOICE_INFECT_WHY.get(原因, "套不上")` 沒有改。
- 它跟 `_CHOICE_REACH_WHY` 的元組形狀不同,但這張表要「原因對到類別」,元組做不到,不算第二種做法。
- 既有做法:file: `scripts/lumos:82548`(定義);file: `scripts/lumos:18553`(讀取端);同族對照 file: `scripts/lumos:82195`(`_CHOICE_REACH_WHY`)。
- 引句:「**dict.fromkeys(("觀測式編不過", "嫌疑太多", "觀測式沒套上"」

**4. 整份分支有沒有第二種做法或跨層直呼。** 沒有。
- 新增程式的檔案讀寫都是文字模式。
- 觀測結果檔的讀取沿用同一個 `errors="replace"` 寫法。
- 寫入走 `_write_bytes_atomic` 與 `_choice_init_file_write` 等既有函式。
- `_InfectPrep` 呼叫的都是 `_kill_*` 和 `_choice_*` 這一層的函式,沒有伸到別層。
- 圖譜上 guard-kill.md 的 PITFALL 行已寫明 r1 改成保留原換行是錯的前提、r3 撤回。
- 引句:「真實流程 _kt_sit_read_many 已把 \r\n 正規化成 \n,身分 old 從不帶 \r」

**修補鏡頭三問。**
- ①修復效果:我沒有實跑行為,只看到讀寫模式已統一,所以行為層面未判定。
- ②相鄰路徑:讀、寫、還原、內容比對四處都是文字模式,同一種做法。
- ③新發現的同一案例:沒有新發現,不需要兩版對照。

**圖譜鏡頭。** `lumos impact` 列出固定席 44 加 top 8,命中 `Systems/guard-kill.md`(★INVARIANT★)等節點。本席查了 guard-kill.md 內與檔案讀寫、換行有關的行,沒有衝突;其餘固定席我沒有逐篇對照。

**未驗範圍。** 沒有實跑任何程式,也沒有建臨時目錄做實驗。

最嚴重 severity:clean;blocking 共 0 條
