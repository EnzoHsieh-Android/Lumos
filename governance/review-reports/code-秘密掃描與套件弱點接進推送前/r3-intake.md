# code-秘密掃描與套件弱點接進推送前 第 3 輪收貨(2026-12-10,high,8 席)

材料:r3-snapshot.patch(d983f6a1f..28822d5bd,133651 行,含第 1、2 輪卷證);修補鏡頭 r3-repair.patch(第 2 輪修補前後兩端 9d55dc7bf → 28822d5bd,見 r3-repair-binding.json,祖先檢查 rc0),另拆 r3-repair-程式.patch 與 r3-pkg-合約.patch;配對案例 r3-behavior-cases.md。8 席同時派、全部交回後才一次從逐字稿存檔。

派工備註:圖譜派工鏡頭這個範圍算一次約 100 秒,超過掛鉤的 45 秒;背景暖快取兩次都沒寫出快取檔(.warming 標記一直重建),照前兩輪做法事先跑好 `lumos dispatch-lens` 原樣附在派工詞尾端(資安席不附),標記行改成說明句。

殘留題:無聲不掃席查過 d983f6a..28822d5 之間 `governance/residual-index.json` 沒變、治理帳新增 62 行中 0 行跟殘留有關;其他席沒翻索引,這一題以該席結果為準。

席位編制:正確性、資源、邊界、合約、通才(八角度)五席佔人數;架構對齊、資安必派;另加「無聲不掃-opus」。外家席沒派:單家族視角。

## 機械收貨

- 7 份報告檔級 major、資安席 minor。通才席檔尾總結句帶括號,`report-normalize --write` 搬成獨立行(純格式);其餘不用改。
- quote-check:7 席全數錨定。資安席唯一一句錨不到:原文是全形逗號「，」,席位抄成半形。編排者機械重現:`grep -c AKIAZ3MSJV4WWNWBOZ7X r1-無聲不掃-opus.md` → 1、`r3-snapshot.patch` → 3,HIT,採信。
- 每份報告檔尾的總結段(三問、未驗範圍)被 `report-normalize --items` 算成一條:正確性 #4、資源 #6、邊界 #2、合約 #4、通才 #4、架構對齊 #2、資安 #2;編排者逐段讀過,只有三問與未驗範圍,沒有新發現。記帳時各掛到該席第一條發現的編號上。
- 席位 git 實驗都在 `/tmp/lumos-seat-work/` 底下;工作樹 HEAD 仍是 28822d5bd,`git reflog -3` 沒有新動作,`git status` 只有本輪卷證未追蹤。

## 席位違規與副作用(照實記)

- 合約席:`-k secret_scan` 在原 repo 跑了約 35 分鐘未完、用 TaskStop 停掉;臨時目錄沒刪(編排者收齊後以字面路徑刪除)。
- 資安席:完整 `-k t_secret_scan_` 跑約 14 分鐘中途停掉。
- 無聲不掃席:席位 Bash 不准推送,改照掛鉤參數逐 ref 叫 `secret-scan` 模擬,並整支掛鉤真跑一次。

## 發現與處置(19 條:15 折入、4 放行)

歸因欄:「回歸」= 有證據的修復回歸(第 2 輪修補造成,修前沒有);「原有」= 有證據的原有漏查。

