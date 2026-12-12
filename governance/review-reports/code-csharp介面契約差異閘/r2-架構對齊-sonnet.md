severity: clean

這輪修補差異我讀完了,沒有發現跟專案既有做法不一致的地方。修補只動五處:Tab 註解的判法、基準版不是 OpenAPI 3 時的原因句、記憶體上限測試、指令總目錄和型錄節序。我另外跑了兩支新測試,都過。

**問 1 分層與依賴方向:對齊**
- `ctx` 多放了一個 `push`(`scripts/lumos:62499` 的 `ctx.update(... push=push)`)。這跟同一行已有的 `mode`、`tip`、`budget` 是同一種做法。`_cd_oas3_why` 用 `ctx.get("push")` 讀它(`scripts/lumos:62774`),跟 `ctx.get("by_main")`、`ctx.get("notes")`(`scripts/lumos:62467`、`scripts/lumos:62132`)的讀法相同。
- 新函式 `_cd_oas3_why` 只被 `_cd_compare_in` 呼叫(`scripts/lumos:62760`),沒有跨層直呼。離開碼對映、`--repo` 的處理、掛鉤接法這輪都沒動。
- 判定本身(`_cd_is_oas3`)沒有改,新函式只多挑原因句。

**問 2 命名與錯誤處理:對齊**
- 新函式名 `_cd_` 開頭,跟這一族一致。
- 單次略過的提示寫成 `{_CD_SKIP_ENV}=1 git push`(`scripts/lumos:62776`),跟 `scripts/lumos:62427` 和秘密掃描的 `scripts/lumos:61806` 同一個寫法。
- 原因句是固定字串,走既有的 not-scanned 列印路徑。記帳方式沒變。

**問 3 第二種做法:沒有**
- Tab 註解改用 `re.search(r"[ \t]#", val)`(`scripts/lumos:62364`)。`re` 在檔頭已經 import(`scripts/lumos:59`),同檔 `scripts/lumos:62330` 也在用 `re.search`,沒引入 YAML 解析器。
- 記憶體上限測試 `t_contract_diff_tool_memory_cap`(`scripts/test_lumos.py:194746`)調 `_SS_RSS_MAX` 的做法,跟 `t_secret_scan_tool_memory_cap`(`scripts/test_lumos.py:190867`)一樣,沒有另一套暫存清理或子程序做法。
- 沒有悄悄依賴秘密掃描才有的前提。

**已驗**
- 我讀了 `r2-repair-程式.patch` 全文,以及 `r2-pkg-合約.patch` 裡的測試、筆記與型錄部分。
- 我重跑了兩支測試:`-k contract_diff_yaml_tab` 是 4 過 0 敗,`-k contract_diff_upgrade` 是 8 過 0 敗。
- 這兩個測試各有對照案例,證明修補沒有放寬判定,也沒有動到被推那一版壞掉的原因句:
  - `# 前面沒有空白` 的案例仍判成不是 OpenAPI 3。
  - 兩版都是 Swagger 2.0 時,原因句不變。
  - 手動 `--diff` 時,原因句仍講範圍起點。

**未驗**
- `t_csharp_security_catalog_covers_rules` 和 `t_command_index_complete` 沒跑。
- 型錄節序只讀了差異,沒有實際重排後比對。
- 沒有逐一比對主線帶進來的差異。
- 修前版本沒有重跑,所以沒有「修前失敗、修後通過」的配對證據,歸因全部是未判定。不過這輪沒有任何 finding 需要歸因。

不對齊共 0 條,其中 major 0 條。

最高等級:clean
