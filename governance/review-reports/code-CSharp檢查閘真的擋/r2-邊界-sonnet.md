severity: major

## 圖譜鏡頭(固定席節點)

- **guard-kill、design-loop(合約 `t_guard_kill_rc_precedence`、`t_guard_kill_json_purity`、處置閘第五步)**:不影響。這份 diff 沒有動 guard kill 的 rc 優先序,也沒有動 `--json` 輸出,更沒有動設計審的處置閘。`_lint_new_wt_json` 只多兩個欄位(`uncovered`、`suppressed_new`),鉤子只讀既有欄位。
- **bound-tests-gate(`code-loop check` 逐支真跑綁定測試)**:不影響。diff 沒有碰這段邏輯。
- **lumos-cli-lifecycle(re-inject 只覆蓋 sentinel 之間)**:不影響。沒有碰安裝與注入。
- **lumos-cli-read(search 預設排除 superseded)**:不影響。
- **pitfalls-code-loop、reversibility-governance-ledger、loop-convergence-recording(RISK 節點)**:`_PITFALL_DIFF_PATTERNS` 的併發正則改窄,我查過邊界。`global using` 與 `System.Threading.Tasks` 不再誤中,`global using_count`、`threading.Lock()`、`lock (` 照中,沒有誤吞 Python 的型樣。帳面新增的 `uncovered`、`suppressed-new` 是提醒類事件,不碰放行計數。
- **殘留問答那段**:這份 diff 沒有動殘留索引與問答編號。機器附註自己說算不出來(時間預算用完),所以我沒辦法比對編號、判定與 checker,只能答「diff 內看不出換號或改字重問」,這句不是核對過的結論。

## pitfalls manifest

四條都是 `open(` 的「檔案 handle 有沒有確定 close」。我取修後版本的對應行核對過:行 46864、47699、47753、70578 全部都是 `with open(...)`,判定為**誤報**。

## 發現

### b1 沒有位置的編譯錯誤:基準版沒有任何報告、或起點是空樹時,整條被丟掉,判成乾淨

severity: major
blocking: 是
引句:「if c.get("nofile") or cov_h is None or cov_b is None:      # 沒有位置的錯誤不在任何清單裡:兩邊都有報告就比」
引句:「if not empty_base:             # 起點是空樹:沒有「改動前」可比連帶的錯誤」
file: `scripts/lumos`(修後版本)`_lint_project_cross` 與 `_lint_project_settle`。這兩段在 r2-pkgA 的 hunk `@@ -47325,29 +47630,297 @@` 之內,我沒有取到修後版的絕對行號。

具體場景:
- 現在那邊的建置只多出一條沒有位置的 error,例如 CS5001「沒有進入點」。
- 有兩種情形,這條 error 會被丟掉:
  - 起點是空樹(CI 新分支首推、拿到全零的起點)。這時 `_lint_project_settle` 完全不呼叫 `_lint_project_cross`。
  - 基準版沒有任何報告,例如這次才第一次加進 C# 專案。這時 `_comparable` 回 `n_h > 0 and n_b > 0`,基準 `n_b == 0` 所以不可比。
- 同一個建置若是「有位置」的錯誤,同樣兩個情形都會擋下(CS1002 擋)。
- 計劃 S2 寫「起點是空樹時現在那一邊的告警 應 全算新增」,S14 寫「兩邊都至少有一份報告才比」。這裡的沒有位置錯誤跟有位置錯誤不一致,編不過的提交被判 clean、rc0。

重現(在我的複本跑,fake 是 `t_cs_gate_*` 用的假建置工具,`_csg_case` 與 `_csg_verdict`):
- 空樹起點:`lv = _lint_new_verdict(root, f"{_EMPTY_TREE_SHA}..{head}")`,head 版多一條 `{"rule":"CS5001","level":"error","noloc":True}`。結果 `status=clean`、`new=[]`。同一個專案換成有位置的 `// ERR:CS1002`,結果 `blocked ['CS1002']`。
- 第一次加 C# 專案:base 只有 README.md,head 加 `New/Foo.cs` 與一條沒位置的 error。結果 `clean`、`new=[]`、`uncovered=[]`。換成有位置的 ERR,結果 `blocked ['CS1002']`。

**歸因:有證據的原有漏查,而且修補只補一半。**
- 修前版 a550acc 的 lumos,配同一份假建置工具:
  - 空樹起點:`clean []`
  - 正常範圍(基準版有報告):`clean []`
- 修後版:
  - 正常範圍:`blocked ['CS5001']`(修成了)
  - 空樹起點:`clean []`(沒修到)
- 所以「修補在正常路徑有效」成立;空樹與基準版沒報告這兩個角落沒有行為證據,而且我實測仍是假乾淨。

### b2 整專案宣告檔壞掉時,只刪檔或只改測試檔的提交,不會記成環境類,靜默回 no-files

severity: minor
blocking: 否
引句:「if not (_lint_new_declared(repo_root) or proj or proj_err):」
引句:「if not pairs and not proj_run:」
file: `scripts/lumos`(修後版本)`_lint_new_tools`,在 r2-pkgA 的 hunk `@@ -47061,68 +47347,80 @@` 的 `@@ -47267,47 +47565,54 @@` 一帶。

具體場景:
- `.lumos/lint-project.json` 是壞 JSON。
- 這次提交只刪了 `Lib/Foo.cs`(`Lib/Bar.cs` 沒改,但依賴它)。
- 壞宣告讓 `proj={}`,所以 `proj_run` 為空。`pairs` 也空,於是 `no-files` 早退(rc0)。
- 作者的宣稱是「讀不了也算有宣告,記成環境類、不靜默跳過」。這個場景沒有成立。
- 同一份壞宣告,只改 `.cs` 時會是 env-unavailable。

