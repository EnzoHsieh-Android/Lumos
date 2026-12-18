severity: minor

我的結論:這次改動大體照專案既有做法走,只有一條 minor。沒有引入第二種做法,也沒有跨層直呼。派工詞沒有「lumos 自動附加」的圖譜節點段或目標架構規則,所以沒有附加段可逐條判。你點名的鎖檔 `…/ee2e3c40….json.warming` 不存在(`cat` 回 No such file),所以沒有鎖可刪、也沒動它。

## A1 原因句的「只列前幾支、註明共幾支」寫法重抄第三遍
severity: minor
blocking: 否(同一套兩行寫法,同函式內已經是模組段與建置檔段各一份,再多一份只是重複,不造成行為或邊界差異)

- 位置:`scripts/lumos` 的 `_e2e_gate_uncovered_block`,第 59671-59672 行(模組段)、第 59680-59681 行(建置檔段)、第 59688-59689 行(新增的寫不進段)。
- 鄰居:同函式前兩段已有的 `shown = ...[:E2E_UNCOVERED_SHOW]` 加 `more = f"(共 N …)" if len(...) > E2E_UNCOVERED_SHOW else ""`。
- 判斷:你的規則是「既有兩遍算慣例,第三遍我判」。第三遍的格式只差在量詞(個、支)與有沒有「(例:…)」。全檔沒有現成的共用函式可借(我 grep 過 `(共 {` 的其他寫法,格式都不同),所以不算重造已有的輪子。
- 影響:三份各自改格式時容易漂移。測試 `t_e2e_gate_say_build_files` 已用「超過上限」與「正好等於上限」兩個案例分別釘住新那一段。
- 引句:「more = f"(共 {len(bad)} 支)" if len(bad) > E2E_UNCOVERED_SHOW else ""」

## 五組對照

**1. `_e2e_unlistable` 對 `_module_cmds_key_issue`:對齊**
- 兩處都只看 `_e2e_relpath_err(...) is not None`,不轉述它回的句子。鄰居在 `scripts/lumos:7162`,第二參數傳 `"鍵"`;新函式傳 `"路徑"`,是各自語境的字眼。
- 正規化不同是有意的,不算不一致。鄰居用 `_e2e_norm(k)` 把鍵正規化後繼續用;新函式要比對被推送的原始檔名,所以改成「正規化後不等於自己就算寫不進」,函式說明有講理由。
- 引句:「return _e2e_relpath_err(rel, "路徑") is not None or _e2e_norm(rel) != rel」
- `_e2e_relpath_err` 說明(`scripts/lumos:57973`)的「這一區以外還有一個使用者」提醒,只用在**實驗收區以外**的呼叫端。新呼叫端 `_e2e_unlistable` 就在 `_e2e_gate_modules` 旁、屬於同一區,所以不用照那個慣例補。
- 順帶一提:該說明的實際使用者清單(`app_dirs`、`exclude`、`flows`、`apk` 與功能對照表)沒有新增一項「擋下訊息的點名」。我認為不補也行,因為這是區內使用。

**2. 結果欄 `unlistable_build_files`:對齊**
- 命名跟 `uncovered_build_files` 同一族。
- 有才帶:`kw["uncovered_modules"]` 與 `kw["uncovered_build_files"]` 也是進該段才設,新欄在 `if bad:` 裡才設。
- 治理帳:`_codeloop_e2e_step`(第 105078 行附近)的 extra 只挑 `gate_classes` 與 `accept_classes`,`uncovered_*` 本來就不進帳,新欄同樣不進,一致。
- 文字輸出:`_cl_say_e2e_next` 的分派條件沒改,因為寫不進的檔是 `uncovered_build_files` 的子集。
- 外來文字:`_e2e_gate_out` 對 kw 的清單統一過 `_out_clean`,新欄不用另外處理。
- 引句:「kw["unlistable_build_files"] = bad」

**3. 「只列前幾支、註明共幾支」:不對齊(見 A1)**,第三遍重抄。

**4. `_cl_say_e2e_uncovered` 多的一行:對齊**
- 同函式前面的「模組」「建置檔」兩段各自用 `if rep.get(欄名):` 決定印不印。新段是同一種頂層 `if rep.get("unlistable_build_files"):`,放在最後那行「主線已經…」之前,所以合主線那一行仍只印一次。
- 它跟 `_cl_say_e2e_cases`、`_cl_say_e2e_accept` 的寫法是同一類(看結果欄、不另設旗標)。
- 引句:「if rep.get("unlistable_build_files"):」

**5. 測試 `t_e2e_gate_say_build_files`:大致對齊**
- 用 `_e2e_paths_err` 當第二入口,和 `t_e2e_non_app_dirs_cfg` 等既有測試用法一致:同樣丟一份最小設定、看回 `None` 或錯誤。
- 差異只有造設定的方式。鄰居 `t_e2e_non_app_dirs_cfg`(約第 24123 行)用 `base` 加 `err(**kw)` 輔助函式;新案例在迴圈裡把同一份 dict 字面值寫了三遍,而且只用 `app_dirs` 驗,沒驗 `non_app_dirs` 那一格。
- 這是寫法偏好,不判不一致。`non_app_dirs` 走同一支 `_e2e_relpath_err` 逐項檢查(`scripts/lumos:58042`),實質上等價。
- 引句:「err = m._e2e_paths_err({"app_dirs": [rel], "flows": ["flows"], "apk": "a.apk"})」

最嚴重等級:minor;blocking 共 0 條;不對齊共 1 條,其中 major 0 條。
