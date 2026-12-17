severity: minor

沒有附加段(LUMOS-LENS 那行只說鏡頭計算超時、沒附固定席節點)。沒建臨時目錄,也沒有要刪的暫存。

## F1 新測試掛在 S5 條款名下,但條款沒綁它
severity: minor
blocking: 否,只是條款與測試的對應不完整,結論沒有錯。

- 位置:`scripts/test_lumos.py` 的 `t_srcset_decl_wiring`(docstring 標 `[原始碼集專案宣告 S5]`),和計劃 `原始碼集專案宣告_計劃.md` 的 S5 條款行。
- 問題:S5 條款行只綁 `[test:t_srcset_decl_cli]`,沒有任何條款或守檔筆記用 `[test:]` 指到 `t_srcset_decl_wiring`。它只出現在計劃「實作紀錄」的散文裡。
- 影響:這支測試是補上次八處漏測的,卻不在綁定測試閘的視野內。條款閘不會跑它,日後它被刪或改壞也沒有條款會紅。
- 為何不能照鄰居的做法補:專案的慣例是一條條款綁一支測試,每個 `[test:]` 一個名字。全 docs 查到的 `[test:]` 全是單一名字,而 CLAUDE.md 說 `note_shape.wording` 會提醒「一行綁多支測試」。
- 可行的對齊:替「接線」另開一條條款(例如 S5b)單綁它。
- 對照:`docs/lumos-toolchain-knowledge/Projects/原始碼集專案宣告_計劃.md:207`(S5 條款,只綁 cli);同檔 S1 到 S4(約 203 到 206 行)各一條對一支測試。
- 這份計劃寫在「實作紀錄」,不是條款,所以不會被規格閘重過;`[test:t_srcset_decl_cli]` 與新測試的 docstring 標記因此並存。

## 順帶核對、不列為發現
- 結尾印 `✓` 那行:同區塊 `t_srcset_decl_config`、`trusted`、`apply`、`none_same`、`cli` 都不印,`t_srcset_single_source` 和 `t_srcset_kind` 等會印。專案裡約 663/4846 支測試印這行,所以沒有單一慣例,只是同族混用,不列。
- 暫時換掉模組函式:`m._srcset_decl_at = real` 加 try/finally 還原,與同檔既有寫法一致。沒有共用的換法輔助可重用,同檔有 176 處這種寫法。
- 語法樹守衛:`_srcd_calls_missing_decl` 與 `_srcset_pat_users`(`test_lumos.py:22826`)、`t_srcset_single_source`(`test_lumos.py:23378` 起)是同一套寫法。同樣有硬編名單、`ast.parse(Path(GRAPHCTL).read_text(...))`、用小段程式自測守衛。`defined` 比對檢查名單是否過期,與 `t_srcset_single_source` 的「★前置★」同型。
- 建專案輔助:新測試重用既有的 `_nh_*`、`_e2e_tgit`、`_ck_cleanup`、`_srcd_*`,沒有重寫輪子。
- 位置:新測試和 `_srcd_react_meta` 緊接在 `t_srcset_decl_cli` 之後,與 `_srcd_*` 輔助同區塊。
- 說明文字:`gradle模組認法` 改的是它自己的節點,指令參考與 06 指令頁各改一列,沒有越界寫別人的檔。

## 四問
1. 分層與依賴方向:對齊。測試只透過 `_load_lumos_inproc()` 與 `m._srcset_decl_at` 進程內換入口,沒有跨層直呼。對照 `test_lumos.py:22826` 與 `test_lumos.py:23296` 起。
2. 命名與錯誤處理:對齊。`_srcd_` 前綴、`S5` 前綴的 check 字串,與 `t_srcset_decl_*` 同族。`t_srcset_decl_wiring` 的 docstring 標記與同族一致。唯一不齊是 F1。
3. 有沒有第二種做法:沒有。語法樹守衛、硬編名單、守衛自己的自我檢查,都跟既有的同一套。`_SRCD_NO_PASS_OK` 是刻意例外,並寫明理由(`include_tests=True`,宣告不影響結果)。
4. 落點合不合理:測試位置、說明文字的家都合理;條款綁定缺一條,見 F1。

不對齊共 1 條,其中 major 0 條。

引句:「def _srcd_calls_missing_decl(tree):」
引句:「m._srcset_decl_at = real」
引句:「_SRCD_NO_PASS_OK = frozenset」
引句:「[test:t_srcset_decl_cli] [scope:1,2,3]」

最嚴重等級:minor,blocking 共 0 條。
