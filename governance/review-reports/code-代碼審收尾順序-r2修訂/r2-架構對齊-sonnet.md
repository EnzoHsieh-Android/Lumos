severity: minor

### A1 治理帳一次寫多筆的失敗語意跟鄰居的多筆寫入器不同(整串全不寫 vs 只略過壞的那筆)
severity: minor
blocking: 否 — 結構上沒有另起寫入器,只有「一筆壞了怎麼辦」的做法跟鄰居不同,且筆記寫明了理由
引句:「給一串時接成一段、一次 write:文字檔先把整段編成 UTF-8 才寫,有一筆編不了(孤立代理字元)整串都不寫」
對照:file: `scripts/lumos:1992`(`_append_governance_log` 收 events 清單,逐筆組、只略過不能編碼的那筆,stderr 印 `telemetry-write-failed`,同批其他筆照寫)、file: `scripts/lumos:79564`(修後 `_codeloop_gov_append` 整串全不寫、回 `(False, 原因)`)
說明:專案裡「一次寫多筆」另有 `_append_governance_log` 這個既有做法,修補沒有沿用它,而是讓 `_codeloop_gov_append` 變成多型(單筆或清單)。這兩支不能直接共用。`_append_governance_log` 會自己補 ts 與 commit,而且失敗時靜默,不回 `(ok, why)`。多筆寫入器的失敗語意還是分成兩套:一套略過壞的、其餘照寫,一套全寫或全不寫。後者的取捨是仲裁拆成兩筆時不能留半份,計劃筆記有寫。收單筆或清單兩種型的寫法專案裡已有(`scripts/lumos:919`、`scripts/lumos:34719` 的 `x if isinstance(x, list) else [x]`),型別本身不算新做法。
歸因:有證據的修復回歸(修前每筆各呼叫一次、各自回 `(ok, why)`,修後才變成整串語意)。

### A2 `_codeloop_gov_append` 與 `_codeloop_gov_log` 的寫帳尾端處理各有一份
severity: minor
blocking: 否 — 兩份重複的是補換行與吞寫入錯誤,結構同形,不是新做法
引句:「if _ledger_tail_needs_newline(path):   # 帳尾沒換行(上一次寫一半或別的工具截斷)先補」
對照:file: `scripts/lumos:77797`(`_codeloop_gov_log` 同一套補換行加 `open(...,"a")` 加吞 `OSError/UnicodeEncodeError`)、file: `scripts/lumos:79564`
說明:這一份在修前就有,`_codeloop_gov_log` 還註明「同 `_codeloop_gov_append`」。修補沒有新增第三份,也沒有去合併。這條只是備案。
歸因:有證據的原有漏查(修前 `dfa4398` 就並存,不是修補造成)。

## 三問
1. 分層與依賴方向:一致。`_gov_situation_collect`(`scripts/lumos:18575`)改讀 `_kt_bj_fold_paired`(`scripts/lumos:80414`),跟 `_kt_bj_read`(`scripts/lumos:80457`)讀同一支,沒有新的跨層直呼。盲判寫入仍經 `_codeloop_gov_append`(`scripts/lumos:81034`)。
2. 命名與錯誤處理:一致。回傳仍是 `(ok, why)`;寫不進去印「擋下:…盲判沒寫」並 `return 2`,跟修前同形。`(OSError, UnicodeEncodeError)` 的攔法跟 `_gate_event` 和 `_codeloop_gov_log`(`scripts/lumos:77801`)一樣。唯一不同是 A1 的失敗語意。
3. 第二種做法:
   - 多筆寫入:沒有另起寫入器,只擴充既有的 `_codeloop_gov_append`。失敗語意見 A1。
   - 折法:有一處可疑。`_gov_situation_collect`(`scripts/lumos:18575`–`18578`)自己用 `setdefault("arbiter")` 把配別的分支的仲裁補進空位。`_kt_bj_merge_fallback`(`scripts/lumos:80428`)是另一套補法(取後備的第一盲判、記 `first_branch`、仲裁先取配後備的)。兩邊的語意不同:統計補「沒有自己仲裁的格」,讀帳補「後備第一盲判的格」。統計不需要 `first_branch`,所以我不判為第二種折法。⚠ 若計劃要求統計與核對口徑完全一致,這裡就是漂移點。
   - 「兩套折法」與 `is` 哨兵是否收掉:
     - `_kt_bj_fold` 已刪。`scripts/lumos` 與 `scripts/test_lumos.py` 都 grep 不到殘留呼叫。
     - 計劃筆記只剩兩處歷史說明。
     - `_CODELOOP_NOT_JUDGED` 的所有消費端(`scripts/lumos:80926`、`80983`、`81804`、`88377`)都改成 `==`,沒有第二處 `is`。
     - 宣告處註解與 `_codeloop_default_range` 的 docstring 也改成「用 ==」,跟 `_PUSH_START_UNKNOWN` 的比對(`scripts/lumos:87927`、`60023`、`74498`)一致。

## 修補鏡頭
① 修補有收掉它要收的不一致:
- 折法:`scripts/lumos:18575` 改讀 `_kt_bj_fold_paired`,`_kt_bj_fold` 已刪(修前在 `dfa4398` 並存)。
- 哨兵:四處消費端與兩處說明文字都從 `is` 改成 `==`。

② 修補處相鄰的既有寫法大致仍一致:
- `_kt_bj_cells_add`(`scripts/lumos:80387`)的「每格每角色只認第一筆」在統計補空位時用 `setdefault` 保住。
- `_codeloop_gov_append` 的補帳尾換行與吞編碼錯誤維持不變。
- 差異只有 A1 的整串全不寫。

③ 新發現在修前與修後:
- A1:修前每筆各寫一次、各自檢查 ok(寫第一筆成功、第二筆失敗會留半份)。修後一次寫、全有或全無。
- A2:修前就有,修後沒變。

不對齊共 2 條,其中 major 0 條