| id | 席 | 一句 | 組 | 歸因 | 處置 |
|---|---|---|---|---|---|
| g1 | 通才 | 補掃 PEM 預篩讓 generic-api-key 跨行命中漏掉:修前擋、修後乾淨 | 甲 | 回歸(席位兩版實跑) | 折 |
| q1 | 無聲不掃 | 同上,kubernetes-secret-yaml 跨行命中漏掉、畫面只說乾淨 | 甲 | 回歸(兩版實跑) | 折 |
| r1 | 資源 | 同上,api_key 換行接值的檔 | 甲 | 回歸(兩版實跑) | 折 |
| b1 | 邊界 | 每個 ref 都記時間,沒東西要掃的 tag 後段被擋 | 乙 | 回歸(14 tag:修前 0 擋、修後 4 擋) | 折 |
| c2 | 正確性 | 同上,預設 60 秒約第 55 個 ref 起被擋 | 乙 | 回歸 | 折 |
| r5 | 資源 | 同上,並指出第 1、2 輪來回改 | 乙 | 回歸 | 折 |
| g2 | 通才 | 同上(席位判 minor) | 乙 | 回歸 | 折 |
| k2 | 合約 | 計劃實測段還寫「跑完已用秒數是 0」 | 乙 | 回歸(文件) | 折 |
| c3 | 正確性 | `_ss_state_save` 說明與新行為相反 | 乙 | 回歸(文件) | 折 |
| k1 | 合約 | 區間索引改回逐筆線性掃,S115 測試照綠 | 丙 | 原有漏查(守衛量不到索引層) | 折 |
| c1 | 正確性 | 區間查詢邊界改錯一處(bisect_right→left、>=→>、前綴最大值),測試照綠,真工具下私鑰只改 END 行被放過 | 丙 | 回歸 | 折 |
| a1 | 架構對齊 | 設定鍵打錯提醒另開第三支近名判準 `_ss_cfg_near` | 丁 | 回歸 | 折 |
| g3 | 通才 | 近名提醒太敏感,不相關鍵也出聲 | 丁 | 未判定(新增行為) | 折(隨 a1 改用既有判準) |
| q2 | 無聲不掃 | 遠端名含萬用字元時 `--remotes=` 排除別的遠端的提交 | 戊 | 回歸 | 折 |
| r2 | 資源 | `_ss_group` 同指紋跨大量提交是二次方 | 己 | 原有 | 折(集合判重,一行) |
| r3 | 資源 | 逐命中各開一個 git diff,上千支私鑰檔會吃光 60 秒 | 己 | 原有(兩版同量級) | 放行 |
| r4 | 資源 | 補掃寫暫存沒有總量上限 | 己 | 原有 | 放行 |
| k3 | 合約 | S118 測試分不出 `--inter-hunk-context=0` 有沒有釘 | 庚 | 未判定(行為等價) | 放行 |
| s1 | 資安 | 第 1 輪卷證留著一串席位造的 AWS 存取金鑰 ID | 辛 | 原有(兩版相同) | 放行 |

放行理由:
- r3:兩版同量級、不是修補造成;逾時時這道照實判「沒掃」並擋下,方向是多擋不是漏放;要上千支私鑰檔在同一次推送才會碰到。回頭條件寫進計劃。
- r4:同 r3,寫暫存的量受單檔與單次讀取上限約束,逾時照實判沒掃;回頭條件寫進計劃。
- k3:解析器已照上下文行切段,這個旗標對結果多餘,行為沒壞;席位自判未判定、不是缺陷。
- s1:那串字是第 1 輪審查席重現「合併提交沒掃」時自己造的假值,單獨的存取金鑰 ID 不是可用憑證;卷證不改(席報告與凍結快照改一字指紋就斷),推送時若被平台推送保護擋下,照實處理並放行該假值。

多席獨立一致:甲組 3 席、乙組 4 席(主條)、丙組 2 席都各自兩版實跑或改壞重現,直接折、不派辯方。沒有重現不到的發現(--refuted-set none)。

## 先查世界

