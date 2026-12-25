severity: major

## F1 `situation-rule --point` 對既有行為條款仍叫人把新測試綁上去
severity: major
依據: repro: `env -u FORCE_COLOR python3.14 -B scripts/test_lumos.py -k t_zz_probe`(在複本裡加臨時探針:條款標 `[keeps]`,存活記成第 3 層,再跑 `situation-rule --point`)

```
PROBE rc 2  擋下:判讀是第 3 層(條款寫了、測試沒驗到):需求已經有,在那條條款補一支驗到這個邊界的測試、綁到它的 [test:]、重跑 lumos choice-kill;這一行要當成需求缺口寫回,得先由人裁定(lumos situation-rule --help 的〈需求缺口〉);計劃沒動
```
blocking: 是
category: stale-message

引句:「任何一處教人補測試的訊息,都不能叫人把新測試綁到標既有行為的條款([S3])。」

- **位置**:`scripts/lumos:113506`,函式 `_situation_rule_point_gap` 的 `layer == 3` 分支。這支沒有改到。
- **為什麼現在才出問題**:這次 `_choice_plan_view` 的 `bound` 納入了 `[keeps]` 條款,所以第 3 層判讀第一次可以引到它。這個分支沒有分辨條款種類。
- **失敗場景**:條款是 `- [S1] … [test:alphaCase] [keeps]`,存活判成第 3 層,使用者或 AI 跑 `situation-rule --point`。照訊息把新測試綁到 S1,風險低的計劃重跑規格閘時,會因為「計劃建立前的提交樹裡不存在」被擋。
- **破壞的東西**:違反 S3 與合約候選第三條。`t_choice_layer_accepts_keeps` 沒走這條路,所以照綠。

## F2 名字帶點號的新測試會被判成「早就有」而放行
severity: major
依據: repro: `-k t_zz_probe_jest`(Jest 平台;舊測試檔只有 `const total = 0`;計劃之後才寫 `test('cart.total', …)`,條款綁 `[test:cart.total] [keeps]`)

```
新版:  PROBE jest rc 0   (沒有任何 keeps 的 ✗ 或「沒驗」行,直接往下走)
基底 a4dc06db9 的 scripts/lumos:
PROBE jest rc 1
[spec-gate] 風險低: ✗ — 這幾條標了 [keeps] 但測試在計劃建立前的提交樹裡不存在:S1 cart.total(keeps 只給既有的綠測試;新測試就別標)
```
blocking: 是
category: false-pass

引句:「err, nm = st["out"], _test_ref_method(name, p.get("profile_name"))」

- **位置**:`scripts/lumos:17802`,函式 `_keeps_find`。
- **原因**:`_test_ref_method` 預設 `dotted=True`,不只 C#,任何「識別字.識別字」的名字都只取最後一段。`cart.total` 於是變成整字找 `total`。
- **失敗場景**:Jest、Vitest 這類字串標題常寫成 `user.login`、`cart.total`。舊測試檔只要出現過 `login` 或 `total` 這個字,全新的測試就算「早就有」。
- **破壞的東西**:S5「根本沒有出現過,規格閘應擋下」。這是相對基底的退步。
- **計劃的推理漏洞**:「整個名字找得到,方法段一定也找得到」只保證不會漏認,不保證不會多認。
- **測試缺口**:S4、S5 沒有非 C# 的帶點號名字。

## F3 代碼審與推送手冊仍叫人在那條條款補測試
severity: major
依據: file: `skills/lumos-code-loop/choice-points.md:17`
blocking: 是
category: doc-contract-conflict

引句:「處置訊息應叫人另開一條不標的條款綁新測試或放行,不叫人綁到那一條」

- **位置**:
  - `skills/lumos-code-loop/choice-points.md:17` 寫「第 3 層在那條條款補測試」。
  - `skills/lumos-project-notes/commands/06-代碼審與推送.md:30` 寫「第 3 層在那條條款補測試(照條款列…)」。
- **失敗場景**:兩處都沒提 `[keeps]` 的例外。AI 照 code-loop 手冊處置一個落在 `[keeps]` 條款的第 3 層存活,就會把新測試綁到那一條,之後被規格閘擋下。
- **範圍**:這次改了手冊 05 與指令索引,這兩處沒跟著改。它們跟合約候選第三條衝突。

## 圖譜固定席
這次沒附固定席節點(鏡頭計算超時),我照派工詞尾端的指示沒有自己跑 `lumos impact`。所以固定席沒有完整逐條判定。

我只看了直接相關的 `Systems/規格閘`:
- **選擇點守的測試不再扣 `[keeps]`**:程式與筆記一致。
- **第 3 層收 `[keeps]` 條款、處置講另開一條**:F1 讓這句「處置一律講另開一條…不叫人綁到那一條」不成立。
- **`[keeps]` 要計劃建立前就有**:F2 讓這條放行條件對帶點號的名字失效。

## 本案鏡頭
**(a) 呼叫端**
- `_choice_guard` 的各呼叫端拿的 dict 形狀沒變。
- `_choice_plan_view` 多了 `keeps` 欄;`bound` 變寬,影響 `_choice_clause_kind`、第 3 層引用與材料標記。漏跟上的是 `_situation_rule_point_gap`(F1)。
- `_choice_clause_kind` 的新值 `keeps`,在對照表、處置、草擬、整條放行都有接。
- `_plan_first_commit` 回傳形狀不變,`timeout=None` 仍是不設上限;`drift c4` 那個呼叫端不受影響。
- `_test_in_tree` 的跳脫改動,其他呼叫端從程式閱讀看只會更準。
- `_submodule_hit` 抽出共用函式後,逾時與失敗的行為跟原本相同。
- `_spec_gate_front` 與 `_spec_gate_prepare` 的回傳形狀沒變。

**(b)「這次沒驗成」**
- 我沒找到被講成「當時沒有」的路徑。
- 會放行的只有「驗不了」排在「沒驗成」前面那一種。這是計劃表格寫明的順序,例如根是 `.` 且 repo 有子模組時,一律只印「沒驗」。

**(c) 仍叫人綁到 `[keeps]` 條款的訊息**:有,見 F1 與 F3。推送前第 3 層那段訊息先講「綁到那一條」再補例外,例外寫得清楚,不另報。

**(d) 合約候選**
- 第一條(照查)有兌現。
- 第二條(沒驗成不講成當時沒有、不放行)除上述「驗不了」優先外有兌現。
- 第三條沒有兌現(F1、F3)。

**(e) S1–S8 與預期值表**
- 表上寫的輸入大致都有對應斷言。
- S3 漏了 `situation-rule` 這條處置路徑。
- S4、S5 漏了非 C# 的帶點號名字。
- 我在複本改壞九處,`-k t_keeps_` 每次都紅:拿掉 `-m`、只看第一個上一版、拿掉內層 repo 判定、忽略列子模組失敗、逾時後繼續問、問不出歷史當完整、列上一版失敗當沒事、grep 錯誤吞掉、不取方法段。
- 我沒有跑選擇點那幾支測試(`t_choice_*`),S1–S3 只讀了斷言。

## 環境
- repo 沒有改動,實驗複本所在的席位目錄已刪。
- 第一次跑探針(預期紅)留下一個現場目錄,在席位目錄之外,依派工限制我沒刪,請編排者處理:`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-pevkv8nl`

總結:三條發現最高是 major,兩條是程式行為(F1、F2),一條是手冊與合約衝突(F3)。
