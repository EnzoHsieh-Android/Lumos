severity: major

## F1 改動側讀整個 repo 的 `*.md`,不只筆記庫:範例圍欄會讓提醒消失或講錯
severity: major
blocking: 是
依據: repro: 臨時 repo 只在 `README.md` 放一塊 `lumos-security-v1` 範例圍欄,筆記庫零登記;下一筆提交在 `src/A.cs` 加 `[Authorize]`,跑 `python3.14 scripts/lumos pitfalls --diff HEAD~1..HEAD --no-lint --repo <臨時repo>` 與 `… security evidence --repo <臨時repo>`
```
README 無範例                      → 提醒:…專案一條資安護欄都沒登記
範例 JSON 寫 "controls": [ ... ]   → pitfalls 與 code-loop check 完全沒有提醒;evidence:沒有任何資安登記痕跡,這一道不判
範例是 active + security           → 提醒:…這幾支檔不在任何一條生效護欄的節點裡
範例是 candidate                   → 提醒:…專案登記的護欄沒有一條生效
```
引句:「r = _secev_git(repo_root, "grep", "-l", "-z", "-F", "--no-color", _SECINV_MARK, sha, "--", "*.md")」

- **失敗場景:** `_secgap_active_files`(`scripts/lumos:89177`)與 `_secev_grep_trace` 都掃全 repo,資安證據檢查本身只認筆記庫。
  - 任何文件裡的示意範例(含 `…` 就是壞 JSON)會讓狀態變 `broken`,提醒永久靜默。資安檢查同時也不判,正是這次要消除的情況。
  - 範例是合法 JSON 時,零登記的專案被說成「有登記」。
- **本 repo 就中了:** `skills/lumos-project-notes/commands/10-資安護欄.md` 有一塊真圍欄。實呼叫 `_secgap_active_files(".", "HEAD")` 得 `('inactive', set())`,而 `lumos security list` 是「沒有任何登記條目」。
- **建議修法:** 登記狀態只看筆記庫底下的 `.md`(跟 `_secev_vault_report` 同一個範圍),補一個「庫外範例圍欄」的測試。