- PRIOR-ART:甲組(補掃預篩)——gitleaks 自己對每條規則用 `keywords` 做預篩(Aho-Corasick),規則清單在工具內建設定 config/gitleaks.toml,版本間會變;本專案在外面再加一層只認 PEM 字樣的預篩,等於用不完整的知識重做工具內部已有的篩選。查到的資料:Debian 打包的 gitleaks 8.26.0 測試設定 generic.toml 的 generic-api-key 帶 key/api/token/secret/password 等關鍵字;TruffleHog 的關鍵字預篩是跟著每個偵測器自己的關鍵字走,不是外層統一一組。採用:拿掉外層的 PEM 字樣預篩,保留「同物件只寫一份」去重;補掃的成本改由既有時間預算與讀取上限約束,逾時照實判沒掃。排除:外層自列關鍵字表(不論列多少,工具改版就漏,本輪已被兩種規則打穿)。來源:https://sources.debian.org/src/gitleaks/8.26.0-1/testdata/config/generic.toml ;https://trufflesecurity.com/blog/making-trufflehog-faster-with-aho-corasick ;https://github.com/gitleaks/gitleaks
- PRIOR-ART:乙組(共用時間預算)——GitGuardian ggshield 的 pre-push 掛鉤用「提交數上限」控規模(預設超過 50 筆不掃、可設定),不是把每個 ref 的牆鐘時間累加;GitHub 工程部落格談推送掛鉤變慢時,也是限制單次工作量。採用:共用預算只累計真的叫工具的時間;沒東西要掃的 ref 只受各自 git 查詢的單次逾時約束,不吃共用預算;第 1 輪擔心的「上百 tag 無總上限」改由每次 git 查詢的固定逾時處理。排除:每個 ref 都記牆鐘時間(本輪 4 席打穿)、只記工具時間而 git 查詢無上限(第 1 輪)。來源:https://docs.gitguardian.com/ggshield-docs/integrations/git-hooks/pre-push ;https://github.blog/engineering/improving-git-push-times-through-faster-server-side-hooks/
- PRIOR-ART:丙組(區間索引測試)——照本專案〈實作測試品質〉:守效能的測試要量到被守的那一層(計數放在索引查詢本身),邊界案例要包含「只改頭行」「只改尾行」「前綴最大值」三種;不另查外部。
- PRIOR-ART:丁組(近名提醒)——本專案已有 `_levenshtein_le1`(lint 開頭欄位鍵打錯)與 `_el_near_name`;程式註解明寫不要再開第三支。採用:改叫既有 `_levenshtein_le1`,判準與 lint 同一套。不另查外部。
- PRIOR-ART:戊組(萬用字元遠端名)——git 官方 rev-list 文件:`--remotes[=<pattern>]` 的樣式不含 `?`、`*`、`[` 時才補 `/*`,含的話照萬用字元比對。採用:遠端名含 `*?[\` 時走既有「不信追蹤分支」路徑。來源:https://git-scm.com/docs/git-rev-list
- PRIOR-ART:己組 r2——Python 集合判重是常數時間,不另查。

方向(連兩輪且本輪有 major 的組):
- 甲組(補掃,第 2 輪丁組起):方向:要換 — 外層字面預篩第二次被打穿(第 2 輪加上、第 3 輪被 generic-api-key 與 kubernetes-secret-yaml 兩條規則打穿),改成不靠字面:預篩交回工具自己的關鍵字,外層只做結構去重與預算約束。來源:https://sources.debian.org/src/gitleaks/8.26.0-1/testdata/config/generic.toml ;https://trufflesecurity.com/blog/making-trufflehog-faster-with-aho-corasick
- 乙組(共用預算,第 1 輪起連三輪):方向:要換 — 「要不要把沒叫工具的 ref 算進預算」已經在兩個症狀之間來回兩次;改成兩種上限分開:工具時間吃共用預算,git 查詢各有固定逾時。來源:https://docs.gitguardian.com/ggshield-docs/integrations/git-hooks/pre-push ;https://github.blog/engineering/improving-git-push-times-through-faster-server-side-hooks/

## 到上限

本輪是 high 分級的第 3 輪(上限)。本輪有 major,折入後要再派全新席審修補差異才算收斂,那需要第 4 輪;依規定由人裁(`loop cap-decision`),編排者不自行加開。
