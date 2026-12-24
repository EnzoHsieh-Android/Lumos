severity: major

## F1 拆完之後 `t_tsplit_module_names_once` 一定紅,下一個搬移合併請求會被擋
severity: major
blocking: 是
依據: repro: `python3.14 scripts/suite_split.py split`(在 3f5c3539 的臨時複本)之後跑 `python3.14 scripts/test_lumos.py -k t_tsplit_module_names_once`
```
  ✗ 沒有變數在兩個檔各賦值一次  CTL:test_134_swift_module.py 與 test_135_guard_kill.py、CTL:test_134_swift_module.py 與 test_136_situation_rule.py、_inf:test_105_choice_kill.py 與 test_135_guard_kill.py、a:test_014_android_native.py 與 test_017_android_e2e.py、…(共列 10 筆)
  ✗ FAILED t_tsplit_module_names_once(1 條斷言)
0 passed, 1 failed
```
引句:「只解析行首的賦值那一行的名字,不整份解析」

file: `scripts/test_lumos.py:238380`

- 這支測試逐行看行首的 `名字 =`,沒分辨那一行是不是在三引號字串裡。假程式夾具裡的 `CTL = %r`、`a = sys.argv[1:]` 都被當成模組變數。
- 用語法樹查同一份切好的結果,跨檔同名的只有 `i`、`n`,看名字像是賦值式裡推導式的變數。點名的 `CTL`、`a`、`_inf` 都不在語法樹的結果裡。
- 失敗清單只印前 10 筆(`[:10]`),實際筆數可能更多。
- 這一段分檔資料夾還不存在,測試只掃入口一個檔,所以現在是綠的。一搬移就紅,而搬移那個合併請求宣稱只搬不改。
- 反方向也漏:`x: int = 1` 切出來的 `x: int` 過不了 `isidentifier()`,帶型別註記的跨檔重複賦值抓不到(讀碼推得,沒跑)。
- 同一份切好的樹上,其他 21 支 `t_tsplit_*` 逐支跑都是綠的。

## F2 `carry` 寫完入口、`git add` 失敗後,分檔沒搬,重跑又被拒
severity: minor
blocking: 否
依據: repro: 合併撞在總檔時先 `touch .git/index.lock`,跑 `carry`,移掉鎖再跑一次
```
擋下:git add -- scripts/test_lumos.py 失敗:fatal: Unable to create '…/.git/index.lock': File exists.
(移掉鎖之後)
擋下:scripts/test_lumos.py 沒有還沒解的衝突(可能已經搬過了);要檢查解完的結果用 carry --check,要重來先 git merge --abort
grep -c 'branch edit' scripts/lumos_tests/test_022_runner_default.py → 0
```
引句:「_write(root / rel(f), heads[f] + result[f])」

file: `scripts/suite_split.py:345`

- 迴圈是逐檔「寫一個、登記一個」,入口排第一。入口寫完、登記失敗(例如 IDE 或別的工具占著索引鎖),其他分檔就沒寫。
- 重跑時入口已經沒有衝突標記,被判成「可能已經搬過了」,但分支的修改其實不在分檔裡。
- `git merge --abort` 能乾淨退回(實測離開碼 0),資料沒有丟,所以列輕微。
- 改法:所有檔先寫完再逐檔登記,或失敗時把入口還原。

## F3 推送掛鉤的「簽章沒提交」檢查,`git status` 失敗時改成放行
severity: minor
blocking: 否
依據: repro: 用壞掉的索引比對新舊兩種寫法
```
status_rc=128
dirty=[]          ← 新寫法:空字串,走到「簽名檔跟提交的一樣」passed
old_diff_rc=128   ← 舊寫法 `! git diff --quiet`:非 0,會擋
```
引句:「status --porcelain --untracked-files=all -- $_BASELINE 2>/dev/null | head -1)」

file: `scripts/hooks/pre-push:502`

- 腳本只開 `set -u`,`git status` 的離開碼被管線與 `2>/dev/null` 吃掉。git 出錯時治理帳記成「通過」。
- 觸發條件是 git 本身讀不了工作目錄,實務上少見,所以列輕微。

## 資源與時間實測(真大小:142 個分檔、5,253 支、159 份簽章)

| 項目 | 拆前 | 拆後 |
|---|---|---|
| `--list` 啟動 | 4.5–6.7 秒,1.44 GB | 2.6 秒,102 MB |
| `--suite keys` 挑測試 | 9.2 秒,1.44 GB | 4.8 秒,201 MB |
| `anchor verify` | 1.7 秒 | 1.7 秒(記憶體約 590 MB,跟只跑 `hook-api` 一樣) |
| `enforcement`(開場掛鉤上限 10 秒) | 沒量 | 2.5 秒 |

- 單檔包每次重組約 10 毫秒,解碼 13 毫秒。
- `split` 5.8 秒;`verify` 11.7 秒、584 MB;`anchor approve` 2.1 秒。
- `carry` 一條小改動分支要 44 秒、峰值 816 MB。這是一次性工具,不列發現。
- `merge_replay.py` 跑 116 次合併花 29 秒。
- 沒找到孤兒子程序,也沒找到會擋掉正常操作的時間預算。

## 表態記錄
- `py-eventloop`、`py-parallel`、`py-external` 標 na:同意,讀 diff 沒看到反例。
- `py-memory` 標 na:同意,量到的峰值如上,拆後執行器記憶體反而大降。
- `py-hotpath` 標 satisfied:同意。`t_tsplit_split_and_verify` 實跑 12 條全過;它只用小總檔,真大小的耗時以上表為準。

## 固定席
- `Issues/code-loop守衛main-direct盲區`:不影響。推送掛鉤只改了簽章的提示文字與未提交檢查,沒碰推送範圍的判法。
- `Systems/anchor-integrity`:行為照筆記新增的一檔一份段落。`t_tsplit_tamper_each_blocked`(31 條)、舊工具、單檔模式不變三支實跑都綠。
- `Systems/lumos-cli-lifecycle`(re-inject 合約):不影響。`_vendor_toolchain` 只改工具檔的複製方式,紀律區塊重注入那段沒動。
- `Systems/測試執行器`:`-k`、`--list`、`--shard`、`--suite` 在分檔下有 `t_tsplit_loader_runs_parts` 實跑綠;拆後的問題見 F1。
- `Systems/bound-tests-gate`(合約):判定邏輯沒改。合約測試靠 `-k` 跑,執行器會載入分檔。本席沒另外驗綁定測試索引掃不掃得到分檔。
- `Systems/guard-kill`(兩條合約:離開碼優先序、JSON 單行):不影響,diff 沒碰 guard kill 的程式,筆記只改了一行回頭條件的寫法。
- `Systems/lumos-cli-read`(search 排除 superseded):不影響,搜尋路徑沒改。
- `Systems/pitfalls-code-loop`:`governance/anchors/` 進了簿記清單與「不算純文件」清單;`t_tsplit_readers_follow` 實跑綠,只推簽章檔仍跑全套。
- 新增殘留:沒有。`governance/residual-index.json` 在這個版本不存在,本範圍 `docs/.ledger` 的差異裡沒有任何 residual 字樣。所以沒有換編號、改字重問或第二代理要核的筆數。

臨時目錄 `/tmp/lumos-seat-work/code-拆測試總檔/資源-sonnet` 已刪。

整份最高等級:major(F1)
