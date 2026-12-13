# r2 收貨紀錄(code-秘密掃描JSON與證據包修補)

七席全數交回(正確性、邊界、整合、資源、通才、架構對齊、資安,皆 sonnet,皆沒參與 r1)。整合席首交總結句寫了「沒找到 major 或 blocker」被收貨工具判成總結句藏高等級,退回原席只改那一句、其餘原樣重出。

事故:邊界席中途跑了 `rm -rf /private/tmp/lumos-seat-work`(整個審查席臨時根目錄),同輪資源、整合、正確性三席的實驗目錄被刪(約 2026-12-12 23:07)。影響:整合席重新 clone 後重跑、結論照算;資源席一項改壞實驗看不到是哪兩支紅、列未驗;正確性席背景突變批次結果遺失、列未驗範圍。已通知同機四個會談。各席報告的發現本身都有引句錨定或編排者重現,不因此作廢。

全部引句錨定(quote-check);資源席 clean、0 條、無引句。refcheck 兩處 missing 是範例路徑(`governance/review-reports/y/`)與席位說「沒改到」的檔(`governance/residual-index.json`),不是證據。

## 發現編號

| id | 席 | severity | 一句 |
|---|---|---|---|
| C1 | 正確性 | minor | secret-scan --json 的 help 與 docstring 寫兩鍵,實際印三鍵(含 unseen) |
| B1 | 邊界 | major | 「整條路徑超長」案例靠本機 PATH_MAX 1024 才成立,Linux CI 是 4096 會紅 |
| B2 | 邊界 | major | --out 超長判斷的邊界(255、1024)與多位元組字元沒測到,改壞照綠;中文名在 APFS 建得出卻被擋 |
| B3 | 邊界 | minor | 秘密掃描階段第二次中斷沒有真送訊號的端到端案例,on_force 接線沒被走到 |
| I1 | 整合 | minor | 同 C1(help 缺 unseen),判為修補回歸 |
| G1 | 通才 | minor | 預檢只比最終檔名,沒留暫存檔名多出的長度,246–255 位元組收集完才失敗並留空資料夾 |
| G2 | 通才 | minor | 同 C1 |
| A1 | 架構對齊 | major | 秘密掃描借登記表時新開 dirs 格,共用收尾 _lint_wt_reap 只認 work/temps,收法分兩處 |
| A2 | 架構對齊 | minor | unseen 欄名與 test-guard --json 的 unseen 同名不同形 |
| A3 | 架構對齊 | minor | 路徑太長借用 out_outside_repo 代碼 |
| A4 | 架構對齊 | minor | 檔內其他借 work 格的地方沒用新 helper |
| S1 | 資安 | minor | 已放行的秘密命中在證據包只留筆數,看不到是哪一筆 |
| S2 | 資安 | minor | mkdtemp 與登記之間有極短空窗,剛好被中斷時暫存資料夾沒人清 |

## 重現表

| id | 怎麼重現 | 結果 |
|---|---|---|
| B2 | 在 APFS 暫存區 `os.mkdir("中"*100)`(300 位元組) | HIT:建得出來;同時 `os.pathconf(".","PC_NAME_MAX")`=255、`PC_PATH_MAX`=1024,守衛 `len(os.fsencode(sg)) > name_max` 會擋 |
| B1 | 讀 `_review_reports_out_too_long`:`path_max = os.pathconf(str(root), "PC_PATH_MAX")`,測試「整條」案例 6 段各 200 位元組約 1260 位元組,<4096 | HIT(程式讀取;席位以換值 4096 模擬得 2 紅);CI 跑 ubuntu-latest |
| A1 | `grep -n '"dirs"' scripts/lumos`、讀 `_ss_tmp_register` 與 `_lint_wt_reap` | HIT:dirs 只在 `_ss_tmp_register`、`_evidence_pack_on_force` 出現,`_lint_wt_reap` 只收 procs、temps、work |
| C1、I1、G2 | 三席各自實跑 `secret-scan --json` 輸出含 unseen,argparse help 字面兩鍵 | HIT(三席獨立一致) |
| G1 | 通才席實跑 250 位元組檔名 `--out`,收集完才失敗並留空資料夾 | HIT(席位實跑) |
| 其餘 minor | B3 讀測試(只送 lint 階段訊號)、A2 A3 A4 讀程式、S1 席位實跑放行一筆、S2 讀程式 | 採信 |

refuted-set:none。

## 修補因果(第 2 輪)

