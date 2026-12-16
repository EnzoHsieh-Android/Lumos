severity: major

# 架構對齊席報告(第 2 輪,架構對齊-sonnet)

審材是 `r2-pack-甲.patch`(`scripts/lumos`),修補差異只看 `scripts/lumos` 那一部分。兩條 major 都是「另寫了一套鄰居已有的做法」,第三條是新碼自己前後不一致。新碼的位置、呼叫方向、輸出慣例、指令登記都跟鄰居一致,沒有跨層直呼。

### F1 測試檔的判法另寫了第四套,跟既有的判法不一致
severity: major
blocking: no
引句:「_SO_TESTISH_RE = re.compile(r"(?:^|/)(?:tests?|spec|androidTest|__tests__|[^/]*(?:Tests?|Specs?))/|(?:^|/)(?:test_[^/]*|[^/]*(?:_test|[Tt]ests?|\.test|\.spec|Spec))\.\w+$")」
依據: repro: 在實驗目錄用 python3.14 載入 `scripts/lumos`,對同一批路徑比 `_SO_TESTISH_RE`、`_nodehome_is_test`、`_choice_is_test`,再對 `Latest.kt` 跑 `_so_scan_new`
```
app/src/main/java/Latest.kt     so_testish= True  nodehome= False choice= False
app/src/main/java/Contest.kt    so_testish= True  nodehome= False choice= False
src/Domain/LoadTest.cs          so_testish= True  nodehome= False choice= False
app/src/main/kotlin/Spec.kt     so_testish= True  nodehome= False choice= False
src/Foo/LoginTests.cs           so_testish= True  nodehome= True  choice= True
app/src/main/kotlin/Foo.kt      so_testish= False nodehome= False choice= False
_so_scan_new(Latest.kt) -> ([], [('num','4242','4242')])
unchecked -> [{'file':'Latest.kt','why':'沒有認得的測試函式(裡面的值只當成共用的測試輸入)'}]
```
- 鄰居:`_nodehome_is_test`(scripts/lumos:58989,先問 `_testmap_is_test` 再認各棧測試資料夾)和 `_choice_is_test`(scripts/lumos:93269)是全庫判「測試檔」的口徑。`_testmap_camel_suffixes`(scripts/lumos:80700 一帶)明寫 `LoadTest.cs` 這類名稱誤殺率高,規格上刻意不當測試。
- 新碼:`_so_scan_new` 用自己的 `_SO_TESTISH_RE`(scripts/lumos:19690)。`[^/]*(?:_test|[Tt]ests?|…)\.\w+$` 讓 `Latest.kt`、`Contest.kt`、`LoadTest.cs` 這種正式程式也被當測試檔。
- 後果:正式檔裡的字面值(上面的 4242)被併進「共用測試輸入」,會讓測試裡同值的斷言不被問;同時產生一筆誤導的「沒查」。
- 做法:改叫 `_nodehome_is_test(path, layout)` 或 `_choice_is_test`。
- 歸因:有證據的原有漏查。修前版本(`git show 8ee6714c4864:scripts/lumos`)就有 `_SO_TESTISH_RE`,`r1-repair.patch` 沒動它。

### F2 讀工作目錄檔案的有界讀取另寫了一份
severity: major
blocking: no
引句:「with open(os.path.join(rr, rel), "rb") as f:」
依據: repro: 在實驗目錄比 `_so_read_worktree` 與既有的 `_retro_read_bytes`(讀同一支檔、同一個上限)
```
so_read_worktree==_retro_read_bytes: True None
symlink so: None  retro: None
```
- 鄰居:`_read_fd_capped`(scripts/lumos:2033)的 docstring 寫「有界讀的唯一一份」。`_regular_own_fd`(scripts/lumos:2007)負責不跟捷徑、非阻塞、開檔後判一般檔。`_retro_read_bytes`(scripts/lumos:28075)已把兩者包成 `(位元組, 錯誤)`。`_regular_own_fd` 的 docstring 還記著另抄一份曾被審查點名。
- 新碼:`_so_read_worktree`(scripts/lumos:19665)自己 `lstat`、`S_ISREG`、`open` 再 `read(_TG_MAX_BYTES + 1)`。
- 結果:兩者對一般檔與捷徑的輸出一樣,所以是純重複。新寫的 lstat 後再 open 這一對有時間差,既有的是先開再 `fstat`,沒有這個縫。總量預算 `budget` 是新碼獨有,可以留在呼叫端。
- 做法:改用 `_retro_read_bytes(path, _TG_MAX_BYTES)`,預算扣除放在外面。
- 歸因:有證據的原有漏查(修前版本就有 `_so_read_worktree`)。

