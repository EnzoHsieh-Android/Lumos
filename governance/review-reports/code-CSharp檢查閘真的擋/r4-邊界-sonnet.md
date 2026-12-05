severity: minor

整體判斷：我沒找到「建置其實失敗、閘卻判乾淨」的洞。我用 .NET 9.0.117 實跑了 20 多種情境。

- **會失敗的建置都被抓到。** 涵蓋編譯錯誤、還原失敗(NU1101)、`Exec` 離開碼、`<Error>` 步驟,以及 `TreatWarningsAsErrors`。
- **檔名與 `#line` 也能對上。** 檔名含空白、`%`、`#`、`;` 與中文都能對上。`#line` 對映路徑也沒有重複合成。
- **誤擋情境沒出事。** 改別的檔時既有錯誤能抵掉,改動前就壞的專案也一樣。
- **涵蓋清單核對符合設計。** 整份編譯器報告都沒有時,改到的檔會被列成「沒檢查到」,不是乾淨。

我找到四條 minor。第一條是修補自己引入的誤擋,其餘是邊角。歸因欄寫「修補自己引入」的,是修前版本沒有這些函式,修前結果見各條。

## b1 看不懂格式的錯誤行會連節點編號一起收,編號一變就被當成新增錯誤
severity: minor
blocking: 否
引句:「return {"rule": "LUMOS-BUILD-ERROR", "file": None, "rel": None, "line": 0, "message": ln} if re.search(r"\berror\b", ln, re.I) else None」
file: `scripts/lumos:_dotnet_build_log_line`(HEAD de7bdb3 的對應段落)

- **失敗場景:**
  - 正則對不上的 error 行(程式碼欄不是「字母開頭、只含字母數字與點」,例如 `error 5:`、`error CA-1:`、大寫 `Error`)會走後備分支,整行原樣收進訊息。
  - 這一行含行首節點編號(`2:6>`)。同一個錯誤的編號會隨建置圖改變,兩邊訊息就不同,改動前就有的錯誤被判成新增。
  - 能解析的行,正則會把編號去掉,不受影響。
- **重現:** `/tmp` 臨時 repo,`lib.csproj` 的 `Exec` 印 `tool.sh: error 5: weird failure` 後 `exit 3`。
  - 對照組只改 `app/P.cs`:`lint-new` 回 clean。
  - 實驗組讓 `app.csproj` 加 `ProjectReference` 指向 lib、再改 `P.cs`:blocked,新增一條 `[LUMOS-BUILD-ERROR] 2:7>tool.sh : error 5: weird failure [lib/lib.csproj]`。
  - 基準版的紀錄是 `2:6>…`,現在版是 `2:7>…`,身分不同。
- **歸因:** 修補自己引入的新問題。
  - 修前版本(7c46de2)沒有紀錄檔解析。
  - 同一個實驗組修前回 rc3 `env-unavailable`,不擋。
  - 修後的對照組仍是 clean。
- **怎麼補:** 後備分支也套用 `(?:\d+(?::\d+)?>)?` 去掉行首編號。
- **測試缺口:** 現有測試的後備行案例沒有帶節點編號。

## b2 同一個資料夾連跑兩次轉接指令,第二次會刪掉第一次合成的建置錯誤
severity: minor
blocking: 否
引句:「for name in (_DOTNET_BUILD_LOG_NAME, _DOTNET_BUILD_SARIF_NAME, _DOTNET_BUILD_COVERED_NAME):」
file: `scripts/lumos:_dotnet_sarif_prepare`

- **失敗場景:**
  - 一條宣告命令用 `&&` 或 `;` 串兩次 `dotnet-sarif`,輸出到同一個 `{LINT_SARIF_DIR}`(兩個方案寫在同一條命令)。
  - 第二次 `prepare` 會刪掉第一次的 `lumos-build-errors.*` 三個固定檔名。
  - 第一次建置出現「有編譯器報告、但另有專案在編譯前失敗」時,那條錯誤整個消失。
  - 第一次有報告所以回 0,`&&` 會接著跑第二個。
- **重現:** `repo2`(`lib` 的 `Exec` 失敗、`app` 正常)的 `s.sln` 與另一個乾淨專案依序輸出到同一資料夾。
  - 第一次後資料夾有 `lumos-build-errors.sarif`。
  - 第二次後該檔不存在,命令列也都回 0。
- **歸因:** 修補自己引入的新問題,修前沒有合成檔。
- **補充:** 文件寫的做法是「每個副檔名的每條命令各有自己的資料夾」,所以只有串接寫法會中。

## b3 報告資料夾路徑含 `=` 時,建置紀錄檔悄悄寫去別處
severity: minor
blocking: 否
引句:「f"-flp9:LogFile={os.path.join(out_abs, _DOTNET_BUILD_LOG_NAME)};ErrorsOnly;Encoding=UTF-8", *(extra or [])]」
file: `scripts/lumos:cmd_dotnet_sarif`

- **失敗場景:** `--out-dir /x/o=eq` 時,MSBuild 把 `LogFile` 在 `=` 處截斷,日誌被寫成一個叫 `o` 的檔案。
  - 資料夾裡沒有 `lumos-build-errors.log`。
  - 離開碼仍是 0,因為有編譯器報告。
  - 建置工具自己的錯誤全部消失。
  - `_DOTNET_SARIF_BAD_CHARS` 只擋 `, ; %`。
