severity: major

三問都對照了既有做法。第 3 問找到兩處「第二種做法」，各有一條 finding。

## 三問

**1. 分層與依賴方向：對齊。**
- 規則檔放 `configs/ast-grep/csharp/rules-unwired/`，檔名等於規則 id，跟 `cs-async-void.yml` 等 14 條鄰居一樣。
- 樣本放 `samples/bad/<id>/` 與 `samples/good/<id>/`，已知誤報樣本用 `review-fp-` 前綴，跟 `review-fp-GroupAuthorized.cs` 等一致。
- 型錄 SGC-4 那一列插在 SGC-3 與 SGC-5 之間，六欄格式跟鄰居列一致。節首段「SGC-4 保留給…」改成「是…」，也跟 `_CSSEC_RESERVED` 的更新同步。
- 技能檔新節是 `## 指標當驗收證據`，放在 `## 檢查閘接法` 之後、`## 選擇點` 之前，層級跟 `## 檢查閘接法` 等同級節一樣。
- 技能檔的規則寫成「`規則 id`(型錄代號 SGC-4)」，符合自檢要求。
- 新測試放在 `t_stop_lint_hook_csharp` 之後。
- 新測試重用了 `_cspack_lines`、`_cssec_need_sg`、`_ktpack_sg`、`_cspack_repo`、`_lng_module`。
- 沒有跨層直呼。`scripts/lumos` 與 check.py 沒動。
- 例外見 a1、a2：兩個小工具函式沒重用既有的。

**2. 命名與錯誤處理：大致對齊。**
- 規則 id `cs-metriccollector-null-scope` 以 `cs-` 開頭，檔名等於 id。
- 訊息開頭 `[SGC-4]` 且帶「;改成…」，跟 `cs-async-void.yml:7` 的寫法一致。
- `ignores` 與其前面的兩行註解跟鄰居逐字相同。
- 測試名 `t_csharp_rulepack_*`、`t_csharp_idioms_*` 與鄰居同形，輸出走 `check(...)`，沒有自訂離開碼。
- 缺 ast-grep 時的處理，`t_csharp_rulepack_samples` 用「印提示後 return」，`t_csharp_rulepack_async_void_shape` 用 `raise _SrcOnly`，兩種鄰居本來就並存。新測試兩種各用一次，跟鄰居一樣。
- 規則檔有 `note:` 欄，C# 鄰居都沒有，Kotlin 規則（`kotlin-android/rules/api.yml` 等）有，且訊息長度測試沒擋。不判不一致。
- 有一處不一致，見 a3。

**3. 第二種做法：有兩處，見 a1、a2。** ⚠ 另有一點交編排者，沒有既有做法可對，不硬判：`known-miss-` 這個樣本檔名前綴是新慣例。`review-fp-` 由共用自檢 check.py 認得（`REVIEW_FP_PREFIX`），`known-miss-` 只靠 `test_lumos.py` 裡的 `_CSMC_MISS` 常數維持，工具鏈沒有對應機制。鄰居規則（SGC-2、SGC-8 等）把已知漏只寫在檔頭與型錄、不留樣本。引句：「`_CSMC_MISS = ("known-miss-VariableAndDefault.cs", "known-miss-AssignCastCommentDefaultT.cs")`」。

## a1 取 csharp 圍欄另寫了一套正則，專案已有共用函式

severity: major
blocking: 是
引句：「+    return _re.findall(r"(?ms)^```csharp\n(.*?)^```", sec)」
file: `scripts/test_lumos.py:131572`（`_kt_lang_fences`）、`scripts/test_lumos.py:131586`（`_kt_fence_blocks(m, body, lang)`）
- 既有的 `_kt_lang_fences` 說明寫著「範本檔取某語言圍欄一律走這支（代碼審 r2 架構對齊 F2：原本三處各寫一份、比對方式不同）」。
- 它走 `m._fence_regions`，看得見未閉合的圍欄，語言照 CommonMark 取 info string 第一個字比對。
- 新的 `_csmc_fences` 又寫了一份非貪婪正則，那個架構對齊審查發現正是要消掉這種寫法。
- `_kt_fence_blocks` 的 `lang` 參數是通用的，直接傳 `"csharp"` 就能用。

