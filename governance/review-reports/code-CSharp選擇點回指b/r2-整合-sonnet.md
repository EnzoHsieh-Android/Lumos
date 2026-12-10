severity: major

我的 D1 包是計劃與總路線筆記、README、`.lumos` 設定和治理帳。我查了 3 條 finding:1 條 major、2 條 minor。所有查證都在自己的 clone 裡做,沒動 repo。修前是 07e659930,修後是 beffb40f6。

## Findings

1. 測試檔判法被修補放寬了,計劃和 skill 的描述沒跟上
   - 歸因:有證據的修復回歸。修補(組 G3)加了 `_CS_TEST_HELPER_SEGS`,只改程式,文件沒動。
   - 計劃範圍 2 和 skill 的〈哪些檔不挑〉都只寫「以大寫 T 的 `Test` 或 `Tests` 結尾」。
   - 修後的 `_cs_choice_test_name` 另外把路徑每段用 `.` 切開,段名等於 `Testing`、`TestUtilities`、`TestUtils`、`TestHelpers`、`TestCommon`、`TestSupport`、`TestFixtures` 的也算測試檔。
   - 照文件做的人會以為 `src/Shop/Testing.cs` 或 `src/MyApp/Testing/Seed.cs` 是正式碼、會被挑壞法。實際上它們被當測試檔,靜默不挑,方向是少檢查。
   - 重現:`python3.14 probe2.py <版本>`,對 `scripts/lumos` 兩版呼叫 `_cs_choice_test_name`。
   - 同一案例兩版結果:

     | 輸入 | 修前 | 修後 |
     |---|---|---|
     | `src/Shop/Testing.cs` | False | True |
     | `src/MyApp/Testing/Seed.cs` | False | True |
     | `src/MyApp.TestUtilities/F.cs` | False | True |
     | `src/MyApp.Tests.Common/B.cs` | False | True |
     | `src/Shop/Order.cs`、`MyApp.Testimonials/X.cs` | False | False |
     | `MyApp.Tests/X.cs` | True | True |

   - 修補本身(Tests.Common、TestUtilities 判成測試檔)有效,非測試檔也沒被誤判。缺的是文件。
   - `grep -rln "TestUtilities\|TestHelpers\|Tests.Common" docs/lumos-toolchain-knowledge skills README.md README.en.md` 沒有任何輸出,所以沒有文件寫到這幾個段名。
severity: major
   - blocking: 是
   - 引句:「路徑的任一段、或檔名去掉副檔名之後,以大小寫敏感的 `Test` 或 `Tests` 結尾(大寫 T;前面是什麼字都可以),就算測試檔」
   - file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:93`
   - file: `scripts/lumos:84252`

2. 開跑前檢查 ④ 的條文跟修補後的行為對不上,而且 skill 沒寫引號規則
   - 歸因:有證據的修復回歸,文件部分。引號分支是修補(組 G1)新加的,文件沒寫。
   - 計劃範圍 3 ④ 的條文是「整條字串裡沒有 `--blame-hang-dump-type` 後接 `none`」才擋。實作階段補充 (f) 和程式則是「任何一個值不是 `none` 就擋」。
   - 程式另外對引號值(`"none"`、`'none'`)擋下,訊息是「值不要加引號」。skill 的第 4 條沒寫這個,計劃和 skill 全文都找不到「值不要加引號」或「不解析引號」。
   - 習慣把值加引號的人會被擋,要靠訊息才知道原因。
   - 重現:`_choice_cs_cmd_problem` 對 `... --blame-hang-dump-type "none"`。
     - 修前:擋,訊息誤講「設成 `(沒有值)`」。
     - 修後:擋,訊息講「值帶了引號」。
   - `... --blame-hang-dump-type none` 兩版都放行(不帶引號的正常路徑沒壞)。
   - `... --blame-hang-dump-type full` 兩版都擋,字樣不變(只寫 full 的舊路徑沒壞)。
severity: minor
   - blocking: 否
   - 引句:「(各自照整詞比對),而整條字串裡沒有」
   - file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:140`
   - file: `scripts/lumos:29904`

3. 實作階段補充 (b)(k) 說到的「簽核指紋」,治理帳裡沒有任何對應紀錄
   - 歸因:有證據的修復回歸。(k) 是修補新加的。
   - (b) 寫「預期值表不改(有簽核指紋)」。(k) 寫「簽核指紋失效,要重簽」。
   - 但這份計劃在治理帳裡沒有任何 `expected-signed` 事件。
     - 查法:`grep 'expected-signed' docs/.governance-log.jsonl | grep -c 'CSharp選擇點回指'` 得 0。
   - spec-gate 判這份計劃風險高,輸出寫「推送前要簽」,表有 233 列、指紋 0d5b7c059f8b。所以現況是第一次簽,不是重簽。
   - 預期值表 S15 那條寫「自己帶 `--logger trx` 時結果檔 0 份、記跑不出結果」,但 (b) 已承認實測與此不同。要簽的表裡留著一條已知不實的列。
   - 後果:推送前會被簽核閘擋住。簽的人若照 (b) 的措辭,會以為只要補簽差異。
severity: minor
   - blocking: 否
   - 引句:「預期值表不改(有簽核指紋),差異記在這裡。」
   - file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:587`
   - file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:596`

## 沒問題的項目(都有查證)

