severity: minor

## F1 內部函式的載入方式跟直接鄰居不同
severity: minor
blocking: no
依據: file: `scripts/lumos_tests/test_guiding_principle.py:24`
引句:「mod = _load_lumos()」
`_load_lumos` 是借用 test_009(`test_009_deinit_remove.py:826`)的定義,沒有快取,每呼叫一次就把整支主程式重新載入;而 `_gp_live` 放在會被反覆呼叫的 helper 裡(S4 一支約三十次,S3 四次)。同樣單測 `_plan_sources_uncomment` 的鄰居用有快取的 `_load_lumos_inproc()`(`test_101_psrc_first.py:56`、`:249`,定義在 `scripts/test_lumos.py:411`),不過 `_load_lumos()` 在別的分檔也有人用(`test_new_project.py:136`),所以只是做法不一,不是新的第二種做法。

## F2 主程式註解寫的使用者範圍不準
severity: minor
blocking: no
依據: file: `scripts/lumos:17580`
引句:「只給讀筆記的這幾處,不動全檔共用的 _visible_lines」
守衛測試拿它讀的不只筆記,還有 `CLAUDE.md`、`AGENTS.md`、守則範本和技能檔,跟「讀筆記的這幾處」對不上。註解列舉的使用者也不齊:`scripts/lumos:19206`、`:20621`、`:20919`、`:23046` 也在呼叫(舊註解寫「這兩個使用者」時就已經過期),可改成不列舉、不限定「筆記」;是否算這個專案的不一致,判不準。

## 三問

**1. 分層與依賴方向:對齊(載入方式見 F1,註解見 F2)。**
- 測試直接呼叫主程式的底線函式,鄰居就是這樣做:`test_101_psrc_first.py:950`(`_plan_sources_uncomment`)、`test_078_secguide_example.py:805`(`_visible_lines`)、`test_051_spec_gate.py:1163`(`_note_lines`)。
- 串接順序 `_visible_lines(_note_lines(_plan_sources_uncomment(text)))` 跟主程式自己的呼叫端一字相同(`scripts/lumos:17854`),`_scope_pick_section`(`:17803-17804`)也是同一套順序。
- 依賴方向是測試依賴主程式,沒有反過來。主程式只在註解裡提到這支測試。

**2. 命名與錯誤處理:對齊。**
- `_gp_` 前綴的寫法跟 `test_handed_to_ai.py` 的 `_hd_`、`test_new_project.py` 的 `_npj_` 一致。
- 函式名 `t_guiding_principle_*`、用 `check(...)` 回報、用 `_need_src` 守門(`scripts/test_lumos.py:227`),都是現成慣例。
- 這次修補沒有新增錯誤處理分支。
- 拿掉對照表後,`_GP_TABLE`、`_gp_rows`、`_gp_missing_rows` 一併移除,我在 diff 裡沒看到殘留的引用。

**3. 第二種做法:沒有 major。**
- **看得看不見:**原本測試自己寫的正則拿掉了,改用主程式的三支函式,這次修補是往「單一做法」收。
- **掃檔:**用 `git ls-files -z` 問名單、看 NUL 判二進位,跟 `test_042_update_dry.py:703` 和 `scripts/lumos:22392` 同路數。
- **正規化文字:**`_gp_flat` 的去空白加標點,效果接近 `_DISP_STRIP_RE`(`scripts/lumos:105194`)。那個常數是表態功能專用的,主程式各處也慣常就地寫 `[\W_]`,不算重複造輪子。
- **去標籤、實體、跳脫換行:**我在 `scripts/lumos` 與測試分檔裡搜 `unescape` 和去標籤正則,沒找到同用途的現成函式。

不對齊共 2 條,其中 major 0 條。

我只讀了程式與指定材料,沒有跑測試,也沒有建立任何暫存目錄,所以沒有東西要刪。