## F2 資安證據檢查明明判了而且擋下,提醒卻說「這次沒有判」
severity: major
blocking: 是
依據: repro: main 有一條 active 資安護欄(節點 `about_code: src/A.cs`);分支把它改成 `candidate`,同時在 `src/A.cs` 加 `[AllowAnonymous]`,跑 `python3.14 scripts/lumos code-loop check --diff main..HEAD --keep-going --repo <臨時repo>`
```
rc 1
  提醒:資安證據檢查這次沒有判——碰到登入或權限(src/A.cs),專案登記的護欄沒有一條生效(只有候選、退役或別的用途)
  提醒:要讓它判就登記資安護欄:…
安全證據 擋下:C1 [護欄] missing:control_removed_unapproved
安全證據 擋下:C1 [behavior] missing:no_evidence
…
```
引句:「why = {"project": "專案一條資安護欄都沒登記", "inactive": "專案登記的護欄沒有一條生效(只有候選、退役或別的用途)",」

- **失敗場景:** `_secgap_diff` 只看範圍終點的登記。`_secev_evaluate` 的必驗集合是推送版、merge-base、主線三版 active 的聯集(`_secev_stage_freeze`)。分支降級或退役護欄時它有判,同一份輸出卻自相矛盾,第二行還叫人去「登記」。
- **同一根因:** `none` 分支只查範圍起點、不查主線。起點之後才算的短範圍(刪登記在更早的提交)照理也會說「一條都沒登記」,這一半是讀碼推得,未實跑。
- **建議修法:** 資安那一道的 `last_security.status` 不是 `no_registration` 時,`code-loop check` 不印 `project`/`inactive`。`pitfalls` 側改看起點與主線任一版有沒有 active。

## F3 提醒算不出來會讓 `pitfalls` 整支崩掉,`code-loop check` 因此 fail-open 放行
severity: major
blocking: 是
依據: repro: `README.md` 放圍欄 `{"schema_version":2,"controls":[{"id":"C1","lifecycle":"active","concerns":1}]}`,下一筆提交加 `[Authorize]`,跑 `pitfalls --diff HEAD~1..HEAD --no-lint` 與 `code-loop check --diff HEAD~1..HEAD`
```
pitfalls rc 1  TypeError: argument of type 'int' is not a container or iterable
check rc 0     ✅ code-loop check: OK——可以推(…,tier=unknown):pitfalls 失敗(fail-open): Traceback …
```
引句:「if any(_secev_active_sec(c) for c in ctls):」

- **失敗場景:** `concerns` 是數字或布林時,`"security" in …` 丟例外(`scripts/lumos:89192`)。`_secgap_diff` 在 `_pitfall_diff_collect` 裡沒有任何保護。
- **後果:** 高風險審查留痕與表態兩道跟著失效,而且只在改到登入、付款等敏感檔時觸發。
- **觸發條件偏窄:** 要有一塊寫錯型別的圍欄。放在庫外時資安檢查完全不會擋。
- **改動前:** 這個 repo 照常分級。
- **建議修法:** `_secgap_diff` 整段包起來,出錯只印一行「提醒:算不出來」、不影響分級;型別不是 list 的當 `broken`。

## F4 連到的節點只在散文提到 `lumos-security-v1` 時,`spec-gate` 不印提醒,另外三個入口會印
severity: major
blocking: 是
依據: repro: 計劃 `lands_in: Systems/Home`,`Home.md` 只有一句散文提到 `lumos-security-v1`、沒有圍欄;分別跑 `pitfalls <計劃> --stage 需求` 與 `_spec_gate_security_line`
```
pitfalls : 提醒:資安證據檢查這次沒有判——碰到登入、權限或個資,專案一條資安護欄都沒登記
spec-gate: [spec-gate] 資安登記: 連到的節點登記了 0 條護欄();格子算不出來(status=unknown),open 數不印
```
引句:「先便宜地看計劃 lands_in 與 related 連到的節點原文有沒有 lumos-security-v1 字樣,一篇都沒有就不建快照,只在計劃碰到敏感面時印沒登記的提醒(_secgap_plan);」

- **失敗場景:** `scripts/lumos:19108` 用字串包含判「有登記」,`_secgap_registered_note` 用真圍欄判。S4 要四個入口印同一句,這裡不成立。
- **很常見:** 本 repo 有 27 篇散文提到這個字樣,這份計劃自己連的 `Systems/安全證據閘` 就是其中一篇。`t_secgap_plan` 只用沒提字樣的 `Plain`,照綠。
- **建議修法:** `linked` 的篩選改用 `_secgap_registered_note` 同一判法,補「散文提及」案例。

## F5 五組寫法漏掉框架常見寫法,也誤叫無關寫法
severity: minor
blocking: 否
依據: repro: 逐行呼叫 `_secgap_lines_hit([<行>])`
```
不叫:send_mail(subject, body) / def send_email(to): / def upload_file(x): / check_password(p) / def reset_password(u): / sign_in(user) / [AuthorizeAttribute]
誤叫付款:StripedTable<Row> / stripes.map(x) / drawStripe(canvas) / zebraStripe(x) / new StripedList()
```
引句:「_SECGAP_KINDS = {k: re.compile(v) for k, v in {」

- **漏叫:** `py`、`rb`、`php` 在副檔名清單裡,但呼叫樣式只認駝峰,Django 的 `send_mail`、`check_password` 這類框架名都不叫。PHP 的 `#[...]` 屬性行會被當整行註解跳過(讀碼)。
- **誤叫:** `stripe` 前後都放寬,條紋表格這類 UI 名稱會報「付款」。
- **效能:** 2,000 字極端行最慢約 6 毫秒,沒有平方時間問題。
- **建議修法:** 動詞與受詞之間允許 `_?`;`stripe` 改成後面不接 `d`、`s`,且前面不接其他字母。

## F6 `related`/`lands_in` 用不帶資料夾的連結時,已登記的節點被說成沒登記
severity: minor
blocking: 否
依據: repro: `lands_in: "[[Home]]"`,`Systems/Home.md` 有圍欄,跑 `pitfalls <計劃> --stage 需求`
```
提醒:資安證據檢查這次沒有判——碰到登入、權限或個資,計劃連到的節點都沒登記資安護欄
```
引句:「if any(_secgap_registered_note(vault / rel) for rel in _plan_linked_rels(fields) if ".." not in rel.split("/")):」

- **失敗場景:** 只拼出 `vault/Home.md`,檔案不存在就當沒登記,`spec-gate` 同樣印這句。
- **建議修法:** 找不到時按檔名解析一次,跟其他連結解析一致。

## F7 S1「被別的檢查擋下時也印」的測試把整個判定換成假的,沒守到接線
severity: minor
blocking: 否
依據: repro: 把 `scripts/lumos:113697` 改成 `… = (data or {}).get("security_gap") if tier != "high" else None`,跑 `python3.14 <副本>/scripts/test_lumos.py -k secgap`
```
50 passed, 0 failed
```
引句:「mod._codeloop_guard_verdict = fake」

- **失敗場景:** 假判定自己設 `last_secgap`,真判定在擋下路徑有沒有帶出這個值沒人驗。高風險被代碼審擋下時提醒消失,測試照綠。這個改壞是刻意構造的,所以只列 minor。
- **建議修法:** 用真的 high 分級、沒留痕的臨時 repo 走一次被擋路徑。

## 其他查過的項目
- **掛鉤轉印:** 兩行都含「提醒」,過得了 `_cl_ok_forward_re`。
- **計劃側剝除:** 「不做」整節與「已排除」行有跳過,現有測試有覆蓋。
- **手冊 06、08、10 與筆記:** 除 F1、F2、F4 使說法不成立外,沒看到其他不一致。
- **角色卡 be-api-compat:** `--json` 只在需要時多一個 `security_gap` 鍵,舊呼叫端不受影響。
- **角色卡 be-authz:** 這次沒有新增或改動端點。
- **固定席筆記與殘留索引:** 這次沒附固定席節點;diff 沒動 `governance/residual-index.json`。
- **證據包:** 沒有 E 項可引用。
- **測試:** `-k secgap` 50 passed,沒跑全套。自己的臨時目錄已刪,repo 沒改動。