- **[test:] 綁定:** 計劃裡所有 `t_` 開頭的測試名,在 `scripts/test_lumos.py` 都有對應的 `def`。只有 `t_choice_` 和 `t_cs_choice_fix_` 兩個是前綴寫法。
- **lint:** `lumos lint` 對計劃和總路線兩篇都是 0 問題。
- **JSON:** `.lumos/config.json` 和 `.lumos/lint-waivers.json` 能解析。config 新增的那行縮排是 3 格,只影響版面。
- **REVISIT:** 寫成 `- REVISIT:日期` 的清單行可以通過(`_REVISIT_MARK_RE` 接受項目符號前綴)。總路線的 `REVISIT:2027-01-31` 是獨立一行。
- **生效日:** `scripts/lumos:84229` 的 `_CHOICE_SINCE_CSHARP` 是 2026-12-07,計劃和 README 都沒寫死日期,所以沒有數字衝突。合併日若不是 12-06,要照範圍 8 改常數。這件事靠計劃的核對項盯,沒有 REVISIT 行。
- **README 數字:** C# 47 列(`CS-` 47 加 `CA-` 3,另有 3 列乾節點)、Kotlin 71 列(`C-` 71 列)都對得上。skill 的〈選擇點〉節存在,舊標題的錨點沒有被其他文件引用。
- **手冊指令:** `lint-waive choice:<檔>:<行> --note "不適用:<理由>"` 的旗標和前綴都存在。skill 的設定範例鍵名(`test_profile`、`platforms.<名>.profile/root/run_cmd`)跟 `load_platforms` 對得上。
- **k 的 S15 列:** `t_cs_choice_fix2_bound_skipped` 在修前和修後都過(21 passed,0 failed),所以 (k) 是文件修正、不是行為變動。
- **plan 內文與 (k):** 計劃範圍 3 內文「離開碼非 0 而無失敗結果 → 弱證據」跟 (k) 的「綁定那支被跳過 → 跑不出結果」表面不同。(k) 已交代是例外,不算新洞。

## pitfalls manifest

四條都是誤報:`with open(...)` 已確定關閉,沒有 handle 洩漏。

- 28388:`_kill_src_read`,`with open(path, "rb")`。
- 28399:`_kill_src_write`,`with open(path, "wb")`。
- 31071:`with open(t, "wb")`,外面包 `except OSError`。
- 83066:`/proc/<pid>/statm` 用 `with open(...)`。

## 圖譜鏡頭(固定席節點)

- **guard-kill:** 那兩條 INVARIANT 沒被破壞。我在修後版本實跑,`guard_kill_rc_precedence` 4 passed,`guard_kill_json_purity` 6 passed。本次改動讓共用寫檔 `_kill_src_write` 保留 CRLF。節點裡的 WHY 已寫這件事,綁了 `t_cs_choice_r1fix_crlf_shared_write`,舊的 PITFALL 也已標作廢。
- **lifecycle:** `reinject_preserves_outside` 在修後版本 3 passed,不受影響。
- **kotlin規則包:** `configs/ast-grep/kotlin-android/check.py` 改了 302 行(規則包自檢,不在我這包)。我沒有逐行驗 Kotlin 規則包自檢本身,這部分留給負責那包的席。
- **其餘固定席節點:**
  - 範圍:lumos-cli-read、pitfalls-code-loop、bound-tests-gate、測試假綠形態、design-loop。
  - 我只對照了 D1 包。沒有發現這包的改動破壞它們宣稱的行為。bound-tests-gate、測試假綠形態、design-loop 的合約測試我沒另外跑。
- **殘留:** 這次沒有新增殘留。
  - `governance/residual-index.json` 不在 46bc14c54..beffb40f6 的差異裡。
  - 同範圍的 `docs/.governance-log.jsonl` 新增行裡,含 `residual` 的行數是 0。
  - 所以沒有任何問答被換編號、改字重問,也沒有「第二個代理是不是另一個代理」的問題。
  - 範圍外的是 `docs/.governance-log.jsonl` 裡 C# 計劃的 10 筆舊記錄,只是 design-loop 等,不是殘留。

## 修復三問

1. **原問題的修復效果,有行為證據的:**
   - G1:`--blame-hang-dump-type "none"` 修前訊息誤講「沒有值」,修後講「值帶了引號」,兩版都擋。
   - G3:`Tests.Common`、`TestUtilities` 修前 False,修後 True。
   - (k):`t_cs_choice_fix2_bound_skipped` 兩版都綠,是文件修正。
   - 其餘組別(G2、G4–G11)不在我的包,沒有驗,未判定。
2. **修補處相鄰路徑仍成立,有證據的:**
   - G1:不帶引號的 `none` 兩版都放行,`full` 兩版都擋。
   - G3:`Testimonials`、`Shop/Order.cs` 兩版都不是測試檔,`MyApp.Tests/X.cs` 兩版都是測試檔。
   - 兩個 CRLF/重新注入合約測試在修後版本是綠的。我沒有拿修前版本跑 CRLF 那條。
3. **新發現的同一案例兩版結果:** 見上面的 finding 1、2 的表。finding 3 沒有兩版對照,它是治理帳狀態,不是程式行為。修前版本的帳我沒回溯,算 `0 筆簽核` 在修後版本成立。

## 未驗範圍

- `skills/csharp-idioms/SKILL.md` 的其餘條文、Systems 筆記,屬別包。我只引了跟我 D1 包直接對照的幾處。
- 計劃 180KB 的範圍 4–8 與預期值表 233 列沒有逐列對程式。
- 沒有跑全套測試,也沒有真的跑 `dotnet`。

severity: major
(最高值為 finding 1)

我建的臨時目錄 `/tmp/lumos-seat-work/code-CSharp選擇點回指b/整合-sonnet` 已刪。
