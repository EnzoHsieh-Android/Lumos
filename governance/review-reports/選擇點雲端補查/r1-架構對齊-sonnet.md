severity: major

這一輪 r1 只看「跟專案既有做法一不一樣」,有 1 條 major、5 條 minor。

## 四問的回答

1. **入口放的層與叫法:一致。** 掛在 `code-loop check` 底下加旗標,跟 `--security-only`、`--choice-only` 同一層(`scripts/lumos:125308-125313` 宣告、`:125649-125652` 分派),判定直接叫 `_choice_push_round`(`:118800`),沒有跨層直呼。`--push-remote`、`--pushed-ref` 的說明字目前寫「--choice-only 用」(`:125312-125313`),實作時要一起改。新叫法撞到既有的字面偵測,見 F2。
2. **命名、離開碼、訊息:大致一致。** 0 過、1 擋、2 參數不對,同 `cmd_codeloop_choice_only`(`:121530-121549`)。單次略過的處理跟它引用的先例不同,見 F3。
3. **第二種做法:** 判主線有一處(F1)。算範圍重用 `_push_range_start`,淺複製與健檢印步驟都有現成寫法可沿用。「用內容編號找工具庫同一版」我 grep 不到現成功能,但判「內容相同」的口徑有出入(F5)。
4. **落點:** 不需要另開節點,見 F6。

## 發現

### F1 「被推的是不是主線」另寫了一套,跟既有判法結果不同

severity: major
blocking: 是
引句:「被推的 ref 是主線(遠端預設分支,查不到時認 `main`、`master`):從給的舊值算起」
file: `scripts/lumos:94838`、`scripts/lumos:84572-84592`

- **既有做法:** 推送掛鉤判「這次推的是不是主線」走 `_pitfalls_pushed_mainline`,名單來自 `_note_reread_mainline_names`。這份名單永遠含 `main`、`master`,再加上遠端預設分支等主線候選指到的分支名。
- **稿子的做法:** 遠端預設分支查得到時就只認它,查不到才認 `main`、`master`。
- **會怎樣(只讀程式推得):** 預設分支是 `develop` 的專案推 `main` 時,既有判法說是主線,補查說不是。補查會改從分岔點算整段,把已經在 `main` 上的舊行列出來擋下;同一個 repo 的兩道檢查對「主線」的認定就不同了。
- **最小修法:** 稿子改成直接用 `_note_reread_mainline_names` 那份名單。如果刻意要更窄,就寫明理由,並在預期值表加「預設分支非 main、推 main」一列。

### F2 新步驟的字樣會被兩處既有偵測當成「代碼審已接」,健檢與總表的接線清單也沒列它

severity: minor
blocking: 否
引句:「`lumos code-loop check --choice-ci --diff <舊>..<新> --push-remote origin --pushed-ref <ref> --repo .`」
file: `scripts/lumos:90530`、`scripts/new_project.py:497-498`

- **健檢:** `_codeloop_ci_doctor_lines` 用 `code-loop check\b[^\n]*--diff` 判有沒有接審查留痕。我造了一個流程檔只有補查那一行的小專案,實跑那支函式,輸出 `review hint lines: 0`,也就是「沒接審查留痕」的提醒被吃掉。
- **總表:** `_CI_STEPS["代碼審判定"]` 的標記是 `scripts/lumos code-loop check`,補查那一行同樣含這串。
- **第二份清單:** 稿子另做健檢提示,卻沒把補查加進總表既有的雲端步驟清單 `_CI_STEPS`。照字面做,總表「雲端檢查」那一列缺了補查也看不出來。
- **最小修法:** 兩處既有偵測排除帶 `--choice-ci` 的行,並各加一題;`_CI_STEPS` 加一列(限宣告了平台的專案)。
- ⚠ 依共同派工詞「照字面做出錯的行為」這條,健檢漏提醒可算 major;依本鏡頭的分級規定記 minor,請編排者裁。

### F3 單次略過在雲端的處理,跟引為先例的秘密掃描不同

severity: minor
blocking: 否
引句:「設了 `LUMOS_SKIP_CHOICE` 也照判,印一句「雲端不認單次略過」。」
file: `scripts/lumos:75192-75196`

- **既有做法(只讀程式):** `secret-scan --ci` 在閘是 block 時看到略過變數,會直接回 1,並叫人把流程裡的變數拿掉。
- **稿子的做法:** 照常判定,沒問題就放行。
- **會怎樣:** 〈依據來源〉表寫「秘密掃描的雲端那道已經這樣做」,跟程式對不上。流程檔裡殘留的略過變數在兩道檢查一紅一綠。
- **最小修法:** 二選一:跟先例一樣回 1;或保留照判,把依據那格改成「都不認,但這道照判、不因此紅」並寫原因。

