severity: minor

## F1 新測試讀來源 repo 才有的檔,沒照鄰居先呼叫 `_need_src`
severity: minor
blocking: no
依據: file: `scripts/lumos_tests/test_140_finding_rules.py:856`(同檔 812 行;約定寫在 `scripts/test_lumos.py:210-235`)
引句:「files = _gp_files(Path(GRAPHCTL).resolve().parent.parent)」
讀 `skills/`、`docs/` 產物的測試,鄰居會先呼叫 `_need_src(...)` 或拋 `_SrcOnly`;新分檔四支都沒有(`scripts/lumos_tests/test_guiding_principle.py:48-112`)。分檔會隨測試總檔更新進舊的消費專案,那裡沒有原則篇與 `docs/心智模型.md`,結果會是紅燈或讀檔例外,不是略過。我沒有在消費專案實跑,這是照程式推的。

## F2 ⚠ S4 的兩份入口檔檢查,跟圖譜健檢 D 段部分重疊
severity: minor
blocking: no
依據: file: `scripts/lumos:5146-5192`
引句:「check(f"S4 {rel} 三條各一份", all(text.count(r) == 1 for r in _GP_RULES)」
健檢 D 段已拿整段範本比對 `CLAUDE.md`、`AGENTS.md`,訊息也一樣是叫人重新注入;這裡是只看三句的較弱版本。新原則篇自己也寫「各專案的守則跟範本一致:既有的圖譜健檢在比」。範本三條要排最前面那一半不重疊,該留;標 ⚠ 是因為健檢沒有驗「恰好一份」這件事本身,也可以視為刻意的雙保險。

## 三問

**1. 分層與依賴方向:大致對齊,缺口是 F1。**
- 測試放在 `scripts/lumos_tests/test_<主題>.py`,檔頭格式跟 `test_handed_to_ai.py` 一樣。
- 用 `GRAPHCTL` 推 repo 根、用 `_load_lumos()` 取主程式的表,跟 `test_new_project.py` 一樣,沒有跨層直呼。
- S2「新增一道沒登記就紅」沿用 `t_newproj_table_covers_everything` 的形狀,含假加一項的反向檢查。
- 筆記放 `Systems/` 合理:它講現況(對照表加一條 `RULE:`),過程與量測放在 `Projects/`。about_code 只列一支測試分檔,我沒看到禁止這樣做的規定;`Systems/測試執行器.md` 也是只列一支測試檔。
- MOC 有補索引。

**2. 命名與錯誤處理:命名對齊,錯誤處理有 F1。**
- `t_guiding_principle_*`、`_gp_` 前綴、`[最高原則 S1]` 說明、`★前置★` 檢查,都跟 `_hd_`、`_npj_` 同款。
- 四份技能檔改成「只寫一處、其他指路」,保留了 `t_finding_rules_docs_wired` 要的「機檢:」、計劃名與 `finding-rules note`(`test_140_finding_rules.py:853` 起)。

**3. 第二種做法:沒看到達 major 的,只有 F2 的部分重疊。**
- 取一節用行內 `split("\n## …")`,跟 `test_010_arch_target.py:1681`、`test_038_dispatch_lens.py:807` 同款。專案沒有共用的取節函式可用。
- 去空白正規化用行內 `re.sub(r"\s+", "", …)`,是全專案常見寫法(例如 `test_076_arch_template.py:910`)。
- 讀表格:`_md_table_rows`(`test_008_skill_health.py:897`)只回格數、拿不到第一格,不能重用。
- 掃檔:`_doc_files_for_guards`(`test_008_skill_health.py:489`)刻意不含知識圖譜與程式。新的 `_gp_files` 一定要掃這兩處,範圍不同,我不列。
- 單一來源守衛:`t_note_convention_single_source`(`test_023_extract_span.py:956`)是各主題自寫的否定式檢查,S1 同型。

不對齊共 2 條,其中 major 0 條。

我沒有跑任何測試,也沒有建立臨時目錄,所以沒有東西要刪。