- 上一輪修補造成:B1、B2、G1(超長預檢與測試都是 r1 修補新增)、A1、A4(dirs 與 helper 是 r1 修 R1 新增)、A3(新增呼叫點借舊代碼)、A2、C1、I1、G2(unseen 是 r1 修 S1 新增,help 沒跟上)。
- 原有缺口:S1(修前連筆數都沒有,r1 已改善)、S2(空窗修前同樣存在)。
- 未判定:B3(中斷收尾接線修前就有,測試缺口是否由修補引入沒對照)。依共用範本 §3.1 不把未知填成 none,記帳的 regression-set 只列上面判定的那些。

## 依根因分組與處置

- **乙(續):寫端超長預檢**(B1、B2 major;G1、A3 minor)→ 折。連兩輪 major,方向見〈先查世界〉。改法:不問本機檔案系統,改用固定可攜上限(每段 255 位元組、整條 1024 位元組,理由:卷證會提交進版本庫、在 Linux CI 取出,APFS 照字元放行的名字在 ext4 取不出來),並替暫存檔名的尾巴預留長度;寫入時遇 ENAMETOOLONG 照舊回原因句當最後一道。補案例:255/256 位元組段、多位元組字元 85/86 個、整條 1023/1024、暫存尾巴邊界,並對三個比較運算子與位元組/字數各改壞一次驗紅。A3:新增失敗代碼 `out_too_long`,spec-freeze 與證據包兩邊一起改,代碼表與測試同步。
- **辛:暫存登記第二種做法**(A1 major;A4、S2 minor)→ A1 折:在 `_lint_wt_begin` 建登記表時正式加一格「借用者的暫存資料夾」集合,由共用收尾 `_lint_wt_reap` 統一刪,拿掉 `_evidence_pack_on_force` 裡的專屬迴圈;補第一段訊號收尾會刪這格的測試。A4 放行(那幾處是自己開登記表的擁有者,用 work 單格本來就對;helper 只服務借用者)。S2 放行(空窗是兩個相鄰陳述之間、資料夾權限 0700、殘骸與 SIGKILL 情況相同,沒有可測的觸發法)。
- **壬:中斷接線沒被測**(B3 minor)→ 折:證據包在秘密掃描階段送兩次 SIGTERM 的端到端案例,斷言暫存資料夾消失,並改壞 `st.on_force` 接線驗紅。
- **癸:unseen 說明與命名**(C1、I1、G2、A2 minor)→ C1、I1、G2 折(help、docstring 寫三鍵與各欄意思)。A2 放行(兩支指令的 --json 各有自己的輸出合約、各在自己的說明定義;改名要同步計劃與兩篇筆記,收益只是避免同名,help 補齊後解析端不會誤讀)。
- **子:放行的命中只有筆數**(S1 minor)→ 折:證據包把已放行的命中列成另一小節(規則、檔、行、指紋,不含原文),審查席看得到是哪一筆。

## 先查世界

- PRIOR-ART:乙組——CPython 討論建議以寫入時的 `errno.ENAMETOOLONG` 判斷,而不是事先猜上限;APFS 的檔名上限是 255 個 UTF-8 字元而 `NAME_MAX` 報 255(位元組語意對不上),ext4、Btrfs、XFS、ZFS 是 255 位元組;實例:106 個字元的名字在 APFS 可建、在 Btrfs 失敗。採用:事先檢查改成固定可攜上限(位元組計、偏保守),寫入時的 ENAMETOOLONG 保留為最後一道;預留尾碼長度。排除:用 `os.pathconf` 問本機(跨平台不一致,正是 B1、B2 的成因)。來源 https://developer.apple.com/forums/thread/726970 、 https://doc.owncloud.com/server/next/admin_manual/troubleshooting/path_filename_length.html 、 https://varunbarad.github.io/blog/filename-limits 、 https://bugs.python.org/msg295831
- 方向:對 — 「寫端事先擋、讀端當不存在」的分法不變,只把上限來源從本機查詢換成固定可攜值;同類工具與 CPython 討論都以位元組計、事先保守擋加寫入時接錯為兩層,來源同上(owncloud 表、CPython 討論)。
- PRIOR-ART:辛組——專案自己的登記表在 `_lint_wt_begin` 宣告「字典只在這裡建」,共用收尾 `_lint_wt_reap` 是唯一刪除點;沿用既有做法,不另找外部。
- PRIOR-ART:壬組——同 r1 丁組(Google 差異式變異測試,改壞接線驗紅)。來源 https://arxiv.org/pdf/2102.11378
