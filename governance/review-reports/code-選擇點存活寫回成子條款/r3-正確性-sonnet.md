severity: minor

### F1 C# 帶 --parent 且範圍項連到了卻沒有條款(no-clause)時,`parent_listed` 與警告這條路徑沒有測試守
severity: minor
blocking: 否
引句:「listed = (parent in cands) if st == "ok" or (scope and st in ("none", "no-clause")) else None」
file: `scripts/lumos:91487`
失敗場景:C# 檔的範圍項已連到家節點、但那一項底下沒有條款。使用者自己帶 `--parent S1`。預期事件 `parent_listed` 是 false,確認畫面多印「⚠ 計劃範圍對到的條款是 這份計劃沒有,不含 S1」。把 `"no-clause"` 從這個元組拿掉,`parent_listed` 變成 null,警告也消失。
重現:在 a7cef4d7 的臨時工作樹把 `(scope and st in ("none", "no-clause"))` 改成 `(scope and st in ("none",))`,清掉 `__pycache__` 後各跑一次。
- `python3.14 scripts/test_lumos.py -k t_situation_rule_point_parent_csharp` 結果 11 passed, 0 failed。
- `python3.14 scripts/test_lumos.py -k t_situation_rule_point_parent_flag` 結果 18 passed, 0 failed。

這個改壞全部照綠。「preserve」那條要求「自己帶的不在候選裡照寫並印警告與 parent_listed false」,而修補前 no-clause 是併在 `none` 裡走這條路。
歸因:未判定。正常路徑的行為經手算與修前一致,不是回歸。屬於修補新拆出的狀態碼分支沒有測試守。
等級理由:改壞只讓事件欄位在這個角落少一個 false 和一行警告,不影響寫入位置。

### F2 縮排 1 格的分隔線關掉父條款後,後面縮 4 格的條款變成頂層(行為與設計文字一致,但沒測試守)
severity: minor
blocking: 否
引句:「分隔線不能當段落續行(CommonMark 4.1、5.2):照一般行用縮排判」
file: `scripts/lumos:84077`
失敗場景:`- [S1]`、`  - [S2]`、` * * *`(縮 1)、`    - [S3]` 這四行。修後 `_clause_parents` 回 `{S2: S1}`,S3 沒有上層,是頂層。修前是 `{S2:S1, S3:S2}`。這符合〈用詞〉「縮排小於內容欄就結束區塊」,而且 CommonMark 會把 S3 當縮排程式碼。新測試只測縮 2 與縮 1 的插入位置,沒測縮 1 後面接更深條款的上層。
這一行本身有測試守:拿掉 `not _THEMATIC_BREAK_RE.match(line.lstrip())` 後,`-k t_clause_parents_structure` 結果 11 passed, 2 failed。
歸因:未判定。我沒發現行為錯誤,只是這個角落沒案例。

## 三問

**①原問題的修復效果**
- 主張:縮排的分隔線不再當上一個清單項的懶續行,改照縮排判。
- 輸入:`- [S1]`、`  - [S2]`、(分隔線)、`    - [S3]`,分隔線試過 `* * *`、`***`、`___`、`- - - -`、`- - -  `、`---`、`_ _ _`、`** *`,縮 0 到 4 格。
- 修前(d64994f9)全部是 `{S2:S1, S3:S2}`,分隔線被當 S2 的續行。
- 修後:縮 2 或 3 格得 `{S2:S1, S3:S1}`,縮 1 格得 `{S2:S1}`,縮 0 格與縮 4 格(含 tab)兩版相同。
- 命令:用 `importlib.machinery.SourceFileLoader` 載入兩版的 `scripts/lumos`,呼叫 `_clause_parents`。
- 改壞佐證:移除 `_clause_lazy_line` 的分隔線排除後,`-k t_clause_parents_structure` 紅 2 支,測試咬得住。

**②相鄰與正常路徑**
- 一般散文懶續行:修補只多加了 `and not _THEMATIC_BREAK_RE...`,只影響分隔線形的行,散文行不受影響。既有續行案例在 `t_clause_parents_structure`(13 passed)與 `t_situation_rule_insert_sub_clause`(21 passed)都綠。
- `_situation_rule_parent_auto`:我用假的 `say` 與 `show` 把狀態碼逐一走過。範圍來源與覆蓋回指各走 ok 一條、ok 多條、ok 空候選、none、no-clause、bad、truncated 與未知碼,都沒有例外。訊息分流正確:no-clause 且範圍來源才印「補 [scope:N]」,none 印「補家節點連結」,Kotlin 的 none 與 no-clause 都落到 no-reach。
- 把 `if st == "no-clause"` 改成 `if False` 後,`-k t_situation_rule_point_parent_csharp` 紅 1 支,這個狀態碼分流有測試守。
- 排序:`sorted` 的 lambda 在非 `S` 加數字時排最前、不丟例外。新測試用 S9 與 S10 守住數字序。
- 自驗拿掉條款指紋:理由成立。插入只多一行,既有行文字原樣,指紋比對是恆真。仍會被抓到的情況(既有條款變重複或被遮、綁的測試變了、上層變了)都留在比對裡。
  - 假造 `refs` 的新案有咬住,是 `t_situation_rule_insert_sub_clause` 的 S2 案。
  - 拿掉 `ps.get(...)`(上層比對)後,`-k t_situation_rule_insert_sub_clause` 紅 1 支,`-k t_clause_parents_structure` 13 passed,上層比對由插入案守住。
- 確認畫面印出父條款文字:C# 的 S7 測試加了斷言,我沒另外改壞驗證。
- C# 與 Kotlin 的 `parent_listed`:`bad` 與 `truncated` 在兩條來源都是 null;只有範圍來源的 none 與 no-clause 才算 listed。邏輯與修前一致,但 no-clause 這支沒測試守(見 F1)。

**③同一案例兩版結果**
- 分隔線案例見 ①。
- C# no-clause 加 `--parent`:修前是 `st=="none"` 加 `label.startswith("計劃範圍")`,所以 listed 是 false。修後是 `scope and st in ("none","no-clause")`,也是 false。這一條來自讀程式碼,沒有實跑兩版比對。

**未驗範圍**
- 沒有實跑端到端的 `lumos situation-rule`,所以治理帳事件欄位只做了程式碼層比對,沒做實跑。
- 沒跑 `t_situation_rule_point_parent_from_reach` 的改壞實驗。
- 只量了範圍來源的 `no-clause` 與 `none`,沒量帳上有 `reach` 的真實治理帳。
- 手冊與 `--help` 講 C# 候選的句子,我讀到的內容與修後行為沒有矛盾。我沒逐條對照計劃〈範圍〉5 與預期值表。

臨時工作樹、臨時目錄與 3 份 `gctl-run-*` 現場都已用字面路徑刪除。

總結:最高 minor
