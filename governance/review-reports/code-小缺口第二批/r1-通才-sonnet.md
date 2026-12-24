severity: major

## F1 — 派工單最外層列「各包總表」時,別席的包會被加進這一席的合計

severity: major
blocking: 是
引句:「for e in [*mine, top] if isinstance(top, dict) else mine:」
依據: repro: 直接呼叫 `_scope_lines_dispatch_block(root,"code-x","r1","a",2000)`。派工單是 `{"materials":["r1-pkg-code.patch","r1-pkg-docs.patch"],"seats":[{"auditor":"a","materials":["r1-pkg-code.patch"]}]}`,整份快照 2000 行、code 包 300 行。
```
情況一:docs 包 1700 行(兩包剛好切完整份)
放行(None)
情況二:docs 包 200 行
擋下:--scope-lines 填 2000 是整份審查材料的行數,但派工單只給 a 這一席下面這幾份…
    r1-pkg-code.patch:300 行
    r1-pkg-docs.patch:200 行
  這一席只看了這幾份 → --scope-lines 改填 500;--snapshot 照舊(好幾份…)
```
file: `scripts/lumos:28827`

- **情況一漏擋**:a 席只拿 code 包卻填整份,`sum(known)` 把總表裡的 docs 包也算進去,剛好等於 2000,於是放行。這正是本次要擋的錯。
- **情況二叫人填錯**:訊息說「這一席只看了這幾份」並要求改填 500,實際只看了 300。照做就寫進一筆改不掉的錯帳(500 ≠ 任何整份,第二次會放行)。
- **與規格不合**:做法寫的是「這一席各份補丁或筆記材料加起來的行數(拆成幾包、全部都給了這一席)」。「最外層分不出來就放行」講的是最外層列了整份快照的情形。
- **常見程度**:庫裡有 62 份派工單的最外層列了兩個以上的包,而且某一席只列其中一部分。
- **歷史帳**:我回算現有帳,沒找到因此漏擋的實例(很多舊材料在 `/tmp`,已經讀不到)。
- **改法**:「加總」與「改填」只用這一席自己的材料。最外層只用來判斷有沒有列整份;這一席沒列材料時,才退回用最外層。

## F2 — 平台根在子模組或隔壁 repo 時,風險高計劃的既有測試全被判成新測試而擋下

severity: major
blocking: 是
引句:「bad = _keeps_missing(clauses, ids, names, (lambda nm: _test_name_in_rev(rr, "HEAD", nm)) if first is None else (lambda nm: _test_exists_before(rr, first, nm)))」
依據: repro: 臨時 repo。`platforms.py.root` 分別設成 `../lib`(隔壁 repo)與子模組 `lib`,測試 `t_old` 早就提交在 lib。之後提交一份風險高計劃(`[test:t_old] [keeps]`),跑 `lumos spec-gate Projects/甲_計劃 --no-run`,新舊版各跑一次。
```
sibling   new rc 1:[spec-gate] 既有行為: ✗ — 這幾條標了 [keeps] 但測試在計劃建立前的提交樹裡不存在:S1 t_old。…改法:把 [keeps] 拿掉、在預期值表補一列…
sibling   base(49acc21a3)rc 0
submodule new rc 1:(同上訊息)
submodule base rc 0
```
file: `scripts/lumos:16856`

- **原因**:`git grep` 只查計劃所在 repo 的樹,看不到子模組內容,也看不到 repo 外的平台根。
- **後果**:改動前放行的風險高計劃,現在一律過不了。訊息還叫人拿掉正確的 `[keeps]`、補預期值表並重簽;照做後,那條既有行為會被當成新行為。
- **既有前例**:這個工具另一處(`_submodule_hit`)對「平台根跟子模組有關」是判「判不了」,不是判「沒有」。
- **範圍**:風險低那條路本來就有同樣限制,這次是把它擴到風險高。
- **改法**:到測試所屬平台根自己的 git 樹裡查;做不到時(子模組、repo 外),印「這條沒驗」照舊往下走。

## F3 — 擋下訊息建議的「改填」數字在幾種材料寫法下是錯的

severity: minor
blocking: 否
引句:「pack = {mp: c for mp, c in counts.items() if Path(mp).suffix in (".patch", ".md")}」
依據: repro: 同 F1 的呼叫方式,整份快照都是 2000 行。
```
同一個 300 行的包,最外層寫相對名、席上寫 repo 相對路徑 → 改填 600
材料是 r1-pkg-code.diff(300)加 ref.md(50) → 只列 ref.md,改填 50;--snapshot 也改成那一份
材料是 pkg-code(300)加一份讀不到的包 → 改填 300(少算)
兩包 300+1700 全給這一席,另帶參考筆記 ref.md(40) → 擋下,改填 2040
```
file: `scripts/lumos:28838`

