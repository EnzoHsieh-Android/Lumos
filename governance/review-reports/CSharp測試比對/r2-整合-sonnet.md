severity: major

1. `guard-run` 事件欄位不夠支撐 RETIRE-IF 與〈到期重看〉的量法
severity: major
blocking: 是 — 照計劃的量法算不出「修掉率」,S44 沒測模式、分支與 `range_end`。
引句:「同分支之後還有推送(之後有同分支的彙總事件)」
file: `scripts/lumos:1936`
- 計劃說 block 與 warn 的專案分開算。現在 off 模式也會記事件,可是事件裡沒有 block/warn/off 的模式欄。
- 計劃用「同分支之後還有推送」來定義「修掉」,但事件沒有分支 `ref`。`_gate_event_build` 只在傳入時才寫 `ref`,`_codeloop_lint_new_step` 沒有分支參數。
- `range_end` 沒有載體。`_lint_new_guard` 回傳的 dict 只多 4 個鍵(notes、unseen、stats、比過清單),裡面沒有 tip。

2. 專案沒宣告測試平台時,單跑 `lumos test-guard` 會漏掉 C# 的「沒比過」
severity: major
blocking: 是 — 與計劃自己的「一定報」原則矛盾,獨立 CLI 路徑沒人補,也沒有條款或測試守。
引句:「cs-no-tool 不論有沒有宣告」
file: `scripts/lumos:88242`
file: `scripts/lumos:59315`
- `_unseen_files` 在 `memo["decl"] is None` 時直接回 None。`cmd_test_guard` 於是得到 `unseen=None`,JSON 的 `unseen` 就是 null。
- 推送路徑有 `_cl_say_lint_guard_notes` 補上,獨立 CLI 路徑沒有。

3. 〈要改的既有測試〉清單漏了 `t_honest_code_loop_ok_names_unseen`
severity: major
blocking: 是 — 該測試在計劃改完後必紅,簽名清單沒列,改測試檔簽名時會漏。
引句:「.cs 正式碼照舊由誠實層唸」
file: `scripts/test_lumos.py:164514`
file: `scripts/test_lumos.py:128157`
- 該測試斷言 `"作弊比對 2 支 .cs" in ln2`,用的是非測試 `.cs`(`_HONEST_CS0/1`,含改名與刪除的二進位檔)。計劃(範圍 1、S36)改成不再逐個列非測試 `.cs`。
- `t_honest_unseen_step_edges` 和 `t_honest_unseen_new_branch_zero_start` 用的 `last_lint_new` 樁沒有 `guard` 鍵,也可能受影響。這兩支需要實跑確認。
- 清單其餘項目我都對過,吻合:`t_lint_new_test_guard_failure_blocks` 的 4 處替換加 1 處直呼(上方 file 第二筆),以及 79 處 `_tqg_cands` 呼叫。

4. 〈不做〉與範圍 1、9、S36 自相矛盾
severity: minor
blocking: 否 — 需統一說法,不影響其他條款成立。
引句:「.cs 正式碼照舊由誠實層唸」
- 〈不做〉第 307 行說非測試 `.cs` 照舊由誠實層唸「沒比過」。範圍 1 和 S36 說非測試 `.cs` 不逐個列,只留一句 `_TG_LIMITS`。
- 照範圍 1、S36 實作,推送彙總就完全不再提到 `.cs` 正式碼的改動。請統一成其中一種說法。

5. off 模式的行為與回退段
severity: minor
blocking: 否 — 屬於回退與舊否決比對的漏列,不改變主設計。
引句:「off 只是不擋、不印」
file: `scripts/lumos:89641`
file: `scripts/lumos:89652`
file: `scripts/lumos:47763`
- 計劃讓 `_lint_new_off` 帶 `out["guard"]`。但 `_cl_say_lint_guard_notes` 沒有狀態閘,既有的 no_baseline 分支在 off 模式下會開始印字,違反「off 只是不擋、不印」。
- 回退段沒列 `_lint_new_off` 這處改動。
- 〈舊否決比對〉漏了 test-guard 節點 WHY 第 19 行:off 模式只在有候選或出錯時才寫帳。`guard-run` 在 off 模式也寫帳,會違反它。釘住這行的測試是 `t_lint_new_warn_off_and_relax`。

