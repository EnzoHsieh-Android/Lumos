severity: major

## F1 總盤點測試抓不到帶預設值的平常寫法,新寫的漏查函式照樣全綠
severity: major
blocking: 是
依據: repro: `printf '\n\ndef _leak_probe(n, files):\n    return [f for f in files if f in as_list(n.fields.get("about_code", []))]\n' >> scripts/lumos && python3.14 scripts/test_lumos.py -k t_suite_part_lookup_inventory`(在 `git clone --shared` 出的臨時複本、50b5b86f3 上跑)
```
  ✓ 例外表沒有過期或重複的名字
  ✓ 掃描自己認得出:沒走對應的、走了的、只在說明裡提到的
3 passed, 0 failed
```
引句:「_SUITE_LOOKUP_RE = (r"about_code[\"']\)|\[[\"']about[\"']\]|\[[\"']own[\"']\]|pitfall_when[\"']\)|\bhomes_[tb]\b"」

- **失敗場景**:有人新寫一支函式,拿改到的檔比 `n.fields.get("about_code", [])`,沒走分檔對應。這支測試照綠,改測試分檔時又安靜漏查,正是它宣稱要擋的那個錯。
- **原因**:掃描要求欄位名的引號後面立刻接 `)`,多一個預設值參數就認不出。
- **同樣躲過**:我直接餵 `_suite_lookup_scan`,下列寫法回傳都是 `{}`(沒被列入):
  - `n.fields.get("about_code", [])`
  - `n.fields["about_code"]`
  - `info.get("own", set())`
  - `note.get("about", [])`
  - 類別方法(只掃頂層函式,`class` 整個跳過)
  - 經 `_nodehome_worktree_homes(...)` 拿對照表
- **另一個方向**:只在註解裡寫 `_suite_home_keys(` 的漏查函式會被判成「有走對應」(回傳 `{'leak': True}`)。
- **這是平常寫法**:主程式自己就有 `.get("about", [])`(`_nodehome_staged_route_tests` 與 `_nodehome_evaluate`)。
- **現況**:我用較寬的樣式掃過一次頂層函式與類別,沒找到因此漏掉、且會拿改到的檔去比的既有函式。問題在守衛對未來的改動無效。
- **修法方向**:欄位名比對改成認「字串常數出現」,用語法樹找;「有走對應」也改看語法樹裡的呼叫,不看原文。
- **歸因**:未判定。這支測試是本次修補新增的,修前(98084454f)沒有同一案例可比;缺口在新守衛本身,不是行為回歸。

## F2 例外表有幾條理由與程式不符
severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:33302`
引句:「"只讀筆記自己的欄位,不拿改到的檔去比": (」

- **`_guard_touches`**:它把這次改到的檔交給 `_guard_touched_hits`,跟家節點的 `about_code` 比。行為正確,因為被呼叫端有走對應;理由寫錯了。
- **`_secev_stage_ctx`**:它提供的 `home_about` 會在 `_secev_bindings_problems` 當「必須綁定的檔集合」,在 `_secev_tq_relevance` 拿去跟被改壞的檔比,兩處都沒走分檔對應,掃描也沒列到它們。
- **⚠ 推得的場景(未實跑)**:資安護欄的家只列 `scripts/test_lumos.py`、綁定也只含入口時,拆檔後改分檔不會讓舊證據變成 `binding_changed`;拆檔前改同一批測試會。這需要護欄的家就是測試總檔,實務上很窄。
- **歸因**:有證據的原有漏查(`_secev_*` 這段不在本次修補差異裡;錯的理由文字是修補新增的)。查證是讀 be5ad9db8 的程式,沒跑修前版。

## 上一輪修補的複看結果

**①上一輪的問題修好了嗎**

在 50b5b86f3 上逐一把修補改回去,看測試是否翻紅:

| 改回哪一處 | 結果 |
|---|---|
| `_nodehome_staged_route_tests` 不補入口 | 提交前那條紅,`part`、`part-del` 被擋(rc 1) |
| `_nodehome_group_route_tests` 不補入口 | 推送前那條紅,`part`、`part-del` 被擋 |
| `_nodehome_evaluate` 不補入口 | 提交前那條紅 |
| `_note_reread_fp_sizes` 不取分檔的鍵 | `t_reread_fp_suite_parts_only_own_changes` 6 條全紅 |

- **寫回落點(f1)**:已修。同一案例還原修法是被擋,現行是放行。
- **重讀指紋夾具(f2)**:改壞查大小那處會紅,已修。我用的改壞寫法比作者說的更粗,所以紅的條數較多。
- **提示改印入口(f3)**:讀過程式,`_suite_home_keys(rel_file)[-1]` 對分檔回入口、對其他檔回自己。`-k t_suite_part` 跑過,輸出沒有紅;沒有單獨改壞這一處。
- **「逐處補永遠差一處」的守衛**:只部分成立,見 F1。

**②修補有沒有弄壞別的行為**

- **保留案例**:改入口照樣放行、名字相近的 `scripts/lumos_tests_old/` 照樣被擋(提交前與推送前都是)。
- **放寬有沒有變成放行**:放寬後的結果跟拆檔前改入口一致;分檔與筆記分在不同提交時,照舊走逐提交判定。新宣告入口的自我作證防線讀過程式,跟改入口時同一條路,沒實跑。
- **未驗**:消費專案自帶同名資料夾、入口不在提交樹裡、分檔改名(只讀過程式:新舊路徑都會進改動集合)。

**③同一案例修前修後**

- f1 的案例:還原修法後被擋、現行放行。
- F1 的案例:修前沒有這支測試,未判定。

**搬移內容比對(be5ad9db8 → 50b5b86f3)**

- **方法**:自寫比對器,比 142 個分檔去掉檔頭後的內容,加上入口。
- **語句**:原檔 8429 個最外層語句,等於入口 103 個加分檔 8326 個;缺 0、多 0。
- **順序**:分檔依檔名串接後仍照原順序,入口的語句也是。
- **非空行**:缺 0、多 0(含註解)。
- 142 個檔頭除檔名那行外一致。
- **結論**:內容沒有改變。沒有重驗簽章檔,也沒有跑整套測試。

證據包沒有任何條目(E 開頭 0 筆),資安掃描標為沒檢查。派工詞說作者的 pitfalls 表態附在尾端,我這份沒收到,所以未判。角色卡兩題(be-api-compat、be-authz):本次沒有端點,也沒有改對外欄位格式。

臨時複本已照指定指令刪除,repo 沒改任何檔。

## 固定席

- **bound-tests-gate(含合約)**:合約講綁定測試逐支真跑、紅就擋,本次修補沒動那條路,不影響。新增的 PITFALL 與 WHY 行裡,「沒處理會直接紅」的說法受 F1 限制;代價欄寫的是「別的寫法看不到」,但帶預設值的同欄位寫法也看不到。
- **測試分檔工具**:`scripts/suite_split.py` 不在修補差異裡,搬移結果比對一致,不影響。
- **pitfalls-code-loop、loop-convergence-recording**:分級與收斂記帳的函式沒被這次修補改到,不影響。
- **guard-kill(含合約)**:rc 優先序與 JSON 輸出沒動,不影響。
- **lumos-cli-read(含合約)**:search 的排除規則沒動;impact 只改了一行提示文字,不影響。
- **lumos-cli-lifecycle(含合約)**:re-inject 沒動,不影響。
- **測試假綠形態(含合約)**:合約要求還原翻紅要配前置斷言。重讀指紋那支有「前置」斷言;寫回落點那支以 `entry` 放行、`other` 被擋做對照,我還原三處都有翻紅,不違反。
- **只列名的其餘節點**:修補差異在主程式只動了 `_suite_with_entry`、三處寫回落點與一行提示。那些節點我沒有逐篇打開,只依差異範圍判斷沒有交集。

最高等級:major(F1)。
