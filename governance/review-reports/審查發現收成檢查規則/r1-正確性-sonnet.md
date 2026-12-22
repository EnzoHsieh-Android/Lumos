severity: major

審查發現收成檢查規則_計劃(r1 快照)正確性鏡頭。我找到 3 條 major、6 條 minor,每條都附了可重現的輸入。我讀完整份 spec,每節都有看,沒有只讀一半。spec 引用的函式 `_jsonl_append_verified`、`_canary_ledger_rows`、`_rules_ids_from_json`、`_lint_sarif_claims`、`_sh_quote`、`_write_bytes_atomic`、`cmd_rule_check` 都存在,行為跟 spec 描述的一致。`.lumos/rules/` 目前不存在,是計劃新增,符合 spec 說法。

## F1 讀帳把「帳上編號尾端數字」當成「席報告編號數字」,會接錯處置
severity: major
blocking: 是 — 照字面實作會把折入的發現標成放行、或根本接不上,`candidates` 與 `stats` 的處置欄因此是錯的。
引句:「編號尾端數字等於報告裡的編號數字」
帳上的 `finding_seats` 編號是編排者自己的編號,英文字母前綴各自從 1 數起,不是各席報告自己的 F 編號。
- 實證迴圈 `code-風險低計劃自願簽核` 第 2 輪。`r2-intake.md` 第 14、15、21 行的對照表寫明:`e1`=整合#1(折入)、`n1`=邊界#2+整合#2(折入)、`t1`=整合#3(放行)。
- 帳上 `finding_seats` 是 `{'e1':['整合-sonnet'], 'n1':['邊界-sonnet','整合-sonnet'], 't1':['整合-sonnet']}`。
- 照 spec 用尾端數字比對:整合席的 F1 同時對上 `e1`、`n1`、`t1`,折入與放行混在一起。F2、F3 一個都對不上,所以真正被放行的 F3(`t1`)會標「沒接上」。
- 我用 `r*-<席>-<模型>.md` 的 `##`~`####` 標題對帳,掃全部 1,990 條有帳可接的發現:156 條零匹配,21 條多重匹配(例如該迴圈整合席 F1)。
- 其餘 1,813 條「唯一匹配」是否真的接對,spec 沒有驗證手段。
- 另外 `m1` 這種合併條目列了 3 席(`正確性`、`通才`、`邊界`),各席自己的編號根本不會等於 1。
- 真正的對照在 `rN-intake.md` 的「來源」欄(`整合#3`),spec 沒用它。
- S1 只用 `c1`↔`F1` 這種剛好數字相同的玩具輸入,抓不到這個錯。

file: `governance/review-reports/code-風險低計劃自願簽核/r2-intake.md:14-21`
file: `docs/.canary-log.jsonl`(該迴圈 r2 的 canary 列 `finding_seats`)

## F2 明確標記 `機檢:<類別> F2,a1` 混用兩套編號,沒有席名無法對到發現
severity: major
blocking: 是 — `_fr_tags` 會把標記掛到錯的發現或多個發現上,「明確標記排前面」的出處就不可信。
引句:「`機檢:path-boundary F2,a1`」
`F2` 是席內編號,每席各有一個 F2;`a1` 是帳上編號。標記行只有類別和編號,沒有席名,也沒說這個 F2 屬於哪一席。
- 同一輪有 3 席都有 F2 時,`_fr_tags` 無從判斷。
- 一行裡兩套編號並排,`_fr_findings` 用哪一套去對,spec 沒說。
- 〈實務隱患〉只說「寫錯編號只會讓出處多一條或少一條」,沒處理「合法寫法卻有歧義」這件事。

