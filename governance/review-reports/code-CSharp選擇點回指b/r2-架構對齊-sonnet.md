severity: minor

我只讀了修補差異裡的程式碼部分和 `scripts/lumos` 的鄰居程式,沒有逐段讀完測試檔差異。文件類(i1–i6)沒有核對。

**第 1 問:分層與依賴方向。對齊。**
- 修補把所有「只看某語言」的寫死判斷改成查語言表 `_CHOICE_LANGS`,沒有 C# 邏輯漏進共用核心。例子:新欄位 `legacy`、`ref_last_dot`、`strict_utf8`,和 `_unseen_choice_lines` 改用 `manual_always` 取語言標籤。
- 共用核心 `cmd_guard_kill` 裡新加的停止檢查,以 `cr is not None`(C# 跑法開關)把關,形式和同處既有的 `cr.base_red` 一樣。
- `_choice_cs_stop_check` 的寫法,和鄰居 `_kill_merge_halt_check`、`_KillHooks.between` 一致。鄰居是 `scripts/lumos:32007` 的 `should_stop` 判斷加 `raise _KillHalt()`,以及 `scripts/lumos:30385`。
- `_choice_scan` 呼叫改成對 Kotlin 也帶 `lang=lang`。`scripts/lumos:83123` 的預設值就是 `"kotlin"`,所以行為相同。
- `_RULEPACK_SAMPLE_RE` 搬到語言表之後,只剩一份定義。它的使用處都在函式內,執行時才讀,所以搬動安全。
- 殘留的 `or "kotlin"` 退回值(`scripts/lumos:84766`、`84846`、`86732`)是修補之前就有的,不算新增。

**第 2 問:命名與錯誤處理。大致對齊,有兩條 minor。**
- `_choice_cs_cmd_problem` 仍然回傳原因字串清單,不丟例外。這和 `_choice_cs_no_result` 等鄰居一致。
- `_cs_choice_test_name` 回傳布林值,和語言表 `test_extra` 的呼叫方式一致。
- `strict_utf8` 這個欄位現在身兼兩職:掃描讀檔、`cmd_guard_kill` 讀目標檔。註解已更新,結構是對的。

**第 3 問:第二種做法。沒有引入新的讀檔、跑子程序或消毒機制。**
- 唯一的分歧是 trx 符號連結(見下面 finding 1)。
- 其他修補都沿用現成的 `_KillHalt` 路徑和語言表。

### Finding 1:trx 結果檔拒收符號連結,對照的 JUnit 讀法沒有

severity: minor
blocking: 否

歸因:有證據的修復造成的新分歧,也就是這次修補讓兩處讀結果檔的做法不再一樣。

引句:「files = sorted(q for q in Path(rdir).rglob("*.trx") if not q.is_symlink() and q.is_file())」

- 對照的 Kotlin 結果檔讀法 `_choice_merge_facts` 還是 `if p.is_file()`,會跟隨符號連結。
- 對照:`scripts/lumos:30529`。
- `_choice_trx_read` 的 docstring 還寫著「防護沿用合併快篩讀 JUnit 結果檔那一組」,現在已經不成立。
- 建議二選一:兩邊一起拒收符號連結,或把 docstring 改成「另加拒收符號連結」。
- 這不是第二種做法,只是同一組防護的兩份實作不同步。

### Finding 2:新增測試的命名不照鄰居的 `fix<N>` 慣例

severity: minor
blocking: 否

歸因:有證據的修復造成的新分歧。

引句:「def t_cs_choice_r1fix_strict_utf8_table():」

- 同一批既有的 C# 選擇點測試都叫 `t_cs_choice_fix_*`、`t_cs_choice_fix2_*`、`t_cs_choice_fix3_*`、`t_cs_choice_fix4_*`。修補新增的 14 支叫 `t_cs_choice_r1fix_*`。
- 對照:`scripts/test_lumos.py` 中 `t_cs_choice_fix2_trx_limit_reason`、`t_cs_choice_fix4_wording`。
- 只是命名分歧,不影響行為。

### 三問的行為證據

做法:取修前 `07e659930` 和修後 `beffb40f6` 的 `scripts/lumos`,在同一支載入腳本裡各跑一次。腳本和結果檔都已刪除。

| 案例 | claim | input | expected | before | after | attribution |
|---|---|---|---|---|---|---|
| G2(派工詞對照表;下同) | repair | `_cs_strip_spans("@"*100000)` | 1 秒內完成 | 19.64 秒 | 0.0 秒 | 有證據的修復 |
| G3 | repair | `src/MyApp.Tests.Common/B.cs`、`MyApp.TestUtilities/F.cs` | 判成測試檔 | 都是 False | 都是 True | 有證據的修復 |
| G3 | preserve | `MyApp.Testimonials/X.cs`、`src/Shop/Order.cs`、`MyApp.Tests/X.cs` | False、False、True | False、False、True | False、False、True | 修前也成立,正常路徑仍成立 |
| G1 | repair | `--blame-hang-dump-type "none"` | 擋,訊息講引號 | 擋,但訊息說「(沒有值)」 | 擋,訊息講「值不要加引號」 | 有證據的修復 |
| G1 | preserve | 值為 `none`、值為 `full` | 前者放行,後者擋且訊息不變 | 放行、擋 | 放行、擋(訊息逐字相同) | 修前也成立,正常路徑仍成立 |
| G7 | repair | 指向資料夾外檔案的 `x.trx` 符號連結 | 不被讀 | 讀到 0 份 | 讀到 0 份 | 未判定 |

G7 未判定的原因:我拿一個非 XML 檔當連結目標,修前也讀到 0 份,所以區分不出有沒有修好。

### 未驗範圍

- 沒有跑 G4(停止旗標)、G5(Serilog 規則)、G6(具名 `out`)、G8(CRLF 寫回)、G9、G10、G11。
- 理由是它們要 `dotnet`、`ast-grep` 或整個 repo 的測試環境,沒有現成的修前版本證據。
- 這些只是靠讀程式判斷結構對齊,沒有行為證據,不能算已驗。
- 兩個提交都在 `finish-order-r2-2026-12` 之外的分支上,我不判整體無回歸。

不對齊共 2 條,其中 major 0 條。
