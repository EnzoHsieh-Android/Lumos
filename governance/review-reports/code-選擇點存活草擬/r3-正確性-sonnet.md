severity: minor

## F1 已綁測試名只比原字串,帶反引號、平台前綴、類別前綴的綁法擋不住撞名
severity: minor
blocking: 否
依據: repro: 在固定版本 8c52589 與修前 7500b84 各跑 `python3.14 t.py`。腳本做的事:把 `_CDR_TEXT` 的 `[test:alphaCase]` 換成不同寫法,再看第 2 層建議的函式名。

```
vmLine5Boundary          -> ['vmLine5Boundary2']   (擋住了)
`vmLine5Boundary`        -> ['vmLine5Boundary']    (撞名)
android:vmLine5Boundary  -> ['vmLine5Boundary']    (撞名)
Vm.vmLine5Boundary       -> ['vmLine5Boundary']    (撞名)
VmTest::vmLine5Boundary  -> ['vmLine5Boundary']    (撞名)
```

位置:`scripts/lumos` 的 `_choice_draft_taken`,把 `r.get("refs")` 原字串直接放進 `names`。
失敗場景:計劃裡寫 `[test:`vmLine5Boundary`]` 或 `[test:Vm.vmLine5Boundary]`,草稿仍建議 `vmLine5Boundary`。貼上去會讓同一個測試名綁在兩條條款上。
repo 內判綁定的辦法是 `_so_ref_name`,它會去反引號、取 `:` 與 `.` 最後一段。`_choice_draft_taken` 沒有用它。
引句:「names.update(t for r in _clause_rows_noindex(text or "") for t in r.get("refs") or [])」
歸因:未判定,偏向有證據的原有漏查。修前完全不避讓,修後只擋最單純的寫法,所以不是修補造成的回歸,是修補沒補完。兩版都跑了上表腳本,修前五種寫法全部撞名。

## F2 條款外殼那條路只檢查引句,不檢查段名與出處名
severity: minor
blocking: 否
依據: repro: 在兩個版本(7500b84 與 8c52589)各跑 `_cdr_run` 一次,判讀的 `where` 帶 U+200B,引句 `選 a 或 b 之一`(不合句式,走外殼)。

```
['      - [S4] 系統 應 符合〈範\\u200b圍〉這一句:「選 a 或 b 之一」 [test:vmLine5Boundary]', "    寫回:lumos situation-rule ... --clause '系統 應 符合〈範\\u200b圍〉這一句:「選 a 或 b 之一」' ..."]
```

位置:`_choice_draft_clause_text` 的 `shell = f"系統 應 符合{src}{where}這一句:「{q}」"`。`_kill_esc` 只比對了 `q`,`where`、`src` 沒有比。
失敗場景:`where` 或出處節點名含看不見的字,可貼那一行與寫回指令裡就多出字面 `\u200b`。這跟修補 ① 要擋的是同一類問題。
引句:「if _kill_esc(q) != q:   # 印出來會變成跳脫碼(\u0009 這種),照貼就多了原句沒有的字(代碼審 r2)」
歸因:未判定,偏向有證據的原有漏查。兩版輸出相同,修補沒有讓它變差。`where` 是 AI 寫的判讀欄位,實際觸發機率低。

## F3 修補 ④ 的截斷沒有測試守
severity: minor
blocking: 否
依據: repro: 在 8c52589 的拋棄式 worktree 改壞後跑 `-k choice_draft` 與 `-k choice_clause_waive`。改壞的內容是把 `_choice_layer_show(...)` 換成不截斷的 `_kill_esc(str(...))`。

```
== M4_show
72 passed, 0 failed
34 passed, 0 failed
```

