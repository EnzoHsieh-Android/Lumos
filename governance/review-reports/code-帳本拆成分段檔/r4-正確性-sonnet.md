severity: minor

原本要修的問題確實修好了:在附加工作樹的提交掛鉤裡讀另一個專案的帳,修前誤報「少了分段」,修後正常。我找到三條小問題,都不擋。

## 發現

### F1 只靠環境變數指定儲存庫的專案,修後少分段不再擋
severity: minor
blocking: 否
引句:「return tuple({"GIT_INDEX_FILE", *(k for k in os.environ if k not in keep)})」

- **輸入**:專案根沒有 `.git`,靠 `GIT_DIR` 加 `GIT_WORK_TREE` 指到外面的儲存庫(裸儲存庫部署、dotfiles 那種用法),帳裡有一個分段已進 git、磁碟上被刪。
- **路徑**:`_ledger_index` 把兩個變數都拿掉,git 回「不是儲存庫」,而 `root/.git` 不存在,於是判成 `"nogit"`。`segments()` 只在拿到集合時比對缺檔,所以直接略過。
- **結果**:少讀一筆,不擋也不出聲。修前會擋。
- **限制**:這種專案連 `ledger enable` 都跑不成(修前修後都是離開碼 2,我的重現是手放分段)。用法很偏,所以列 minor。一般 clone、附加工作樹、`--separate-git-dir` 都有 `.git`,不受影響。
- **歸因**:有證據的修復回歸。

依據: repro: `bash exp.sh`(臨時專案設 `GIT_DIR`、`GIT_WORK_TREE`,提交分段後刪掉,跑 `lumos ledger cat canary --repo <專案>`;before=458babb3a,after=ebc903a73)
```
[before] env-only repo, segment deleted: cat rc=2
⚠ 分段帳有問題:git 裡有、磁碟上沒有 1 個分段(例 docs/.ledger/canary/20261224T000000000000Z-aaaaaaaa.jsonl),少讀會判錯…
[after] env-only repo, segment deleted: cat rc=0
```

### F2 修補裡 `ledger enable` 的兩處清環境變數,拿掉測試照綠
severity: minor
blocking: 否
引句:「r = _lens_git(root, "rev-parse", "--show-prefix", unset=_ledger_inherited())」

- **改壞方式**:把 `_ledger_enable_blocked` 的 `--show-prefix` 那處,或 `_ledger_enable` 的 `status --porcelain` 那處的 `unset=` 拿掉。
- **結果**:`t_lsplit_foreign_git_env` 兩次都是 6 passed。另外三處(索引、頂端紀錄、忽略規則)拿掉都會紅,這三處的守衛有效。
- **影響**:`enable` 是人直接下的指令,不是放行閘,所以列 minor。
- **歸因**:未判定(這是修補新增程式的覆蓋缺口,修前沒有對應的程式)。

依據: repro: `python3.14 mut.py`(在臨時 clone 逐處改壞,再跑 `-k t_lsplit_foreign_git_env`)
```
== head          ✗ S3 封口看自己的頂端
== ignored       ✗ S4 忽略規則看自己的
== enable_prefix 6 passed, 0 failed
== enable_status 6 passed, 0 failed
== index         ✗ S20 不在 git 裡的資料夾 / 另一個 git repo
```

### F3 筆記說「拿提交編號讀帳那條路不適用」,實測不成立
severity: minor
blocking: 否
引句:「[不適用:拿提交編號讀帳的那條路,版本與儲存庫由呼叫端一起給]」

- **原因**:`GIT_DIR` 會蓋掉 `git -C <root>`。`_ledger_tree`、`_ledger_at`、`_ledger_tamper` 問 git 時沒清這組變數,所以呼叫端給了專案根也沒用。
- **輸入**:`GIT_DIR=<另一個 repo>/.git lumos ledger check --repo <main> --diff HEAD~1..HEAD`,main 的 HEAD 刪掉了一個分段。
- **結果**:回「沒有動到」、離開碼 0。乾淨環境下會正確列出少了分段。
- **輕重說明**:`ledger check` 與推送時的竄改比對只提醒、不擋,而且要在別的 repo 的掛鉤裡跑才會踩到。筆記那句會讓下一個人以為這條路不用管。
- **歸因**:有證據的原有漏查(修前修後結果相同;那句「不適用」是這次修補新寫的)。

依據: repro: `bash ck.sh`
```
== [before] clean env      這段範圍動到已經寫好的紀錄(1 處)
== [before] GIT_DIR=other  ✓ 這段範圍裡沒有動到已經寫好的紀錄  rc=0
== [after]  clean env      這段範圍動到已經寫好的紀錄(1 處)
== [after]  GIT_DIR=other  ✓ 這段範圍裡沒有動到已經寫好的紀錄  rc=0
```

## 核對三問