6. 治理帳的「至多 3 筆」不成立,寫入政策也沒交代
severity: minor
blocking: 否 — 屬量法與政策交代不足,不阻擋主設計。
引句:「所以一次推送至多 3 筆,跟候選多寡無關」
file: `scripts/lumos:1936`
file: `scripts/lumos:85906`
- 修的過程會反覆跑 `code-loop check --keep-going`,`pass` 還會再跑一次機械檢查,所以不止 3 筆。
- 計劃沒提 `_gate_event_fit` 和 4096 位元組單行慣例。`_TG_CS_EVENT_FP_MAX` 也沒跟長度上限掛鉤。
- 計劃沒說明它是否刻意偏離「治理帳例行紀錄分流」的政策。
- 治理帳被 git 忽略的消費專案(如 mOrangePos)量不到,計劃沒給替代量法。
- 帳增長與 doctor 檢查的取捨也沒寫。

7. 起點是空樹時的略過句沒有載體
severity: minor
blocking: 否 — 只影響提示是否可見,不影響比對結果。
引句:「起點是空樹,C# 測試檔這次沒比」
file: `scripts/lumos:89652`
- 這句沒有承載它的欄位,也沒有 S 條款。
- 既有 no_baseline 印字分支要求 `cands` 非空。所以推送路徑上這句可能靜默,誠實層的聯集行也會讓 `.cs` 消失。

8. 計劃誤引兄弟計劃的 S5
severity: minor
blocking: 否 — 條款字面不一致,改述即可修正。
引句:「宣告端的基底型別一定寫全名帶 `Attribute` 尾,因為 C# 規格只在**使用**屬性時可省略尾巴,繼承時寫的是型別名」
file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md:185`
file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md:67`
- 兄弟計劃 S5 和第 67 行寫的是「常數裡每個名字都被這個樣式比中」。本計劃的預篩正規式要求 `Attribute` 尾,又把兄弟條款改述成「加 `Attribute` 尾」。
- 兄弟那句字面斷言對這個正規式不成立,也違反本計劃自己的「不得比清單窄」。

9. 〈落地順序〉的依賴清單漏列選擇點那批的符號
severity: minor
blocking: 否 — refcheck 抓不到漂移,補列即可。
引句:「開工前重跑 refcheck」
- 範圍 2 要改或倚賴下列符號,清單都沒列:`_choice_scan`(語言版)、`_ChoiceUnverifiable`、`_ChoiceNoTool`、`_CHOICE_SYNTAX_RULE`、`_CHOICE_BATCH_SHARE`、`_choice_sg_version`,以及 `_CHOICE_LANGS` 的 `scan_ext` 欄。
- 「開工前重跑 refcheck」因此抓不到它們漂移。

10. `_TG_WHY` 鍵改成(語言, 規則)沒跟既有讀者對帳
severity: minor
blocking: 否 — 屬同步清單漏列,補測試與 check.py 調整即可。
引句:「要改的既有測試」
file: `configs/ast-grep/kotlin-android/check.py:731`
file: `scripts/test_lumos.py:133062`
file: `scripts/test_lumos.py:127480`
- 既有讀者有 `tq_wiring_problems`、`t_tq_catalog_rows_wired`,以及 4 支直接讀 `_TG_WHY["tq/…"]` 的測試(127480、127489、127826、128610)。
- 照字面改成元組這些讀者會壞。字串鍵與元組鍵混用又有歧義。
- 新增的 C# 專屬規則也不會被這些讀者看到。

11. `code-loop check --json` 會夾帶 `lint_new.guard`
severity: minor
blocking: 否 — 屬 `--json` 合約範圍漏列,不影響比對正確性。
引句:「--json 輸出合約」
file: `scripts/lumos:89324`
- 被擋時 `code-loop check --json` 會把整個 verdict 印出,含 `lint_new.guard`。
- 計劃的 `--json` 合約只涵蓋 `lumos test-guard`。新增的鍵(含沒有上限的比過清單)沒有上限,也沒列進合約。