### F3 Kotlin 測試標註的名單,新碼自己有兩份,其中一份跟既有常數不同
severity: minor
blocking: no
引句:「return re.search(r"@(?:\w+\.)*\w*Test\b" if ext == ".kt" else _SO_CS_ATTR_PAT, t) is not None」
依據: repro: 對 `_so_has_test` 餵各個標註,對照 `_TG_TEST_ANNS`
```
@Test True True
@ParameterizedTest True True
@TestFactory False True
@TestTemplate False True
@Theory False True
```
- 同一組新碼裡,`_so_file_tests` 算「對不到函式的標註」用 `_TG_TEST_ANNS`(scripts/lumos:19562),`_so_has_test`(scripts/lumos:19727)卻用另一條正則。`_tg_functions` 認的 `@Theory`、`@TestFactory`、`@TestTemplate` 在這裡認不得。
- 影響:測試路徑判法一致後,漏的只有「路徑不像測試、又只用這三個標註」的檔,邊角。
- 做法:Kotlin 這邊也用 `_TG_TEST_ANNS` 組正則。
- 歸因:有證據的原有漏查。

### F4 `--answer` 寫回計劃,沒有鄰居寫回計劃指令那幾道配套
severity: minor
blocking: no
引句:「now, why = _situation_rule_read(path)」
依據: file: `scripts/lumos:20097`
- 鄰居 `cmd_situation_rule`(scripts/lumos:92663 起的 `_situation_rule_commit`)同樣用 `_vault_write_lock`、`_situation_rule_read`、`_situation_rule_write` 寫回計劃,但另外做了三件事。
  - 寫回後記治理帳。
  - 等鎖時處理 Ctrl-C 與終止訊號。
  - `--plan` 解開後的路徑檢查(`_situation_rule_plan_path_problem`,擋 Projects/ 本身是捷徑)。
- `_so_answer` 只用前三支底層工具,沒有這三件。
- 計劃明寫「只提示不擋」,所以這可能是刻意取捨。⚠ 判不準:`--answer` 是唯一會改計劃的路徑,但記不記治理帳要看計劃的意圖。
- 歸因:未判定。

不對齊共 4 條,其中 major 2 條

## 三問

1. **分層與依賴方向**:新碼放在 `_spec_gate_push_check` 與 `cmd_spec_trace` 之間(scripts/lumos:19200 到 20200 一帶)。規格閘用 `_so_gate_line`,`spec-trace` 用 `_so_trace_origin`,都包 `try/except Exception` 只印一行,跟 `_spec_gate_print_rejections`(scripts/lumos:16852)、`_spec_trace_parents`(scripts/lumos:20303)同一寫法。沒有跨層直呼:Kotlin 沿用 `_tg_functions` 等,C# 用全庫的 `TEST_METHOD_RE`、`_cs_test_attr_pattern`、`_cs_strip_spans`。這跟計劃寫明的做法一致,scripts/lumos:16574 也有非 tg 區的呼叫端。例外是 F1、F2 兩處重做。
2. **命名與錯誤處理**:`_so_` 前綴與 `sor_` 的 argparse dest 有避開 `signoff` 的 `so_ref`,登記在 `HELP_WHEN`、argparse 段與分派段三處。「擋下:…」走 stderr、rc 2,寫回失敗 `1 if err[1] else 2`,與 `_situation_rule_say` 一致。`--json` 用 `ensure_ascii=False` 單行輸出。使用者可見字串都過 `_scope_show`。`_so_since` 與 `_plan_sources_since`(scripts/lumos:15641)、`_scope_cover_since`、`_kt_sit_spec_since` 同一寫法,鄰居已有四份拷貝,所以不另列。
3. **第二種做法**:有兩處,即 F1 與 F2。另有 F3 這種新碼內部不一致。

## 修補鏡頭

① 原本的問題:架構面向我沒有原始發現可對,不能說「修好」。就這一席的鏡頭,F1、F2、F3 修前就有,修補沒碰它們。未判定。
② 修補處:`_so_since`、`_so_deadline`、`_so_top_split`、`_so_cond` 是修補新增的。`_so_since` 與鄰居一致,`_so_deadline`、`_so_late` 與 `_secev_deadline_check`(scripts/lumos:10624)等散落寫法同型,沒有看到不一致。
③ 新發現的同一案例修前修後:F1、F2、F3 的函式與常數在 `git show 8ee6714c4864:scripts/lumos` 都存在(`grep -c` 有 7 個命中),`r1-repair.patch` 的加減行沒有出現它們,所以修前修後相同。

跑過:載入 `scripts/lumos` 對路徑與讀檔函式做上面幾組對照,另外把 `r1-repair.patch` 的 `scripts/lumos` 部分過了一遍函式與常數。實驗目錄已用字面路徑刪掉。

## 固定席

- `lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`design-loop` 的合約都綁在 `scripts/lumos` 與 `scripts/test_lumos.py` 上。這份改動只新增 `_so_` 函式、一個指令分支與 `spec-gate`、`spec-trace` 多印的幾行,沒有碰那些合約講的行為。從結構看不受影響,我沒有逐條跑它們的綁定測試。
- `pitfalls-code-loop`、`loop-convergence-recording`(`★RISK★`)只牽連 `scripts/lumos`,同樣沒有動到那些函式。

最高等級:major(兩條,均為既有做法的重複實作,不阻擋)