位置:`_lint_waive_clause_write` 的「判讀引的條款句」那一行。
失敗場景:把截斷拿掉,測試仍全綠。修補宣稱輸出與修前一致,但沒有測試證明一致。
我比對了程式:`_choice_layer_show` 等於舊寫法 `_kill_esc(str(x or ''))[:200]`,目前輸出確實相同,所以只是缺測試。
引句:「print(f"    判讀引的條款句:「{_choice_layer_show(_choice_layer_cite_item(st['doc'], 3).get('quote'))}」")」
歸因:未判定。輸出沒變,沒有回歸。

## 已驗主張(同一案例證據)

兩種結果分開報。

**repair(修補是否有效)**

- **① 控制字元擋住:有效。**
  - 輸入:引句含 `\t`、`\x1b`、`\u202e`、`\u2028`。
  - 預期:不給可貼那一行,講原因,不算進可貼份數。
  - 改壞(拿掉 `_kill_esc(q) != q` 檢查)後 `t_choice_draft_clause_shell` 四條斷言全紅,測試咬得住。
  - 修前沒有這道檢查,所以兩版行為不同。
  - 外殼那條路對引句也先過這道檢查,因為檢查放在 `_situation_rule_clause_problem` 之前。
- **① 誤擋範圍:**
  - 一般中文、全形標點「」，、反引號、全形空白 U+3000、組合字元 e+U+0301、單一 emoji,`_kill_esc(q) == q`,不被擋。
  - 帶 ZWJ(U+200D)的 emoji 家庭序列,以及 BOM、軟連字號會被擋。原因是它們屬 Cf 類。
  - 擋下時有照實講原因,不是靜默丟掉。這算保守,不當缺陷報。
- **② 避開已綁測試名:部分有效。**
  - 純名寫法有效。
  - 第 2、3 層拿掉 `_choice_draft_taken` 的呼叫,測試各自紅,咬得住。
  - 計劃讀不到(text 為 None)時不報錯,`names` 維持空。
  - 沒有條款的計劃,rows 為空,`names` 不變。
  - 同一份計劃多份草稿時,`run["text"]` 累積試插全文,貼出的名字本來就在 `names`,不會重複登記。
  - 帶反引號或前綴的寫法見 F1。
- **④ 輸出一致:** 程式比對相同,見 F3。
- **③ 改名 `_so_quotes`:有效。**
  - `_choice_draft_origin` 只用 `r["text"]`。
  - `_so_quote_rows` 把 `--asked`、選項行、答覆說明排除在 `body` 之外。
  - 「同意 P1」展開的提案文字放在 `agree`,不放在 `text`。
  - AI 署名的筆會進 `bad`,不進 `quotes`。
  - 所以我找不到任何路徑會把 AI 寫的字標成人說的。未做逐案實跑,是讀程式判斷。

**preserve(正常路徑仍成立)**

- `-k choice_draft`:72 passed,0 failed。
- `-k choice_clause_waive`:34 passed,0 failed。
- 這兩組是我自己在固定版本上跑的。

**無寫檔或寫帳路徑**
- 修補差異裡新增的程式只有印字與讀字串,我沒看到寫檔或寫帳的呼叫。
- 輸出跳脫:可貼那一行與寫回指令都過 `_kill_esc`,沒有發現漏。只有 F2 提到的「跳脫後字面不同於原句」。

**未驗範圍**
- 其他未列出的 `-k` 子集(例如推送前閘的測試)沒有跑。
- 沒有對大型或深層巢狀輸入做效能檢查。
- 沒有驗證 `where` 在記錄判讀時是否已被清過。

**工作區狀態**
- 我跑完測試後,`docs/.governance-log.jsonl` 在工作樹顯示為已修改。
- 我沒有自己寫它。可能是測試順帶寫入,也可能來自別的會談。我沒有動它。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-選擇點存活草擬/正確性-sonnet` 已照指定字面指令刪除。

**圖譜鏡頭**
- 證據包只有 lint 與 pitfalls,沒有命中項。
- 沒有附固定席節點,也沒有殘留段,所以沒有逐條答題。

最高等級 minor:三條都只影響建議文字,修補核心主張已驗成立,只有已綁名避讓不完整。
