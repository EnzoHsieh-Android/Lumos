severity: major

blocking 共 5 條(F1–F5),minor 2 條(F6、F7)。結論是:大小上限那道閘沒有沿用既有的起點與設定讀法,另寫了第二套,其中兩處會讓檢查安靜變鬆。

## F1 範圍起點另寫一套,沒用既有的單一起點函式,雲端合併請求那條路也沒交代

severity: major

blocking: 是,推送閘出現第二套起點算法,而既有程式明寫起點只准在一處算。

引句:「起點:主線候選用推送閘既有的 `_push_mainlines`(會跳過正在推的那一條)。」

- **既有做法**:`scripts/lumos:96273` 的 `_push_range_start`。它的說明寫「起點只在這裡算一處」,理由是掛鉤、CI、工具端各算一份時「三份各有洞」。存量漂移、回頭重讀都走它,`.github/workflows/ci.yml` 的 drift 步驟註解也寫「起點由 lumos 的 `_push_range_start` 算」。
- **它已處理而 spec 沒寫的情況**:
  - 遠端舊值全零。
  - 強推後舊頂端在本機找不到。
  - 找不到主線時退用舊值或頂端的第一個父提交。
  - 用 `merge-base --all` 一次算全部候選。
  - git 查詢失敗回「判不出」。
- **spec 的自訂版**:各候選各比一次 `merge-base`、「任一個比起來沒有變大就放行」、一個候選都沒有就全部算新的。
- **雲端**:spec 要求合併請求事件也跑。合併請求沒有 `github.event.before`,`GITHUB_REF` 是 `refs/pull/N/merge`,現有的範圍類步驟(code-loop、note-shape、drift)全都只在 push 事件跑。spec 沒說這條路的範圍參數怎麼給。
- **具體例**:強推改寫過的分支,舊頂端本機沒有。「推的就是主線時,起點是推送前的舊頂端」就算不出來。照 spec 是判不出而擋下,照鄰居是退到分岔點照常檢查。
- **建議**:新增證據與樹大小比較的起點一律取 `_push_range_start` 的回傳值。另寫清楚雲端合併請求事件傳哪個 `--diff`、遠端名與 ref。

## F2 開關只讀被推版本與主線,漏了遠端舊值;直接推主線時可以自己關掉

severity: major

blocking: 是,照字面做出來會讓檢查安靜變鬆,違反 S15。

引句:「開關讀被推的提交與主線兩邊,任一邊開了就算開,所以分支自己關掉躲不過」

- **既有做法**:`scripts/lumos:71566` 的 `_ss_settings` 讀三版取最嚴:被推版本、遠端舊值(`base`)、主線。放寬時另記 `relax-deferred`。
- **漏洞**:`_push_mainlines`(`scripts/lumos:96243`)會跳過正在推的那一條。推 main 時 `origin/HEAD`、`main@{upstream}`、`origin/main` 都指到同一條,全被跳過,所以「主線」那一邊是空的。
- **具體例**:直接推 main,同一批提交把 `review_evidence.gate` 改掉並加 6 MB 證據。只剩被推版本可讀,讀到沒開,放行。雲端推主線事件走同一支,也放行。本 repo 有主線保護擋直推,但模組會隨工具裝到別的專案。
- **建議**:照 `_ss_settings` 的三版讀法,直接抽成共用或照抄,含遠端舊值那一版。

## F3 讀不懂的設定檔用「找字樣」判有沒有開,跟既有解析器明寫否決的做法相反

severity: major

blocking: 是,引入第二套設定讀法,而且有安靜當成沒開的路。

引句:「讀不懂的設定檔:裡面出現 `review_evidence` 這個字就當成開著,照常量」

- **既有做法**:`scripts/lumos:71525` 的 `_ss_cfg_parse`。說明原文是「不靠在檔裡找字樣判有沒有開(UTF-16 的檔找不到)」。
  - 它只認嚴格 UTF-8 JSON。
  - 讀不懂回原因,由三版合併決定;被推版本讀不懂且其餘都沒開時判「沒掃」,不當成沒開。
  - gate 值限 block、warn、off,打錯鍵名有提示。
- **實測**:`b'review_evidence' in '{"review_evidence":{"gate":"block"}}'.encode('utf-16')` 得到 `False`。
- **具體例**:設定檔被編輯器存成 UTF-16,主線與分支都是這一版。照 spec 找不到字樣,當成沒開,6 MB 證據放行,沒有任何訊息。
- **另一個缺口**:spec 只定義 `"block"`。寫成 `"Block"`,或照 `note_lint.gate` 的習慣寫 `"on"`,照字面就是沒開,也沒說要提醒。
- **建議**:解析、值域、讀不懂的處置都沿用 `_ss_cfg_parse` 與 `_ss_settings`。「修設定檔那次推得上去」既有三版規則本來就成立:修好的被推版本讀得懂。

## F4 審查複本要放一份 post-checkout,但消費專案沒有這支檔可放

severity: major

blocking: 是,spec 內部矛盾,照字面做不出來。

引句:「複本自己的掛鉤資料夾放一份 `post-checkout`,並把複本的掛鉤路徑明確指到那裡」

