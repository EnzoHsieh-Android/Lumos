severity: minor

鎖檔 `…2dac2039.json.warming` 不存在，沒有要處理的鎖。實驗都在派工詞給的臨時目錄做，沒動 repo，結束後已跑那一整行刪除指令。

## 先說結論

- 這輪四支測試（`t_choice_infect_crlf_apply` 重寫版、`t_choice_infect_too_many_suspects`、`t_choice_infect_control_red`、`t_choice_infect_target_fence`）用的是真實管線形狀的輸入，判準獨立，也都抓得到各自守的行為。
- 我找不到「改壞、測試照綠」且被保護行為是必要行為的 major。
- 我只找到 4 條 minor，都是覆蓋或文件精度問題。
- 基準：在 1e219a35 的乾淨副本跑 `-k choice_infect`，139 條全過。

## 修補鏡頭三問

1. **原問題修好了嗎？** 修好了，有兩版對照證據：
   - claim：CRLF 檔上的多行 `old` 要套得上。
   - input：新版 `t_choice_infect_crlf_apply`，`old` 由 `_choice_pick_iter` 對換行正規化成 `\n` 的文字取壞法，檔案寫成 CRLF。
   - expected：觀測式套得上，還原後位元組不變。
   - before（`git show d9f43b1f…:scripts/lumos`）：兩條紅，觀測項被記成「跟其他觀測重疊」，合批編譯的 `ranges` 是空。
   - after（1e219a35）：全綠。
   - 歸因：有證據的修復效果。
2. **相鄰路徑是否仍成立？** 大致成立：
   - 把 `_choice_file_text` 改回 `newline=""`，兩條位元組還原斷言翻紅。
   - 只把讀檔改回 `newline=""`，兩條翻紅。
   - 只把寫檔改回 `newline=""` 仍全綠。這是等價改動：寫的是已正規化的 `\n` 文字，還原靠 `git checkout`。
   - 只剩 T1 那個窄角落不成立。
3. **新發現的同一案例，修前修後各是什麼？** 見 T1。

## T1 PITFALL 說「身分 old 從不帶 `\r`」，lone `\r` 的檔案不成立
severity: minor
blocking: 否

- file: `scripts/lumos:43424`。`_kt_sit_read_many` 只做 `.replace("\r\n", "\n")`，單獨的 `\r`（舊 Mac 換行或混合換行）會留在身分 `old` 裡。
- file: `scripts/lumos:30121`（改後）。`_KillCompileCore` 用文字模式讀檔，Python 通用換行會把單獨的 `\r` 也轉成 `\n`，帶 `\r` 的多行 `old` 於是對不上。
- 重現：
  - input：`raw = b"val x = 1\rif (a > b) go()\rval y = 2\n"`。
  - 管線文字（照 `_kt_sit_read_many` 的算法）：`old in pipeline = True`。
  - 修後讀法（`open(..., encoding="utf-8").read()`）：`old in txt = False`，文字變成 `'val x = 1\nif (a > b) go()\nval y = 2\n'`。
  - 修前（`newline=""`）的讀法會對得上。
- 歸因：有證據的修復回歸，只限這個窄輸入。我只驗了兩種讀法的差別，沒有拿修前修後整條管線端到端跑，所以端到端算未判定。
- `_kill_merge_apply` 本來就是文字模式，行為一致。這可以當設計取捨，但筆記不該說「從不」。
- 建議：把筆記改成「`\r\n` 一律正規化；lone `\r` 屬已知不支援」，或補一條 lone `\r` 的測試。
- 引句：「真實流程 _kt_sit_read_many 已把 \r\n 正規化成 \n,身分 old 從不帶 \r」

## T2 S15 的新增表列沒有綁到測試
severity: minor
blocking: 否

- 計劃預期值表新增三列：CRLF 多行、原樹對照組紅、圍欄擋下。
- 三列都有對應測試真的斷言到，我用變異確認過：
  - 拿掉對照組紅的 early return，`control_red` 翻紅。
  - 拿掉圍欄，`target_fence` 翻紅（原因變成「跟其他觀測重疊」）。
  - `crlf_apply` 見上。
- 但驗收條款 S15 的句子沒寫這三件事，`[test:]` 也只綁 `t_choice_infect_instrument_check`。
- `lumos spec-trace` 結果是「[S15] 綁了 ← t_choice_infect_instrument_check」。
- `t_choice_infect_crlf_apply` 只出現在 `guard-kill.md` 的 PITFALL。`control_red`、`target_fence`、`too_many_suspects` 在 docs 與 `scripts/lumos` 都找不到引用。
- 這樣表列與條款脫鉤，之後有人刪了這幾支測試，spec-trace 不會紅。
- 建議：S15 條款補上三件事的句子，並加綁 `[test:t_choice_infect_crlf_apply]`、`[test:t_choice_infect_control_red]`、`[test:t_choice_infect_target_fence]`。
- 引句：「| S15 | 原樹對照組編譯紅 | 全組 `unobserved`,平台組沒進準備;不套觀測式 | 〈用詞〉寫檔、編譯與還原 |」

## T3 圍欄測試只守「逃出工作樹」，沒守「落在 `.git` 底下」
severity: minor
blocking: 否