- **同類:** `"` 與 `|` 也會壞,但會 rc 2、響亮失敗,不算悄悄。
- **觸發條件:** 閘自己的暫存路徑不會有 `=`,所以只有手動用 `--out-dir` 或暫存目錄含 `=` 時才中。
- **歸因:** 修補自己引入。可以把 `=` 加進擋字元,或檢查日誌檔有沒有出現。

## b4 測試抓不住「同名舊報告被重寫」的判法
severity: minor
blocking: 否
引句:「fresh = sorted(name for name, sig in _dotnet_sarif_listing(out_abs).items() if before.get(name) != sig)」
file: `scripts/lumos:cmd_dotnet_sarif`;測試在 `r4-pkgB-tests.patch` 的 `t_cs_gate_dotnet_build_errors`

- **改壞實驗:** 把比較改成 `if name not in before`(只看檔名)。
  - 重用同一資料夾連跑兩次時,第二次回 2,真碼回 0。
  - 現有測試不會紅:舊報告案例用的檔名 `Old__…` 假 dotnet 從不重寫,每次也都用新資料夾。
- **影響範圍:** 重用資料夾是計劃點名要驗的角度,但閘本身不會重用,所以只傷手動使用。
- **歸因:** 修補自己引入。

## 另外兩個小點

- N2 正則(`_LINT_SHAPE_DOTNET_RE`)會把 `dotnet build-server shutdown` 當成 `dotnet build`,印出不必要的提醒。只是提醒,不改退出碼。
- pitfalls manifest 8 條 `open(`(`scripts/lumos` 46882、47720、47775、70662、70677、70688、70693、70705)我逐條看過,全是 `with open(...)`,判誤報。

## 固定席節點(guard-kill、bound-tests-gate 等 7 個)

這份 diff 動的是新增告警閘與轉接指令,沒碰這些合約的行為,不影響。

- guard kill 的 rc 優先序與 `--json` 純度:沒碰 `cmd_guard_kill`。
- search 排除 superseded:沒碰。
- 綁定測試必跑:沒碰。
- re-inject byte-equal:沒碰。
- 處置閘第五步:沒碰設計審的審材判斷。
- 三個 RISK 節點(pitfalls-code-loop、reversibility-governance-ledger、loop-convergence-recording):`_PITFALL_DIFF_PATTERNS` 的併發型樣只是變窄(`threading.` 前不能接點或識別字元、`global using` 不算)。我用 `dotnet build-server`、`global using_count` 這類輸入走過,行為如描述。
- 殘留問題:圖譜鏡頭檔寫「算不出來」,我沒有驗到換編號重問,也沒有證據。

## 三問

1. **原問題的修復效果:** 已驗到行為證據,下表。
2. **正常、錯誤與相鄰路徑是否仍成立:** 是,下表第 4、5 列與 b1 的對照組都成立。
3. **同一案例修前修後:** b1 已給出,修前 rc3 `env-unavailable`,修後 blocked,對照組修後 clean。b2、b3、b4 修前沒有合成機制,修前結果「不適用」。

| claim | input | expected | before(7c46de2) | after(de7bdb3) | attribution |
|---|---|---|---|---|---|
| 另有專案在編譯前失敗、其他專案有報告時被擋 | `repo5`:sln 內 `bad.csproj` 新增不存在套件 | blocked,點名 `bad/bad.csproj` NU1101 | 未判定(修前版沒另跑) | blocked,新增 1 條 NU1101,另列 `bad/B.cs` 沒檢查 | 修復有效,案例見 `r4-pkgB-tests.patch` 的 `t_cs_gate_dotnet_build_errors` |
| `Exec` 離開碼 3 的建置失敗不被吞 | 管線中 `echo ...; exit 3` | 合成 MSB3073 | 修前無紀錄解析 | `lumos-build-errors.sarif` 有 MSB3073 | 修復有效 |
| 兩邊同一個錯誤抵掉 | base 有編譯錯誤、head 只改 `Q.cs` | clean | 未判定 | clean | 保持 |
| 路徑含空白、`%`、`#`、`;`、中文 | `d ir/My File%20x.cs` 等三檔各帶 error | 3 條新增 | 未判定 | 3 條正確、路徑對得上 | 保持 |
| 離開碼 1 且無任何報告 | `MSB1009` 類 | 補合成檔與空涵蓋清單 | 修前只回 2 | 合成檔照寫、改到的檔列「沒檢查到」 | 修復有效 |

未驗範圍:

- 多節點與真並行時節點編號是否漂移。我只量到結構變動造成的 `2:6`、`2:7`。
- Windows 路徑。
- 真正逾時被殺時紀錄檔寫到一半的狀態。我只讀碼確認閘走 env,沒實殺。
- 十萬條以上的超大報告。
- 全套 `t_cs_gate_*` 沒在對話裡跑,只讀了測試碼。

暫存已用 `rm -rf /tmp/lumos-seat-work/code-CSharp檢查閘真的擋/邊界-sonnet` 清掉。
