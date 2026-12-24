severity: major

## F1 carry 搬完後,照印出的指示跑 git merge --abort 會失敗

severity: major
blocking: 是
依據: repro: 小型臨時 repo 走一次衝突的 carry,接著直接 `git merge --abort`(新版與修前版各一次)

```
== new carry
✓ 搬進 scripts/test_lumos.py
⚠ 兩邊改到同一段,要人解:scripts/lumos_tests/test_001_a.py
解完衝突標記、git add 之後跑:python3.14 scripts/suite_split.py carry --check。要放棄就 git merge --abort
-- merge --abort 立刻
error: Entry 'scripts/test_lumos.py' not uptodate. Cannot merge.
fatal: Could not reset index file to revision 'HEAD'.
rc=128
== old carry
(同樣兩行 ✓ / ⚠)
-- merge --abort 立刻
rc=0
```

引句:「_git(root, "update-index", "--index-info", data=("\n".join(lines) + "\n").encode("utf-8"))」

- **位置**:`scripts/suite_split.py:340`(`_write_all`)。
- **原因**:修補把乾淨的檔從 `git add` 改成全部走 `--index-info`。這樣登記的項目沒有檔案時間與大小資訊,`merge --abort` 一律判成「not uptodate」。
- **影響**:工具自己印的退路、手冊的退路,以及「已經搬過了就先 git merge --abort 再合併一次」全部失敗。在 17MB 的真實大小複本上也撞到同一個錯。
- **繞過方式**:先跑一次 `git status` 或 `git update-index -q --refresh`,abort 就回 0。所以在 `_write_all` 登記完之後補一次 refresh 即可,我實測過有效。
- **測試為什麼照綠**:`t_tsplit_carry_old_branch` 在 abort 之前先跑了 `st = _ts_git(root, "status", "--porcelain").stdout`(`scripts/test_lumos.py:238332`),這一行順手刷新了索引。我沒有實跑「拿掉這行」的版本,依據是上面的直接重現。
- **歸因:有證據的修復回歸。** 同一個案例,修前 `3f5c353` 的 `suite_split.py` 回 0,修後 `646ff807` 回 128。

## F2 推送掛鉤把 git 的警告當成「簽章沒提交」,乾淨的樹也被擋

severity: major
blocking: 是
依據: repro: 把掛鉤的 `_BASELINE` 到 `_BASELINE_DIRTY` 那段抽出,在乾淨 repo 上設一支會失敗的 `core.fsmonitor` 掛鉤後執行

```
--- fsmonitor hook missing
DIRTY=[fatal: cannot exec '/nonexistent/hook': No such file or directory
fatal: cannot exec '/nonexistent/hook': No such file or directory]
--- failing hook
DIRTY=[fsmonitor broke
fsmonitor broke]
```

引句:「if ! _BASELINE_DIRTY="$(git -C "$REPO_ROOT" status --porcelain --untracked-files=all -- $_BASELINE 2>&1)"; then」

- **位置**:`scripts/hooks/pre-push:502`。
- **原因**:`git status` 離開碼 0,但 stderr 有字。`2>&1` 把它併進「髒檔清單」,變數非空就擋。
- **結果**:使用者看到「簽名檔改過了但沒提交」,照著 `git add` 再 `commit` 也沒有東西可提交,推送一直被擋。
- **觸發條件**:fsmonitor 掛鉤壞掉(例如監看程式沒裝好)、開著 `GIT_TRACE=1`、簽章資料夾裡有讀不了的子資料夾。三種我都重現了。這些都不是日常狀態,但一發生就擋死,訊息又指錯方向。
- **修法**:stderr 另外收,只在離開碼非 0 時拿來印。
- **測試缺口**:`t_tsplit_prepush_unsaved_signature` 只測了離開碼 128,沒有測「離開碼 0 但 stderr 有字」。
- **歸因:有證據的修復回歸。** 修前那行是 `2>/dev/null | head -1`,stderr 進不了變數。修後用上面的指令可重現。修前版我只比對了程式,只在「讀不了的子資料夾」案例上實跑舊指令,輸出 0 行。

## F3 carry 多解析兩遍整套測試,記憶體峰值約 1.2GB

severity: minor
blocking: 否
依據: repro: 在 17MB、切成 142 個分檔的複本上,對同一個合併狀態各跑一次 `/usr/bin/time -l … carry`

```
修後: 55.75 real  45.80 user   1212710912  maximum resident set size
修前: 51.78 real  33.46 user    865419264  maximum resident set size
```

引句:「was, now = (_defs([u for t in x.values() for u in units(t)]) for x in (theirs, result))」

- **位置**:`scripts/suite_split.py:286`(`_carry_layout_problems`)。
- **原因**:`_carry_problems` 已經對 `theirs` 和 `result` 做過 `units()`(即 `them`、`got`),這裡又整份重做一次。每個單位還帶一份 `ast.dump` 字串。
- **影響**:多用約 12 秒 CPU 和 350MB 記憶體。把 `them`、`got` 傳進來就能省掉。
- **表態**:py-memory 的「不適用」理由只提到「整份讀 17MB」,沒有反映這支工具實際要用 1.2GB。
- **歸因:有證據的修復回歸**(資源用量)。兩版數字如上;牆鐘時間受機器負載影響,差異以 user 時間和峰值記憶體為準。

