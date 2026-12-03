severity: minor

鎖檔 `…601fb262….json.warming` 不存在,所以沒有鎖要處理,我照派工詞直接審。

兩版都是從 `git archive` 解開的獨立樹(修前 d9f43b1f、修後 3f823069),放在臨時目錄,已用指定那一行指令刪除。

## B1 換行還原成文字模式後,只有 `\r` 的檔從「套得上」變成「套不上」
severity: minor
blocking: 否
歸因:有證據的修復回歸。修前能套上,修後套不上。
file: `scripts/lumos` 的 `_KillCompileCore.apply_compile`
- 失敗場景:目標檔的換行是單獨的 `\r`(舊 Mac 風格),身分 `old` 由 `_kt_sit_read_many` 對正規化後文字產生,只換 `\r\n`,所以 `old` 仍帶 `\r`。
- 修後改成文字模式讀檔,Python 會把單獨的 `\r` 也轉成 `\n`,`_count_overlapping(src, old)` 不是 1,`old` 就套不上。
- 感染觀測因此記成 `unobserved`(跟其他觀測重疊)。這個原因字串不符實情,因為真正原因是 `old` 對不上檔案文字。
- 合批編譯那側則把壞法放進 `later`,交給測試階段逐支跑,不會出錯。
- 重現:用 `_choice_pick_iter` 對正規化後文字取身分,原檔寫成 `\r` 換行,單行與多行各一份。

| 輸入 | 修前 | 修後 |
|---|---|---|
| `\r` 換行、單行 `old` | infected、批次套得上 | `unobserved`(跟其他觀測重疊)、`later=['g']` |
| `\r` 換行、多行 `old` | 同上 | 同上 |

- 修後的行為跟 `_kill_merge_apply` 一致,是撤回的代價,不算錯。只有單獨 `\r` 的檔很罕見,且 choice-kill 其他路徑對它本來就套不上,所以降為 minor。
- 建議:在計劃的〈範圍〉或天花板寫一句「只有單獨 `\r` 的檔不支援」。
- 引句:「真實流程 _kt_sit_read_many 已把 \r\n 正規化成 \n,身分 old 從不帶 \r」

這句只對 CRLF 成立。`_kt_sit_read_many` 的 docstring 寫「換行統一成 \n,只認 \r\n」,單獨的 `\r` 仍會留在 `old` 裡,所以 guard-kill.md 的「從不帶 \r」寫太滿。

## B2 `git checkout` 失敗後的直接寫回路徑會把 CRLF 檔寫成 LF,內容比對卻照過
severity: minor
blocking: 否
歸因:有證據的修復回歸。修前位元組不變,修後 CRLF 變 LF。
file: `scripts/lumos` 的 `_KillCompileCore.restore`
- 失敗場景:`_kill_revert` 回 None(`git checkout` 失敗,例如 `index.lock`)時,restore 走「直接寫回原文」的路徑。
- 修後該路徑用文字模式寫入,CRLF 檔被寫成 LF。接著 `_choice_file_text(t) != orig[t]` 兩邊都用文字模式,看不出位元組差異,不丟 `_KillPrepAbort`。
- 實測:把 `m._kill_revert` 換成 `lambda *a, **k: None`,CRLF 檔做 `apply_compile` 單行 `old`。
  - 修前:`bytes_same=True`,CRLF 數 7 → 7。
  - 修後:`bytes_same=False`,CRLF 數 7 → 0。
- 影響很小:隔離樹會丟棄,編譯結果不受換行影響。但 `t_choice_infect_crlf_apply` 的「位元組等於原版」只涵蓋 `git checkout` 成功的主路徑。
- 建議:要保證位元組不變,fallback 寫回時用 `newline=""` 寫、讀仍用文字模式;或在計劃註明 fallback 不保證換行。
- 引句:「_KillCompileCore 讀寫、還原與 _choice_file_text 照 _kill_merge_apply 用文字模式」

## B3 測試 docstring 沒跟著新歸類改
severity: minor
blocking: 否
歸因:有證據的修復造成的不一致。
file: `scripts/test_lumos.py` 的 `t_choice_infect_too_many_suspects`(1e219a35 的第 157963 行附近)
- docstring 仍寫嫌疑太多屬「時間與環境」類,同一個函式裡新加的 check 卻斷言歸「套不上」。
- 計劃第 57、115、138 行和 `_CHOICE_INFECT_WHY` 都已是新歸類。照 docstring 做會誤判 RETIRE-IF 的分母。
- 引句:「整組記「嫌疑太多」(時間與環境類,不算進 RETIRE-IF 的套不上),不逐個單獨編。」

## 對照紀錄(不是發現)
三問的回答如下。

**①原問題的修復效果**:CRLF 加多行身分 `old` 在修前套不上,修後套得上。

| 輸入(身分一律由 `_choice_pick_iter` 對正規化文字產生) | 修前 | 修後 |
|---|---|---|
| CRLF,多行 | `unobserved`(跟其他觀測重疊)、`later=['g']` | infected、批次 `ranges` 有、`later=[]` |
| CRLF 檔尾沒換行,多行 | 同上 | 通過 |
| CRLF 加 BOM,多行 | 同上 | 通過 |
| 混合換行,多行 | 同上 | 通過 |
| LF 加 BOM,多行 | 通過 | 通過 |
| 以上所有單行 `old` | 通過 | 通過 |

主路徑上位元組都等於原版(`bytes_same=True`)。

**②修補處的正常、錯誤與相鄰路徑**
- `_kill_target` 圍欄在讀檔之前檢查,跟換行無關。
- 原樹對照組紅(`got[0] != 0`)只看編譯結果,跟換行無關。兩者的行為都是讀碼加 `t_choice_infect_control_red`、`t_choice_infect_target_fence` 驗到。
- 用 `-k choice_infect_` 跑修後樹的子集:139 passed、0 failed。
- 嫌疑邊界,用 `batch_only={"1"}` 的假執行器:

| 嫌疑數 | 修前 | 修後 |
|---|---|---|
| 7 | 觀測式編不過(10 次編譯) | 同 |
| 8(等於 `_CHOICE_COMPILE_SOLO_MAX`) | 觀測式編不過(11 次編譯,逐個單獨編) | 同 |
| 9(剛好超過) | 嫌疑太多(2 次編譯) | 同 |

  - 8 個嫌疑裡 1 個真壞(第 3 項)時,只有它記觀測式編不過,其餘 7 個 infected。這個結果修前修後相同。

**③舊帳原因字串與新歸類**
- 字串沒改,只改了歸類。
- 讀取端 `_CHOICE_INFECT_WHY.get(原因, "套不上")` 在讀帳時才查表,舊帳裡的「嫌疑太多」會一律被當成「套不上」,不會壞,也不會漏算。
- 計劃與 guard-kill 相關各處沒有殘留舊歸類,只有 B3 那一處。

**未驗範圍**:沒測 Windows 的 `os.linesep`、`\r\r\n` 這類怪異序列、非 UTF-8 檔。非 UTF-8 檔走 `UnicodeDecodeError` 到 `later` 這條路是讀碼確認的。

最嚴重 severity:minor;blocking 共 0 條
