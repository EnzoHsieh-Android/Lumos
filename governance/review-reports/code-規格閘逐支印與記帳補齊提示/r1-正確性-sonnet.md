severity: minor

## F1 多支時綠的那幾支的說明被丟掉
severity: minor
blocking: no
引句:「inner = "、".join(f"{mt} {marks[mv]}" + (f":{mw}" if mw and mv == "weak" else "") for mt, mv, mw in shown)」
依據: file: `scripts/lumos:17518-17534`
位置:diff 檔第 260 行,`_spec_gate_run_clauses` 多支分支。
- 失敗場景:一條條款綁 A、B 兩支,測試棧讀不出支數(`_spec_gate_verdict` 的 `n is None` 路徑,why 是「這棧還讀不出支數,只印有沒有跑過」),或 C# 結果檔路徑(why 是「結果檔裡綁的那支執行了 k 筆」)。兩支都綠。
- 只綁一支時,那一行是 `S1 綠(A;這棧還讀不出支數…)`,會帶這句說明。
- 改成綁兩支後,多支分支只在 `mv == "weak"` 時才印原因,印出 `S1 綠(A 綠、B 綠)`。「綠但沒有支數佐證」這個提示消失,讀的人會把它當成有計數的綠。
- 這不影響判定(`verdicts` 不變),只是印出的資訊比單支少。
- 另外,紅的那支的 detail 本來就不印,這點新舊一致。

## F2 補齊提示把外來 id 與席名原樣印出,同一擋下的前一行卻是跳脫過的
severity: minor
blocking: no
引句:「print("  " + ";".join(said), file=sys.stderr)」
依據: repro: 在 repo 根目錄用 python3.14 載入 `scripts/lumos`,以 ids 含 ESC 字元的集合呼叫 `_finding_flag_fill_hint`
```
還沒標的:c=d、<ESC>[31m;不在發現清單裡的:f9
補齊後照這樣帶(尖括號的換成真的值):
    --finding-kind 'a b=code' --finding-kind 'c=d=<code>' --finding-kind '<ESC>[31m=<code>' ...
```
(輸出裡的 `<ESC>` 是我標示的,終端實際收到的是 ESC 控制字元。)
- 位置:diff 檔第 298、299 行。
- 失敗場景:`--findings-set` 裡有 id 含 ESC 等控制字元。擋下訊息緊接在前的那一行是 `發現有 {sorted(F)}`,用 repr 會跳脫控制字元。新加的兩行則把 id 和席名原樣印到 stderr。
- 同一次擋下,前一行安全、後兩行不安全,新舊不一致。
- 嚴重度只列 minor:id 是使用者自己帶的旗標,同函式第 312 行(`--finding-seat` 的 `{k}` 不在清單)也是原樣印。依 lumos 的單人、自用威脅模型,實際風險很低。
- 小補充:id 含 `=` 時補齊串會印出 `'c=d=<code>'`,但這種 id 本來就無法用 `id=值` 的形式標,與提示本身無關。

## 其他逐項查過、沒有發現的地方
- **規格閘邊界**:
  - 剛好 6 支與 7 支:`<= 6` 時照綁定順序列滿,7 支起排序加「另有 N 支」。
  - 全綠超過 6 支:列 6 支綠、其餘講「綠 N」。
  - 同一支名字重複:各印各的。
  - 條款編號排序沿用原本的 `int(x[1:])`。
- **既有訊息解析**:grep 全 repo,沒有任何掛鉤或程式去解析 `[spec-gate] 跑:` 那一行。
  - 讀它的只有測試:`scripts/test_lumos.py` 的 S10(只綁一支,斷言 `S1 弱證據(M5;結果檔:`)與本次新測試。
  - 只綁一支的格式沒變,S10 不受影響。
  - 「跑: —(略過…)」那幾條也沒動。
- **問題單宣稱**:「Kotlin 與 C# 共用同一段印出」成立。印出只在 `_spec_gate_run_clauses`,呼叫端在 `scripts/lumos:18010`,rows 來自平台無關的 `_spec_gate_judge_items`。
- **補齊提示的例外與邊界**:
  - `--findings-set` 不能為空,且 `none` 是保留字,所以 all_ids 不會是空集合,補齊串不會變成空字串。
  - 旗標值不合法時,函式在更前面就 rc2 返回,不會走到補齊提示。
  - id 可以是 `sorted()` 的字串,不會丟例外,離開碼仍是 2。
  - 席名一條多席時用 list 展開成多個旗標,正確。
  - 補齊串以 `shlex.quote` 處理,尖括號與空白貼回 shell 可用(我跑過含空白與單引號的 id,輸出合法)。
- **帳的格式與寫入**:這次沒動,新增程式只多印兩行 stderr,在 `return 2` 之前,不在寫帳路徑上。「冪等、新舊互讀、寫一半」都不適用。
- **測試**:
  - 我跑了 `t_spec_gate_lists_every_bound_test`,8 項全過。
  - 抽驗幾個改壞,測試都會紅:
    - 「列得完也排序」被 ⑦ 抓到。
    - 「上限多列一支」被 ④ 的 `Case4` 斷言抓到。
    - 「剩餘支數的順序」被 ④b 抓到。
  - 「上限 6 剛好 6 支」沒有案例(`<=` 改 `<` 時輸出內容相同,只差順序),找不到有意義的改壞,不報。
  - 沒有找到「必要行為被改壞而測試照綠」的具體例子。
- **筆記與手冊**:
  - 兩篇 Systems 筆記、兩張 Issue 與兩份 skills 手冊的敘述與程式行為一致(照舊擋、擋下時多印兩行、不是綠的排前面)。
  - Issue 裡對 `t_finding_kind_ledger_and_stats`、`t_escape_auto_code_finding_severity`、`t_canary_record_finding_seat` 的描述,與 diff 中新增的斷言相符。
- **圖譜鏡頭**:派工詞說這次沒附固定席節點(鏡頭計算超時),不逐條判。
- **臨時目錄**:`/tmp/lumos-seat-work/code-規格閘逐支印與記帳補齊提示/正確性-sonnet` 我沒用到,已照指令 `rm -rf` 清掉。`/tmp` 下有一個 `gctl-run-tc0q7b8w`,我無法確認是不是我跑測試留下的,所以沒刪,請編排者確認。

總結:最高等級是 minor。兩條都只涉及印出資訊,沒有找到會讓行為出錯或測試漏接的問題。
