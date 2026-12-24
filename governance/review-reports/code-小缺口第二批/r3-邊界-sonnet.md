severity: major

複看結論:原本五個症狀都修掉了,但修補本身帶出兩條重大回歸,另有兩條小回歸。下面的「修前」指 5efcdc6b,「修後」指 9605df01,兩版用 `git clone --shared` 分別 checkout 實跑。

## F1 — C# 只拿方法名去翻歷史,別的類別有同名方法時,新測試會被當成早就有的而放行
severity: major
blocking: 是
引句:「return {cid: [(pl, _test_ref_hit(m, pl, methods_for) or m) for pl, m in rs] for cid, rs in refs.items()}」
依據: repro: 下列腳本(借用測試總檔的 fixture)
```
# d,kg = _mk_spec_gate_repo(<tmp>);config: platforms.cs = {root ".", profile csharp-xunit, run_cmd "true {method}"}
# 1. tests/PayTests.cs:class PayTests { [Fact] public void Rejects_Negative() }  → 提交
# 2. 計劃:- [S1] 當送出表單,系統應回 200 [test:RefundTests.Rejects_Negative] [keeps]  → 提交
# 3. 之後才新增 tests/RefundTests.cs:class RefundTests { [Fact] public void Rejects_Negative() }
# 4. lumos spec-gate Projects/甲_計劃 --no-run

[before] rc 1
  既有行為: ✗ — …測試在計劃建立前的提交樹裡不存在:S1 RefundTests.Rejects_Negative
[after]  rc 0
  條款綁定: ✓ — 1 條全標
  (沒有任何「既有行為」行)
```
file: `scripts/lumos:18128`

- **原因**:類別名在去歷史找字之前就丟掉了,而 `_test_rev_state` 是在整棵樹裡整字找,別的類別的同名方法、甚至產品程式裡的同名字都算數。
- **後果**:違反 S3(計劃建立前不存在就要擋),而且不講「沒驗」,是靜默放行。選擇點那一圈之後會跳過這條的測試。
- **風險低**:走同一個 `seek`(`_spec_gate_front` 兩條路都傳它),所以同樣放行。這一點是讀碼得知,沒另外實跑。
- **測試為何沒抓到**:`t_spec_gate_keeps_cs_dotted` 用的方法名全部唯一。
- **修法方向**:舊版本裡要求同一支檔同時有類別名與方法名;做不到就至少講「沒驗」。
- **歸因**:有證據的修復回歸(修症狀 ⑤ 帶出)。

## F2 — 子模組沒抓下來、但平台根比子模組大時,早就有的測試被擋,還叫人拿掉標記
severity: major
blocking: 是
引句:「return not any(Path(plat.get("root") or rr).iterdir())」
依據: repro: 下列腳本
```
# d,kg = _mk_spec_gate_repo(<tmp>)(單平台,root = 整個 repo)
# git submodule add <含 test_l.py::t_old 的 repo> lib → 提交
# 計劃:[test:t_old] [keeps] → 提交;lumos spec-gate … --no-run
# 再跑 git submodule deinit -f lib,重跑一次

子模組有抓:    before rc0 沒驗    after rc0 沒驗
子模組沒抓:    before rc0 沒驗    after rc1
  既有行為: ✗ — 這幾條標了 [keeps] 但測試在計劃建立前的提交樹裡不存在:S1 t_old。…改法:把 [keeps] 拿掉、在預期值表補一列
```
file: `scripts/lumos:16861`

- **原因**:只看平台根本身是不是空的。平台根是整個 repo 時一定不空,空的是裡面的子模組。
- **後果**:違反 S4 與預期值表的「子模組……資料夾沒抓下來 → 都不因這條被擋」。訊息講的「不存在」是假的,照著改會拿掉正確的標記。
- **什麼時候會遇到**:沒加 `--recursive` 的新 clone,或 `git worktree add` 開出來的新工作樹。
- **測試為何沒抓到**:第 ⑨ 條只測「平台根就是那個子模組」。
- **修法方向**:平台根底下有 gitlink 且該資料夾不在或是空的 → 歸「沒驗」。子模組有抓下來時仍照擋,症狀 ② 不會回來。
- **歸因**:有證據的修復回歸。

## F3 — 子模組裡的舊測試,只要本 repo 某支檔提到同一個字,就被擋
severity: minor
blocking: 否
引句:「return not _test_in_own_worktree(rr, plat, name)」
依據: repro: F2 同一個 repo,子模組抓回來後在 `tests/note.py` 寫一行 `# see t_old in lib`,重跑 spec-gate:修前 rc0「沒驗」,修後 rc1「不存在:S1 t_old」。
file: `scripts/lumos:16851`

