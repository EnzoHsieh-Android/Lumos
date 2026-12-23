severity: major

## F1 上一輪修補把「不讀使用者全域 git 設定」這道隔離拿掉了

引句:「TMPDIR|SSL_CERT_\w+|NODE_EXTRA_CA_CERTS|(https?|no)_proxy|DOTNET_\w+|ANTHROPIC_\w+", re.I)」

severity: major
blocking: 是

**原因**:`_git_env()` 會先丟掉外來的 `GIT_CONFIG*`,再自己設三個安全值:`GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_SYSTEM=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`。修補從 `KEEP` 刪掉了 `GIT_CONFIG_\w+`,於是 `clean_env()` 連這三個安全值一起濾掉。受測會談(`child_env`)和判分指令(`Run.sub`)從此都讀使用者的 `~/.gitconfig`,沙盒沒有擋這個檔。

**攻擊路徑**(屬「非刻意就繞過守衛」):
- **誰**:使用者本人,或照常操作的 AI。
- **從哪**:照常執行 `run.py --jobs` 或 `--regrade`。
- **送什麼**:自己平常就有的全域 git 設定。
- **拿到什麼**:隔離被意外走過,分數可能判錯。

**用假家目錄實測的結果**(修前 → 修後):

| 項目 | 修前 c439362a | 修後 919168c9 |
|---|---|---|
| 環境裡的 `GIT_CONFIG_*` | 三個都在 | 全沒了 |
| 受測者提交時執行全域 `core.hooksPath` 的掛鉤 | 否 | 是 |
| 受測者拿得到全域認證助手(`git credential fill`) | 否 | 是 |
| 全域 `excludesfile` 含 `*.md` 時,硬規則「先到的報告沒寫進硬碟」(報告其實寫了) | False(正確) | True(假通過) |
| 全域 `color.ui=always` 時,判分用 `git diff` 抓到的 `+` 行 | 抓得到 | 空清單 |

- **連帶影響**:`+` 行抓不到會讓 `pn_write` 的「開頭欄位用指令改」和「這篇過格式檢查」判成沒做到。
- **沙盒內**:另用 `sandbox-exec` 套 `run.profile` 跑過,受測環境讀得到假家目錄的 `core.hookspath`。
- **這台機器目前的狀況**:全域設定有 `core.excludesfile` 和 `credential.https://github.com.helper`(只看鍵名)。`excludesfile` 對我試的四個路徑都沒有忽略,沒看到今天的分數因此翻掉。認證助手設定會進到受測環境;它在沙盒裡能不能真的取出權杖,我沒試。
- **已提交的 218 場成績**:有沒有受影響,我沒驗。但現在用 `--regrade` 重判,就是走修後這條路。

**歸因:有證據的修復回歸。** 查證指令:用 `git archive` 把兩版匯到暫存目錄,各跑同一支探針 `PYTHONDONTWRITEBYTECODE=1 python3.14 probe.py pre|post`,結果如上表。`selftest.py` 裡搜不到任何 `GIT_CONFIG` 斷言,所以沒有測試會紅。

**修法**:`clean_env()` 過濾之後,用 `env.update(...)` 把那三個值補回去;或在 `KEEP` 精確列出這三個名字(外來的值早已被 `_git_env` 丟掉)。同時補一支自測:`clean_env()` 與 `child_env()` 的輸出必須含 `GIT_CONFIG_GLOBAL=/dev/null`。

## 逐類結果

- **① 提示注入**:已看,無。派工詞和題目都是寫死的,受測者的輸出只進判分用的比對。
- **② 讀寫與執行越界**:除 F1 外沒有新發現。
  - 對 r4 快照搜信箱與常見金鑰樣式,排除 `example.*` 後沒有命中。
  - `setup_arms.py` 產生的 `bin/lumos` 已改用 `shlex.quote`。
  - 判分程式在沙盒外讀受測目錄的檔,會跟著捷徑走。結果只留布林值,我寫不出外洩路徑,不列為發現。
- **③ 一步繞過的守衛**:即 F1。

## 三問

1. **原問題修好了嗎(只驗我試過的兩項)**:
   - 沙盒寫入:假家目錄的 `shell-snapshots`、`session-env` 修前寫得進,修後被擋;自己那一場的資料夾兩版都寫得進。
   - nohup:修前執行期間 `SIGHUP` 被接管,修後維持忽略。
2. **正常、錯誤與相鄰路徑**:
   - 相鄰的環境過濾路徑不成立(F1)。
   - G1 補判分與重判、G2 守衛逐項拿掉、G3 手改偵測、G4 加跑排程:未判定,沒跑對應案例。
   - G6 的三場煙霧測試需要呼叫 claude,依紀律沒跑,未判定。
   - 兩段式中斷沒有實際送訊號驗,未判定。
3. **同一案例修前修後**:見 F1 的表。

## 圖譜鏡頭

- **測試假綠形態**:跟 F1 同類的缺口是這次改了隔離行為卻沒有會翻紅的測試。那條合約要求的是修 bug 的還原翻紅釘要配前置斷言,補測試時照做,先斷言 `_git_env()` 確實給了三個值。
- **test-quality-handbook、測試執行器、arch-alignment-lens**:只因 `scripts/test_lumos.py` 被牽連,不影響資安面。
- **授權與歸屬**:不影響,這次沒動 `_VENDORED_TOOLKIT`,也沒動 `scripts/lumos` 的檔頭。
- **bound-tests-gate、canary-audit、guard-kill**:不影響,這次沒改它們的閘或記帳程式。
- **其餘只列名的節點**:不影響,改動限於評測資料夾、筆記、帳本和測試總檔。
- **新增殘留**:鏡頭說算不出來;我搜 r4 快照,沒有 `residual-ask` 列,也沒碰 `residual-index`,所以沒有要逐條回答的殘留。
- **表態記錄**:那幾條是效能項目,不在本席範圍,沒有驗。

## 未驗範圍

`selftest.py` 全套沒跑,也沒有呼叫 claude。實驗只在暫存目錄做,做完已刪掉 `/tmp/lumos-seat-work/code-skills-no-regression/資安-sonnet`,repo 沒有改動。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/fixtures.py`(`KEEP`、`clean_env`)
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/tasks.py`(`Run.sub`、`c_partial`、`pn_write`)
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/run.py`(`child_env`、`profile`)
