severity: major

整份快照 295 行逐節讀完,spec 引用的函式與常數都開檔核對過。測試用的暫存目錄已刪。

查證過、與 spec 相符的部分:
- `_prov_read`、`_prov_check`、`_replay_git_blob`、`_gated_seat_rows`、`_report_reader`、`_write_bytes_atomic`、`_spec_freeze_out_path`、`_repo_walk_lstat`、`_write_refusal_reason`、`_canary_ledger_scan`、`_disposal_round_groups`、`_loop_review_row`、`_NODEHOME_CODE_EXTS`、`_BOOKKEEPING_DIRS`、`_LOOP_ID_PATH_CHARS`、`_RETRO_MAX_BYTES` 都存在,現況描述與程式一致。
- 凍結的 `':/' ':(top,exclude)…'` 寫法實測可用,從子資料夾執行也排得對。
- `--summary` 能印出符號連結與可執行檔的模式,RETIRE-IF 第二條的 `git log` 指令實測有輸出。
- 解壓的演算法(1 MiB 吐出、64 KiB 輸入)實測:補零、雙串流、截斷、剛好等於上限、上限加一的行為與 spec 寫的一致。
- 宣告 256 MiB 字典的檔,在 64 MiB 的記憶體上限下丟 `Memory usage limit exceeded`。preset 9 連小輸入也被拒,與 spec 一致。
- 文件內部的交叉引用(〈做法〉各小節、〈回退〉、〈要人裁〉、〈收尾順序〉第 3、4、6 步、各 `[[…]]` 連結)目標都存在。

### C1 壓縮指令對資料夾做 `os.fsync`,在 Windows 上永遠失敗
severity: major
blocking: 是
引句:「再開所在資料夾做 `os.fsync`(新檔的內容與名字都落盤;`_write_bytes_atomic` 本身不改),失敗就刪掉剛寫的 `<p>.xz`、原檔不動、rc1」

- Windows 不能用 `os.open` 開資料夾,會丟 PermissionError。這個 repo 支援 Windows:file: `scripts/lumos:67`(`_IS_WIN = os.name == "nt"`),README 也有 Windows 安裝說明。
- 照字面實作,Windows 上每次都是「寫完 `.xz`、資料夾 fsync 丟錯、刪掉 `.xz`、rc1」,指令永遠壓不成。
- 對策:資料夾 fsync 在 Windows 略過,或把「資料夾 fsync 不支援」獨立成一種不算失敗的情形。S11 也要補一列。
- 現況只有 `scripts/lumos:18552` 與 `:18577` 兩處檔案 fsync,沒有任何資料夾 fsync 的既有寫法可借。

### C2 `canary record` 的大檔提醒印在帳已寫入之後,補救要多審一整輪
severity: minor
blocking: 否
引句:「位置在記帳成功之後(提醒的是「已記進帳的這份檔」,寫帳失敗時不該印)」

- 〈做法〉只講「記帳時擋等於永遠記不進帳」,沒回答「不加這個提醒為什麼不夠」。
- 新的凍結指令排除卷證後,新快照不會巢狀變大。要超過 50 MiB,只剩沿用舊技能文件的人,或真的很大的程式差異。
- 技能文件本來就有「超過 1800 行拆開審」與 `--scope-lines` 軟上限提醒:file: `scripts/lumos:21028`。
- 提醒出現時那一列已 append 進帳。補救要照 spec 自己寫的流程多開一輪、過 `cap-decision`。這是代價最高的一刻才提醒。
- RETIRE-IF ② 又預告 6 個月後可能拿掉。
- 要嘛補一句「為什麼不能只靠 1800 行規則加現有 `scope_oversize`」,要嘛把提醒前移到凍結步驟。

### C3 抽出「判定檔讀法」不必要,而且動到會擋人的 `code-loop pass`
severity: minor
blocking: 否
引句:「從 `_codeloop_pass_read_verdict` 抽一支純讀取輔助,吃 repo 根與編號,步驟照現行」

- file: `scripts/lumos:79818-79849`。`_codeloop_pass_read_verdict` 本來就是純函式,不印任何字,回 `(判定, None)` 或 `(None, (代碼, 訊息行))`。
- 代碼已經分開:「不存在」是 `no-verdict`,「不安全」與「形狀不對」都是 `bad-verdict`。壓縮指令只需要區分「不存在就照常」與「其他一律拒絕」。
- 壓縮指令直接呼叫現有函式、看代碼就夠了。rows 是不是字串清單,在壓縮指令這邊再驗一次。
- 抽輔助要改一支擋推送的閘,spec 自己也承認「合法定義更嚴」。這是可以省掉的改動面,spec 沒寫出「不抽為什麼不夠」。
- 補充:現行驗證對 `fails` 缺鍵視為合法(`res.get("fails", [])`),spec 的「合法定義」寫成必須是清單,〈相容〉④只提 rows 一項差異。我掃過 551 份現有判定檔,都帶 fails 與字串 rows,實務上不會擋到。

