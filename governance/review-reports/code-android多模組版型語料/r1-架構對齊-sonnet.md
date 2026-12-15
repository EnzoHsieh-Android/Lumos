severity: clean

沒有附加段(鏡頭計算超時,沒附固定席節點)。

**1. 分層與依賴方向:對齊。**
- 位置:新測試放在 `scripts/test_lumos.py:22158`,緊接在 `t_gradle_module_of`(`scripts/test_lumos.py:22082`,結尾 `22155`)之後,下一支是 `t_e2e_non_app_dirs_cfg`(`scripts/test_lumos.py:22258`)。
- 載入方式:新測試用 `_load_lumos_inproc()`(`scripts/test_lumos.py:22160`),跟 `t_e2e_non_app_dirs_cfg`(`scripts/test_lumos.py:22260`)一樣。
  - `t_gradle_module_of` 用 `_load_lumos()`,但它自己註明原因:要換掉 `_ls_tree_items` 與兩個上限,不能動到共用那份(`scripts/test_lumos.py:22086`)。
  - 新測試只讀判斷函式的回答、不改它們,所以用共用的 inproc 版是對的。
  - 檔內 `_load_lumos_inproc()` 有 1351 處,`_load_lumos()` 有 160 處,inproc 是多數寫法。
- 呼叫對象:新測試只呼叫 `m._PITFALL_DIFF_TEST_PAT`、`m._e2e_default_excluded`、`m._gradle_module_of` 這類 `scripts/lumos` 裡既有的底線函式,沒有繞過去直呼別層。`t_gradle_module_of` 也是直接呼叫 `m._gradle_module_of`、`m._gradle_module_candidate`。

**2. 命名與錯誤處理:對齊。**
- 測試名:`t_<主題>` 的寫法跟鄰居一致。
- docstring:`"""[計劃名 S1] …"""` 開頭,與 `t_gradle_module_of`(`scripts/test_lumos.py:22083`)、`t_e2e_non_app_dirs_cfg`(`scripts/test_lumos.py:22259`)同形。
- `check(...)` 訊息:全部以 `S1 ` 起頭,並帶 detail 字串(`scripts/test_lumos.py:22252-22254`),與 `check("S1 空集合 → None", …)`(`scripts/test_lumos.py:22097`)同形。
- 結尾:`print("  ✓ t_android_layout_corpus")`(`scripts/test_lumos.py:22255`)與 `scripts/test_lumos.py:22155` 同形。
- 小註記,不列為發現:
  - 內部用 `nonlocal total` 的巢狀函式計數,整支檔只有這一處(`scripts/test_lumos.py:22197`)。
  - 這屬於寫法偏好,沒有第二套機制,所以不列。

**3. 第二種做法:沒有。**
- 「預期表加已知清單、兩個方向的差集都要為空」在檔內已有同形先例,而且都是各測試內聯寫、沒有共用輔助函式可以沿用:
  - 名單外不准碰、名單內要還在,見 `scripts/test_lumos.py:17697-17701`。
  - 清單外新引用要紅,見 `scripts/test_lumos.py:58692`。
  - 少登記、多登記兩邊都點名,見 `scripts/test_lumos.py:15746` 與 `scripts/test_lumos.py:30490`。
  - 新測試用 `sorted(wrong - known)`、`sorted(known - wrong)` 兩條 `check`,是同一個形狀。
- 本檔沒有檔案式的快照基準(approval 式),計劃也明說不採快照檔,沒有被跳過的既有做法。
- 筆記結構:
  - Projects 計劃的章節(為什麼、範圍、做法、不做、驗收條款、依據來源、回退、實務隱患)與 `docs/lumos-toolchain-knowledge/Projects/多模組設定漏列模組要講_計劃.md` 同一套。
  - 該計劃的「預期值表」與「實作紀錄」兩節,新計劃沒有,但已完成的計劃有 164/198 篇也沒有實作紀錄,所以不算偏離。
  - `Systems/gradle模組認法.md` 新增的是 `WHY:` 行,前綴與必有鍵 `[出處:][因:][不選:][test:]` 齊全,與同篇既有三行 WHY 同形。
  - `verified_by:` 欄位在 97 篇 Systems 筆記裡有出現,例如 `Systems/android-e2e-acceptance.md:95`。
  - 新 WHY 插在 `SEE:` 之後,但檔內 `SEE:` 本來就不固定在最後(`Systems/android-e2e-acceptance.md:73`、`Systems/pitfalls-code-loop.md:94`),不算不一致。
  - Verification 筆記的 frontmatter 欄位(`valid_under`、`revalidate_when`、`plan_refs`)與近期那幾篇一致。檔名沒帶日期尾碼,但同目錄已有不帶日期的先例(例如 `TTY確認不取得控制終端驗證.md`)。

⚠ 判不準,交編排者:無。鄰居之間沒有互相矛盾到需要裁的地方。

不對齊共 0 條,其中 major 0 條。