- **矛盾**:範圍 2 寫這支掛鉤「只在 Lumos 自己的 repo 用,不隨工具安裝到別的專案」。範圍 9 寫「模組隨工具安裝,別的專案開了開關就有上限與複本指令」。在別的專案用它自帶的 `scripts/lumos` 跑 `evidence clone`,`scripts/hooks/post-checkout` 不存在。
- **第二個問題**:範圍 2 寫「執行的是掛鉤旁邊那一份主程式」。複製到複本的 `.git/hooks` 之後,旁邊沒有主程式,新開工作區那一支分支會找不到。
- **既有做法**:只在本體用的功能用 `[[ -d "$REPO_ROOT/skills/lumos-project-notes" ]]` 判(`scripts/hooks/pre-push` 的 `pp_queue`)。隨工具安裝的檔登記在 `_VENDORED_TOOLKIT` 與 `_VENDORED_TREE_FILES`(`scripts/lumos:45522` 附近)。
- **建議**:二選一。
  - 明寫 `clone` 在沒有這支掛鉤來源時擋下,並刪掉「別的專案有複本指令」。
  - 複本掛鉤的內容改由模組自己帶一段只做「舊提交就 disable」的 shell,不依賴來源檔,也不叫主程式。

## F5 只看有沒有叫 post-checkout 的檔,不認是不是自己的那支

severity: major

blocking: 是,別人的同名掛鉤會讓保護條件通過,之後切舊提交沒人把證據放回來。

引句:「生效的掛鉤路徑就在這個工作區裡,或那裡沒有 `post-checkout`(切到舊提交時不會有東西把證據放回來)」

- **具體例**:消費專案用 Git LFS,有自己的 `.git/hooks/post-checkout`。在連結工作區裡,掛鉤路徑不在工作區內,檔案也存在,所以 `slim` 放行。之後切到舊提交,LFS 的掛鉤不會 disable。該專案的 pre-commit 與 pre-push 也不是 Lumos 的,第三層擋不到,舊程式安靜給錯答案。spec 自己在範圍 2 就舉 LFS 用這支。
- **既有做法**:專案判「掛鉤是不是自家的」有專門函式 `_hooks_path_is_ours`(`scripts/lumos` 的 `_deinit_unbar_gate` 呼叫它)。判「某道檢查接線沒」用掛鉤原文裡的上線標記字串(`scripts/hooks/pre-push` 回頭重讀那段的註解)。
- **建議**:要求那支 `post-checkout` 帶固定標記行,沒有標記就拒絕瘦身。S21 補一列「有別人的同名掛鉤」。

## F6 另開 evidence_slim 模組,要跨模組用補取模組的內部成員

severity: minor

blocking: 否,不改行為,屬模組邊界取捨。

引句:「不匯入主程式,git 與鎖由主程式傳進來;載入走主程式載入補取模組的那一套」

- `scripts/evidence_sparse.py` 全檔 358 行,已經擁有規則檔位置、稀疏是否開著、鎖、半途復原、`_escape`、`ROOT`。瘦身要的正是這幾樣,分開放就得用 `_lock`、`_finish_half`、`_rules`,或再寫一份。
- 併進同一支可以拿掉範圍 9 第一條的整組登記:工具清單、兩支掛鉤白名單、簽章、第二個指紋常數、3.9 語法檢查;`Systems/工作區瘦身與證據上限` 也可併進 `Systems/審查證據補取`。
- **建議**:併進去,或在計劃寫明為什麼要分。

## F7 三支掛鉤各寫一份「舊提交、工具管的」判斷,沒納入逐字一致測試,定義也不一樣

severity: minor

blocking: 否,目前各層互為後援,屬維護漂移風險。

引句:「規則檔有基本規則那一行、稀疏取出開著、目前提交是舊提交、還有證據沒取出,四項都成立就擋下」

- **不一致**:這裡只要求「有基本規則那一行」。post-checkout 用的是名詞節的「工具管的工作區」,有任何別的行就不算。
- **既有做法**:掛鉤間重複的 shell 一律用 begin/end 標記加逐字比對測試(`t_r6sh_path_verbatim`、`t_python_launcher_blocks_agree`,以及 python-314 段)。spec 只把清路徑與找 Python 兩段加進清單。
- **建議**:舊提交與規則辨識寫成一段標記區塊,三支逐字一致並加測試;定義上的差異寫明是刻意的。

## 其他節與附帶檢查

- 白話、需求原話、重述、為什麼、名詞、裁示、範圍 3–5、7、10、不做、依據來源、回退、修正紀錄:從架構對齊看,除上述外無 finding。
- 預期值表:S15 缺「直接推主線並關開關」與「設定檔非 UTF-8」兩列,見 F2、F3。
- 實務隱患:本鏡頭涉及併發、相容、失敗回退三類,除 F1–F5 外沒有新增;效能、資安、個資、金流非本鏡頭重點,無另外發現。
- `Issues/git-hooks路徑指向樹內_checkout即執行分支碼`:不影響,本設計只在掛鉤路徑位於樹外時瘦身。
- `Systems/審查證據補取`:範圍 5 加的擋下條件與它「問不到不能當成沒開」一致。復原段「不叫 git 改索引」的限制只管復原,`slim` 是另一條路,不破壞。
- `Systems/loop-convergence-recording`:不影響,設計沒有改帳本格式或收斂判定。

本次只做讀碼與一次單行 Python 實測,沒有建臨時 repo,沒有改動 repo。

總結:最嚴重等級 major,blocking 共 5 條。