重現:我在複本跑 `_lint_new_verdict`。
- 刪檔場景:`status=no-files`、`reason=這次改動沒有要掃的程式碼檔或依賴宣告檔`、`undone=[]`。
- 對照組:改 `.cs`,結果 `env-unavailable`。
- 「只改測試檔」那條我是照程式路徑推的,沒有另外跑。

**歸因:有證據的原有漏查。**整專案宣告是本分支新增的,修前沒有這段;這是修補後仍留著的缺口,不是回歸。`lint-check` 與健檢仍會對壞檔報錯,所以影響面小。

### b3 新增告警的主列表印出外來檔名、規則代號、訊息時沒有消毒;新加的 `_lint_show` 只套在 uncovered 與 suppressed 那幾行

severity: minor
blocking: 否
引句:「print(f"  - {c.get('file')}:{c.get('line')} [{c.get('rule')}] {str(c.get('message', ''))[:_LINT_MSG_SHOW]}", file=stream)」
file: `scripts/lumos`(修後版本)`_lint_new_cli_items`(r2-pkgA 的 hunk `@@ -44868,20 +44898,53 @@` 之內)。`_cl_say_lint_block` 同理。

具體場景:
- 專案路徑 `Lib/\x1b[31mX.cs` 的告警,檔名與規則代號經整專案報告進到 `new`。
- 我實測:擋下文字原樣印出 ESC 控制字元。同一輪新加的 `uncovered` 與 `suppressed_new` 行則已用 `_lint_show` 消毒。
- 整專案報告的檔名與規則代號是外來字串,卻只在新增的幾行消毒。這個專案的威脅模型把外來文字回顯列為放行,所以只給 minor。

**歸因:未判定。**檔案命令那條路修前就有同樣的列印行(有證據的原有行為)。整專案路徑把更多外來字串送進這行,是新增的暴露面,我沒有在修前版跑對照。

## 三問

**① 原問題的修復效果,有何行為證據?** 有兩項,都是修前、修後對照。
- 沒有位置的 error:同一份假報告,修前 `clean`,修後正常範圍 `blocked ['CS5001']`。
- 路徑邊界:空白、中文、分號、逗號、單引號、`&$`、`#`、`+?` 在真實 `_lint_new_verdict` 都比對正常。含反斜線的目錄名會判成 uncovered / not-checked,偏向保守。

真的 dotnet 9.0.117 輔助驗證:
- 含空白與中文的路徑,以及含 `$(x)`、`'`、`@a(b)` 的樹路徑,都能產出 `.sarif` 與 `.covered`。
- 解析出的 CS5001 沒有位置,被收成專案層級。
- CS0168 檔名與涵蓋清單路徑完全對得上,涵蓋清單有 BOM 也處理得了。
- 專案目錄名含 `%41` 或 `%25` 時,dotnet 自己就壞了(NETSDK1004)。lumos 以 rc2「擋下」的方式失敗,變成 env 類,不是乾淨。

**② 修補處的正常、錯誤、相鄰路徑是否仍成立?** 大致成立,例外是 b1、b2。
- 刪檔觸發建置:刪 `Lib/Foo.cs` 讓沒改的 `Bar.cs` 編不過,`blocked CS0246`,正確。
- 只改測試檔,連帶錯誤照擋,正確。
- `_lint_new_changed_files` 的重構,我逐個狀態對照:R/C/D/A/M 輸出與舊版等價。
- 基準版沒有報告但現在有涵蓋清單時,判成 `not-checked`,偏向保守。
- N2 正則的邊界我讀過:`mydotnet`、`dotnet format`、`dotnet.exe msbuild`、`sh -c "..."` 全部符合預期,測試也有釘。

**③ 同一案例修前、修後各是什麼?**
- b1:修前 clean(空樹、正常範圍都是),修後正常範圍 blocked、空樹仍 clean。
- b2、b3:修前沒有對應機制(b2),或兩版輸出行相同(b3,我沒在修前版跑對照)。

## 證據表

| 項目 | claim | input | expected | case_source | before(a550acc) | after(dde928c) | comparison | attribution |
|---|---|---|---|---|---|---|---|---|
| 沒有位置的 error | 正常範圍被擋 | 現在多一條 CS5001 | blocked | `_csg_case`,head extra noloc | clean | blocked | 改善 | 修復有效 |
| b1 空樹 | 空樹起點應算新增 | `EMPTY..head` 加 CS5001 | blocked | 同上 | clean | clean | 無變化 | 原有漏查 |
| b1 新專案 | 首個 C# 專案應算新增 | base 無 .cs、head 新增 Foo.cs 加 CS5001 | blocked | `_csg_case` | 未跑 | clean | 缺修前對照 | 未判定 |
| b2 | 壞宣告記環境類 | 壞宣告加只刪檔 | env-unavailable | 手建 repo | 無此機制 | no-files | 不成立 | 原有漏查 |
| b3 | 新增主列表消毒 | 路徑含 ESC | 無 ESC | `_csg_case` | 未跑 | 原樣印出 ESC | 兩版同行 | 未判定 |

## 未驗範圍

- 沒有跑完整的 `t_cs_gate_*` 測試集。
- 沒有做變異實驗,例如 `a not in vskip` 或 `realpath` 變體。macOS 的 `/var` 到 `/private/var` 符號連結讓 `realpath` 變體被測試釘住,Linux 上可能釘不住,我沒有驗證。
- 殘留問答的鏡頭因機器附註算不出來,沒有核對。

臨時目錄我已刪除,且只刪我自己建的。我的複本 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/邊界-sonnet` 以及測試在系統暫存區留下的 `gctl-*` 都清了,再查沒有殘留。
