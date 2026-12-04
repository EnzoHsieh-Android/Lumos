severity: minor

我在 10 萬支檔、1 萬支 .cs 被改的測試 repo 上實測,沒找到會讓正常推送超過 20 秒預算、或漏印提醒的洞。以下是兩條 minor。

1. 工具副本狀態每一格各算一次,不受截止時間管
severity: minor
blocking: 否(只是成本偏高,沒有錯誤行為;改動含工具檔名的推送才會中)

- `_unseen_files` 每次都呼叫 `_vendored_skip(rr, rng, paths=paths)`。
- 改動路徑含工具檔名時(消費專案做 `lumos update`),會對 `_VENDORED_ALL`(34 支)在起點與終點各跑一次 `git show`,約 68 次。
- 這段沒有帶 deadline,也不在 `_UNSEEN_MEMO` 裡。推送判定走三格,每格重算一次。
- 實測:改動加入 `scripts/lumos` 後,三格合計 6.0 秒,對照沒改工具檔時約 1.9 秒。單次 `_vendored_skip` 約 1.4 秒,所以三格白花約 4.3 秒。
- 每支 `git show` 各自有 20 秒上限,不吃共用的 `_UNSEEN_BUDGET`。git 卡住時,最壞可超出「20 秒共用預算」的承諾。
- 建議:`states` 參數已存在,三格共用一次 `_vendored_range_states`;或先確認有宣告副檔名的候選檔,再算工具副本。

引句:「vend = _vendored_skip(rr, rng, paths=paths)」
file: `scripts/lumos:37650`
file: `scripts/lumos:37570`

2. test-guard 的沒看清單沒有上限
severity: minor
blocking: 否(輸出量大但不影響判定與 rc)

- `_unseen_guard_lines` 對每支沒看的檔印一行。`--json` 的 `unseen.files` 也一樣,是 `unseen["files"]` 全列。
- 實測:1 萬支 .cs 被改,印 10001 行。code-loop 的放行小結只印計數,沒有這個問題。
- 提醒行本身有 `_UNSEEN_LINE_MAX` 字數上限,逐檔清單沒有條數上限。

引句:「return [head] + [f"  {_kill_esc(f[0])}(」
file: `scripts/lumos:86563`

資源三問與截止時間的查核結果

- **①子程序收尾**:新加的三支 git 都用 `subprocess.run(timeout=left)`,逾時會被殺並回收。
  - 我用一支會睡死的假 git 實測:2 秒預算回 `逾時`,耗時 2.0 秒。
  - 截止時間已過時耗時 0.0 秒,git 沒被呼叫。
  - 假 git 留下的孫程序是我測試用的 sh 腳本自己產生的,不算產品問題。
- **②時間預算**:
  - 剩餘 ≤0 時不呼叫的檢查,`_sc_numstat` 和 `_unseen_lists` 兩處都有。逾時回「算不出來(逾時)」,不會靜默漏印。
  - `_UNSEEN_MEMO` 的鍵是 `(repo, 範圍)`,在 `_codeloop_unseen_step` 設定,`finally` 還原成 None。同一份清單在三格間只取一次。
  - 失敗結果不進快取,後兩格會重試,但被同一個截止時間限住。
  - 100 萬檔量級的 ls-tree 輸出我沒實測;100 萬級的記憶體是推估。
- **③記憶體與時間**:
  - 10 萬檔、1 萬改動:`git diff --numstat` 1.3 秒、ls-tree 0.05 秒、三格 Python 部分每格約 0.15 秒。
  - 整個程序最大駐留記憶體 83MB,沒有二次方行為。
  - 沒有宣告副檔名的專案,`_unseen_decl_exts` 回 None,不花任何成本。
- **順帶看到的舊債**:`_codeloop_disp_range` 內的 `git merge-base` 沒有 timeout。它在放行路徑上現在每次都會被呼叫,但不屬於這份 diff 的新增。

pitfalls manifest(`scripts/lumos:86594`「共享狀態有沒有鎖保護?」)
- 判誤報。`global _UNSEEN_MEMO` 是單程序、依序操作,在 `finally` 還原;依本 repo 規則,併發類判範圍外。

圖譜鏡頭
- **Systems/bound-tests-gate、pitfalls-code-loop、guard-kill 的 rc 優先序:** 這份 diff 不改任何 rc,誠實層全是 print,沒有破壞。
- **Systems/guard-kill 的「`--json` 成功時 stdout 恰一行 JSON」:** test-guard 的 `--json` 只多一個 `unseen` 鍵,仍是單一 JSON 輸出,沒有破壞。choice-points 沒有 `--json`。
- **Issues/code-loop守衛main-direct盲區(牽連 `scripts/hooks/pre-push`):** 轉印樣式抽成 `_cl_ok_forward_re`,內容與原本相同,沒有破壞。
- **Systems/design-loop、lumos-cli-lifecycle、lumos-cli-read、測試假綠形態:** 這份 diff 沒碰到它們的合約行。
- **residual:** diff 沒改 `residual-index.json`,免答。

最高 severity:minor;blocking 條數:0