具體失敗場景：技能檔範例區塊寫成 ```` ```csharp title=x ````（CommonMark 合法，鄰居的 Kotlin 圍欄函式會認）時，`_csmc_fences` 取不到。S8 的 `len(bad) == 1 and len(good) == 1` 會紅，訊息只說「0 段」，看不出是取法的問題。

重現（此刻已能翻紅，不用改任何檔）：
```
$ python3.14 -I /private/tmp/claude-501/s/775841488459/scratchpad/arch_repro2.py
csmc regex: []
```
輸入是 ```` ```csharp title=x\n// 好\nvar a=1;\n``` ````。`_kt_fence_blocks(m, body, "csharp")` 對同一輸入會回一段。

## a2 取技能檔一節另寫了字串切割，專案已有同功能函式

severity: major
blocking: 是
引句：「+    return skill.split("\n## 指標當驗收證據", 1)[1].split("\n## ", 1)[0] if "\n## 指標當驗收證據" in skill else ""」
file: `scripts/test_lumos.py:143627`（`_cssec_md_section(text, heading)`）、`scripts/test_lumos.py:144040`（用 `"## 檢查閘接法"` 當 heading 的既有呼叫）
- `_cssec_md_section` 同樣是從技能檔取一節，說明寫「圍欄裡的行不當標題」。
- 它在 `scripts/test_lumos.py:143828`、`143951`、`143966`、`144040` 都這樣用，`## ` 層級也能用。
- 新的 `_csmc_skill_section` 是第二種寫法，而且不看圍欄。小節內任何圍欄裡出現行首 `## ` 時會被誤當下一節的開頭。例如好例註解寫 `## 好`，後面的內容就被截掉，S7、S8 讀到殘缺的小節。

重現（腳本抽出鄰居函式原文，跟新寫法對同一份技能檔取同一節）：
```
$ python3.14 -I /private/tmp/claude-501/s/775841488459/scratchpad/arch_repro.py
3061 3051 False
```
兩邊取的是同一節。差異只在鄰居版本多帶標題行，所以 `False`；這證明現有函式能直接取代它。圍欄內 `## ` 的截斷情形我沒另外跑，只是讀程式碼得出的推論。

## a3 新規則的分級登記寫成字典外的單獨賦值，鄰居是寫進同一個字典

severity: minor
blocking: 否
引句：「+_CSPACK_LEVELS["cs-metriccollector-null-scope"] = "rules-unwired"   # [[Projects/CSharp_OpenTelemetry指標條款_計劃]] 範圍 4:停放級(SGC-4)」
file: `scripts/test_lumos.py:142372`
- 資安 11 條當時是直接加進 `_CSPACK_LEVELS` 這個字典字面值，同一個字典的其餘條目也都寫在字面值裡。
- 新條目改成字典定義之後另起一行賦值，結構正確，只是登記分級的寫法跟鄰居不同。
- 具體失敗場景講不出來：測試 S1 的 `got == _CSPACK_LEVELS` 兩種寫法行為相同。純寫法差異，所以只列 minor。

## 圖譜鏡頭固定席節點

- `Systems/csharp規則包`（家）：本分支已補這條規則，不影響其他結構。
- `Systems/測試假綠形態`、`授權與歸屬`、`bound-tests-gate`、`canary-audit`（含合約）：新增測試只加 C# 規則包相關檢查，沒動這些合約綁的測試與授權白名單，不影響。
- `Systems/arch-alignment-lens`、`測試執行器`、`test-quality-handbook`：本次審查就是依它們的鏡頭做，沒有新衝突。
- 其餘「超出上限，只列名」的節點：改動沒碰到它們，判不影響。
- 殘留鏡頭：機器附加的「殘留算不出來」一段，我沒去翻 `governance/residual-index.json`，這一項沒驗。派工詞只准讀 patch 與指定檔。

## 已驗與未驗

已驗：
- 規則檔、樣本、型錄列、技能檔節位置的格式對照。
- 測試輔助函式的重用情形。
- a1、a2 的重現。
- 上面三條引句已用 grep 對過 patch，各恰好出現一次。

未驗：
- 沒有真的跑任何 pytest 或 `-k` 子集。
- 沒有檢視 `governance/anchor-baseline.json` 那段 diff。
- 計劃筆記與驗證紀錄兩篇，只看了需要核對的部分。
- 本席沒建立臨時目錄，沒有需要清的檔。
