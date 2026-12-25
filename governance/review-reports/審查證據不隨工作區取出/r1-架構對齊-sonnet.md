severity: major

**架構對齊審查結果(r1,只看一不一致)**

## 第 1 問:分層與依賴方向 — 大致對齊,一處偏移(F4)

- **對齊的部分:** 主程式呼叫旁掛模組、模組不反向匯入主程式,git 包裝由主程式傳入。`test_quality.py` 也是這個方向,對照 `scripts/lumos:118590` 與 `scripts/test_quality.py` 開頭的匯入清單。git 包裝沿用 `_lens_git`(`scripts/lumos:95134`)。
- **不對齊的部分:** 以主程式子指令為鍵的登記表放進旁掛模組。既有的同類表 `HELP_WHEN` 放在主程式解析器旁(`scripts/lumos:116686`),見 F4。

## 第 2 問:命名與錯誤處理 — 對齊

- **離開碼:** 推送掛鉤只有 1 才擋、其他非零記成略過(`scripts/hooks/pre-push:872-886`)。工具類失敗用 2(`scripts/lumos:98676` 的 `_evidence_pack_fail`)。計劃的分法跟兩者一致。
- **標準錯誤:** 失敗說明寫到標準錯誤、標準輸出不混入,跟鄰居一致。
- **命名:** `evidence_sparse.py` 的放法與 `push_queue.py`、`test_quality.py` 一致。

## 第 3 問:第二種做法 — 不對齊

- **git 包裝:** 對齊,沿用 `_lens_git`。
- **鎖的原語:** `flock` 專案已有(`scripts/push_queue.py:121-134`、`scripts/lumos:2965`)。鎖檔位置與開檔檢查不一致,見 F2。
- **讀帳:** 見 F1。
- **模組載入:** 見 F3。
- **指令登記表:** 見 F4。

## 第 4 問:落點 — 對齊

`lands_in` 指向新節點 `Systems/審查證據補取`。新的旁掛模組各自開家有前例:`docs/lumos-toolchain-knowledge/Systems/推送排隊.md` 的 `about_code` 只列 `scripts/push_queue.py`。`loop-convergence-recording` 管的是審查帳與收斂(`about_code` 是 `scripts/lumos`,第 108-109 行),補取併進去會混兩種職責。

## 發現

### F1 指名迴圈要讀審查帳,但沒說沿用主程式的讀帳入口 ⚠
severity: major
blocking: 是
file: `scripts/lumos:29741`
引句:「指名迴圈時,除了同名資料夾,也補審查帳上那個迴圈的列、以及它的凍結判定檔裡任何文字欄位提到的證據資料夾」

- **既有做法:** 審查帳有共用讀法 `_canary_ledger_scan` 與 `_canary_ledger_rows`(`scripts/lumos:29709`、`29741`),處理分段帳、壞行、超深巢狀、規格閘留痕與結局帳的過濾。分段帳另有 `_ledger_index`(`scripts/lumos:2093`)。
- **不一致處:** 範圍第 1 點說模組不匯入主程式,只交代 git 由主程式傳入,沒交代帳列從哪來。照字面實作,模組得自己讀一份帳。
- **建議:** 寫明帳列由主程式用既有讀法讀好傳進模組,比照 git 包裝。
- **⚠ 原因:** 計劃沒明說要自寫讀帳,這是從依賴限制推出來的。

### F2 補取鎖的位置與開檔方式跟既有的鎖不同 ⚠
severity: minor
blocking: 否
file: `scripts/push_queue.py:74`
引句:「補取前用檔案鎖排隊(鎖檔放那個工作樹自己的 git 資料夾),最多等 60 秒」

- **既有做法:** 鎖檔放 `~/.cache/lumos/`,先過信任檢查。`push_queue` 的 `_open_lock` 刻意載入主程式,用 `_mkdir_trusted_under_home` 與 `_regular_own_fd`,註解寫明不另寫。寫入鎖同樣放家目錄(`scripts/lumos:41856`)。
- **不一致處:** 計劃的〈依據來源〉說跟推送排隊同一種寫法,實際只有 `flock` 相同。位置改成 git 資料夾,模組又不匯入主程式,開檔檢查拿不到 `_regular_own_fd`。
- **建議:** 由主程式傳入開鎖檔的函式。若堅持放 git 資料夾,寫一句理由(一個工作樹一把鎖)。
- **⚠ 原因:** 按工作樹放鎖有合理性,所以只列 minor。

### F3 同程序匯入旁掛模組,沒沿用既有的驗指紋載入 ⚠
severity: major
blocking: 是
file: `scripts/lumos:116974`
引句:「模組缺了:完整工作樹照跑;稀疏工作樹一律擋下、離開碼 1、叫人更新」

- **既有做法:** 主程式在同一程序內載入隨工具安裝的旁掛模組,目前只有 `test_quality` 這一組,走 `_test_quality_load_bundle`。它先用 `_TEST_QUALITY_BUNDLE_DIGESTS` 核對指紋,從驗過的位元組執行,任何錯誤(缺檔、版本不合、語法壞)都收成部署不完整並叫人 `lumos update`(`scripts/lumos:116928-117012`)。`push_queue.py` 是子程序執行,主程式不匯入它。
- **不一致處:** 範圍第 7 點只列防竄改簽章與安裝清單,沒說怎麼載入,失敗也只處理缺檔。舊版或壞掉的模組沒有行為定義。照直覺寫成 `import evidence_sparse`,就是第二種載入法。
- **建議:** 寫明走同一套驗指紋載入(併進既有清單或抽成共用),缺檔、版本不合、載入出錯同樣處理。
- **⚠ 原因:** 計劃沒指定載入法,不是明寫要另開一套。

### F4 主程式子指令的登記表放在旁掛模組
severity: minor
blocking: 否
file: `scripts/lumos:116686`
引句:「以及每支子指令需要哪些證據的登記表」

- **既有做法:** 以指令為鍵的表放在主程式、緊鄰解析器,例如 `HELP_WHEN` 由 `_fill_help_when` 走解析器樹灌入(`scripts/lumos:116895-116910`)。旁掛模組要管指令時,管的是自己的指令(`test_quality` 的 `add_parser` 與 `dispatch`,`scripts/lumos:117300`、`118590`)。
- **不一致處:** 這張表讓模組反過來認得主程式所有子指令。模組缺了時,主程式仍要自己判斷是不是稀疏工作樹(S15),同一個判斷可能寫兩份。
- **建議:** 登記表與稀疏偵測留在主程式,模組只做補取與在不在的查詢。鍵的寫法比照 `HELP_WHEN` 的父子指令名。

不對齊共 4 條,其中 major 2 條。

(本席只讀原始碼與筆記,沒有建臨時目錄,也沒有寫任何檔。)