### F4 語法樹工具的版本號多抄了幾份,既有的版本一致守衛沒涵蓋它

severity: minor
blocking: 否
引句:「用 pip 裝釘死版本的語法樹工具,版本跟 Lumos 自己線上用的同一個。」
file: `scripts/lumos_tests/test_new_project.py:1971-1978`、`.github/actions/test-tools/action.yml:19`

- **既有做法:** 那支 action 的檔頭寫「版本只寫這一份」。範本不得不另抄的 gitleaks 版本與雜湊,由 `t_newproj_ci_versions_match_own` 比對。
- **缺口:** 它只比 `GITLEAKS_VERSION`、`GITLEAKS_SHA256`、`python-version`。`ast-grep-cli==0.51.1` 會新增在 `tail.yml` 與健檢字串裡,升版忘改一邊不會紅。
- **最小修法:** 把 ast-grep 版本加進那支守衛的比對項目。

### F5 ⚠ 判「專案裡的 lumos 是不是原封不動」的口徑,跟既有安裝指紋不同

severity: minor
blocking: 否
引句:「比對內容編號,不另外記「裝的是哪一版」:既有專案沒有那個欄位」
file: `scripts/lumos:46757-46760`

- **既有做法:** `_vendored_digest` 先把 CRLF 統一成 LF 再比,註解明寫是為了 Windows 的換行轉換。
- **稿子的做法:** 比 git 物件編號,也就是原始位元組。
- **會怎樣(推論,沒實跑):** 專案若把 `scripts/lumos` 以 CRLF 提交,健檢認為原封不動,雲端這步卻會紅並說「改過」。
- **判不準的地方:** 既有功能裡沒有「反查工具庫提交」這件事,所以我不算它是第二套做法。
- **最小修法:** 算物件編號前照同一條規則轉成 LF。

### F6 落點兩篇夠用,但「專案檢查總表」那篇照現在的改動清單寫不進東西

severity: minor
blocking: 否
引句:「  - Systems/專案檢查總表」
file: `docs/lumos-toolchain-knowledge/Systems/專案檢查總表.md:6-9`

- **那篇管什麼:** 它的家是 `scripts/new_project.py`,負責範圍寫「不負責各道檢查怎麼判」。
- **缺口:** 稿子只提範本與 `scripts/lumos`,沒說要改 `new_project.py`。照 F2 把 `_CI_STEPS` 補上,這個落點才成立。
- **規格閘:** 適合放判定、範圍與時限;它的 `responsibility` 目前沒提雲端補查,要一起補。
- **結論:** 不需要另開節點。

## 看過沒問題的

- **直接叫 `_choice_push_round` 加 `site="ci"`:** 現有分支多半是 `site != "pass"` 讀被推那一版,ci 沿用是對的;沒有第二份判定。寫帳要另外關掉,稿子已寫。
- **標籤與合併請求的範圍:** 重用 `_choice_push_range`、`_push_range_start`,沒有另算。
- **淺複製:** 同一條路上已有 `_choice_is_shallow`,另有 `_git_is_shallow`,實作沿用即可。
- **健檢印可貼步驟:** 跟 `_DRIFT_CI_STEP`、`_REVIEW_CI_STEP`、`_SECEV_CI_STEP` 同型。專案裡沒有工具庫的 `configs`,所以放字串常數再用測試比對是合理的。
- **範本拼接:** 改 `tail.yml` 由 `ci_text` 拼,沒有新的拼法。
- **補遠端預設分支紀錄:** `ci.yml` 與 `_DRIFT_CI_STEP` 已有同一段寫法,可照抄。
- **工具庫根目錄:** 用 `LUMOS_HOME` 指過去,走的是既有的 `_kt_toolchain_root` → `_lumos_src`(`scripts/lumos:53441`)。
- **雲端放寬時限:** 秘密掃描是設下限秒數(`_SS_CI_BUDGET`),這裡是乘 4 倍;量的是不同的時限組,我不算第二套做法。
- **派工詞附的節點:** `Systems/規格閘` 受影響(F6);`Systems/專案檢查總表` 受影響(F2、F6),其中「總表不說已生效」那條 RULE 不受影響。兩篇都沒有合約行清單附在派工詞裡。

我沒有改 repo 裡任何檔,沒跑測試,自己的臨時目錄已刪。
