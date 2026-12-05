severity: major

# r3 邊界席審查報告（sonnet）

我審的是程式本體那一包（pkgA）。共 1 條 major、0 條 minor。

先講結論：`dotnet build` 在沒有編譯器報告的情況下失敗時，閘會判成乾淨。這是原有的漏查，不是 r3 修補造成的。r3 的統一規則和 `_lint_sarif_text`（取 SARIF 訊息文字）在我實跑的案例裡都成立，沒找到回歸。

## b1　整個方案 `dotnet build` 失敗、但至少一個專案有報告時，閘判成乾淨

severity: major
blocking: 是
引句:「至少有一份報告回 0——不看 dotnet 的離開碼(有編譯錯誤照樣有報告,錯誤就在報告裡)」
file: `scripts/lumos:cmd_dotnet_sarif`（pkgA patch 第 1548 行；在 `_lint_project_settle_ran` 與 `_lint_project_cross` 一路成立）
歸因：有證據的原有漏查（修前修後結果相同）

**失敗場景**
- 作者假設「build 失敗就一定有編譯錯誤寫在報告裡」，這個假設不成立。
- 只有編譯器（CoreCompile 這一步）的診斷會進 ErrorLog。MSBuild 層的錯誤不會進報告，例如自訂 target 的 `<Error>`、Exec 前置命令失敗、source generator 之外的建置步驟失敗。
- 方案裡專案 B 在 CoreCompile 之前就失敗，所以 B 沒有 `.sarif`。專案 A 照常產出報告，`cmd_dotnet_sarif` 就回 rc 0。
- 閘走到 `_lint_project_settle_ran`：現在那一版 `n_sarif=1`，不記環境類。
- 沒有任何 error 級結果進比對，結論是 clean、rc 0。
- 「連帶編譯錯誤」那套統一規則在這裡完全派不上用場，因為錯誤根本不在報告裡。
- B 因此整個沒被檢查，而這次提交讓整個方案編不過。
- 同時改了 B 底下的 `.cs`，也只會被標成「沒被報告涵蓋」，狀態是 rc3，不是擋。

**重現（真實 dotnet 9，實跑）**

```
All.sln = A/A.csproj + B/B.csproj
base 提交：兩個專案正常；
  .lumos/lint-project.json = {"cs":["{LUMOS} dotnet-sarif --project All.sln --out-dir {LINT_SARIF_DIR}"]}
head 提交：B/B.csproj 加入
  <Target Name="Boom" BeforeTargets="CoreCompile"><Error Text="prebuild failed" /></Target>
  並改 A/C.cs 為 `public class AC { public int X = 1; }`（無告警的小改）

lumos lint-new --diff <base>..<head>
→ 沒有新增的告警(狀態 clean)   rc=0
同一棵樹直接 `dotnet build All.sln` → "B.csproj(3,51): error : prebuild failed"，Error(s)=1
```

**修前、修後各是什麼**
- 修前 dde928c 的 `scripts/lumos`，同一個範圍：`✓ … 沒有新增的告警(狀態 clean)`，rc 0。
- 修後 7c46de2：結果相同，clean、rc 0。
- 所以這是原有漏查，不是修補回歸。

**對照**
- 我另測 B 的 `net99.0`（NETSDK1045）：整個方案連 A 都沒有報告，閘走「沒有產出任何報告」的環境類，rc3。這個沒問題。
- 只有「部分專案有報告」這個縫是漏的。

**建議修法（方向）**
- 讓 `cmd_dotnet_sarif` 記下 dotnet 的離開碼。
- 離開碼不是 0，而且各報告裡沒有任何 error 級結果時，補寫一份只含一條沒有位置的 error 的 SARIF，例如 `dotnet build exit N`。
- 這條會走現有的「沒有位置的 error」流程，不用改閘本身。

## 正向主張的證據

所有案例都用真實 dotnet 9，透過 `lumos lint-new --diff` 跑。

