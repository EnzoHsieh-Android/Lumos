severity: major

## F1 推送掛鉤把 git 的警告訊息當成「簽名檔沒提交」,工作區乾淨也會擋推送

severity: major
blocking: 是
依據: repro: `git -C <乾淨的臨時 repo> -c core.fsmonitor=<印一行到 stderr 後 exit 1 的腳本> status --porcelain --untracked-files=all -- governance/anchor-baseline.json 2>&1`;另外用 git 替身跑整支掛鉤
```
直接跑 git:  rc=0 out=[oops
oops]
不可讀的子資料夾: rc=0 out=[warning: could not open directory 'governance/anchors/locked/': Permission denied]

整支掛鉤(git 替身只在 status 時往 stderr 印一行 warning,照常回 0;簽章都已提交)
修後 646ff807:
PROBE clean rc 0
PROBE warn rc0 rc 1
擋下:簽名檔改過了但沒提交,這樣推上去 CI 一定紅。
       git add governance/anchor-baseline.json && git commit -m "gov: 錨點簽名"
修前 3f5c353 的掛鉤:
PROBE clean rc 0
PROBE warn rc0 rc 0
```
引句:「if ! _BASELINE_DIRTY="$(git -C "$REPO_ROOT" status --porcelain --untracked-files=all -- $_BASELINE 2>&1)"; then」

`2>&1` 讓成功時的 stderr 也進了 `_BASELINE_DIRTY`。下一行只看它是不是空字串,所以只要 `git status` 回 0 但印了任何警告就擋。常見來源有:全域忽略檔讀不到、某個資料夾沒權限、fsmonitor 掛鉤出錯、環境帶著 `GIT_TRACE`。

- 照畫面提示做 `git add && git commit` 會得到「沒東西可提交」,推送一直被擋。
- 這支掛鉤會裝進消費專案,每個消費專案都吃得到。
- 修法方向:stdout 與 stderr 分開收,只有離開碼非 0 時才印 stderr。
- 現有的 `t_tsplit_prepush_unsaved_signature` 只測了離開碼 128,沒測「回 0 但有警告」,所以照綠。

歸因:有證據的修復回歸。查證方式是把 `git show 3f5c353:scripts/hooks/pre-push` 蓋回臨時複本,重跑同一支探針,結果如上。

## F2 掛鉤簽章撞衝突或不見時,訊息誤說「多了沒登記的掛鉤」,叫人去改 ANCHOR_FILES

severity: minor
blocking: 否
依據: repro: 在臨時複本的 `governance/anchors/scripts/hooks/pre-push.json` 開頭插一行 `<<<<<<< HEAD`,再跑 `python3.14 scripts/lumos anchor verify`
```
  簽章 governance/anchors/scripts/hooks/pre-push 讀不懂(可能還有合併衝突標記)
  scripts/hooks 底下多了 1 支沒登記的檔:scripts/hooks/pre-push
  掛鉤是自己加的 → 先寫進 scripts/lumos 的 ANCHOR_FILES 再核可
rc=1
```
引句:「msgs += more + extra + (["掛鉤是自己加的 → 先寫進 scripts/lumos 的 ANCHOR_FILES 再核可"] if extra else [])」

`live` 只收「簽章讀得懂而且不是墓碑」的檔。簽章壞掉、缺簽章的掛鉤,就算本來就寫在 `ANCHOR_FILES` 裡,也會被算成「沒登記」。兩條分支都改 `pre-push` 就會撞這份簽章,屬於正常情境。

擋下本身是對的,錯的是指示。我另在一個單檔舊版簽章的現場看到 14 支早已登記的掛鉤全被這樣點名。修法方向:名單檢查要把 `_anchor_scope` 裡的檔算成已登記。

歸因:有證據的修復回歸。`extra` 與這句訊息是 r2-repair.patch 新增的,修前的 `_anchor_split_problems` 沒有名單檢查。

## F3 接舊分支時,「測試落在入口」仍用文字行判名字,字串裡的行會誤擋

severity: minor
blocking: 否
依據: repro: `python3.14 -B` 匯入 `suite_split`,對三組假的入口原文呼叫 `_entry_strays(theirs, result)`
```
string-literal: ['測試 t_fake 會落在入口,入口不放測試;重跑 carry 加 --new-file <主題>,…']
indented: []
async: []
```
引句:「names = lambda t: set(re.findall(r"(?m)^def (t_\w+)", t))      # noqa: E731」

分支如果改了入口裡某個共用輔助函式,讓它的三引號字串中有一行頂格的 `def t_fake`,`carry` 就擋下。它建議的 `--new-file` 只搬「共同起點沒有的名字」,改既有函式搬不走,所以照提示做仍然被擋。

同一輪修補在別處(`_ts_module_names`、重演工具的 `owners`)已改用語法樹。這裡改成比對 `units()` 出來的函式單位即可。縮排在 `if` 裡的與 `async` 的寫法抓不到,這兩種很少見。

歸因:有證據的修復回歸。`_entry_strays` 是修補新增的函式。

## F4 單檔簽章的工具鏈 repo 只剩一個空殼 `scripts/lumos_tests/`,就整組判成一檔一份而驗簽失敗

severity: minor
blocking: 否
依據: repro: 臨時複本簽出 837ae934(單檔清單),`mkdir scripts/lumos_tests; touch scripts/lumos_tests/.DS_Store`,分別用修前、修後的 `scripts/lumos` 跑 `anchor verify --repo .`
```
--- 無資料夾
✓ anchor verify — 17 個驗證器檔案都跟基準線一致,沒被動過
--- 只多一個被忽略的雜檔
!! scripts/lumos_tests/
✗ anchor verify 失敗——…
  沒簽過的檔:scripts/test_lumos.py
--- 修前
✓ anchor verify — 17 個驗證器檔案都跟基準線一致,沒被動過
```
引句:「if any(os.path.lexists(Path(root) / d) for d in (_ANCHOR_DIR_REL, _SUITE_PARTS_REL)) and _is_toolchain_repo(root):」