## F4 有登記的掛鉤只是缺簽章,卻被說成「沒登記、自己加的」

severity: minor
blocking: 否
依據: repro: 在複本上刪掉 `governance/anchors/scripts/hooks/pre-push.json` 後跑 `anchor verify`

```
  沒簽過的檔:scripts/hooks/pre-push
  scripts/hooks 底下多了 1 支沒登記的檔:scripts/hooks/pre-push
  掛鉤是自己加的 → 先寫進 scripts/lumos 的 ANCHOR_FILES 再核可
  簽章不見了:scripts/hooks/pre-push(以前簽過,刪檔也要核可)
```

引句:「live = {k for k, v in good.items() if v is not None and (root / k).is_file()}   # 檔不在的上面已經逐檔講過」

- **位置**:`scripts/lumos:48017`。
- **問題**:`live` 只收「簽章合格」的檔,缺簽章或簽章壞掉的登記掛鉤都會落進「沒登記」。`pre-push` 本來就在 `ANCHOR_FILES` 裡,照「先寫進 ANCHOR_FILES」做會找錯地方。該擋的仍然有擋。
- **修法**:比對名單時,把 `_anchor_files_for` 裡的掛鉤也算作已登記。
- **歸因:有證據的修復回歸。** 這兩行訊息是本次修補新增的 `extra` 段印的;修前版沒有這段呼叫,我只比對了差異,沒有實跑修前版。

## 三問回答

1. **原問題有沒有行為證據顯示修好?** 我在修後版跑了兩支:`t_tsplit_carry_writes_checked` 8 過 0 敗,`t_tsplit_prepush_unsaved_signature` 5 過 0 敗。這兩支我沒有在修前版翻紅,所以「修好了」判**未判定**。其餘分組沒有跑。
2. **修補處的正常、錯誤與相鄰路徑是否成立?** carry 成功後的放棄路徑不成立(F1)。掛鉤在乾淨樹上的正常路徑,遇到 stderr 有字時不成立(F2)。
3. **同一案例修前、修後結果?** F1 是 0 → 128。F2、F3、F4 見各條。

**本鏡頭量到的其他數字**(機器有負載,僅供量級參考)
- 切檔 5.9 秒、峰值 387MB。
- 單檔包重組 17MB 只要 0.013 秒。
- 跨檔變數名解析(142 個分檔)3.5 秒。
- 整套 `units()` 一遍 7.4 秒、峰值約 720MB。

**未驗範圍**:沒跑整套測試;沒量驗簽讀舊版本的耗時;`merge_replay.py` 只讀過差異。

**棧別表態**
- py-eventloop、py-external:同意不適用。
- py-parallel:這次修補沒有新增並行,同意。
- py-memory:見 F3。
- py-hotpath:`t_tsplit_big_file_in_pieces` 守的是分段解析,這次沒有重跑,未判定。

## 〈固定席〉

| 節點 | 判定與理由 |
|---|---|
| Issues/code-loop守衛main-direct盲區 | 不影響。修補只動 pre-push 的裁判檔與簽章提交兩段,沒動判主線直推的邏輯。 |
| Systems/anchor-integrity | 驗簽多了掛鉤名單比對,方向是加嚴。訊息誤導見 F4,推送前的簽章提交檢查見 F2。 |
| Systems/lumos-cli-lifecycle | re-inject 的合約不受影響,修補沒碰注入那段。 |
| Systems/測試執行器 | `_keys_suite_select` 改用主程式的收檔規則。資料夾裡有不認得的東西時現在會丟例外,不再略過,這種狀態驗簽本來就擋。 |
| Systems/bound-tests-gate | 不影響。合約測試的真跑與判定沒有改。 |
| Systems/guard-kill | 不影響。離開碼優先序與 `--json` 輸出沒有改。 |
| Systems/lumos-cli-read | 不影響。`search` 沒有改。 |
| Systems/pitfalls-code-loop | 不影響。分級與 `code-loop check` 沒有改。 |
| 只列名的其餘節點 | 這次修補的符號是驗簽、carry、重演工具與測試,沒有逐篇打開讀,判定**未判定**。 |

**新增殘留**:派工鏡頭沒算出來,我自己查了 `837ae9342893..646ff807d`。`governance/residual-index.json` 與 `docs/.governance-log.jsonl` 都沒有改動。帳本差異裡的 `residual-ask` 是 0 筆,圖譜差異裡的 `residual:` 是 0 筆。因此沒有新的殘留問答可逐條答,也就沒有換編號、改字重問或第二個代理的問題。

我的臨時目錄 `/tmp/lumos-seat-work/code-拆測試總檔/資源-sonnet` 已刪除,repo 本身沒有改動。