12. 同步清單漏了 `lumos lint-new --diff`
severity: minor
blocking: 否 — 只需補列或註明刻意不印。
引句:「同步清單」
file: `scripts/lumos:45085`
- 它跑同一個 verdict,也會做 C# 比對。它不印 notes 和 unseen,它的 `--json` 走 `_lint_new_wt_json`,也沒有 guard。
- 計劃的同步清單沒列它,也沒說這是刻意的。

13. 技能文件有一處過時
severity: minor
blocking: 否 — 文件措辭過時,不影響行為。
引句:「同步清單」
file: `skills/lumos-project-notes/commands/03-寫回圖譜.md:38`
- 該行仍把 `tq/not-run` 說成只對 JUnit 方法。計劃的同步清單沒涵蓋這處。

說明:按派工邊界,這次沒有重讀快照。發現 3、9、10、11、12、13 的引句是憑記憶挑的最接近原文,逐字性需要收貨端核對。其中 12、13 用的是同一個泛稱詞「同步清單」。發現 3 與 4 共用同一句引句。

**讀者逐個判定(行為變不變、有沒有守)**

| 讀者 | 行為 | 條款與測試 | 計劃有沒有列 |
|---|---|---|---|
| 新增告警閘與 `lint-waive` 指紋 | 會變。`waived` 事件不帶指紋 | 有 S 條款 | 有列 |
| 代碼審 `code-loop check` 與 `pass` | 會變。`pass` 的機械檢查也跑 lint-new 並寫事件 | 見發現 1、6 | 部分 |
| 誠實層「沒比過」 | 會變 | 見發現 2、3、4、7 | 部分 |
| pre-push 彙總與 `_cl_say_*` | 有變 | 見發現 5 | 部分 |
| 治理帳事件 | 新增 `guard-run` | 見發現 1、6 | 部分 |
| `--json` 輸出合約 | 見發現 11 | 沒守 | 沒列 |
| 標準文件〈推送前的防竄改檢查〉 | 沒有可驗證的對應條款 | 沒有 | 不確定 |

**其他確認**
- 治理帳沒有輪替。新的 `guard-run` 不在 `_LINT_NEW_COUNTED_KINDS` 白名單內,不會干擾既有計數。
- `_gate_event` 可以收 `ref`,`code-loop` 的帳讀者只讀 gate=code-loop,不受影響。
- 與兄弟計劃的依賴方向一致。落地順序是選擇點、共用清單,然後本計劃與綁定測試。
- 綁定測試讀結果檔那份計劃共用 `_lint_new_clean_stale` 的前綴元組,衝突點只有那一個,兩邊都有提。
- 總綱〈要人裁〉一到二十七都存在,我沒有當成「未決」回報。
- S 條款編號 S3、S5、S18、S24、S26、S28、S35、S36、S39、S40、S42、S43、S44、S45 都存在。

**圖譜鏡頭**
- test-guard 節點沒有合約行(★INVARIANT★)。它的 WHY 有部分被偏離:第 16 行計劃已申明,第 19 行沒申明(見發現 5)。
- 規格閘:共用掃描函式的改動都是帶預設值的選用參數,選擇點行為不變(S24)。
- pitfalls-lint-adapter:KEY 與 RULE 都沒提 clean_stale,所以不影響。
- pitfalls-code-loop:帳本檔免責範圍涵蓋帳本附加,所以通過留痕不會失效。

**風險類別**
- 金流:無,計劃排除正確。
- 對外送出:無。
- 不可逆:只有兩處永久寫入。
  - 版本化治理帳的追加,不是「至多 3 筆」,見發現 6。
  - 對系統暫存目錄的 `rmtree`。它限定自己的 uid、真目錄、超過一天,可接受。
- 守衛面:C# 比對預設開啟,`cs-*` 碼只報不擋。CI 備援路徑沒有 ast-grep。逃生口 `LUMOS_SKIP_LINT_NEW` 仍會跑 C# 掃描,跟既有 WHY 一致。

子一範圍:共用清單的效能形狀我沒找到問題。唯一相關的是本計劃預篩正規式比清單窄,見發現 8。

最嚴重 major,blocking 共 3 條
