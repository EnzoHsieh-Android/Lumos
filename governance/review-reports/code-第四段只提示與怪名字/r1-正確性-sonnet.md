severity: minor

兩條都是體檢輸出過濾的邊角問題。`_dc_last_full` 少看 `relax-deferred` 這一項沒找到放鬆閘的路徑。

### F1 筆記放在圖譜根目錄、整個名字是換行或顏色碼時,體檢輸出被整片改壞
severity: minor
blocking: 否

引句:「只含一兩個字的名字(例:整個名字就是一個換行)單獨拿來換,會把正常的換行與顏色碼也換掉;整條路徑那一份照換」

位置是 `scripts/lumos` 的 `_odd_names_shown`,約 96192–96194 行。

- **原因:** `rel.removesuffix(".md")` 不受字數門檻限制。筆記在圖譜根目錄時,整條路徑就等於檔名。
- **`\n.md`:** 要換掉的字串就是 `"\n"`,每個正常換行都會變成字面的 `\u000a`。實跑時體檢輸出從 171 行變成 2 行,離開碼仍是 0。
- **`\x1b[0m.md`:** 每個顏色重置碼都會被換成文字。
- **測試:** `t_path_show_doctor_output` 只測了帶資料夾的 `S/\n.md` 和 `\x1b[1m/a.md`,抓不到根目錄這種。

資訊沒有遺失,離開碼也沒變,而且這種檔名很罕見,所以我標 minor。若照「行為做錯就算 major」的尺嚴格判,可以上調。

依據: repro: 在臨時圖譜根目錄建 `\n.md` 後跑 `lumos --vault docs/p1-knowledge doctor > out; wc -l out`,再刪掉該檔重跑
```
有 \n.md:rc=0,wc -l = 2
    • \u000a.md
lumos doctor — vault: docs/p1-knowledge (...)\u000a\u000a[1/4] 驗證紀錄有沒有掛到…\u000a  ✓ …
刪掉後:rc=0,wc -l = 171
```

### F2 怪名字的英數字與中文字不超過 3 個時,只印檔名的段落照樣原樣印出換行或控制碼
severity: minor
blocking: 否

引句:「體檢用:後面幾百處都會印筆記名,有怪字的先列出來叫人改名,其餘在輸出這一層統一換掉」

位置是 `scripts/lumos` 約 96193 行的 `> 3` 門檻。只印檔名的段落例如約 3689 行的 `missed = sorted(notes[v].stem ...)`。

- **中文短句:** 檔名是 `Verification/\n快刪庫.md`,且 `Systems/A` 沒有回掛它時,「反向登記」那一段會讓「快刪庫」自成一行,像工具自己講的話。
- **終端控制碼:** `\x1b[2J`(清畫面)只算 2 個英數字,單獨印檔名時原樣送到終端。我用合成輸入直接呼叫 `_odd_names_shown` 確認過。
- **影響範圍:** 這是為了不把正常換行換掉而做的取捨,但中文 3 個字已經能成一句指令。

依據: repro: `lumos --vault docs/p2-knowledge doctor --verbose | grep -n -B1 快刪庫`
```
18-      • Systems/A.md 漏: 
19:快刪庫
```

### 重點 (a):體檢輸出過濾的實跑
做法是用 `evidence clone` 開複本,直接呼叫 `_odd_names_shown`,另外用臨時圖譜跑真的 `doctor`。

| 試的情況 | 結果 |
|---|---|
| 兩個怪名字一個是另一個的前綴 | 正確,長的先換 |
| 名字帶正則特殊字元 `a(b)+[c].*` | 正確,用的是字串取代 |
| 名字是正常詞的子字串 | 一般不會誤換,因為要換的字串一定含怪字;例外是 F1 |
| `print` 帶 `sep` | 名字整個在同一個參數裡就換得到 |
| `writelines`、分多次 `write` | 會漏。`writelines` 經 `__getattr__` 直通底層;名字切開後對不上 |
| `SystemExit`、`ValueError` | stdout 和 stderr 都有還原 |
| 1000 個怪名字 × 5000 次 `print` | 約 0.73 秒 |

- **漏接路徑目前碰不到:** 在 `scripts/lumos` 裡 grep 不到任何 `writelines`。幾處 `stdout.buffer.write` 看行號都不在體檢的程式段。
- **子程序:** 直接繼承 stdout 的子程序,我沒有逐一追完體檢裡的每個子程序呼叫。
- **其他屬性與離開碼:** `isatty`、`encoding`、`flush` 等經 `__getattr__` 轉給原物件。顏色在包起來之前就決定了。`return run_doctor(...)` 的離開碼照傳。

### 重點 (b):`_dc_last_full` 少看 `relax-deferred`
- **誰寫、什麼意思:** `_dn_say_relax` 在「這次推送本身把閘放寬」時寫一筆,意思是放寬還沒生效、照舊判。它不是檢查結果,而且只在推送時寫。
- **會不會放鬆閘:** 如果之後那次檢查沒留下結果(中斷之類),現在會沿用更早的通過紀錄。但 `_dc_docs_only` 還要求「上次通過的提交到這次頂端只改文件」,SDK 和工具指紋也要一樣,所以程式碼與通過時相同。紅燈、沒查成、擋下、略過各有自己的種類,照舊會讓它重跑。
- **順序與同秒:** 先過濾再取最後一個時刻,同秒的其他結果仍要全部通過。
- **舊紀錄沒有 `kind`:** 不在略過清單裡,會因為 `kind != "passed"` 而照跑。

### 測試
- `-k t_path_show`:74 過。
- `-k t_edge_docs_skip_tables`:77 過。
- `-k t_lint_new_only_nine_hint`:7 過。

我沒有做「改壞看會不會紅」的變異實跑,F1 的測試缺口是讀測試內容判的。

### 固定席逐條判定
| 節點 | 判定 |
|---|---|
| `lumos-cli-read`(search 排除 superseded) | 不影響,這份 diff 沒動 search |
| `lumos-cli-lifecycle`(re-inject 保留區塊外內容) | 不影響,這份 diff 沒動注入邏輯 |
| `guard-kill`(離開碼優先序、`--json` 純度) | 不影響,過濾只包 `doctor` |
| `bound-tests-gate` | 不影響,閘的判定沒改 |
| `pitfalls-code-loop`、`kotlin規則包` | 提示清單加到第九條,型錄和指令速查同步改成九條 |
| `graph-sync-coverage`、`測試執行器` | 只有測試改動,不影響宣稱的行為 |
| 其餘只列名的節點 | 沒逐篇讀,未判 |

### 角色鏡頭
- **be-api-compat:** 沒有欄位改名或刪除。`rule_hints` 的 JSON 形狀不變,只是多一條規則會落在這格。
- **be-authz:** 沒有端點,不適用。

我開的臨時目錄 `/tmp/lumos-seat-work/code-第四段只提示與怪名字/正確性-sonnet` 已刪除,原 repo 沒有改動。
