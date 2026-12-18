severity: minor

## 三問

**1. 分層與依賴方向:對齊。** 新碼沒有跨層直呼。
- `_SPEC_GATE_RUN_SHOWN` 和印出的改動都留在 `_spec_gate_run_clauses` 裡,這個函式本來就負責印「跑:」那一行。`_spec_gate_judge_items` 的回傳(rows)沒變,所以整條的判定不變,下游相依回歸與推送前的呼叫端不受影響。
- `_finding_flag_fill_hint` 放在 `_finding_seat_since_key` 與 `_finding_seat_parse` 之間,由 `cmd_canary` 的三個旗標區塊和 `_finding_seat_parse` 呼叫。它只依賴既有的 `_sh_quote`。
- 對照:`_spec_gate_judge_items` 與 `_spec_gate_run_clauses` 在 `scripts/lumos:17625-17665`,`_finding_seat_parse` 在 `scripts/lumos:24415`。

**2. 命名與錯誤處理:大致對齊,兩處不一致(F1、F2)。**
- 對齊的部分:
  - 擋下訊息走 `file=sys.stderr`、縮排與同函式其他「擋下:」一致。
  - 印給人照貼的指令過 `_sh_quote`,用法跟 `scripts/lumos:17844`、`:17977`、`:22764` 一致。
  - 規格閘的行維持 `[spec-gate] 跑:` 前綴走 stdout。
- 常數 `_SPEC_GATE_RUN_SHOWN`:專案裡「列前 N 筆」的常數名有 `_CLAUSE_HANG_SHOW`(`scripts/lumos:17179`,規格閘同族,值 15)、`_SO_MAX_PRINT`、`_NS_CLOSE_SUMMARY_CAP`、`_KT_SIT_LEDGER_CAP`。`_SHOWN` 這個後綴只有這份 diff 用。命名沒有單一慣例,所以 ⚠ 交編排者,不判等級。
- 剩幾筆的措辭 `;另有 N 支:…` 跟既有的「另有 N 處/條」同詞。

**3. 第二種做法:沒有。**
- 專案裡沒有現成的「列前 N 筆其餘講幾筆」輔助函式。`:17194`、`:16590`、`:18989`、`:19022`、`:21371` 都是各處內嵌的 `[:N]` 加「另有 N」,新碼照同樣的內嵌寫法。
- 補齊指令也沒有現成函式:`_sh_quote` 加手組字串就是既有做法。
- 測試:`_load_lumos_inproc()` 加換掉模組函式、`try/finally` 還原、`contextlib.redirect_stdout(io.StringIO())` 擷取輸出,跟 `scripts/test_lumos.py:10280`、`:10291`、`:15639` 一致。測試開頭 `print("t_…")` 也是常見寫法(約 1002 處)。
- 筆記:
  - 兩個 `WHY:` 帶 `[出處:] [因:]`,跟 `Systems/規格閘.md` 同篇其他 WHY 同形。
  - 問題單改 `status: resolved`、tags 與 `updated` 都改了,跟既有 resolved 問題單一致。
  - 新加的小標題「## 2026-12-18 修了什麼」跟既有慣例有出入(F3)。
  - 手冊的半句補在講那個旗標的原句內括號裡,跟同段寫法一致。

## Findings

### F1 補齊提示印外來 id 沒過消毒
severity: minor
blocking: no
引句:「    print("  " + ";".join(said), file=sys.stderr)」

`_finding_flag_fill_hint` 把使用者從 `--finding-kind`、`--finding-severity`、`--finding-seat` 給的鍵(`extra`)與席名(`val`)原樣印到 stderr。`shlex.quote` 不處理控制碼,ESC 之類會直接輸出。

- 同一處原本的擋下訊息用 `sorted(kinds)`,印出來是 repr(含跳脫),或用 `{item!r}`。例:`scripts/lumos:25454` 附近的 `{sorted(F)},標了 {sorted(kinds)}`,以及 `_finding_seat_parse` 的 `{item!r}`。所以這是新增了一條沒消毒的輸出路徑。
- 專案規則(`skills/lumos-code-loop/SKILL.md` 的「補防護工具先找既有」):外來文字在 print 那一刻過 `_kill_esc`。同檔 `scripts/lumos:2851-2869`、`:17191` 都這樣做。
- 附帶:lumos 威脅模型是單人自用,所以只列 minor。

### F2 席位路徑上補齊提示重複講「還沒標的」
severity: minor
blocking: no
引句:「        print(f"擋下:--finding-seat 要每條發現各標至少一席,重現不到的也算(還沒標的:{sorted(all_ids - set(seats))})", file=sys.stderr)」

`_finding_seat_parse` 原訊息已經帶「還沒標的:[...]」,新增的提示又印一行「還沒標的:g1」。同一件事講兩遍,而且兩處格式不同(一個是 list repr,一個是用「、」串)。

- `--finding-kind` 與 `--finding-severity` 的原訊息沒有這段,提示補上正好。
- 席位那一路的原訊息沒有拿掉重複的那段,三條路徑的擋下訊息形狀沒有統一。
- `t_canary_record_finding_seat` 的 S2b 斷言「還沒標的:g1」靠的是新提示那行,原訊息那行是 repr 形式、斷言抓不到。

### F3 問題單新小標題不在既有慣例裡
severity: minor
blocking: no
引句:「+## 2026-12-18 修了什麼」

既有已解決的問題單,收尾段慣用「## 進度」(7 篇)、「## 修法」(15 篇)、「## 修法(2026-12-04)」(7 篇)、「## 修補(2026-12-15)」(8 篇)。「修了什麼」只有新增的這兩篇用。

- 對照:`docs/lumos-toolchain-knowledge/Issues/` 底下用 `grep -h "^## "` 統計。
- 另外 PITFALL 摘要行同時帶 `[repro:]` 與新加的 `[test:]` 與 `[修法:]`,規格允許(三選一至少一個)。

不對齊共 3 條,其中 major 0 條

清理指令 `rm -rf /tmp/lumos-seat-work/code-規格閘逐支印與記帳補齊提示/架構對齊-sonnet` 沒有跑。我沒建過那個目錄,檢查全程只用 grep 與讀檔,臨時目錄不存在,所以沒有可清的東西。