## F3 候選門檻把設計審的「文件缺陷」和代碼審的「程式缺陷」混算,但規則只作用於程式碼
severity: major
blocking: 是 — 「至少 3 個迴圈」等於沒有篩選力,候選清單的證據含不是程式碼的發現。
引句:「可機械檢查、出現在至少 3 個不同迴圈、還沒被接受或拒絕的類別」
- 〈量測〉(a) 寫明 11,484 條裡設計審佔 6,641 條,「被審文件缺陷」13,429 對「程式缺陷」8,068。`_fr_findings` 只記迴圈,沒記設計審或代碼審,`candidates` 不分開算。
- spec 自己用來當 `fr/path-prefix-startswith` 反例的 `Claude-mod第二批` 就是設計審(非 `code-` 開頭)。F2 批評的是 spec 裡的一句話「絕對路徑去掉…的前綴」,不是任何程式碼。
- 〈量測〉(b) 的 9 類可機械類全部 ≥45 個迴圈,門檻 3 對真實資料一個類別都濾不掉。
- 這 9 類是 `candidates` 永遠列出的固定名單:不做清單裡的 5 類永遠留在清單上,要靠人逐個 `--reject` 才會消失。

## F4 `fr/json-shape-unchecked` 的 try 豁免用在 `return`,漏掉最常見的壞寫法
severity: minor
blocking: 否 — 只報不擋,屬漏報,不會讓動作出錯。
引句:「用的地方在 `try` 裡、而那個 `try` 有接 `Exception`」
輸入:
```python
def load(p):
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}
```
- 讀 spec 範圍 7 的文字,① 把「直接 return」列為用法,而豁免說「用的地方在 try 裡」。照字面這段不報。
- 但解析失敗被吞掉之後,`null` 或陣列照樣回給呼叫端,取值在呼叫端、在 `try` 之外,正是 `code-lumos事件帳` r1 F1 那個崩潰。
- S7 只寫「取值寫在接 `Exception` 的 `try` 裡」,沒說 return 該不該豁免,兩處措辭不一致。

## F5 `fr/path-prefix-startswith` 對「事先補好分隔符」的常見寫法會誤報
severity: minor
blocking: 否 — 屬誤報,只報不擋。
引句:「而 `B` 不是「某值 `+ os.sep`」或「某值 `+ "/"`」——就報」
輸入:
```python
pre = str(root) + os.sep
return str(p.resolve()).startswith(pre)
```
- `B` 是 `Name`,不是 BinOp,而 A 含 `.resolve()`,照字面會報。
- `startswith(os.path.join(str(root), ""))` 和 `startswith(f"{root}{os.sep}")` 同樣會報。這兩種都是正確寫法。
- 豁免條件只認就地 BinOp,沒說追不追一層賦值。
- 另外「名字的最後一段」是按 `.` 還是按 `_` 切,spec 沒定義:`repo_root` 算不算 `root`、`self.wt` 算不算 `wt`,結果不同。

## F6 `fr/raw-api-has-helper` 的 `os.replace`→`_write_bytes_atomic` 對「搬檔」會給出錯誤建議
severity: minor
blocking: 否 — 誤報與錯誤的修法建議,只報不擋。
引句:「`os.replace`→`_write_bytes_atomic`(原子寫入)」
- 檔案 `scripts/lumos:42900`(`cmd_archive`)是 `os.replace(src, dst)`:把檔案從 vault 搬到 `Verification/Archive`。
- 這是搬檔,不是寫位元組。`_write_bytes_atomic(path, data: bytes)` 要的是資料,不能當搬檔用。
- 照規則會報「已有 `_write_bytes_atomic`,改用它」,改不了。
- 全檔 `os.replace` 共 8 處,其中的 `_testmap_build_inner`、`_home_cache_write`、`_replay_write_verdict` 等是各自原子寫入,不是這支 helper。
- 規則只按函式名豁免、不看語意,所以這條的誤報率不比「殼命令」的 `shlex.quote` 低。

## F7 規則 1 的別名解析沒說範圍(整檔或各函式)
severity: minor
blocking: 否 — 屬誤報,且 spec 已在〈實務隱患〉承認同類型誤報。
引句:「認 `import shlex as _shlex`、`from shlex import quote`、函式內的 import」
- `scripts/lumos` 有 130 處函式內 `import json as ...`,別名 `_j` 另外還被當迴圈變數用過(`scripts/lumos:102972`)。
- `quote` 是很多函式的參數名,例如 `_so_answer(..., quote, ...)`。
- 若別名表是整檔共用,某函式內 `from shlex import quote` 之後,另一個函式的 `quote(x)` 會被誤判。
- spec 沒說別名按函式作用域處理,S6 也沒有這種反例。

