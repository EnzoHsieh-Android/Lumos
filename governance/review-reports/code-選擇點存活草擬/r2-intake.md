# code-選擇點存活草擬 r2 收貨紀錄

- 席位:正確性-sonnet(3 條,全 minor)、架構對齊-sonnet(3 條,全 minor);兩席都是全新代理,派工詞不給第 1 輪報告與作者結論。
- 正確性席報告最後一行 `severity: minor(max)` 用 report-normalize --write 純格式搬成獨立一行(不改等級)。
- quote-check 兩份全數錨定;refcheck 全部對得上。
- 修前一輪的修正關卡(fix-check r1):第一次因三組 category other 沒寫 note 擋下,補 note 後全部通過(271 秒,修正前 c3c0d278 → 修正後 7500b840);它提醒的殺傷力配方 Systems/canary-audit 259cf76bb8ae 守的是記帳回報成功,這次沒動那段程式,收尾前另跑一次確認。

## 重現表

| id | 席 | 原報 | 重現 | 結果 |
|---|---|---|---|---|
| c1 | 正確性 | minor:計劃是 CRLF、BOM、單獨 CR 時草稿照給可貼那一行,寫回會拒 | 讀碼:草稿的計劃文字來自判讀讀端 text_of(被審版本的內容),寫回用 `_situation_rule_read` 讀工作目錄檔並拒這三種 | HIT |
| c2 | 正確性 | minor:建議測試名不跟計劃已綁的比 | 補的測試先紅:計劃已綁 vmLine5Boundary 時修前仍建議同名 | HIT |
| c3 | 正確性 | minor:引句含控制字元時可貼的條款多出字面跳脫碼 | 補的測試先紅:Tab、ESC、U+202E、U+2028 四種修前都給了可貼那一行 | HIT |
| a1 | 架構對齊 | minor:沒有候選的原因句另成一張表 | 讀碼:`_choice_draft_nocand` 與 `_situation_rule_no_source` 措辭各一份 | HIT |
| a2 | 架構對齊 | minor:讀原話叫低一層的 `_so_quote_section` | 讀碼:其他呼叫端走 `_so_quotes` | HIT |
| a3 | 架構對齊 | minor:還剩一處行內截斷 | grep:〈要人處理的〉印判讀引的條款句那一行 | HIT |

## 先查世界

本輪全是 minor、而且是第一次出現的類別(第 1 輪那幾組根因沒有再被打穿),不查方向。c3 的判法借 repo 既有的 `_kill_esc`(跟顯示同一支):印出來會變的字就不給可貼那一行,不另寫一份字元清單。

## 去向

| id | 去向 |
|---|---|
| c1 | 放行:草稿拿到的是判讀讀端給的被審版本內容,沒有寫回指令讀的那個檔案路徑;要對齊只能在草稿另寫一份行尾與 BOM 檢查,等於第二種讀檔判法。照抄指令時寫回指令會擋下、計劃不動,不會寫壞東西 |
| c2 | 折:`_choice_draft_taken` 把目標計劃已綁的 [test:] 記進已用名字,第 2、3 層都先記再取名 |
| c3 | 折:`_choice_draft_clause_text` 先比 `_kill_esc(引句)` 跟原句,不同就不給、講原因 |
| a1 | 放行:草稿只要一句白話原因,寫回指令要完整擋下訊息加補救路(列頂層條款、教補 [scope:] 或補量),用途不同;狀態來源與判法(`_situation_rule_point_cands`)仍共用一支 |
| a2 | 折:改叫 `_so_quotes` |
| a3 | 折:改叫 `_choice_layer_show` |

## 改壞驗證

見同目錄 `r2-repro.txt`(四種:控制字元不擋、第 2 層不記已綁名、第 3 層不記已綁名、自動帶不排除過期)。
