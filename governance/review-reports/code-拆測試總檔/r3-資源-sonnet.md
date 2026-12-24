severity: minor

## F1 寫入索引之後、刷新索引之前按 Ctrl-C:工作目錄還原了,索引沒還原,放棄合併與重跑都走不通

severity: minor
blocking: 否
依據: repro: 在合併途中讓 `_git` 一遇到 `--refresh` 就丟 KeyboardInterrupt 再跑 `carry`,接著跑 `git merge --abort` 與 `carry`

```
interrupted
--- unmerged
       0
--- abort
error: Entry 'scripts/test_lumos.py' not uptodate. Cannot merge.
fatal: Could not reset index file to revision 'HEAD'.
rc 128
--- rerun
擋下:scripts/test_lumos.py 沒有還沒解的衝突(可能已經搬過了);要檢查解完的結果用 carry --check,要重來先 git merge --abort
rc 2
```

引句:「_git(root, "update-index", "-q", "--unmerged", "--refresh", check=False)」

file: `scripts/suite_split.py:349-351`

- **失敗場景**:這次新加的刷新放在同一個 `try` 裡、`--index-info` 之後。刷新途中被 Ctrl-C(或 git 起不來丟 OSError),`except BaseException` 只把檔案寫回舊內容,索引已經是合好的 stage 0。
- **後果**:工作目錄是舊內容,索引是新內容。使用者照提示跑 `git merge --abort` 被拒,重跑 `carry` 也被擋。
- **範圍**:時間窗只有一次索引刷新,很短,所以判低。我是用注入中斷重現的,沒有量真人按鍵撞中的機率。
- **修法方向**:把刷新移到 `try` 外面,或在還原分支裡不把已登記的索引留成半套。
- **歸因:未判定**。這個時間窗是本次修補加的行帶出來的,修前沒有這一行,同一個注入點打不到。修前(`646ff807d` 的 `suite_split.py`,`grep -c -- --refresh` 為 0)正常跑完 `carry`,`git merge --abort` 本來就是 rc 128。所以它不是「原本好的被弄壞」。

## 三問

**① 原問題的修復效果有何行為證據**(只列我實跑過的)

- **接舊分支後放棄合併(G2)**:
  - 修後用真實大小(142 分檔、5,262 支)跑 `carry`,再 `git merge --abort`,rc 0。
  - 修前版本同一場景 rc 128。
  - 在複本刪掉刷新那一行,`-k t_tsplit_carry_old_branch` 由 9 過 0 紅變成 7 過 2 紅。
- **同一份內容記住解析結果(G6)**:同一場景跑 `carry`,有快取 58 秒、峰值 0.97GB;拿掉快取 79 秒、1.13GB。兩次量的時候機器負載都很高(33 到 79),秒數只能看相對大小。
- **未驗**:G1(推送掛鉤)、G3(掛鉤名單與提示)、G4(壞檔名、空分檔資料夾)、G5(重演工具)我沒有跑案例,判未判定。G2 的另外兩條(字串裡的假測試、主程式讀不進來)也沒跑。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立**

- **切檔與比對**:`split` 10 秒、峰值 0.35GB;`verify` 25 秒 CPU、峰值 0.79GB,8,413 個單位相同。
- **驗簽**:真切並核可後,159 支簽章一致,每次約 4.7 秒。驗簽函式本身 0.31 秒、13 次 git 呼叫。命令列整體的 0.59GB 峰值,我推定是直譯器編譯主程式本身,沒有另外證實。
- **入口判假測試**:搬完後入口只有約 1,400 行,解析 0.02 秒;入口含衝突標記時也沒有出現平方成長。
- **重演工具的記憶體**:`owners()` 之後父程序 373MB,清掉快取後 215MB。多留約 160MB 到程式結束,不構成問題。
- **推送掛鉤**:我只讀了程式。`status` 失敗時多呼叫一次 git 只為印原因,有 `|| true`,沒看到問題。
- **子程序**:修補沒有新增背景程序。新增的 git 呼叫都是同步的。

**③ 新發現在修前、修後的結果**

只有 F1,兩版結果與查證方式寫在該條裡。

## 固定席

| 節點 | 判定 |
|---|---|
| Issues/code-loop守衛main-direct盲區 | 不影響:本次掛鉤修補只動簽名檔有沒有提交那一段,沒動 main 直推判斷。 |
| Systems/anchor-integrity | 修補改了名單比法、檔名判斷、分檔模式判定。大小實測下核可後驗簽通過;逐條行為我沒重跑,未判定。 |
| Systems/bound-tests-gate | 不影響:修補沒動綁定測試的挑選與執行,測試總檔只加案例。 |
| Systems/lumos-cli-lifecycle | 不影響:沒動 re-inject 的區塊覆寫。 |
| Systems/測試執行器 | 不影響:修補沒動載入分檔與挑測試的程式。 |
| Systems/guard-kill | 不影響:沒動離開碼優先序與 `--json` 輸出。 |
| Systems/pitfalls-code-loop | 不影響:修補沒動分級邏輯;新增的 REVISIT 是記下原有做法。 |
| Systems/lumos-cli-read | 不影響:沒動 search。 |
| 只列名的其餘節點 | 修補只碰驗簽、切檔工具、重演工具、掛鉤一段與測試,沒看到牽連;沒有逐篇打開,未判定。 |

**殘留**:「算不出來」那一段,我查了 `837ae934..2c4d90c8e` 對 `governance/residual-index.json` 與 `docs/.governance-log.jsonl` 的差異,兩者都沒有改動。圖譜差異裡 `residual` 出現 0 次,所以沒有新增殘留,也沒有換編號或改字重問的對象。

**表態**:
- `py-memory`:0.97GB 的宣稱我實測相符。「不記住時約 1.2GB」我量到 1.13GB,相近。
- `py-hotpath`:綁的測試存在,我沒重跑。
- `py-parallel`、`py-external`、`py-eventloop`:沒看到反例。

## 清理

- 我的臨時目錄 `/tmp/lumos-seat-work/code-拆測試總檔/資源-sonnet` 已刪。
- **有一處沒清**:刻意改壞後那次紅燈,執行器把現場留在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-rkhr_jsx`。它是我這一席產生的,但在我那一層之外,照派工限制沒有刪,請編排者處理。

最高等級:minor(1 條)。
