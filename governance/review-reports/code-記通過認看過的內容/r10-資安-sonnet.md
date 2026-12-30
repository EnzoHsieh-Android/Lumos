severity: minor

## F1
severity: minor
blocking: 否
引句:「也不跑原專案的掛鉤(什麼都沒更新,git 抓檔時照樣會叫)」
依據:
- 在我的臨時部分複製專案裡,直接呼叫 `scripts/lumos` 的 `_review_cover_fetch`,本機是 git 2.54.0。
- `.git/hooks/reference-transaction` 這種檔案式掛鉤沒有跑,修正有效。
- 用 `hook.<名>.command` 加 `hook.<名>.event=reference-transaction` 宣告的設定式掛鉤照樣跑了。`core.hooksPath=/dev/null` 關不到它。
- `git help config` 只列出按名字停用的 `hook.<friendly-name>.enabled`。實測 `-c hook.reference-transaction.enabled=false` 無效,`-c hook.probe.enabled=false` 有效。
- 測試 `t_cover_freeze_fetches_missing` 這次新增的斷言只放了檔案式掛鉤,所以擋不到這一條。我沒有跑這支測試。

失敗情境(類別③,照常操作就走過「補抓不跑原專案掛鉤」這道保護):
- 誰:使用者本人或照常操作的 AI。
- 從哪:在部分複製的專案裡跑 `lumos code-loop freeze`,記通過的判定走同一條補抓路。
- 送什麼:該專案自己用 git 2.54 的新寫法設了掛鉤,例如它的安裝腳本跑過 `git config hook.x.command …`。
- 拿到什麼:缺內容而補抓時,那支掛鉤照樣執行。

嚴重度定 minor 的理由:`.git/config` 不會隨 clone 帶過來。能改它的人本來就能用 `remote.<名>.uploadpack` 或 `core.sshCommand`,在任何一次 fetch 執行程式。

重現:
1. 建一個開了 `uploadpack.allowFilter` 的來源庫,用 `--filter=blob:none` 複製。
2. 在複本設 `hook.probe.event reference-transaction`,`hook.probe.command` 設成寫一個記號檔。
3. 呼叫 `_review_cover_fetch(複本, [舊版檔案編號], (), None)`。回傳空字串,記號檔出現。

修法方向:先用 `git config --get-regexp '^hook\..*\.event$'` 列出名字,再逐個帶 `-c hook.<名>.enabled=false`。或者把 docstring 的宣稱改窄,寫明只關檔案式掛鉤。

同一個問題下的另一條殘留路(順手記,不另立條):
- freeze 寫完材料後會跑 `_review_dirty`,也就是在原專案跑 `git status`。
- 我實測設了 `filter.probe.clean` 加 `.git/info/attributes`,被碰過時間戳的檔會讓這支過濾器執行。
- `_GIT_ENTRY_CONFIG` 已經關掉 `fsmonitor`、外部 diff 和 gpg,內容過濾器是主程式註解寫明不在這裡關的已知上限。
- 所以「在別人的專案裡凍材料不會執行它設定的程式」這句話不成立。

## 逐項查核(沒有發現)

**掛鉤與線上檢查(衝突解法)**
- 我用 `git show --remerge-diff` 逐個看了三次合併提交。
- `ci.yml` 的 ruff 清單、`pre-commit` 與 `post-commit` 的白名單、`_VENDORED_TOOLKIT`、`ANCHOR_FILES`、兩支測試的清單,都是兩邊取聯集。`leak_scan_guard.py` 和 `review_cover.py` 都在,沒有少擋。
- `scripts`、`.github`、`.lumos`、`skills` 底下沒有殘留衝突記號。
- 掛鉤沒有新增任何執行不可信位置檔案的路徑。
- 兩支掛鉤、改到的四支測試、`test_lumos.py` 和三支配套模組的內容指紋,都對得上 `governance/anchors`。`scripts/lumos` 本身沒有對應的基準檔。
- `06-代碼審與推送.md` 的衝突取了本分支那一邊,主線那邊的兩句提示不見了(分段範圍、要看「提醒:」那一行)。這不影響資安,交給別席判斷。

**載入配套模組改用 `_sibling_module`**
- 它跟原本的 `_paired_module` 行為相同:只從主程式所在資料夾讀,經 `_bundle_read` 核對 SHA-256,再編譯核對過的那份位元組,不留快取檔。
- 三個指紋常數跟三支模組的實際雜湊一致。全庫已沒有人呼叫 `_paired_module`。不會載到被換過內容的檔。

**放行清單 16 筆**
- 16 筆的指紋都能在所指的檔裡唯一對到一行,位置就是證據包列的那些檔與行。
- 治理帳 12 筆:都是 `fix-check` 事件的 `token` 欄,值是 32 位十六進位的流水編號。
- 證據檔 4 筆(`r8-evidence.json`、`r9-evidence.json` 的第 177、240 行):是秘密掃描自己印的指紋。回查到的原始行,`token` 欄是審查帳的短編號。
- 16 筆都不是金鑰。原本的放行項目沒有被刪改。

**補抓修正的其他部分**
- 檔案式掛鉤已關掉。
- `diff-tree` 觸發的惰性抓取會繼承同一組 `-c`。
- 隔離環境不讀原專案設定。

**三類總結**
- ①提示注入:已看,無。
- ②越界讀寫與執行:只有 F1。
- ③一步繞過的守衛:只有 F1。

## 證據包逐筆判讀
- 16 筆已放行的密鑰命中(`Edc7eb159b664` 到 `E756f60e23db3`):同上,都是誤報,放行合理。
- `Edd3802720054`(`scripts/lumos:104789` 資源類)和五題 `pitfalls-stack`:沒有資安面。
- 表態紀錄:`py-external`、`py-memory` 兩題與資安無關,我沒有去複核。
- `secret-scan` 回報有 1 支檔太大或讀不到。證據包沒寫是哪一支,我也沒有查。

## 圖譜鏡頭逐條(只看資安面,依 diff 與鏡頭摘要判,沒有逐篇開節點)
| 節點 | 本次改動的影響 |
|---|---|
| `canary-record未落盤事件` | 牽連的是慣例測試,記帳路徑沒改,無 |
| `vendored測試套件在消費端假紅` | `pre-commit` 白名單只多了兩支工具自己的檔,且源 repo 守門還在,無 |
| `loop-convergence-recording` | `scripts/lumos` 的衝突解法不碰收斂帳,無 |
| `design-loop`(★INVARIANT★) | 處置閘沒改,無 |
| `測試執行器` | 只改清單與守衛掃描範圍,掃描檔變多,沒有放寬 |
| `pitfalls-code-loop` | ruff 清單取聯集,無 |
| `lumos-cli-read`(★INVARIANT★) | 搜尋濾網沒改,無 |
| `測試假綠形態`(★INVARIANT★) | 新斷言有配「掛鉤平常真的會跑」的前置斷言;漏了設定式掛鉤,見 F1 |
| 只列名的其餘節點 | 沒有逐篇開 |

`test_git_entry_env.py` 把 `version` 加進唯讀子命令清單,`git version` 確實唯讀,沒有放寬守衛。

我的臨時目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/資安-sonnet` 已刪除。原工作樹只做唯讀操作。