## F8 `--diff` 的命中行定義不夠,多行呼叫與規則 2 的指派行會漏
severity: minor
blocking: 否 — 漏報,只報不擋。
引句:「帶 `--diff` 時只報落在改到的行上的命中」
- `str(p.resolve()).startswith(\n    str(root.resolve()))` 的 `Call` 行號在第一行,只改第二行的 `B` 時,命中不會落在改到的行上。
- 規則 2 ② 的命中位置是「用的地方」,spec 沒說。新加 `x = json.loads(s)` 而用法行是舊行,命中落在沒改的行,新增的風險不會報。
- spec 沒定義命中行指節點起點還是整段範圍。

## F9 其他文字與精度問題
severity: minor
blocking: 否 — 文件措辭與量測精度,不會讓動作出錯。
引句:「帳本層全部處置 28,434 條(含沒接回席位的):折 26,806(94%)、放行 1,628(5.7%)、駁回 81(0.3%)」
- 26,806 + 1,628 = 28,434,所以分母不含 81 條駁回;含的話總數是 28,515,百分比加起來超過 100%。
- 〈用詞〉「類別」說每列有「標題關鍵字正規式」,但〈範圍〉第 2 項並沒有給那張表。29 類的正規式 spec 都沒定,S3 與 S13 要的標題範例無從導出。
- `_fr_findings` 的排除清單只列 `intake`、`snapshot`、`dispatch`、`fold-diff`、`preflight`、`repro`。實際符合 `r<N>-<席>-<模型>.md` 又不在清單裡的還有 `behavior-cases`(66 份)、`fold-spec`、`外家codex-transcript`(51 個發現標題)、`外家否決-gpt-5.6-sol`(52 個)。
- 這些會被當成席報告計入,`stats` 輸出會跟〈量測〉的 11,484 對不上。
- spec 引的反例 `Claude-mod第二批` r2 F2 批評的是 spec 裡的一句話,不是程式碼。S10 說樣本「取自〈依據來源〉三個反例」,但那條路徑樣本實際得自己合成。
- 這個反例的原文是「去前綴」(切掉前綴),規則 3 只認 `startswith`。同一類寫法 `p[len(root):]`、`removeprefix` 不會報,spec 也沒寫成不做。

## 已讀無 finding 的部分
- 〈白話〉〈需求原話〉〈為什麼〉〈用詞〉:已讀,無 finding。
- 〈量測〉:總數與分項核得上。重大合計 508、條次合計 1,293 都對。`finding_seats` 在 349 筆帳上有,與 spec 的「349 筆」一致。
- 〈不做〉〈回退〉〈天花板〉:已讀,無 finding。
- 〈範圍〉第 5 項 `decide`:`_jsonl_append_verified` 的簽名是 `(path, rec, key_field, key_value)`,用新 `token` 當鍵可行,無 finding。
- 〈範圍〉第 8 項:`_rules_ids_from_json` 的判法符合 spec 描述;`rules` 欄必填與 `cmd_rule_check` 的實際檢查一致。
- 新增告警閘不會自動讀 `.lumos/rules/index.json`:`_rules_load` 只被 `rule-check` 與 `rule-gap` 使用,所以「只報不擋」成立。
- 固定席三條:`Systems/design-loop` 的處置閘第五步 INVARIANT 只管設計審的 `.md` 審材與條款綁測試。本計劃是 `.md` 且 S1–S13 都帶 `[test:]` 或 `[manual:]`,不影響。`Systems/規格閘` 與 `Systems/pitfalls-lint-adapter` 不衝突,spec 已比對舊否決。`Systems/pitfalls-code-loop` 不受影響。

## 實務隱患逐類
- 金流:無,只讀卷證與程式碼。
- 對外送出:無,指令不連網;CI 時間是一次性查詢。
- 不可逆:無,新帳只追加,回退是還原提交。
- 資源與效能:S11 的 30 秒上限對 1.1 萬份報告看起來夠。我沒實跑,只是 spec 的量級可信,不另列 finding。
- 資安:規則 2 與規則 3 在掃描自己程式碼,不執行 AST 以外的東西,無外部輸入進入。

最嚴重 severity:major;blocking 共 3 條(F1、F2、F3),其餘 6 條皆為 minor(blocking: 否)。
