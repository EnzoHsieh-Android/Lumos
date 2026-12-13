# code-秘密掃描與套件弱點接進推送前 第 2 輪收貨(2026-12-09,high,8 席)

材料:r2-snapshot.patch(d983f6a1f..9d55dc7bf,45660 行,含第 1 輪卷證);修補鏡頭 r2-repair.patch(第 1 輪修補前後兩端,見 r2-repair-binding.json,祖先檢查 rc0),另拆程式、測試、筆記三份;合約席讀 r2-pkg-合約.patch,其他席讀 A/B/C 三包。8 席同時派、全部交回後才一次從逐字稿存檔。

派工備註:圖譜派工鏡頭這個範圍沒有快取、算超過掛鉤的 45 秒,編排者照第 1 輪做法事先跑好 `lumos dispatch-lens` 原樣附在派工詞尾端(資安席不附),標記行改成說明句。

殘留題:範圍內沒改殘留索引(`governance/residual-index.json` 在 d983f6a1f..HEAD 差異裡 0 行),治理帳新增行裡沒有 residual 列(`git diff … -- 'governance/*.jsonl' | grep -ci residual` → 0)。所以沒有「重問或換編號的殘留問答」;邊界、資源兩席說沒翻索引,這一題由編排者答。

席位編制:正確性、資源、邊界、合約、通才(八角度)五席佔人數;架構對齊、資安必派;另加「無聲不掃-opus」。外家席沒派:單家族視角。

## 機械收貨