**① 原問題的修復有什麼行為證據?**
- 單支測試 `t_lsplit_foreign_git_env`:6 passed。
- 真的在附加工作樹裝 pre-commit,用 `git commit -- a` 提交,同時讀另一個專案的帳:修前 `other rc=2`(誤報少分段),修後 `other rc=0`。

**② 正常、錯誤與相鄰呼叫路徑是否仍成立?**
- **臨時索引**:`git commit -- <路徑>` 時,已暫存、磁碟上缺的分段,修前修後都是 `own rc=2`。
- **真的缺分段**:帶著別的 repo 的變數照樣擋(測試最後一條)。
- **一般環境**:沒有 `GIT_` 開頭的變數時直接回空清單,行為與速度不變。有任何 `GIT_` 變數時,每次沒命中快取的查詢會多開一次 `git rev-parse`,量小。
- **環境變數帶的 git 設定**:`GIT_CONFIG_COUNT`、`GIT_CONFIG_PARAMETERS` 由 `_git_foreign_env` 保留(讀程式確認,沒另外實跑)。
- **`_gov_ledger_ignored`**:新參數預設空值,其他呼叫端(健檢、紅燈版那幾處)行為不變。那幾處本來就沒清變數,與這次修補無關。
- **例外**:只靠環境變數指定儲存庫的用法,見 F1。

**③ 同一案例修前、修後結果?** 見各條的重現區塊與上面 ①。

**沒做的**:
- 沒有在掛鉤裡實跑推送,審查席的護欄擋下含推送字樣的指令,我沒有繞過。提交掛鉤有實跑。
- 沒有重跑自主迴圈測試。
- `GIT_COMMON_DIR` 沒有單獨實跑,只確認它在 git 列出的清單裡。

## 證據包逐筆
全部判為誤報,理由分組如下。

- 誤報: E8546dd008c33 理由:`os.open` 後同一行立刻 `os.close`。
- 誤報: Eef0932bf25f4, E3a699569ab95 理由:一個是 docstring,一個是方法定義。
- 誤報: E4765af020405 理由:檔案代號交給回傳物件,由呼叫端關;中間只建記憶體緩衝。
- 誤報: E6f8457f6539b, Ebede61e7722d, E4733676dfaf0 理由:都在 `with` 裡。
- 誤報: E0734b5bc5f15 理由:管線斷掉後把標準輸出改指空裝置,程序隨即結束。
- 誤報: Ec3603a640878 理由:下面接 `with fh_cm as fh`。
- 誤報: Efd5da2dd1c6e, E876b46d7022a 理由:沒有事件迴圈;外部呼叫只有 git 子程序。修補多用到的 `_git_foreign_env` 那次 `rev-parse --local-env-vars` 沒設逾時,它是不碰儲存庫的查詢,我看不出會卡住的具體情境。

## 圖譜固定席
這次修補只改了問 git 時的環境、一個預設空值的參數、一支測試和兩篇筆記。以下判斷依改動範圍作出,沒有逐篇重讀節點全文。

| 節點 | 是否破壞 |
|---|---|
| Issues/code-loop守衛main-direct盲區 | 不會,推送前掛鉤這次沒改 |
| reversibility-governance-ledger | 不會,治理帳寫入與忽略判定的預設行為不變,只有分段那條路多傳清單 |
| guard-kill、pitfalls-code-loop、loop-convergence-recording、design-loop、canary-audit、cross-family-audit、judge-severity-gate、規格閘、risk-tiered-review | 不會,判定邏輯沒動,讀到的帳只在掛鉤環境下變得正確(F1 的偏門用法除外) |
| bound-tests-gate、測試假綠形態、測試執行器、test-quality-handbook、arch-alignment-lens | 不會,只新增一支測試;覆蓋缺口見 F2 |
| autonomous-iteration-loop、審查帳離線統計 | 不會,修的正是它們在掛鉤裡的誤報 |
| lumos-cli-read、lumos-cli-lifecycle、lumos-deinit、slim 三篇、授權與歸屬、anchor-integrity、lumos-refcheck、cochange-guard、check-r-guard、check-t-sentinel、節點範圍與索引守衛、doctor-irreversible-hint、core-invariant-baseline | 不會,修補沒碰它們的路徑 |
| 固定席裡的各篇 Projects 計劃 | 不會,同上;帳本拆成分段檔_計劃只多了一句說明與一列依據 |

## 環境紀錄
- 我的臨時目錄已刪。
- 三次故意改壞造成的紅燈現場由測試執行器留下。派工詞限定我只刪自己那一層,所以沒刪,請代為清理:
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-zw5a7l92`
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-4i2w4dv8`
  - `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-7fe8g1jv`
- 被審的工作目錄多了一個未追蹤檔 `docs/.ledger/kill/20261223T171954058858Z-4a33d723.jsonl`,開工時的狀態快照裡沒有。我在那裡只做過讀取,不是我寫的。

總結:三條發現都是小問題,沒有需要擋下推送的。

模型 ID:claude-sonnet-5-6