### C4 S5 的預期值沒有「現場成立」的前置斷言(測試假綠形態)
severity: minor
blocking: 否
引句:「兩次 `[disposal]` 各行與離開碼逐字相同、不丟例外」

- 這條要證明「壓縮後處置閘判定不變」。資安席一步被跳過時兩次輸出也逐字相同,例如:
  - 帳的 ts 早於生效日,或編制表沒有必派而且會擋的席。
  - 判定在 `_gated_seats_for` 就回 skip:file: `scripts/lumos:41331`。
  - 此時舊輪快照根本沒被讀,後援拿掉測試照綠。
- 對應固定席「測試假綠形態」的 ★INVARIANT★:要有前置斷言證明被測路徑真的執行到。
- 補法:S5 預期值明列兩次輸出都含 `資安席: ✓`、第二次原檔不存在而 `.xz` 存在,而且資安席帳列確實引用那份被壓的快照。
- S7、S8 同理:要斷言走到的是 `<p>.xz` 那條。

### C5 `prov_path()` 呼叫是否仍在 try 內,spec 沒寫
severity: minor
blocking: 否
引句:「把 `prov_path(帳上路徑)` 的回傳值與帳上 snapshot_sha256 交給快照純讀」

- 現行 `_prov_read` 把 `prov_path(pth)` 放在 `try … except (OSError, ValueError)` 裡:file: `scripts/lumos:41312-41316`。
- 輕量審傳進來的 `prov_path` 內含 `.resolve()`:file: `scripts/lumos:17772`。我實測路徑含 NUL 時 `Path.resolve()` 本身就丟 ValueError。
- spec 的「同一個 try」只涵蓋 `lexists`、開檔、讀取、解壓。照字面把 `prov_path` 呼叫移到 `_snapshot_read` 外面,帳上路徑含 NUL 時輕量審路徑會崩潰,變成回歸。
- S4 的 NUL 一列沒指明用哪一種 `prov_path`。補一句「`prov_path` 呼叫留在 try 內」,並讓 S4 用帶 `.resolve()` 的那種。

### C6 全域忽略 `*.tmp-wlf` 與 `*.restore-tmp`,與 spec 自己「git status 看得到」的論據衝突
severity: minor
blocking: 否
引句:「`.gitignore` 補 `*.tmp-wlf`(這個副檔名只有 `_write_bytes_atomic` 會產,筆記寫入中斷留下的也一併忽略)」

- 根目錄的 `*.tmp-wlf` 會讓筆記寫入中斷的殘檔也從 `git status` 消失。程式裡把這些殘檔當成要被看見的訊號:file: `scripts/lumos:62291`、`:63291`。
- 〈中斷殘檔〉不替消費專案補忽略行,理由正是「`git status` 看得到」。這裡對自己的 repo 卻把訊號整個蓋掉。
- 現有 `.gitignore` 的先例是限定在卷證資料夾:`governance/review-reports/**/*.err`。
- 對策:改成 `governance/review-reports/**/*.tmp-wlf` 與 `governance/review-reports/**/*.restore-tmp`,S16 的測試路徑本來就在卷證資料夾裡。

### C7 回退與不可逆那兩段的描述,跟實際主流程對不上
severity: minor
blocking: 否
引句:「刪之後原內容可由壓縮檔無損解回(〈回退〉那幾行),原檔若已提交過也能從版控歷史取回。」

- 主流程是「把含原檔的本機暫時提交壓成一個」。原檔只在被壓掉的本機提交裡,壓提交之後只剩 reflog,不是「版控歷史」。
- 能取回的保證只剩壓縮檔,這句應該刪掉或改成只有 reflog。
- 〈回退〉要「逐檔解回」,但沒寫:
  - 怎麼列出所有被壓的檔(`git ls-files 'governance/review-reports/**/*.xz'`)。
  - 每個檔的帳上指紋從哪找。
- 腳本第二個參數要手填帳上的 `snapshot_sha256`,檔一多就不好做。
- macOS 的 `os.fsync` 不保證寫到磁碟(要 `fcntl.F_FULLFSYNC`),本機是 Darwin。「名字與內容才保證撐過斷電」在這個平台說得太滿。實際風險很小,因為原檔在讀回驗證通過前不刪。

### C8 RETIRE-IF 兩條回頭條件,有一條看不到、有一條會必然觸發
severity: minor
blocking: 否
引句:「凍結指令排除卷證之後,若有任何處置閘或資安席判定因為快照少了卷證而誤擋或漏擋(逃逸帳出現一筆),就回頭重議排除範圍。」

