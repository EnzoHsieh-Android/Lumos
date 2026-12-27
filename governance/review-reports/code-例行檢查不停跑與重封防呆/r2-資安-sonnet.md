severity: minor

複看結論:這次修補沒有打開可直接利用的洞。上一輪那個重大問題(自己另寫的換檔)在我看的資安面向已修好。剩兩條 minor,都不擋。

### F1 舊題備份先用較寬的權限建立,再補收緊,中途斷掉就一直是 0644
severity: minor
blocking: 否
引句:「spare.chmod(target.stat().st_mode & 0o777)」
依據: repro: 我的臨時目錄裡的探針腳本:假的 0600 題目檔,分別呼叫修前、修後的 `keep_old`,再讓 `Path.chmod` 丟 `KeyboardInterrupt` 後重跑一次(umask 022)
```
old target 0o644 backup 0o644
new target 0o600 backup 0o600
interrupted-then-rerun backup 0o644
```
位置:`governance/eval/route-benchmark/run.py:178-179`(`keep_old`)。

- **走法:** `_atomic_write_bytes` 對一個還不存在的檔,會照 umask 建成 0644,下一行才改成原本的權限。程序在兩行之間被停掉,或 `chmod` 失敗,備份就留在 0644。下次重跑時 `lexists(spare)` 成立,寫入和 `chmod` 都跳過,內容又對得上,所以不會補收緊,也不會講。
- **攻擊路徑(推論):** 同一台機器的另一個使用者,讀放保留題的資料夾裡的備份檔,拿到舊題。這落在本 repo 單人使用的威脅模型之外,屬縱深防禦。
- **歸因:** 有證據的原有漏查。修前備份永遠是 0644,修後正常路徑是 0600,只剩中斷這個窗口,不是回歸。

### F2 健檢會把紀錄檔裡的「怎麼修」原文印給 AI,陌生 repo 可以自己放這個檔
severity: minor
blocking: 否
引句:「怎麼修(紀錄檔裡寫的,照做前先看過):{_wl[1]}」
依據: file: `scripts/lumos:4115`
- **攻擊路徑(推論,沒實跑):** 陌生 repo 的作者強制提交 `governance/.daily-governance-health.json`,寫 `mode=partial`,`fix` 放一段誘導指令。使用者或 AI 在那個 repo 跑 `lumos doctor`,最多 300 字的對方文字就出現在輸出裡。要 AI 照做才有後果。
- **已有的防護:** 文字先過 `_out_clean`,修補又加了「紀錄檔裡寫的,照做前先看過」的標示。
- **歸因:** 印出 `fix` 是這條分支先前就有的。修補讓逾期那段也印,但作者本來就能自己挑時間戳,能碰到的範圍沒有變大。修前版本我沒有實跑比對。

## 三個必答
**① 原問題的修復效果有什麼行為證據**
- **換檔權限:** 0600 的題目檔,修前換完變 0644,修後目標和備份都是 0600(上面探針)。
- **暫存檔名固定:** 修後改走 `_atomic_write_bytes`,暫存檔名是隨機的,用 `O_EXCL|O_NOFOLLOW` 建立,例外時會刪掉。這是讀碼確認。`t_sealing_write_trouble_keeps_the_old_set` 是整支換掉寫入函式,所以沒有驗到暫存檔清理。
- **換大小寫放進 repo、寫不進去的資料夾、草稿不見、磁碟滿:** 在修後版本跑 `selftest.py t_sealing_knows_the_repo_by_folder t_sealing_write_trouble_keeps_the_old_set`,全部通過。修前沒有跑同一批案例。
- **鎖資料夾權限 077:** 修前說「別人也寫得進去」、給 `chmod go-w`;修後說「你自己讀寫不了」、給 `chmod u+rwx,go-w`。兩版都照樣擋下(rc=2)。
- **已有 `.old`:** 資料夾是捷徑時,修前印 `mv … .lumos-run-locks.old`,會蓋掉既有的檔;修後挑 `.old2`。
- **同一秒兩筆背書:** `-k t_secev_same_second` 9 過 0 敗。讀碼確認修後的問題清單是各筆的聯集,只會比修前嚴,沒有放寬。
- **python 多印一行:** `-k t_run_lock_ignores_python_noise` 4 過 0 敗(只跑修後)。

**② 正常、錯誤與相鄰呼叫路徑**
- **看門狗紀錄:** 修補改成保留引號和反斜線。用同一串 `tr`、`sed` 處理含引號、反斜線、換行、ESC 的字串,解出來是合法 JSON,控制字元變成空白。通知那條走檔案或 `argv`,沒有拼進指令。
- **照貼指令:** 路徑仍經 `_run_lock_quote` 單引號包住。`rm` 改成 `mv` 之後,破壞性比修前小。
- **`@@` 記號:** 拿不到鎖、讓行、舊鎖被握住這幾條分支不受影響。雜訊或家目錄路徑本身含 `@@` 時訊息會被截斷,我沒有找到能造成雙開的走法。
- **工作樹比對:** 不存在的工作樹跳過,其餘用 `samefile` 比各層父目錄,沒有比修前寬。
- **範圍外:** 在備份檔名位置預先放捷徑這類刻意布置,行為跟修前一樣,不另列。

**③ 新發現在修前、修後的結果**
- F1:修前備份 0644,修後 0600,中斷後重跑仍是 0644。
- F2:修前是否相同只靠讀差異判斷,沒有實跑。

## 逐類與證據
- **①提示注入:** 見 F2。其他沒有新增進 AI 脈絡的外來文字。
- **②讀寫與執行越界:** 除 F1 外已看,無。新增指令沒有下載來源、密鑰或信箱。
- **③非刻意繞過守衛:** 已看,無。
- **python-idioms R15、R16、R18:** 沒有新增反序列化或 shell 拼接。封存失敗訊息帶的是檔案路徑,不帶題目內容。
- **infra-path 題(換寫法、捷徑、別人先放好東西):** 鎖檔用裝置與檔案編號認資料夾,開檔前擋捷徑,舊位置用 `O_NOFOLLOW` 唯讀開。移開目的名避開既有的檔和捷徑。備份內容對不上就停。表態引的 `t_run_lock_same_dir_other_spelling` 只涵蓋「換寫法」這一面,我沒有跑它。
- **py-eventloop:** 同意不適用。
- 誤報: E066946fc2d0e, Efa2891c61aea 理由:資源類不在本席範圍;`run-lock.sh` 那處的描述子有在 `finally` 關閉,`daily-governance.sh:82` 是短命的一次性 python。
- E0f0c12916df8 即 infra-path 題,已在上面回答;Efd5da2dd1c6e 即 py-eventloop 題。

## 圖譜固定席
- **排程整跑鎖、每日治理看門狗:** 修補差異裡的筆記改動跟程式行為一致(`rm` 改為移開、看門狗多講健檢失敗與逾期)。
- **測試假綠形態的合約:** 跟本席鏡頭無關,沒有逐條驗。
- **lumos-cli-read、design-loop、guard-kill 的合約:** 修補沒有動到對應的行為。
- **其餘只列名的節點:** 沒有打開。

## 沒驗到的
- 沒跑整套測試,也沒跑 `t_run_lock_unusable_says_how_to_fix`、看門狗和治理帳併發那幾支。
- 沒讀保留題資料夾。
- 我的臨時目錄已刪掉。repo 沒有寫入,`git status` 的 7 個未追蹤檔是原本就有的。

最高等級:minor
