severity: major

## C1 補 `[scope:]` 到標題形式的條款,會讓存活判讀依據指紋改變
severity: major
blocking: 是
file: `scripts/lumos:81887`(`_choice_plan_sections`);標題分支在其後,節名取 `m.group(2)`,沒有剝除。
場景:條款寫成 `### [S1] 當 x,應 y [test:t_a]`(明文允許的定義行形式,repo 內 17 篇筆記有),放在 `## 設計` 這類不是讀取器節的底下。補上 `[scope:1]` 後,標題行走標題分支,節名是 `〈設計〉/〈[S1] … [scope:1]〉`,標記沒被剝。結果 `_choice_plan_sections`、`_choice_plan_view["all"]` 都變,存活判讀變成待複核。這違反計劃〈範圍〉1 與 S1 的「補標不動判讀依據指紋」。
重現(寫進 `sec` 測試即可):
`a = "# P\n## 設計\n### [S1] 當 x,應 y [test:t_a]\n說明文字\n"`
`b = a.replace("[test:t_a]", "[test:t_a] [scope:1]")`
`m._choice_plan_sections(a, rows_a) == m._choice_plan_sections(b, rows_b)` 回 False。
輸出:`〈設計〉/〈[S1] 當 x,應 y [test:t_a]〉` 對 `〈設計〉/〈[S1] 當 x,應 y [test:t_a] [scope:1]〉`。
`_choice_plan_view(...)["all"]` 也不等。放在 `## 驗收條款` 底下的因為整節被排除而不受影響,所以現有測試抓不到。
引句:「buf.append(_scope_marks_strip(lines[no - 1]) if no in visible else lines[no - 1])」

## C2 `[noclause:]` 理由把被隱藏的反引號內容算進字數
severity: minor
blocking: 否
file: `scripts/lumos:15330` 前後(`_scope_items`)。
場景:範圍項 `1. foo [noclause:x`abcdef`]`。理由取自 `_scope_visible`,反引號 span 被換成 `\0`,長度算進 `_scope_noclause_ok`。可見文字只有 `x`,卻被判合格,`noclause="x\0\0\0…"`;對照 `[noclause:x]` 會被擋。計劃〈用詞〉規定只讀看得見的文字、至少 4 字。
重現:`m._scope_items("## 範圍\n1. foo [noclause:x`abcdef`]\n")["items"][0]["noclause"]` 回非 None。
引句:「reasons = [mm.group(0)[10:-1] for mm in _NOCLAUSE_TAG_RE.finditer(vis)]」

## C3 標記剝除在「很多標記加很多反引號」的一行上是平方時間,計劃宣稱線性
severity: minor
blocking: 否
file: `scripts/lumos:13932`(`_scope_marks_strip`);`_clause_sha`、`_clause_body_of` 都會經過。
場景:一行 `"`a` [scope:1] " * 8000`,`_clause_sha` 要 3.0 秒;改前同形狀的 `[keeps]` 行只要 0.001 秒。每個合格標記都對全部隱藏區段做 `any(...)`。S16 只測了沒收尾的標記,這個形狀沒測。
引句:「if not any(a < mm.end() and mm.start() < b for a, b in hidden)]」

## 無問題項
- 452 份比對:我用 repo 內全部 1143 份 docs 筆記,對比 a6074273a 的舊版。`_clause_sha`、`_clause_body_of`、`_choice_plan_sections`、`clause_bindings`(去掉新欄位後)、`_expected_clause_sets` 都逐字相同。唯一的差異是計劃本身與規格閘.md,這兩份本來就寫了標記字樣。
- 範圍項選節:剛好一半算適用,混雜就往下一節找;`[0-9]` 的邊界、註解與圍欄、全形數字都對。
- 重複定義照第一次;`[scope:]` 值的各種寫法判得對。
- 疑似變體與錯位提醒對得上;新計劃判不適用印 ⚠、舊計劃印 `—`,都不擋。
- 推送前:標題混合與尾段判得對,讀不到時擋且不寫帳;`scope-missing` 事件去重正確。
- 隨機 3 萬筆輸入沒有例外;剝除在沒有標記的行上原樣回傳。
- 選擇點提示:路一與路二、只取進行中計劃、例外一律吞掉,我讀過沒發現問題。
- 提示出錯不影響 rc。

未跑完:我起了 `-k scope` 的測試子集,中途停掉,沒有結果。

最嚴重 severity:major;blocking 共 1 條