- 〈相容〉① 已預告:判定輪用舊指令、資安席用新指令時,資安席一步會擋下,擋下訊息列的檔全在卷證資料夾。這正是「因為快照少了卷證而擋下」。
- 這個已知的過渡情形會讓條件在第一天就成立。要寫明「不含〈相容〉① 那種已知過渡」。
- 「因為快照少了卷證」也沒有機械判法,逃逸帳不記這個原因。
- RETIRE-IF ② 的第二個條件「主線上沒有超過 50 MiB 的卷證」沒有可執行的指令。
- ① 與 REVISIT 兩條的日期與指令是看得到的、做得到的。

### C9 「只能換存放形式」的必要性論證,漏了「換新迴圈編號」這個比較
severity: minor
blocking: 否
引句:「帳只增不改,不能刪、不能換小檔,推又推不上去」

- 〈範圍取捨〉只比了「換小檔」與「讀側後援」。已經超限的那一輪,另一條路是放棄該迴圈編號,用新編號配上新的凍結指令重審。
- spec 沒說這條為什麼不選。能成立的理由其實存在:每週回放會掃所有 `*/verdict.json`,已凍結的舊迴圈卷證被刪就會判「佚失」:file: `governance/autonomous_loop/replay_weekly.py:88`、`:107`。重審本身的成本也沒比較。
- 加一格比較,並寫明凍結過的舊迴圈為什麼不能這樣放。
- 結論(要讀側後援)我認為站得住,只是論證缺這一格。

### 固定席逐條判定
- Issues/審查快照層層包進前幾輪卷證會超過推送單檔上限:附到的是在凍結提交裡的版本,會談目錄還沒有。我只核對了計劃的連結目標存在,沒有讀它的內文。
- Systems/loop-convergence-recording(★RISK★)、autonomous-iteration-loop(★RISK★)、convergence-evidence-gate(★RISK★)、reversibility-governance-ledger(★RISK★):附到的只有標記與牽連檔,沒有 RISK 內文。我用牽連檔 `replay_weekly.py` 判斷,設計不影響。
  - 它只掃 `*/verdict.json`,用 repo 內的 `scripts/lumos`:file: `governance/autonomous_loop/replay_weekly.py:83`、`:88`。
  - 補凍用帳上最後一筆 `spec_path`,那一定是最新一輪的原檔:file: `governance/autonomous_loop/replay_weekly.py:32-60`。
  - 判定檔判定輪的快照被壓縮指令拒收。
  - 沒壓過的卷證行為一個位元組不變。
- Systems/測試假綠形態(★INVARIANT★ 還原翻紅釘要配前置斷言):設計本身沒破壞它,但 S5 這條新測試沒有前置斷言,見 C4。
- Systems/lumos-cli-read(★INVARIANT★ search 預設排除 superseded):設計不碰 search 與筆記讀取,不影響。
- Systems/pitfalls-code-loop、Issues/凍結接受非綠判定:不影響,理由如下。
  - 設計不改凍結接受非綠判定的行為;重凍沿用既有 `--note`。
  - `pitfalls --diff` 對卷證目錄本來就豁免:file: `scripts/lumos:71591`。

### 各節與風險類
已讀,無發現的節:名詞、現況、範圍、不做、做法的讀側入口、凍結判定、壓縮指令的位置與帳上比對、技能文件與程式訊息、條款(S1 到 S19 與 `[scope:]` 對應)、預期值表、依據來源、審計修正紀錄。

〈要人裁〉我看不出有該問人而被自己定掉的事。三項由編排者或起草者自定的(排除範圍、壓縮範圍、多開一輪)都標了「待使用者複核」,其中多開一輪明寫要過 `cap-decision`。

未能核對的外部引用:Debian wiki 那段「壓縮索引也要列未壓縮指紋」,我沒有連網查證,只在程式與文件範圍內核對。

風險類逐類:
- **效能**:無新問題。處置閘只多解壓每筆資安席帳列引用的舊輪快照一次;單次 0.3 到 0.4 秒的估計合理。
- **資源**:壓縮指令最壞約 1.1 GiB 是一次性手動指令,spec 已寫明。暫存檔由 `_write_bytes_atomic` 清,`.xz` 驗證失敗時由指令自己刪,控制代碼都有 with。
- **回退**:見 C7。
- **不可逆**:見 C1、C7。
- **相容**:舊版工具讀新卷證、新版讀舊卷證、CI 與每週回放都有講。
- **資安**:字典炸彈與輸出炸彈兩道防線我都實測確認有效;壓縮檔對秘密掃描不透明已列入〈要人裁〉。
- **金流與對外送出**:無,spec 已排除,理由成立。
- **併發**:不適用(單人、依序操作)。

總結:最高等級 major,blocking 1 條(C1);其餘 C2 到 C9 共 8 條 minor,blocking 0 條。
