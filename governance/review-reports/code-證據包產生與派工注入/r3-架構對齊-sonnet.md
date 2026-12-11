severity: minor

審查版本範圍 a0ea8df3..1509b6b5。修補差異 531d1bb→f7dc8fa 在 scripts/lumos 只動一行註解。我沒有跑行為案例,理由在最後一節。

## 三問

**1. 分層與依賴方向:對齊。**
- 掛鉤只做三件事:找 `LUMOS-EVIDENCE:` 標記行、把值當成一個 `--evidence=<值>` 參數傳給 `lumos dispatch-lens`、失敗時從回傳 JSON 讀 `evidence_text`。掛鉤沒有讀證據包檔,也沒有自己的原因句表。
- `scripts/hooks/claude/dispatch-lens-hook.py` 的 `_extra_text` 把 `evidence_text` 加進 `("evidence_text", "role_text", "arch_text")`,跟既有的 role/arch 附加段同形。
- 掛鉤的舊版 lumos 退路(rc2 加空輸出就拿掉選配旗標重叫)是延伸既有的 `_opt_flags` 做法。
- `scripts/lumos` 裡 `cmd_evidence_pack` 對應 `cmd_spec_freeze`,`_dispatch_lens_evidence` 對應 `_dispatch_lens_role_text` 與 `_dispatch_lens_arch_text`,外層用 `_lens_emit_with_extra` 收尾,跟鄰居一致。
- 讀檔防護是把 `_spec_freeze_lstat` 抽成 `_repo_file_lstat_why`、`_read_nofollow_capped`、`_review_reports_segs_ok`,由 spec-freeze 與證據包共用,沒有跨層直呼。

**2. 命名與錯誤處理:大致對齊,有兩處 minor(見下)。**
- 命名和錯誤處理跟鄰居一致:
  - 名稱用 `cmd_`、`_` 前綴。
  - 失敗代碼表 `_EVIDENCE_PACK_FAIL_CODES` 加 `_evidence_pack_fail`,形狀同 `_spec_freeze_fail`(`scripts/lumos:81554-81567`):stderr 一行、`--json` 印 `{"pack_fail": code}`、沒登記的代碼丟 `ValueError`。
  - rc 帶參數的形狀同 `_dispatch_lens_fail`(`scripts/lumos:80560-80575`)。
- 注入框和消毒走既有出口:`_frame_injected`、`_lens_author_name_show`、`_lens_visible`、`_json_text_escaped`。
- 證據包段寬接 `Exception` 並印「提醒:…算不出來」,對齊 `_dispatch_lens_arch_text` 與 `_dispatch_lens_role_text`(`scripts/lumos:80501-80570`)。

**3. 第二種做法:沒有 major。**
- 設定讀取:`_evidence_pack_config` 逐段複製 `_note_lint_config`(`scripts/lumos:13576`)與 `_nodehome_config`(`scripts/lumos:54729`)的捷徑檔、JSON 壞、整份不是物件判法。repo 裡已有至少兩份同樣的複本,屬於既有慣例,不判第二種做法。
- 寫檔和中斷:`_spec_freeze_out_path`、`_spec_freeze_out_ok`、`_write_bytes_atomic`、`_situation_rule_signals`、`_lint_wt_begin`/`_lint_wt_end` 都是既有函式。
- 中斷處理新增的 `on_force` 回呼是選配,不設時行為不變。
- 唯一動到原有邏輯的是 `_lint_new_tools` 多了 `_LINT_WT_REG["work"]`,用來讓 `_lint_wt_end` 照既有路徑清暫存目錄。

## Finding

### F1 位元組雜湊另寫 `hashlib.sha256(...).hexdigest()`,既有 `_sha256_bytes` 沒用
severity: minor
blocking: 否
引句:「if _hl.sha256(data).hexdigest() != sha.lower():」
對照:`scripts/lumos:21052` 的 `_sha256_bytes(raw)`,檔內已有 22 處呼叫。寫端 `_evidence_pack_write` 的 `sha = _hl.sha256(data).hexdigest()` 同形。
結構沒錯,只是少用共用函式。
歸因:有證據的原有漏查。讀端與寫端在 r3-pkg-src.patch 裡都是本功能原本就有的碼,修補差異沒碰。
- 命令:`ast.parse` 比對 531d1bb、f7dc8fa、1509b6b 三版 `scripts/lumos`。
- 結果:三版 AST 全等,所以這處在修補前後行為相同。

### F2 `_LENS_EVIDENCE_FAIL_CODES` 只有測試在讀,產線沒檢查「代碼要先登記」
severity: minor
blocking: 否
引句:「_LENS_EVIDENCE_FAIL_CODES = frozenset({"missing", "outside", "symlink", "too_large", "sha_mismatch", "bad_json", "bad_version",」
對照:`_dispatch_lens_fail`(`scripts/lumos:80560-80575`)、`_spec_freeze_fail`(`scripts/lumos:81559`)、`_evidence_pack_fail` 都在產線程式 `if code not in CODES: raise ValueError`。這裡的 `_lens_evidence_fail_text` 直接 `_LENS_EVIDENCE_FAIL_REASONS[code]`,代碼表只剩 `scripts/test_lumos.py:192466` 在讀。
功能沒問題,但代碼表和原因句表是兩份,產線只用其中一份。
歸因:有證據的原有漏查。該處未被修補差異改動,三版 AST 全等。

## ⚠ 交編排者(不硬判)

- **範圍檢查複本**:`_evidence_pack_range` 重寫了 `_dispatch_lens_graph`(`scripts/lumos:80575` 起,約 80593-80609)的「兩端存在、完整 sha、base 主線可達、空範圍」那段。該段是行內寫法、沒有可重用的函式,代碼名也不同,依計劃「照 dispatch-lens」可接受。若要消除複本,需要先把 `_dispatch_lens_graph` 的這段抽出,不屬於本次範圍。
- **`_evidence_sorted`**:`_json_text_escaped` 沒有 `sort_keys`,作者另寫了遞迴排序函式,而檔內有 24 處用 `sort_keys=True`。替代做法是給 `_json_text_escaped` 加 `sort_keys` 參數,跟它已有的 `default` 參數同類。鄰居沒有同樣需求的先例,我不判錯。
- **`_evidence_pack_write` 的寫檔段**:`mkdir`、`resolve().relative_to`、`_write_bytes_atomic` 這四行跟 `_spec_freeze_finish` 逐行相同,是複製呼叫順序,不是第二種做法。

## 修補鏡頭

- **修復效果(行為證據)**:修補差異只改了 `scripts/lumos` 的一行註解:「密鑰掃描(secret-scan)等它進主線才接」改成「…的 --json 接口排在計劃範圍 6」。
  - input:531d1bb、f7dc8fa、1509b6b 三版的 `scripts/lumos`。
  - 命令:`python3.14 -I` 用 `ast.dump(ast.parse(...))` 逐版比對。
  - 結果:修補前後 AST 相同,修補後到最終版 AST 也相同(`before==after True`、`after==final True`)。
  - 這支掛鉤檔在修補差異裡沒有改動。
  - 結論:修補沒有行為改動,正常、錯誤與相鄰呼叫路徑跟修補前相同,沒有修補造成的回歸。
- **未判定的部分**:`r3-behavior-cases.json` 的修復案例我沒有執行,因為這一輪沒有行為改動,沒有「修前紅、修後綠」可以驗。上面的 F1、F2 在修補前後兩版 AST 全等,所以兩版結果相同。
- **未驗範圍**:我沒有跑測試總檔,也沒有實際執行派工掛鉤端到端。

不對齊共 2 條,其中 major 0 條。
