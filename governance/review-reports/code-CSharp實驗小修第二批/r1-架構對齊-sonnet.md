severity: major

**1. 分層與依賴方向**:大致對齊,只有一處跨出既有判斷點(見 F1)。
- 新碼全落在 `scripts/lumos` 同一支單檔 CLI 裡,位置沿用鄰居。
  - `_design_loop_cmd` 緊接 `_nogo_light_cmd`(`scripts/lumos:16493`、`16502`),由後者委派。這是原函式拆出共用部分,不是另寫一份。
  - `_test_name_in_rev` 由 `_test_exists_before`(`scripts/lumos:15976`)委派,內文原樣搬出,沒有另開 git 查詢路線。
  - `_BtTails.cs_ran` 比照既有 `noresult`(`scripts/lumos:80698-80703`)的旁路字典做法。讀取也一樣用 `getattr(tails, ..., None)`,比照 `scripts/lumos:80731`。
  - `_bt_cs_ran_count` 呼叫既有的 `_choice_cs_bound_hit`(`scripts/lumos:30018`)。
- 不對齊:F1(認 C# 的方式)。

**2. 命名與錯誤處理**:對齊。
- 常數與函式都用底線前綴,和同檔 `_SG_*`、`_LENS_*`、`_REQUIREMENT_LABEL`(`scripts/lumos:41228`)一致。
- `_kill_merge_off` 加的 `note` 放在 `print(..., file=sys.stderr)` 前,沿用既有 `hint` 接尾做法(`scripts/lumos:32060` 一帶)。`note` 是固定字串,不需要 `_kill_esc`。
- `scripts/test_quality_semgrep.py` 新增的 `except FileNotFoundError` 排在原本的 `except (OSError, ...)` 之前,且同樣用 `entry.update(status='unavailable', reason=...)`。錯誤回報方式與原有分支一致。
- `scripts/test_quality_scan.py` 的純文字輸出多印 `item['reason']`,沿用旁邊 `item['path']` 的裸印法。鄰居本來就沒跳脫,所以不算不一致。
- `_REQUIREMENT_LABEL` 擴充後,`scripts/lumos:71745` 那個共用呼叫端自動吃到新字,沒有另寫第二份。
- 測試名稱與寫法照 `scripts/test_test_quality_scan.py` 的 `ScanTests` 慣例。

**3. 第二種做法**:有一處,另有一處輕微重複(F2)。

**F1. 用字面 `"csharp-xunit"` 判斷是不是 C# 平台,繞過既有的判斷入口**
severity: major
blocking: yes
file: `scripts/lumos:80253`(既有的 `_bound_is_cs`);新增處是 `_kill_merge_ready` 裡的 `cs = (c.pentry or {}).get("profile_name") == "csharp-xunit"`(`scripts/lumos:32090`)
引句:「cs = (c.pentry or {}).get("profile_name") == "csharp-xunit"」
- `_bound_is_cs` 的 docstring 明寫「算不算 C#」只在這裡判:語言表有那一列(`_cs_lang_row`,`scripts/lumos:29825`),或 profile 在 `_BOUND_CS_PROFILES`(`scripts/lumos:80233`)。
- 檔內其他呼叫端都走它,例如 `scripts/lumos:80438`、`80477`、`80780`、`80828`、`81264`。
- 新碼直接比字面值,是第二種判法。以後語言表加 C# profile 或改名,提示會悄悄不出現。
- 建議改成 `_bound_is_cs((c.pentry or {}).get("profile_name"))`。

**F2. 「綁定名 `+` 換成 `.`」的正規化被複製成第三份**
severity: minor
blocking: no
file: `scripts/lumos:80711`(新增的 `_bt_cs_ran_count`);既有的兩份在 `scripts/lumos:80291`(`_bound_cs_judge`)與 `scripts/lumos:29983` 一帶
引句:「name = str(method).replace("+", ".")」
- 結構是對的:它呼叫共用的 `_choice_cs_bound_hit`,筆數條件(`oc != "NotExecuted"`)也只是這個計數特有的。
- 但 `+` 換 `.` 這步在 `_bound_cs_judge` 已經寫過一次。它的 docstring 還特別說明比對前要換。
- 可以抽成一支共用小函式,或接受現狀。
- 判斷:鄰居本身就各寫一次,沒有統一的既有函式可對。我標 minor,不是 major。⚠ 交編排者決定要不要統一。

**其他確認過、對齊的項目**
- 新增的 `_LENS_SLOT_TOPICS` 與 `_LENS_SLOT_GUIDE_LINE` 是靜態字典加提示常數,風格同 `_REQUIREMENT_LABEL` 與 `_LENS_SCOPE_TOOLCHAIN_LINE`。
- `_PROJECT_BODY_SKELETON` 與 `_ISSUE_BODY_SKELETON`(`scripts/lumos:37286` 一帶)同層、同寫法。`cmd_new` 改成用字典分派,而不是再加一個 `if`,沒有第二套機制。
- `EXCLUDED` 加 `obj`、`bin` 是在既有集合裡加元素,不是另開排除機制。
- `_SG_NO_COUNT_WHY` 把原本的字面訊息抽成常數,供比對使用。這是把「用字串比對判斷是哪條 why」做成顯式常數,風格 OK。這種字串比對耦合在既有碼就有,只是更乾淨。
- 沒有新寫的 git 查詢小工具、結果檔讀取器或輸出跳脫工具。

不對齊共 2 條,其中 major 1 條