- 計劃寫圍欄擋「逃出工作樹或落在 `.git` 底下」，`t_choice_infect_target_fence` 只造 `../outside/Vm.kt`。
- 變異：把 `_InfectPrep._run` 的 `_kill_target(...)` 換成只判逃逸的 `realpath` + `startswith`。結果 `t_choice_infect_target_fence` 照綠（1 passed, 0 failed）。
- 共用函式本身有 `t_kill_target_git_shared` 守，但「觀測這條路有接 `_kill_target`」的 `.git` 側沒有測試。
- 另外，測試用的外部檔案不存在。圍欄拿掉時它只是記錯原因，不會真的寫到外面。這個測試證明了「被擋」，沒證明「沒寫出去」。
- 建議：加一個 `file=".git/config"` 的觀測項，並讓外部檔真的存在、斷言內容不變。
- 引句：「判準來源:計劃〈用詞〉寫檔、編譯與還原(寫檔圍欄擋下記觀測式沒套上)。翻紅釘:圍欄擋下的照套 → 逃出工作樹那項有結果而紅。」

## T4 `_infect_head_moved` 的「讀不到也算變了」沒有測試
severity: minor
blocking: 否

- 修補改用 `_lens_full_sha(self.rr, "HEAD")`，函式註解寫「讀不到也算變了」。
- 變異：把 `return not now or now != str(self.head)` 改成 `return bool(now) and now != str(self.head)`。`t_choice_infect_halt` 的 7 條全綠。
- 「HEAD 已變」只有「有新提交」那條有斷言，讀不到 HEAD 的分支沒有。計劃條款 S9 也沒寫這一支。
- 它也屬於 `_lens_full_sha` 這次修補的新增行為。
- 建議：用 `_lens_full_sha` 回 `None` 的情境補一條斷言。
- 另一個小點：`t_choice_infect_too_many_suspects` 的新斷言只比對常數表 `_CHOICE_INFECT_WHY`，沒測 `gov --stats` 的實際分類消費端（`scripts/lumos:18553`）。把分類搬回「時間與環境」確實會紅（我驗了），所以只是覆蓋可以更完整。
- 引句：「`_lens_full_sha(rr, "HEAD")` 跟 self.head 比,同 `_choice_kill_base` 讀 HEAD 的寫法;choice-kill 的被讀版本是完整提交編號;」

## T5 guard-kill 改寫後的 CRLF PITFALL 寫成了過程紀錄
severity: minor
blocking: 否

- 格式符合前綴表：`[出處:]`、`[根因:]`、`[test:]` 都有。
- 但症狀句「r1 曾把…誤判成…」是審查過程紀錄，語句也不通順。`[根因:]` 寫的是「r1 用沒經過正規化的文字重現」，那是審查席重現的錯誤，不是程式的根因。
- 根目錄 CLAUDE.md 寫「過程紀錄(哪天做了什麼、第幾輪折了什麼)不寫進筆記，留在 git 與審查卷證」。
- 對下一個讀者有用的內容是：讀寫目標檔時若保留原換行，多行 `old`（以 `\n` 相接）會對不上；根因是 `_kt_sit_read_many` 已把 `\r\n` 正規化。
- 建議：症狀改成現況描述，`[根因:]` 改寫 `_kt_sit_read_many` 的正規化，輪次放在 `[出處:]` 即可。
- 引句：「PITFALL:r1 曾把 CRLF 檔的觀測項被記成跟其他觀測重疊誤判成「讀檔換行轉換吃掉身分 old 的 \r」」

## 對照紀錄（已驗、未驗）

已驗主張：
- `t_choice_infect_crlf_apply` 的前置斷言證明現場成立：`old` 是多行且不帶 `\r`。
- `t_choice_infect_control_red` 與 `t_choice_infect_target_fence` 在修前版本也綠。它們是補覆蓋的特徵測試，不是回歸釘。
- guard-kill 與計劃把「嫌疑太多」歸「套不上」，跟程式的 `_CHOICE_INFECT_WHY` 一致。
- 計劃 §115 的「時間與環境」清單也已不含「嫌疑太多」。

未驗：
- 其餘六席的鏡頭。
- 真實 Gradle 與 Kotlin 編譯。
- git checkout 失敗後 fallback 寫回時，CRLF 檔位元組會不會被改成 LF。我只靠讀碼推論，沒實跑。

## 固定席（LUMOS-IMPACT 範圍）必答

- 以 `lumos impact --diff 4797d025…..1e219a35…` 實跑：3 檔，固定席 44 加 top 8。
- 與本席有關的有：`Systems/guard-kill`（INVARIANT：rc 優先序、`--json` 純度）、`Systems/測試假綠形態`（INVARIANT：還原翻紅釘須配前置斷言）、`Systems/bound-tests-gate`、`Systems/test-quality-handbook`、`Systems/測試執行器`。
- 結果：
  - guard-kill 的兩條 INVARIANT 這輪沒碰，觀測呼叫走 `prep_only`、`source` 不寫殺傷力帳，由 `t_choice_infect_guard_call` 守。
  - 測試假綠形態：`crlf_apply` 有前置斷言，只缺「檔案真的是 CRLF 位元組」那一句，我認為不需要補。
  - 其餘固定席都是家的連帶，沒有矛盾。
- 尾端沒有「這次新增的殘留」段，所以沒有逐條的兩問。

最嚴重 severity:minor;blocking 共 0 條
