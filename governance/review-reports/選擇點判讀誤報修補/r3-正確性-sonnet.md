severity: major

這輪審的是折入後的 r3 spec。我對照了 `scripts/lumos` 與舊計劃原文。r2 的 8 條 major 裡,6 條逐字核過已解決。B3、I4 原本講的洞(三份永遠放得下)已不在,但這輪另開新條(finding 2)。這輪新發現 2 條 major、4 條 minor。

r2 C1:已解決(拿掉 `basis_src`,收件改比清單檔存的 `src_text`,不再重算也不讀 git)
r2 B1:已解決(引句落在單一條目、旁證只准第 2 層、依據指紋只算那個條目)
r2 B2:已解決(同 C1)
r2 B3:已解決(原洞是三份永遠放得下;現在放不下就跳過、列出沒附的)
r2 I1:已解決(舊計劃 `選擇點存活回指條款_計劃.md` 第 242 行與第 277 行,確有 spec 要改的「或那條是 manual」與預期值表 S14 列)
r2 I2:已解決(舊計劃第 31、59、165 行,以及 `選擇點存活寫回成子條款_計劃.md` 第 50、52、216 行,確有「不問人」字樣,同步清單抓得到)
r2 I3:已解決(第 2 層依據任一項是提交說明就先問人,不看順序)
r2 I4:已解決(同 B3)

severity: major
blocking: 是
spec 段落:〈範圍〉6,測試名併進 `_bind_name_problem`。
問題:這個函式是 guard bind、guard settle 共用的,新增的兩道擋會誤擋現行合法的測試名。
- 擋 `|`:JS/Dart 的標題字串可以含 `|`,例如 `a | b 顯示`。現行 `_test_name_ok` 收得下。
- 擋「含反引號但不是頭尾一對包住整串」:
  - `[[Projects/測試名收自由字串_計劃]]` 做法明寫「其他位置的反引號是名稱的一部分」。
  - 測試 `t_scan_title_backtick_head`(`scripts/test_lumos.py:115594`)釘住 `` `useFoo` 回傳 x `` 要原樣解成名稱。
  - 多平台寫法 `` android:`顯示 空狀態` `` 讀端會先切前綴再拆殼,解成平台 android、名稱 `顯示 空狀態`。新規則拿整串去問 `_unwrap_backticks`,整串不是頭尾一對,所以擋掉。
壞在哪:輸入 `` `useFoo` 回傳 x `` 或 `a | b` 給 `lumos guard bind`,現在綁得進去,照 spec 做完會被擋(rc2)。多平台專案用 `situation-rule --test 'android:`x y`'` 寫回,也被擋。
我用 `_test_name_ok`、`_unwrap_backticks`、`_split_test_ref_ex` 實際跑過這三種輸入,現行行為如上。
修法方向:`|` 與反引號這幾道只放進 `_situation_rule_args_problem`(寫回專用),不放全庫共用的那支。要放全庫,反引號判斷得改成先切平台前綴再看,而且不能擋「開頭是反引號但沒包住整串」的標題名。
引句:「`_bind_name_problem` 本身多擋三種(全庫一支,guard bind 與 guard settle 跟著擋)」

severity: major
blocking: 是
spec 段落:〈用詞〉旁證上限的輪流分配,以及 S5。
問題:spec 說輪流是為了讓後面的存活不被吃光,但機制做不到。
- 每個存活只有一份旁證(例如不同檔各一篇家節點,各 16KB)時,第一輪就依存活順序吃滿 48KB。第 4 個以後的存活一份都拿不到。
- 一份材料最多 20 個存活,這是常態,不是邊角。S5 自己的案例就是這樣:第四個存活的 `sources` 為空。
- spec 引用的做法是「每項保底加每項上限」,但這裡只有上限,沒有保底。
壞在哪:Kotlin 試用有 18 個存活、橫跨多個檔,每檔家節點摘要常超過 16KB。照 spec 實作,前三個存活的家節點就用完 48KB,其餘存活的誤報照舊落回第 1 層,也就是這份計劃要修的問題。
修法方向:給每個有旁證的存活一個保底額度(例如 `48KB ÷ 有旁證的存活數`),或把單份上限隨存活數縮小。
引句:「輪流是為了不讓排在前面的存活把額度吃光、後面的存活一份都拿不到。」

severity: minor
blocking: 否
spec 段落:〈範圍〉6,測試名往下傳的範圍。
問題:只列「插入、找既有條款、判平台」。實際用到 `test` 的還有殺傷力(`_situation_rule_kill`)、`_kill_method_name`、記人裁事件(`_situation_rule_event_parts`)、確認畫面,以及 `_situation_rule_point_gap` 之後的路徑。
- `_situation_rule_args_problem` 的回傳型別也要改(原本回問題句或 None),兩個呼叫端(`scripts/lumos:89642`、`scripts/lumos:96274`)都要重新綁 `test`。
- 漏改任何一處,頭尾帶空白的 ` alphaCase ` 會在下游又被當成帶空白的名稱。
引句:「兩個呼叫端之後的插入、找既有條款、判平台都用這個名稱」

severity: minor
blocking: 否
spec 段落:〈用詞〉家節點,合約行的認法。
問題:`extract_contracts`(`scripts/lumos:6491`)只認 `INVARIANT_RE` 與 `DEBT_RE`,不認 `CHECKPOINT_RE`、`IRREVERSIBLE_RE`。「同一套前綴認法」不精確,實際是同一族正規式。
- `KEY:★DEBT★` 行會落進〈摘要〉的 KEY,可信度中,spec 沒講。
- 照字面實作的人可能去呼叫 `extract_contracts`,漏掉兩種合約。
引句:「跟 `extract_contracts` 同一套前綴認法;可信度高」

severity: minor
blocking: 否
spec 段落:〈範圍〉4,家節點那一項的依據指紋。
問題:指紋綁「讀端現在那一段裡含這句引句的第一個條目」。若同一句話出現在兩個條目,前面那個因為超過 16KB 被跳過沒附,指紋就綁到判讀代理沒看到的那一條。被引的那條改了偵測不到,沒被引的那條一改反而變待複核。
⚠ 機率低,而且 spec 不用段號是有理由的,所以只報 minor。
引句:「找不到記 None、一定對不上」

severity: minor
blocking: 否
spec 段落:〈用詞〉提交說明的讀法。
問題:解析只靠「第一行是提交編號」。使用者設了 `log.showSignature=true` 時,`git log` 會在每筆前印簽章驗證文字,第一行不是 40 位十六進位,旁證編號就變成亂字串,判讀代理抄不到。
- spec 沒要求驗第一行是 40 位十六進位,也沒要求 `-c log.showSignature=false`。
- 空樹起點的範圍我實測 `git log <空樹>..HEAD -- ':(literal)a'` 可以跑,不需要特別處理。
引句:「每筆提交用 NUL 分開、第一行是提交編號,提交說明裡不會有 NUL,偽造不了分隔」

總結:最嚴重 severity 為 major,blocking 共 2 條(finding 1、2)。