| claim | input | expected | before | after | comparison | attribution |
|---|---|---|---|---|---|---|
| 統一規則：沒改的檔多一條 error 會擋 | 單一 csproj，Util.cs 的 `Add` 加第三個參數，沒改的 Program.cs 呼叫處編不過 | blocked，列出 `src/Program.cs [CS7036]` | 未跑 | blocked，rc 1，有放行指令 | 符合預期 | 修後行為；r3 規則的 repair 例 |
| 改動前就有的 error 不誤算成新增 | base 的 Program.cs 已呼叫不存在的 `Util.Missing()`（本來就編不過），head 只在 Util.cs 加一個方法 | clean | 未跑 | clean，rc 0 | 符合預期 | preserve 例，修後 |
| 改名路徑身分對得上 | `git mv src/Util.cs src/Helpers.cs`（R100），檔內有既有 CS0168 | clean | 未跑 | clean，rc 0 | 符合預期 | preserve 例，修後 |
| 中文加空白檔名印出正確 | 新增 `src/測 試.cs`，內含未使用變數 | blocked，檔名原樣顯示，放行指令有加引號 | 未跑 | `src/測 試.cs:1 [CS0168]`，放行指令 `--file 'src/測 試.cs'` | 符合預期 | 消毒沒有印壞中文與空白 |
| `-k t_cs_gate_project_error_unified` | 該測試共 33 項 | 全綠 | 未跑 | 33 passed、0 failed | 通過 | 只證明那些案例 |
| 報告資料夾路徑含特殊字元 | 直接跑 `dotnet-sarif --out-dir`，路徑分別含 `'`、`$(x)`、空白、中文、`#`、`&` | rc 0 且產出 `.sarif` 與 `.covered` | 未跑 | 六種都 rc 0，產出兩個檔 | 符合預期 | 修後；逗號、分號、百分號另被擋下，我沒再測 |

**檔案命令路徑（不帶 locless）的行為**
- 我逐行對照 `_lint_sarif_text`、`_lint_sarif_claims` 與被取代的舊解析。
- v1 與 2.1 的訊息取法等價，都截 120 字，不套 `strip_root`。
- 唯一差別：舊程式在 message 是 list、或 text 不是字串時會丟 `AttributeError`／`TypeError`，現在轉成字串。這比較寬鬆，不是壞行為。
- 新增的 `level` 欄位，我追了 `_lint_run_and_parse` 的呼叫點（約 45759、46199、47984、70247 行），沒看到有人用 claim 的鍵集合做比對。

**pitfalls manifest**
- 四條都是 `open(` 的「檔案 handle 有沒有 with」。
- 在 diff 裡逐一對過，全是 `with open(...)`。判誤報。

**固定席節點（逐組答）**
- guard-kill、bound-tests-gate、design-loop、lumos-cli-read、lumos-cli-lifecycle：不影響。
  - 這份 diff 沒碰 guard kill 的 rc 優先序與 `--json`，沒碰 bound-tests 的跑測試邏輯，沒碰處置閘、search 預設排除，也沒碰 re-inject 的 sentinel。
  - `_isolated_worktree` 改的是例外與收尾路徑，guard kill 共用，但正常路徑的呼叫序列沒變。
- pitfalls-code-loop、reversibility-governance-ledger、loop-convergence-recording：只受「風險掃描併發型樣改窄」影響。
  - 新正則 `(?<![\w.])threading\.` 與 `global\s+(?!using\b)\w+` 我走過 `global using Foo` 與 `global using_count` 兩個輸入，行為正確。
- 殘留索引那段：這份 diff 不含 `residual-index.json` 與 governance-log，我沒有資料可核對，**未判定**。

## 未驗範圍

- 沒跑不帶 `-k` 的全套測試。
- 沒逐道改壞測試，所以沒驗「作者說的每個判斷各改壞一次都會紅」。
- 沒驗 SIGTERM 與 Ctrl-C 的中斷路徑，以及 `_isolated_worktree` 例外路徑真的收得掉「初始化中」的鎖。這兩條我只讀了程式。
- 沒驗 `TMPDIR` 含百分號（會被擋下並走環境類）。
- 沒驗 `scripts/lumos` 是 wrapper 腳本的消費專案：N3 提醒可能對它誤報，我只看程式，沒有重現。

暫存目錄 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/邊界-sonnet` 已刪。
