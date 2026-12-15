severity: minor

## 1 計劃本文的整條放行指令寫法沒跟著改
severity: minor
blocking: 否
引句:「整條放行 lumos lint-waive choice-clause:Projects/<計劃名>#S<n> --note」
依據: file: `docs/lumos-toolchain-knowledge/Projects/選擇點減輕人工負擔_計劃.md:91`(修後版本 dc1f2d0d4)

1. 這次把整條放行的指令寫法改成帶 `Projects/<計劃名>`,程式裡的處置句、`lint-waive` 的 help、`--diff` 說明,以及手冊 06 與 `skills/lumos-code-loop/SKILL.md` 都跟著改了。
2. 計劃〈範圍〉第 1 條(第 91 行)還是舊寫法 `lumos lint-waive choice-clause:<計劃>#S<n> --note ...`。
3. 修後版本的 `git grep "choice-clause:<計劃>"`(排除 governance)只剩這一處。
4. 同一份計劃裡有兩種寫法,而這份計劃是這一族指令的單一來源。
5. 結構沒問題,只是名稱沒對齊。

## 2 新測試用 `__import__` 和手寫放行檔的夾具
severity: minor
blocking: 否
引句:「marked = [w for w in (doc["waivers"] if isinstance(doc, dict) else doc) if not w.update(acked=True」
依據: file: `scripts/test_lumos.py`,`t_choice_clause_waive` 內新增的片段(修後版本約 208270 行),對照 `_cpl_repo` 約 208163 行的 `import json as _j`

1. 這段新測試兩處跟鄰居不同。
   - **引 json 與 types**:全檔 `__import__("json")` 只有 18 處,`import json as _j` 有 1090 處。這個新片段單在 `t_choice_clause_waive` 與 `t_choice_clause_ok_sources` 裡就用了好幾次 `__import__("json")` 與 `__import__("types")`。
   - **標成看過**:同族別處用 `with_pty` 走真實的 `--ack` 路徑(約 134427 行)。這裡改成直接重寫 `.lumos/lint-waivers.json`,還為了兼容兩種形狀寫了 `isinstance(doc, dict)` 分支。
2. 在 `scripts/lumos` 裡,讀這支檔已經有 `_lint_waivers_load`(51733 行),新測試沒用它,自己解析。
3. 測試不寫成 `with_pty` 有理由,註解已說明標看過要互動終端。所以這條只是夾具風格不一致,沒有第二套功能。

## 三問

**1. 分層與依賴方向**:沒有不對齊。
- `_plan_src_user_said` 放在計劃〈依據來源〉那一區(`scripts/lumos` 約 15813 行),`_plan_source_cell_ok` 與選擇點的 `_choice_user_said`(約 98431 行)都呼叫它。選擇點呼叫計劃那一區的方向,本來就是既有的(舊版直接引用 `_PLAN_SRC_USER_RE`、`_plan_src_day_ok`)。
- 這次是把重複的判法抽成一支共用函式,屬於收斂。
- `_choice_clause_ok_at` 的 `ruled()` 加上 `_gov_event_types_ok` 過濾(約 98477 行),跟 `_choice_push_ledger`(97857 行起,約 97874 行)用同一支型別守衛,依賴方向一致。

**2. 命名與錯誤處理**:只有第 1 條(計劃本文用詞沒同步)。
- 新函式名 `_plan_src_user_said` 跟鄰居 `_plan_src_*` 同一前綴。
- 型別壞掉的整筆丟掉,跟 `_choice_push_ledger` 的處理一致。

**3. 第二種做法**:沒有 major。
- 程式端沒有自創已有的工具函式,反而把兩份判法收成一份。
- 新測試 `t_choice_clause_ok_sources` 沿用既有夾具,包括 `_ckls_git`、`_lens_sha`、`_ck_cleanup`、`gctl-cpl-` 暫存前綴與 `check(...)`。
- 測試端的小差異就是第 2 條。

不對齊共 2 條,其中 major 0 條。

最高等級:minor