判模式只看資料夾在不在,不看裡面有沒有分檔。這時照跑 `anchor approve`(不帶 `--per-file`),會直接把 repo 換成一檔一份。

實際會碰到的範圍很窄:要「新版 lumos 配單檔簽章的工作樹」。它往擋下的方向錯,不會放行。修法方向:分檔資料夾那一條改看 `_suite_part_rels` 非空。

歸因:有證據的修復回歸,兩版結果如上。

## 鏡頭三問

**① 原問題修好了沒有(行為證據)**
在臨時複本逐支跑。「修前」是把 `scripts/lumos`、`suite_split.py`、`pre-push`、`merge_replay.py` 退回 3f5c353,測試保留修後版。

| 測試 | 修後 | 修前產品碼 |
|---|---|---|
| `t_tsplit_carry_writes_checked` | 8/0 | 0/8 |
| `t_tsplit_carry_leftover_markers` | 7/0 | 2/5 |
| `t_tsplit_prepush_unsaved_signature` | 5/0 | 3/2 |
| `t_tsplit_parts_force_split` | 3/0 | 2/1 |
| `t_tsplit_tamper_each_blocked` | 35/0 | 31/4 |
| `t_tsplit_retired_file_has_exit` | 6/0 | 5/1 |
| `t_tsplit_small_change_judge` | 4/0 | 2/2 |
| `t_tsplit_old_list_bad_names` | 5/0 | 0/1 |
| `t_tsplit_replay_reads_names` | 2/0 | 0/2 |

(格式是通過/失敗。)

另外把 `_write_all` 的失敗還原拿掉,`t_tsplit_carry_writes_checked` 會紅(7/1),所以這段有測試守著。

以下幾項修前產品碼也全綠,只能算「沒有修前紅燈證據」:`t_tsplit_module_names_once`、`t_tsplit_keys_suite_part_changed`、`t_tsplit_split_and_verify`。前兩者的修改在測試檔本身,我的退版沒有退它。G7 的兩支測試沒跑,未判定。

**② 正常、錯誤與相鄰路徑是否仍成立**
- **仍成立**:`t_tsplit_carry_old_branch`(8/0)與 `t_tsplit_single_file_mode_unchanged`(4/0)修前修後都綠。當前分支的 `anchor verify` 通過,17 個檔。
- **不成立**:相鄰的錯誤路徑有 F1、F2、F3、F4。
- **修好的部分**:`git status` 回非 0 時,現在會擋下並講「查不出」。

**③ 新發現的案例在修前、修後各是什麼結果**

| 案例 | 修前 | 修後 |
|---|---|---|
| F1 | 放行 | 誤擋 |
| F2 | 沒有這句指示 | 印出錯的指示 |
| F3 | 沒有這個檢查 | 誤擋 |
| F4 | 驗簽通過 | 驗簽失敗 |

F2、F3 的「修前」是讀修補差異得出,沒有實跑舊版。

**未驗範圍**
沒跑整套測試,沒跑歷史合併重演,沒驗 CI 設定。合約綁定測試在搬進分檔後能不能被索引找到,這次沒有分檔可搬,未驗。不對整體有無回歸下保證。

**清理**
我的臨時目錄已用指定的字面指令刪掉。第一次跑探針時沒改 `TMPDIR`,測試紅而保留的現場在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-m4fm7j9o`。它在我那一層之外,依派工限制沒有刪,請編排者處理。

## 固定席

- **anchor-integrity**:受影響。擋竄改的方向沒有變弱:分檔資料夾存在就強制一檔一份,未登記的掛鉤也會擋,篡改案例 35/0。副作用是 F2 的錯誤指示與 F4 的誤判模式。
- **lumos-cli-lifecycle**(re-inject 保留 sentinel 之外的內容):不影響,修補差異沒有碰注入區塊的程式。綁定測試沒跑。
- **bound-tests-gate**:不影響修補部分。`_keys_suite_select` 改用主程式的收檔規則,相關子集 2/0。修補沒有改合約測試怎麼跑。
- **guard-kill**(rc 優先序、JSON 一行):不影響,修補差異沒有改 guard kill 的程式。
- **lumos-cli-read**(search 預設排除 superseded):不影響,沒有碰搜尋。
- **測試執行器**:修補只改分檔清單的來源與手冊文字,入口載入、分片、`-k` 的程式沒動。單支 `-k` 跑得起來。
- **pitfalls-code-loop**:不影響,分級與表態的程式沒改。
- **code-loop守衛main-direct盲區**:它牽連 `pre-push`。本次只動簽名檔提交檢查那段,沒改 main 直推的判定。F1 是這段的新問題。
- **只列名的其餘節點**:沒有逐篇讀,未判定。
- **新增殘留**:`r2-snapshot.patch` 裡沒有 `governance/residual-index.json` 或 `docs/.governance-log.jsonl` 的改動,搜 `residual-ask` 是 0 筆。所以沒有要逐條答的殘留問答,換編號重問與第二代理兩題不適用。
- **表態記錄**:`py-eventloop`、`py-parallel`、`py-external`、`py-memory` 沒找到可反駁之處。`py-hotpath` 所指的測試我沒有跑,未判定。

最高等級:major(F1)。