- **原因**:本 repo 這邊用整字找,註解、呼叫端清單都算「測試的程式在這裡」。
- **範圍**:平台根要包住子模組,而且本 repo 要剛好提到那個名字。C# 方法段是常見字時較容易撞到。
- **歸因**:有證據的修復回歸。

## F4 — 平台根資料夾名含方括號時,本 repo 的新測試又放行了
severity: minor
blocking: 否
引句:「spec = _test_pathspec(rr, plat.get("root") or rr, plat.get("profile"))」
依據: repro: 平台 root 設 `apps/[web]`,計劃提交後才加 `t_new` 並標 keeps。修前 rc1「不存在:S1 t_new」,修後 rc0「這幾條沒驗——…S1 t_new」。
file: `scripts/lumos:16851`

- **原因**:`_test_pathspec` 把資料夾名直接塞進 `:(glob)`,`[web]` 被當成字元類,找不到任何檔。
- **影響**:有印「沒驗」,不是靜默;這種平台根很少見。
- **歸因**:有證據的修復回歸。

## F5 — 標題型測試名含星號時,早就有的測試被當成不存在
severity: minor
blocking: 否
引句:「st = _test_rev_state(rr, "HEAD" if first is None else first + "^", nm)」
依據: repro: node-jest 平台,先提交 `test('GET /api/* is rejected', …)`,再提交標 keeps 的計劃。修前、修後都是 rc1「不存在:S1 GET /api/* is rejected」。
file: `scripts/lumos:16832`

- **原因**:`_test_rev_state` 的 `git grep` 沒帶 `-F`,名字被當正規式。`_test_in_tree` 與新的 `_test_in_own_worktree` 都帶了 `-F`。
- **歸因**:有證據的原有漏查,與這次修補無關。

## F6 — 這一席多列一份參考筆記、最外層是各包總表時,原本擋得住的填錯現在放行
severity: minor
blocking: 否
引句:「mats = list((mine if mine and mine.keys() <= shared.keys() else {**mine, **shared}).values())」
依據: repro: 整份 2000 行,最外層列 pkg-a(300)與 pkg-b(1700),甲席列 pkg-a 加 ref.md(40),行數填 2000。修前擋下,修後放行。
file: `scripts/lumos:28883`

- **影響**:別席的包也被算進這一席。方向是少擋,計劃〈做法〉有寫明「有一份不在就併進來一起算」,但跟 S1「那一席的材料加起來不到就擋」有落差。
- **歷史資料**:對現有審查帳超過 1800 行的 1014 列重算,修前、修後都擋 126 列,完全一致。
- **歸因**:有證據的修復回歸(影響很窄)。

## 三問

1. **原問題修好了嗎**:五個症狀都有行為證據。
   - `-k t_spec_gate_high_keeps`、`-k t_spec_gate_keeps`、`-k t_canary_scope_lines` 在修後全綠,涵蓋警告行、子模組、內層 repo、兩邊都列參考筆記、C# 類別.方法。
   - ⑤ 修掉的同時帶出 F1。
2. **正常、錯誤與相鄰路徑是否仍成立**:不完全。F1 到 F4、F6 是新的差異。`_NsTrJudge` 內聯回去的子模組判斷、`_test_in_tree` 抽出的 `_test_pathspec`,我讀碼比對與原本等價,沒另外跑它們的測試。
3. **同一案例修前、修後**:見各條。

## 固定席、證據包與殘留

- **不受這次修補影響**:
  - guard-kill、lumos-cli-read、lumos-cli-lifecycle:修補沒碰 kill 回傳碼與 JSON、search 過濾、re-inject。
  - design-loop、bound-tests-gate:沒改處置閘與合約測試執行路徑。
  - kotlin規則包:修補沒碰 `check.py`。
- **有牽連**:
  - pitfalls-code-loop、loop-convergence-recording:行數核對只有放寬(F6),帳的格式不變。
  - 規格閘的新判斷:見 F1 到 F5。
- **超出上限只列名的節點**:沒逐篇讀。
- **證據**:`誤報: Ee270e0384dea 理由:_newline_count 用 with 開檔,而且先驗過是一般檔。`
- **殘留**:這個範圍內 `governance/residual-index.json` 沒有改動,`docs/.governance-log.jsonl` 新增的行裡沒有 residual 字樣。所以我判定沒有新增殘留,沒有問答要逐條答。

## 清理

- 我的席目錄 `/tmp/lumos-seat-work/code-小缺口第二批/邊界-sonnet` 已刪,實驗建在系統暫存的 `aa`、`bb`、`cc`、`cc-lib`、`ee` 五個資料夾也已刪。
- 第一輪實驗呼叫 `mkvault()` 時,可能在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 留下幾個隨機名稱的小資料夾。我認不出哪些是自己的,沒有刪。
