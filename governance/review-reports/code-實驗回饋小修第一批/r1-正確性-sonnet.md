severity: minor

審完整份 diff,沒有 blocker 或 major。檢查範圍是 `scripts/lumos`、`scripts/test_lumos.py`、兩份 skill 文件和三篇筆記。我沒有跑測試,也沒有動 repo 的檔。

派工詞指的鎖 `1b55d4b8…501e.json.warming` 不存在。`dispatch-lens/` 下只有另外四把 `.warming`,我沒碰任何一把。

**逐項走過、判不影響的路徑**
- **時限門(`_kill_merge_need`)**
  - 0 支缺、全缺都沒問題,缺 0 支時提示改成「合併基準約需 N 秒」。
  - 耗時欄是 None 或布林時照單價算;字串走同一條路徑,不是數字就照單價,沒有例外。
  - 剩餘時限為負時走 `remaining() < need`,判不夠、提示印「剩 0 秒」。剩餘剛好等於 need 時放行,跟舊行為一致。
  - 純函式、不碰時間或子程序,同一組輸入重跑結果一致,沒有新增子程序或暫存。
- **新舊 baselines 互讀**
  - baselines 的值是 5 元組,覆蓋快取讀回的也是 5 元組(`_choice_cov_base_read`),`b[2]` 兩邊都是秒數,不會 IndexError。
  - `_kill_merge_ready` 只有 `_kill_merge_iter` 一個呼叫者,它拿到的現場來自 `mctx`,本來就帶 `baselines`。
- **收手提示(`_kill_measure_singles`)**
  - `have0` 是進入量基準前的快照。如果改成讀即時的 `c.baselines`,第三輪起缺的支數會變 3 而不是 4,新測試的「4 支、18 秒」會翻紅,所以快照確實被守住。
  - 沒有覆蓋快取時 `have0` 是空的,結果等同舊算法 `avg × 全部支數 × 1.5`,行為不變。
- **照提示重跑**
  - 提示的 X 是 `(已花 + est + 60)` 進位到百。重跑時缺的支數與已有基準的耗時總和不變,所以閘能過。
  - 合併基準的逾時上限 `max(總和 × 2, floor)` 比閘的估算寬。閘放行後合併基準逾時,會走既有的「合併基準不通過、退回逐支」路徑,不會壞。這是舊設計,不是這次新增的問題。
- **盲判**
  - `mode` 只有 `missing`、`disagreements` 和 `None` 三種。argparse 把兩個旗標設成互斥,沒有第三個旗標會漏帶。
  - 1 份不印提示。2 份時的「其餘」提示正確。多份時用「、」分隔,每份各帶旗標。
  - 步驟④的文字沒有被其他字串比對卡住:`t_bj_steps_use_missing` 和三處既有檢查(S3、S6)都只查 `code-loop blind-judge --template` 這個片段。
- **橫幅**
  - `banner` 只影響兩句 `print`,兩個回傳碼不變。
  - `--json` 模式下橫幅本來就走 stderr,stdout 單行 JSON 的合約沒動。
  - choice-kill 沒有直接 guard kill 的路徑,而且它不接回傳碼。
- **固定席節點**
  - `guard-kill` 的 INVARIANT(rc 優先序、`--json` 純度)不受影響:rc 路徑與 stdout 都沒改。
  - 其他固定席(`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop`)沒碰到這次改的函式。
  - 殘留段:派工鏡頭寫「殘留算不出來」,所以我拿不到殘留清單。這份 diff 沒有任何表態問答被換編號或改字的改動,答「沒有」。

**Findings**

1. 舊條款字面跟新提示對不上。
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/選擇點變異加速第三段_計劃.md:91`
- 第三段 S7 條款寫「標準錯誤那行 應 含『合併要先量齊 4 支基準,約需 12 秒,剩 5 秒;…』」,綁 `t_choice_kill_merge_budget_hint`。
- 這次程式改印「…4 支基準,連同合併基準約需 12 秒…」,測試也改成新字串。條款字面對這句已經不成立。
- 第二段計劃 `:79`、`:142` 的預期值表同樣停在舊措辭。`:126` 已有「被取代」註記,其他幾處沒有。
- 我沒有找到哪個檢查會逐字比對這些條款,所以只標 minor,不算會擋推送。
- 引句:「這次不合併(基準量不齊),照逐支跑;合併要先量齊 4 支基準,連同合併基準約需 12 秒,剩 5 秒;要合併請帶 --max-seconds 200」

2. 橫幅條件被改寬也不會翻紅。
severity: minor
blocking: 否
file: `scripts/lumos:28796`
- 把 `banner = src_tag != _CHOICE_KILL_GATE` 改成 `banner = not src_tag`,新測試的四個案例仍全綠。
- 前兩案是 choice-kill,橫幅本來就不印。兩個對照案的 `src_tag` 都是 `None`,橫幅照印。
- 沒有案例覆蓋 `src_tag` 是 `_SITUATION_RULE_SOURCE` 的情形,也就是 `situation-rule` 經 `recipes_override` 走進來、`source` 為空的那條路。改寬後它的橫幅會被一起吞掉。
- 我沒有查 `situation-rule` 的現有測試是否斷言過橫幅,所以只標 minor。
- 引句:「banner = src_tag != _CHOICE_KILL_GATE」

3. 輕微觀察:盲判步驟①的輸出檔名固定。
severity: minor
blocking: 否
file: `scripts/lumos:77445`
- 步驟①叫人把每一份都印出來,但示範的是固定的 `> /tmp/bj.json`。
- 照字面連跑 `--part 2` 重導向到同一檔會蓋掉第 1 份。文字沒有說要換檔名。
- 這個行為不是新引入的,只是新文字更鼓勵一次印多份。
- 引句:「先把每一份都印出來,全部派完、全部收回才逐份寫回:寫回一份後份數會變」

最嚴重 severity:minor;blocking 共 0 條
