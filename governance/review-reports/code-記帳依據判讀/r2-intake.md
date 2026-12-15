# r2 收貨紀錄(code-記帳依據判讀,standard,三席:正確性看程式、邊界看測試、架構對齊)

席報告三份都過格式、引句錨定、引用檢查,從逐字稿原樣存檔。審查席臨時目錄收齊後確認沒有程序開著,已刪。
派工方式:這一輪派工詞本文放在檔案裡讓席位自己讀,訊息只帶標記行;三席的訊息尾端都附了證據包段與一行鏡頭說明,但沒附圖譜固定席節點(派工前暖鏡頭時「新增的殘留」與外部碼表兩段因時間上限中止),所以三席都沒有逐條答的固定席。
證據包零筆;秘密掃描沒開,那一列是沒檢查,派工詞已明講。
材料:完整改動 r2-snapshot.patch(拆 r2-pack-code、r2-pack-test);修補差異 r2-repair.patch(兩版完整差異,混有主線 #329)與扣掉主線那段的 r2-repair-review-code、r2-repair-review-test;來源與歸因界線在 r2-repair-binding.json;待驗案例在 r2-behavior-cases.json。
r1 修正關卡:`lumos loop fix-check code-記帳依據判讀 --round r1` 全部通過(修正前 2299ada0 → 修正後 6d817483,387.6 秒);它提醒 Systems/canary-audit 的殺傷力配方 259cf76bb8ae 指著改過的檔,推送前重跑。
編排者試用訂正(不是席位發現):拿 r1 席報告試記帳,指到主程式檔的 file: 依據全記成 file_too_large(主程式 6.5 MB 超過原訂 5 MB);上限改 32 MB、補真實檔案大小的斷言,已在本輪審材內。

## 重現表

| id | 席與序號 | 內容 | 重現 | 去向 |
|---|---|---|---|---|
| p1 | 正確性 #1 minor | file: 寫成 `./路徑`、`//` 或行號範圍時,真實存在的檔記成沒依據 | HIT:`_review_basis_file_ref("./src/pay.py:1")` 放行原樣路徑,後面逐字比對 ls-tree 輸出;`src/a.py:100-120` 回不合格 | 折(併 h1:路徑正規化、接受範圍) |
| e1 | 邊界 #1 minor | 密鑰沒核完的 omitted 門檻沒驗邊界 | 採信席的改壞輸出 | 折 |
| e2 | 邊界 #2 minor | 提示不受 200 筆上限影響沒有測試守 | 採信席的改壞輸出 | 折 |
| e3 | 邊界 #3 minor | 兩支測試的掛鐘門檻在負載高時可能誤紅 | 採信席的實測秒數(五個程序同時跑時 55 秒) | 折(改成不怕負載的判法) |
| h1 | 架構對齊 #1 major | file: 依據另寫路徑消毒、ls-tree 解碼、行數計算 | HIT:既有 `_repo_ref_token_unsafe`、`_repo_ref_source_line_count`、`_repo_ref_line_span`、`_nodehome_list` 都在;只用 CR 換行的 `a\rb\rc\rd` 既有算法得 4、新碼得 1 | 折(整族掃一遍) |
| h2 | 架構對齊 #2 minor | bad_shape 放在派工端那張表 | HIT | 放行:計劃〈審計修正紀錄〉的決定(同 r1 的 a7) |
| h3 | 架構對齊 #3 minor | 提交樹路徑沒統一成 NFC | 席自述未實跑;對照程式 `_nodehome_list` 有 `nfc`、新碼沒有,HIT(讀碼) | 折(改用 `_nodehome_list` 後一併解決,補 NFD 案例) |
| h4 | 架構對齊 #4 minor | 證據編號正規式寫了三份 | HIT:grep 得三處字面 | 折 |

## 歸因(修補鏡頭)

| id | 席的歸因 | 編排者核對 | 結論 |
|---|---|---|---|
| p1 | 未判定(只在修後重現) | 修補差異沒動 `_review_basis_file_ref` 的行號與路徑判法 | 原有漏查,非修補造成 |
| e1 | 未判定 | 修補差異裡 omitted 那行沒變 | 原有漏查 |
| e2 | 原有漏查 | 同意 | 原有漏查 |
| e3 | 未判定 | 20 秒門檻是 r1 修補新增的測試(丁組),6 秒門檻是原有 | 其中一處是 r1 修補新增的測試門檻;沒有實際紅過的證據,不列回歸 |
| h1 | 原有漏查(兩版出現次數相同) | 同意 | 原有漏查 |
| h2 | 原有漏查 | 同意 | 原有、已放行 |
| h3 | 未判定 | 兩版這段相同 | 原有漏查 |
| h4 | 原有漏查 | 同意 | 原有漏查 |

沒有發現有證據屬於 r1 修補造成的回歸。三問裡席位留未判定的:G2、G3、G4、G5、G9 的修前修後逐項比對(正確性席只讀碼與間接實跑)、G6 修前的錯席位重現不出(gov 載入時已先照 cutoff 濾過,缺陷只在直接呼叫函式時出現,與 r1 修補報告說法一致)。席位實跑確認改善的:G1(檔名帶空白,修前四條全判有、修後改動行判沒依據)、G7(三萬條 7.7 秒降到 1.2 秒)。

## 先查世界

- 這一組根因(另寫一套而專案已有)連續兩輪出現、這一輪有 major,照規矩除了查怎麼修,也查方向。
- PRIOR-ART(另寫一套):業界審查做法是寫之前先搜工具目錄與既有函式、審查時指名該用的那一支並說明為什麼(Gemini CLI 的 review-duplication 技能、Circle 工程實務);研究〈Do Coding Agents Reuse Existing Code or Reinvent the Wheel?〉指出即使任務明列可重用的函式,最好的設定仍漏掉約 24% 的 repo 既有目標,A3-CodGen 等以「先檢索既有函式再生成」減少重造。採用:修補不只補被點名的三處,改成對整族函式的每個基本動作逐一搜既有函式、交對照表,不能用的把理由寫進 docstring。來源:https://tessl.io/registry/skills/github/google-gemini/gemini-cli/review-duplication 、https://eng-practices.circle.com/learn/code-review/code-structure/code-duplication 、https://arxiv.org/pdf/2609.35357 、https://arxiv.org/pdf/2312.05772
- 方向:對 — 重用既有函式的方向沒有問題,要換的是做法的形狀:由「席位每輪點到幾處補幾處」改成「修補者整族先掃一遍再交審」;來源同上(tessl 與 arXiv 2609.35357 兩處)。
- 排除:只靠字面相似度的重複碼偵測(同功能不同寫法抓不到,ProjAgent 一文指出名稱或結構不同的輔助函式會被漏掉)。
- 測試門檻(e3):掛鐘時間門檻改成規模比值或呼叫次數,是專案內既有做法(手冊〈修與釘〉的大輸入案例),不另查。