- 8 份報告檔級全是 major,`report-normalize` 不用改格式;quote-check 全數錨定(沒有 ✗)。
- 每份報告檔尾的總結段被 `report-normalize --items` 算成一條 major(合約 #5、資安 #5、邊界 #4、資源 #6、架構對齊 #3、正確性 #4、通才 #5);編排者逐段讀過,只有未驗範圍與三問,沒有新發現。記帳時各掛到該席第一條折入的編號上(`--finding-source`)。
- 席位提到的 git 實驗都在 `/tmp/lumos-seat-work/` 底下用 `git -C`;工作樹 `git status` 只有卷證檔未追蹤,HEAD 沒動。

## 席位違規與副作用(照實記)

- 合約席:又跑了一次 `pkill -f mut2.py`(派工詞明令禁止);席位自報目標不存在、沒殺到東西。
- 資安席:`-k secret_scan` 子集跑了約 7 分鐘中途自己停掉;臨時目錄沒刪,留給編排者刪。
- 報告引用:無聲不掃第 1 輪報告第 12 行有一串席位實驗造的假 AWS 金鑰(資安席附註)。不是真金鑰;推送時若被平台推送保護擋下,照實處理(放行該假值),不改席報告。

## 發現與處置(28 條:24 折入、4 放行)

歸因欄:「回歸」= 有證據的修復回歸(第 1 輪修補新加或改的程式造成,修前沒有這個問題);「原有」= 有證據的原有漏查(修前就有)。

| id | 席 | 一句 | 組 | 歸因 | 處置 |
|---|---|---|---|---|---|
| r1 | 資源 | 追蹤分支很多時參數超長,正常推送被擋成「沒掃」 | 甲 | 回歸(修前用 `--remotes=` 常數長度,修後逐條 `^編號`) | 折:改回常數長度寫法,見〈先查世界〉甲組 |
| c1 | 正確性 | 同上,且訊息誤說成逾時 | 甲 | 回歸 | 折:同 r1;參數太長與逾時分開講 |
| b1 | 邊界 | 同上 | 甲 | 回歸 | 折:同 r1 |
| q3 | 無聲不掃 | 同上 | 甲 | 回歸 | 折:同 r1 |
| g3 | 通才 | 同上(minor) | 甲 | 回歸 | 折:同 r1 |
| k3 | 合約 | 同上(minor) | 甲 | 回歸 | 折:同 r1 |
| s1 | 資安 | 推較長遠端名(team/old)時,team 的 old/… 分支被當成已在遠端,少掃 | 甲 | 原有(第 1 輪只修了反方向) | 折:只要有任何別的遠端名跟這個遠端名互為「名稱加斜線」的前綴(兩個方向都算),就不信追蹤分支,走既有「不信追蹤分支」路徑 |
| q2 | 無聲不掃 | 同 s1 | 甲 | 原有 | 折:同 s1 |
| q1 | 無聲不掃 | 超過讀取上限的檔,從 NUL、UTF-16 提醒與多行補掃裡無聲消失,畫面說乾淨 | 丙 | 原有(NUL/UTF-16 判斷原本就只看讀得到的檔) | 折:凡一般檔讀不到內容,一律印一行「N 支檔太大沒看內容(多行補掃、UTF-16、NUL 判斷都沒做)」 |
| g1 | 通才 | 同 q1 | 丙 | 原有 | 折:同 q1 |
| b3 | 邊界 | 同 q1(minor) | 丙 | 原有 | 折:同 q1 |
| r2 | 資源 | 補掃每個(提交,路徑)各寫一份暫存,同內容重複寫、寫檔迴圈不看截止時間 | 丁 | 回歸 | 折:每個物件編號只寫一次、寫檔迴圈看截止時間 |
| b2 | 邊界 | 補掃在大歷史上慢 7 倍、不守時間上限,沒先篩 `-----BEGIN` | 丁 | 回歸 | 折:先篩新增行與檔內容有沒有 PEM 開頭字樣,沒有就不寫、不叫工具 |
| r3 | 資源 | 補掃去重用 any(),平方級 | 丁 | 回歸 | 折:改用索引(集合)去重,補大輸入案例 |
| r5 | 資源 | 每支檔切好的行清單全留在記憶體,峰值翻倍 | 丁 | 回歸 | 折:用完就放掉;補記憶體量測 |
| r4 | 資源 | 沒叫工具的 ref 不記時間,整次推送總時間沒有上限 | 丁 | 回歸 | 折:每個 ref 不論有沒有叫工具都計入總時間 |
| g2 | 通才 | 補掃那次叫工具的記憶體上限拿掉,測試照綠 | 戊 | 回歸 | 折:補測試(改壞會紅) |
| k1 | 合約 | 同 g2 | 戊 | 回歸 | 折:同 g2 |
| k2 | 合約 | 補掃「檔名對不回去」判沒掃那條換成略過,測試照綠 | 戊 | 回歸 | 折:補測試 |
| a1 | 架構對齊 | 補掃的新增行比對自己釘 git diff 旗標,沒用專案那份唯一的釘法;設了 `diff.interHunkContext` 會多報 | 己 | 回歸 | 折:改用專案共用的差異釘法常數;解析標頭能重用既有函式就重用 |
| c2 | 正確性 | 暫存根目錄路徑含 node_modules 時,補掃絕對路徑被工具預設放行,無聲乾淨 | 己 | 回歸 | 折:補掃在暫存根目錄用相對路徑叫工具;補測試 |
| c3 | 正確性 | 逾時測試依賴讀檔是第一個超時步驟,負載高時會紅 | 己 | 回歸 | 折:讓測試不靠時序(注入時鐘或固定觸發點) |
| k4 | 合約 | 家筆記說 C901 放行 7 條,放行檔實際 8 條,舊那筆沒移走 | 己 | 回歸 | 折:移除舊放行、筆記數字對齊 |
| s2 | 資安 | 設定鍵打錯或缺 gate 時整道閘無聲沒開 | 己 | 原有 | 折:鍵名接近已知鍵或有 secretScan 段卻缺 gate 時印一行提醒(不擋) |
| s3 | 資安 | 放行指紋是秘密行內容的無鹽雜湊,低熵秘密可離線猜 | — | 原有(第 1 輪 s4 重提) | 放行:本工具威脅模型是單人自用、放行檔進自家版控;放行的本來就是使用者判定不是真秘密或已作廢的值;加鹽要多一份不進版控的鹽檔,換來的只有低熵秘密的離線猜測成本。REVISIT 條件見計劃 |
| s4 | 資安 | 檔名原樣進擋下訊息,可夾給 AI 的指令句 | — | 原有 | 放行:檔名已過 `_out_clean` 去控制碼;外來文字回顯照工具鏈威脅模型放行(信賴原則不防刻意偽造),跟其他閘的檔名回顯同一做法 |
| a2 | 架構對齊 | 掛鉤用 grep 探測 lumos 檔裡有沒有子指令,鄰居直接叫 | — | 原有(第 1 輪 a4 重提) | 放行:探測是為了安裝版 lumos 比掛鉤舊時不把「沒這個子指令」當成擋下;第 1 輪已在家筆記寫明理由,本輪沒有新證據 |
| g4 | 通才 | 含 NUL 的提醒會被圖片等二進位檔天天觸發 | — | 回歸 | 放行:只是一行提醒、不擋;照實講「這些檔沒看內容」本來就是本功能要的行為,寧多不少;雜訊大到被忽略時再收斂(回頭條件寫進計劃) |

## 先查世界

- PRIOR-ART:甲組(推送範圍排除已在遠端的提交)——git 官方 rev-list 文件:`--exclude=<glob>` 要放在 `--remotes`/`--branches`/`--glob` 前面、只作用於下一個、可重複疊加;這是常數長度、不受追蹤分支數量影響的寫法。git 內附的 pre-push 範例掛鉤用 `<遠端舊編號>..<本機編號>`,新分支才掃全部;gitleaks 文件說範圍用 `--log-opts` 傳給 `git log -p`。採用:回到 `--not --exclude=refs/remotes/<較長遠端>/* --remotes=<名>`;互為前綴(任一方向)就不信追蹤分支。排除:逐條追蹤分支編號(第 1 輪修法,參數長度跟分支數成正比,Linux 單一參數 128KB)。來源:https://git-scm.com/docs/git-rev-list ;https://man7.org/linux/man-pages/man1/git-rev-list.1.html ;https://github.com/gitleaks/gitleaks
- PRIOR-ART:丙組(讀不到的檔沒講)——GitHub 秘密掃描的偵測範圍文件、GitLab 推送保護文件都把「不掃的檔」明列;gitleaks `--max-target-megabytes` 的說明是「超過就略過」,搜尋沒找到它會逐檔提醒。採用:同第 1 輪甲組的形狀,把讀不到的檔數印成一行。來源:https://docs.github.com/en/code-security/reference/secret-security/secret-scanning-detection-scope ;https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/ ;https://sources.debian.org/src/gitleaks/8.26.0-1/cmd/root.go
- PRIOR-ART:丁組(補掃效能)——TruffleHog 用關鍵字預篩(Aho-Corasick)先判一段內容可不可能有秘密,沒有關鍵字就不跑正規式,官方部落格量到 1.1 到 91 倍加速;其 privatekey 偵測器也帶關鍵字預篩。採用:先篩 PEM 開頭字樣再寫暫存與叫工具;同內容只寫一次(以物件編號去重)。來源:https://trufflesecurity.com/blog/making-trufflehog-faster-with-aho-corasick ;https://beta.pkg.go.dev/github.com/trufflesecurity/trufflehog/v3/pkg/detectors/privatekey
- PRIOR-ART:戊組(守衛沒測試)——照本專案〈實作測試品質〉,不另查外部。
- PRIOR-ART:己組 a1——git 文件:`diff.interHunkContext` 是 `--inter-hunk-context` 的預設值,會讓靠近的區塊合併;只影響 porcelain 的 `git diff`。採用:用專案既有的差異釘法常數(已含 `--inter-hunk-context=0`)。來源:https://git-scm.com/docs/diff-config
- PRIOR-ART:己組 s2——ESLint 對未知設定給「是不是要寫…」提示、lint-staged 對未知選項警告;Knip 有使用者回報拼錯鍵被無聲接受。採用:只提醒、不擋。來源:https://chromium.googlesource.com/devtools/devtools-frontend/+/main/node_modules/eslint/lib/config/config.js ;https://github-redirect.dependabot.com/lint-staged/lint-staged/issues/482 ;https://polar.sh/webpro-nl/knip/issues/966
- PRIOR-ART:己組 c2——gitleaks 路徑放行是正規式比對,目標路徑怎麼給會影響比對;席位已用真工具 8.30.1 重現。採用:在暫存根目錄用相對路徑。來源:https://github.com/gitleaks/gitleaks

方向(連兩輪且本輪有 major 的組):
- 甲組(遠端範圍,第 1 輪乙組 q2 起):方向:對 — 用 git 原生的 `--exclude` 搭 `--remotes` 排除比自己列追蹤分支簡單且常數長度;互為前綴這種罕見設定退回既有「不信追蹤分支」路徑。來源:https://git-scm.com/docs/git-rev-list ;https://man7.org/linux/man-pages/man1/git-rev-list.1.html
- 丙組(沒掃要講,第 1 輪甲組起):方向:對 — 兩大平台都把不掃的範圍明講,本功能同一形狀。來源:https://docs.github.com/en/code-security/reference/secret-security/secret-scanning-detection-scope ;https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/
- 丁組(補掃與資源,第 1 輪乙組 s1、丙組起):方向:對 — 多行秘密工具的提交模式抓不到是已知限制,補掃要留;成本用關鍵字預篩壓下來是同類工具的標準做法。來源:https://trufflesecurity.com/blog/making-trufflehog-faster-with-aho-corasick ;https://github.com/Yelp/detect-secrets