- **後果**:這些數字一填就進帳,而且改不掉。
  - 重複計算:去重只比字串,不比實際檔案。
  - 漏算:`.diff` 不算包(庫裡派工單材料有 88 筆 `.diff`)。
  - 誤擋:整份拆包全給一席、又附參考筆記時會被擋。
- **改法**:
  - 用解析後的路徑去重。
  - 把 `.diff` 納入。
  - 有任何包讀不到時,不要給具體數字。

## F4 — 材料的相對路徑沒有接 repo 根,換目錄記帳會誤擋

severity: minor
blocking: 否
引句:「got = (_newline_count(c) for c in (_under_root(None, mp), _under_root(f.parent, mp)))」
依據: repro: 派工單寫 repo 相對路徑,兩包 300+1700 全給同一席,填 2000。
```
cwd 是 repo 根   → 放行(None)
cwd 不是 repo 根 → 兩份都「讀不到」→ 擋下
```
file: `scripts/lumos:28836`

- **後果**:手冊建議的派工單寫法是 repo 相對路徑。從別的目錄用 `--vault` 記帳時,「接目前目錄」和「接派工單目錄」兩條都讀不到,合法的記帳被擋。
- **改法**:函式本來就拿到 `repo_root`,候選路徑再加一個 `_under_root(repo_root, mp)`。

## 證據包

誤報: Eb3dd44e0245c 理由:`_newline_count` 用 `with open(...)` 讀檔,開檔前有 `is_file()` 擋掉管線與裝置,錯誤路徑也會關檔。

## 其他角度查過、沒有另列的

- **照留寬限拿掉(S5)**:`_DRIFT_ACK_LEGACY_UNTIL` 沒有其他使用者;推送檢查那條路(`as_of is None`)不看期限,行為不變。
- **型錄自檢(S6)**:`--catalog-only`、整套自檢、`--json` 三個出口都併進了沒查證的列。
- **治理統計**:新增的一格有從「缺 refuted-set」扣掉。
- **風險低那條路**:`keeps - ruled` 與淺複製分支照規格。
- **測試**:本席沒有重跑 `test_lumos.py`,上面的重現都是直接呼叫函式或跑命令列。

## 固定席節點

| 節點 | 判定與理由 |
|---|---|
| design-loop(★INVARIANT★ 處置閘第五步) | 不影響:處置閘與條款定義判定的程式沒改 |
| lumos-cli-read(search 濾 superseded) | 不影響:搜尋路徑沒改 |
| guard-kill(rc 優先序、`--json` 純度) | 不影響:`guard kill` 沒改;`check.py` 只改型錄自檢 |
| bound-tests-gate | 不影響:`code-loop check` 與合約測試挑選沒改 |
| lumos-cli-lifecycle(re-inject 保留區外內容) | 不影響:注入路徑沒改 |
| kotlin規則包 | 筆記已同步成「有一列就失敗」,跟程式一致 |
| loop-convergence-recording | `canary record` 多一條 rc2 路徑,筆記指向 canary-audit;F1、F3、F4 是這條新路徑的問題 |
| pitfalls-code-loop | 不影響:風險分級沒改 |
| 只列名的其餘節點 | canary-audit、規格閘、存量漂移守衛有改到對應行為;規格閘筆記那句 WHY 沒提 F2 的子模組與 repo 外限制。其他節點管的程式沒改到 |

## 新增殘留

答「沒有換編號或改字重問,也沒有第二代理的問答要判」。憑據:這個範圍沒改 `governance/residual-index.json`;`docs/.governance-log.jsonl` 新增 21 行,種類是 drift-check、note-reread、nodehome-check、design-loop,沒有任何一行是 residual-ask。

## 相關檔案

- `/Users/enzo/harness/lumos-toolchain-small-gaps2/scripts/lumos`
- `/Users/enzo/harness/lumos-toolchain-small-gaps2/docs/lumos-toolchain-knowledge/Projects/小缺口第二批_計劃.md`

我的臨時目錄 `/tmp/lumos-seat-work/code-小缺口第二批/通才-sonnet` 已刪除,被審的工作目錄沒有改動。

最高等級:major
