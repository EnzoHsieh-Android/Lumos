# code-測試名空白引號 r3 收貨紀錄

範圍:b5b9207ce59a481174956b6db9fdd932f3379f2a..35ce92aab073fb4f118ff0c05936460848feda8e,快照 r3-snapshot.patch 528 行(sha256 3a9575b931d3587d8062b9e4389a6592d9333d36635725b85bb547b4c4a4ef21);修補差異 r3-repair.patch(2b2d582d3..35ce92aab,綁定檔 r3-repair-binding.json)。
分級:standard,正確性一席加架構對齊一席,全新 sonnet 代理,沒拿到前兩輪席報告。圖譜鏡頭照上一輪手動附上(dispatch-lens 輸出另存)。

## 收貨檢查

- 兩席交回後才從逐字稿原樣存檔。
- 架構對齊席第一次交件引句用反引號、`blocking:` 行帶了說明,quote-check 抽不到引句;SendMessage 退回只改格式,判斷與嚴重度不變,照重交版存檔。編排者沒改報告。
- report-normalize 兩份都合格;quote-check 兩份全錨定(正確性 1 句、架構對齊 2 句)。
- refcheck:架構對齊 11 條 ok;正確性 2 ok,1 條 missing 是 `governance/residual-index.json`(那句在說「這個檔沒被改、沒有新增殘留」)。

## 發現與處置

| id | 席 | 原報 | 重現 | 處置 |
|---|---|---|---|---|
| x1 | 正確性-sonnet | minor:單引號內「反斜線緊接佔位符」不特別處理這條,拿掉 `state != "'"` 測試照綠 | HIT:席位在複本改壞跑出 24 passed;編排者折入時同一改壞先確認照綠再補案例 | 折:⑥ 補單引號內 `'\{method}'` 案例(真殼層判),改壞要紅 |
| g1 | 架構對齊-sonnet | major:佔位符引號處理出現第二套做法——lint 指令的 `{LINT_FILES_CSV}` 一律 shlex 引號、被引號單獨包住就警告;run_cmd 在 POSIX 改成掃引號狀態,Windows 與工具附加參數仍走 `_cmd_arg_quote` | HIT:`_lint_cmd_with_files` 一律 `shlex.quote`、`_lint_csv_quoted_alone` 只警告;`_run_cmd_expand` POSIX/Windows 分走兩條 | 折:不換回一律引號(理由見〈先查世界〉),改成把「跑測試指令的佔位符照引號狀態跳脫」明文定成這一類的唯一規則——`_run_cmd_expand` 說明寫清楚跟 lint 佔位符為什麼不同、Windows 為什麼不跟進、工具自己附加在樣板外的參數為什麼照舊用 `_cmd_arg_quote`;圖譜 test-profile-multiplatform 補一行 WHY 決策(不選一律引號加警告) |
| g2 | 架構對齊-sonnet | minor:反斜線緊接佔位符寫成字面反斜線的規則沒寫進 `_posix_fill_in_quote_context` 說明與 PITFALL 修法欄 | HIT:兩處都只列三種引號狀態 | 折:說明與 PITFALL 修法欄補上 |

輪內有 major 席,全數折入,沒有放行。

## 修補因果(第 3 輪)

- x1:原有漏查。單引號分支在 r1 就有(`state != "'"` 條件),r2 修補只改了引號外與雙引號內;修前修後行為相同(席位實跑兩版 `'\a b'` → 參數 `\a b`),缺的是測試。
- g1:原有做法,第一版(3fd609771)起就這樣設計,不是 r2 修補造成。
- g2:列為上一輪修補造成。r2 修補新增了反斜線規則卻沒寫進說明字串與筆記;修前版本沒有這條規則,所以沒有這個落差。
- 正確性席三問的正向主張附了實跑:兩個 repair 案例修前 rc2、修後 rc0;3581 組隨機合法樣板對真殼層 0 筆不符;預設樣板逐字相同;Windows 分支、合併與展開鍵一致。採信;未驗範圍(`$(...)`、`$'...'`、反引號、註解語境、跨段引號)照留。

## 先查世界

PRIOR-ART: fzf 手冊 https://manpages.debian.org/bullseye/fzf/fzf.1.en.html ——`{}` 一律換成單引號包好的字串,使用者自己不要再加引號;專案 lint 指令佔位符(`_lint_csv_quoted_alone`)也是同一型:一律引號、被單獨包住就警告。不採:跑測試指令的樣板 init 骨架已經寫成 `--tests '*{method}'` 發到每個 Kotlin 消費專案,改回一律引號加警告,那些專案含空白的測試名照樣被拆開,只是多一句警告;而 `*` 萬用前綴必須跟名字在同一個詞裡,佔位符單獨成詞的約束對這個樣板不成立。
PRIOR-ART: VS Code 工作的變數代換 https://code.visualstudio.com/docs/reference/variables-reference 與工作說明 https://code.visualstudio.com/docs/editor/tasks ——代換是純文字、單一指令字串原樣交給殼層,引號由使用者自己負責;參數形式才有 strong/weak/escape 三種引號,cmd.exe 沒有 weak。採用其中「依平台選引號」的部分:Windows 沒有單引號語意,照舊用 list2cmdline。
PRIOR-ART: POSIX Shell Command Language 2.2 Quoting https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html ——引號狀態掃描與三種跳脫照這一節(前兩輪已引)。
方向:判不準 — 業界兩個主要做法(fzf、VS Code)都把「佔位符不要再加引號」的責任交給使用者,我們改成照引號狀態跳脫是為了相容已經發出去的樣板;查了「placeholder substitution shell quote context aware」「fzf placeholder quoting」「VS Code task variable quoting」,沒找到別的工具做引號狀態感知的代換,也沒找到說這樣走不通的實證。維持現做法,並把它寫成這一類的唯一規則與決策紀錄,交人複核。
