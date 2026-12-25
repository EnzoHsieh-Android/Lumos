severity: blocker

我逐節讀完 spec。總結是 1 條 blocker、4 條 major、3 條 minor。最嚴重的一條我在自己的臨時 repo 實跑重現了,該目錄已刪,repo 本身沒改任何東西。

### F1 健檢與回顧統計照登記只補 cap-retro.json,112 個迴圈的回顧全部判錯
severity: blocker
blocking: 是(照字面做會印出看似正常的錯數字,違反裁示二與 S6)
- **spec 位置**:〈範圍〉2 的「掃每個迴圈」清單,以及〈範圍〉3。
- **原因**:
  - 回顧的合格判定 `_cap_retro_check` 除了讀 `cap-retro.json`,還要求 `families[].evidence` 列的每一份席報告 `is_file()`。這些席報告不在補取清單裡。
  - 〈範圍〉3 只把「路徑存不存在」「有沒有卷證資料夾」改成認得沒取出,沒講這一處。
  - 健檢的 I2 段也走同一支判定(`_cap_retro_scan`),但清單寫健檢只要 `*intake*.md`,連 `cap-retro.json` 都不補。
- **實跑**(現行程式,只取出 `cap-retro.json` 與 intake 檔,跑 `loop retro-stats`):
  - 完整版:「已記回顧 112」。
  - 稀疏版:「不適用 112」。
  - 照〈範圍〉3 模擬「卷證資料夾算在」(改掉 `_retro_has_dossier` 的 `is_file`,只取出 `cap-retro.json`):「過期 112」,離開碼 0。
- **後果**:它還會叫人「改好現有回顧檔」。代理照做就會改壞已記好的回顧。
- **佐證**:file: `scripts/lumos:31438`、`scripts/lumos:31519`、`scripts/lumos:4020`、`scripts/lumos:31016`
- 引句:「掃每個迴圈的只有這幾支:健檢要 `*intake*.md`;回顧統計要 `cap-retro.json`」

### F2 模組缺了時,hook-api 與 python-path 也被擋,掛鉤報成「找不到 Python 3.14」
severity: major
blocking: 是(使用者看到錯的原因與出口)
- **觸發**:稀疏工作樹裡模組不見。spec 只放行更新與安裝類指令,`python-path` 與 `hook-api` 都不在其中。
- **走到哪裡壞**:
  - pre-push、pre-commit、post-commit 第一步就叫 `lumos python-path`。
  - 非 0 時走 `_lumos_block_no_py314`,印「這一道檢查要用 Python 3.14 跑 lumos,但找不到」,並叫人裝 3.14。
  - 每次提交都會這樣。
- **測試抓不到**:S15 與 S17 直接跑指令,不經掛鉤。S17 說的 `secret-scan` 回 1,在真實推送裡根本走不到。
- **另一個缺口**:模組不見時,主程式無法判斷「有沒有沒取出的證據」。「稀疏工作樹一律擋下」會連沒有任何審查證據、只是開了稀疏取出的消費專案(常見於大型單一版本庫)一起擋。spec 沒定義這時怎麼判。
- **佐證**:file: `scripts/hooks/pre-push:272`、`scripts/hooks/pre-push:375`、`scripts/hooks/pre-push:389`
- 引句:「稀疏工作樹一律擋下、離開碼 1、叫人更新,只放行更新與安裝類指令」

### F3 `finding-rules note` 的出處藏在參數字串裡,四種登記和路徑規則都接不到
severity: major
blocking: 是(完整版成功的指令,稀疏版被拒)
- **輸入**:`lumos finding-rules note <類別> --ref code-x/r1/邊界-sonnet#F2 …`
- **走到哪裡壞**:
  - 迴圈名不是獨立參數,`code-x/r1/…#F2` 也不是證據路徑。
  - `_fr_resolve_review` 用 `_fr_loop_dirs`(只認磁碟上的資料夾)去找,回「找不到迴圈 code-x 的卷證資料夾」。
- **同一處的第二個問題**:不以 `code-` 開頭的設計迴圈出處,`_fr_ref_is_review` 在資料夾沒取出時回否。這條出處會被當成自由文字記進帳,完整版則是拒絕。
- **佐證**:file: `scripts/lumos:57870`、`scripts/lumos:57888`
- 引句:「不管登記什麼,參數值本身是證據路徑(相對、絕對都算)就補那個迴圈」

### F4 沒定義入口把關看哪一個工作樹、讀哪一本帳
severity: major
blocking: 是(照字面做會補錯工作樹,掃全部的指令安靜少算)
- **現況**:指令的根目錄來自好幾處:`--repo`、`--vault`、目前目錄。
  - `loop replay` 的卷證根是 `--repo`,審查帳卻是 `env.vault.parent`,兩者可以不同。
  - `finding-rules`、`dispatch-lens`、`evidence-pack` 又各有自己的取法。
- **失敗情境**:在完整工作樹跑 `lumos finding-rules stats --repo <稀疏工作樹>`。實作照目前目錄把關,就判定「沒有要補的」,`_fr_collect` 在目標樹讀到殘缺的證據並照印數字。
- **測試抓不到**:spec 的三情況比對沒要求帶 `--repo` 或跨樹。
- **佐證**:file: `scripts/lumos:1442`、`scripts/lumos:1443`、`scripts/lumos:57416`
- 引句:「解析完參數、執行任何子指令之前,照登記表算出這支指令需要哪些證據」

### F5 第三支吃真實證據的測試沒列到,稀疏工作樹跑全套會紅
severity: major
blocking: 是(照做後 S14 要的「沒有舊證據仍然綠」不成立)
- **漏掉的測試**:`test_096_csharp_rulepack.py` 的 S24 檢查直接讀 `governance/review-reports/CSharp資安靜態檢查/evidence/realrun/T1範本全文_補using.cs.txt`。
- **走到哪裡壞**:檔不在時 `code=None`,`check` 判紅,訊息是「卷證檔不在」。它不是 C# 結果檔,〈範圍〉6 的「那兩支」不包含它。
- **後果**:稀疏工作樹推 main 要跑全套,會被擋下。
- **建議**:〈範圍〉6 改成由掃描找出所有讀真實卷證的測試。
- **佐證**:file: `scripts/lumos_tests/test_096_csharp_rulepack.py:863`
- 引句:「拿舊證據當樣本的測試(讀 C# 結果檔的那兩支)」

### F6 發版後第一次 `lumos update` 不會裝到新模組
severity: minor
blocking: 否(再跑一次就好,完整工作樹不受影響)
- **原因**:`_vendor_toolchain` 先在同一個程序裡 `git pull` 來源,接著 `_vendored_pending` 用的是拉之前就載入的 `_VENDORED_TOOLKIT`。
- **結果**:專案拿到新的 `scripts/lumos`,卻沒拿到 `scripts/evidence_sparse.py`。消費專案的稀疏工作樹會整個被擋,訊息叫人再 update 一次。
- spec 與手冊應寫明要跑兩次,或讓 update 在拉完後重新啟動自己。
- **佐證**:file: `scripts/lumos:45957`、`scripts/lumos:45982`
- 引句:「模組隨工具安裝到消費專案」

### F7 〈離開碼〉對掛鉤的講法跟現況不符
severity: minor
blocking: 否(其他閘仍會擋,沒找到會放行推送的路徑)
- **回 1 也擋不住的兩支**:
  - `pitfalls` 在掛鉤裡是 `2>/dev/null || true`,離開碼完全被丟掉。
  - `push-range` 任何非 0 都退回原本的範圍照跑。
  - 所以「用 1 是為了那時候也不放行」對這兩支不成立。
- **對照測試寫不出來**:掛鉤還叫了 `doctor`、`anchor verify`、`impact`、`test-layers`、`push-summary`、`hook-api`、`python-path`、`loop escape`,都不在名單。「檢查」沒有定義,測試要嘛一寫就紅,要嘛由實作者自己挑。
- **訊息誤導**:`doctor` 因補不到而擋時,掛鉤印的是「把筆記修好再推」。
- **佐證**:file: `scripts/hooks/pre-push:679`、`scripts/hooks/pre-push:77`、`scripts/hooks/pre-push:560`
- 引句:「一支測試把推送前掛鉤裡真的叫到的檢查跟這張名單對照」

### F8 ⚠ 目錄模式下,一次推送的健檢就把證據幾乎全部取回
severity: minor
blocking: 否(結果仍正確,但抵銷第二步要省的空間)
- **情境**:用 Orca 內建稀疏功能(目錄模式)的工作樹。推送掛鉤固定跑 `doctor`,健檢要每個迴圈的 intake 檔,目錄模式就改補整個迴圈資料夾,而且不自動收回。
- **後果**:幾乎每個迴圈都回到磁碟。第二步動工前,這裡需要一個決定,例如健檢改用 `git cat-file` 讀 intake 而不取出。
- **佐證**:file: `scripts/hooks/pre-push:556`
- 引句:「目錄模式遇到只要某種檔名的需求時,改補整個迴圈資料夾」

### 其他節
- **已讀,無 finding**:白話、需求原話、為什麼、名詞、不做、回退、依據來源。
- **併發與資源**:取出鎖與推送排隊鎖各自獨立,沒有互相等待的環。
- **每週回放腳本**:`replay_weekly.py` 用 `--repo` 加 `cwd=repo`,離開碼 2 會記進 errors,跟 spec 說法一致;跨樹問題併在 F4。
- **精簡版產生器**:`slim/FROZEN.md` 寫明已凍結、沒有使用者拿得到,不列。
- **雲端與簽章**:接點 spec 都列了。

### 固定席節點
- **`Systems/loop-convergence-recording`**:會破壞跑滿回顧在健檢與統計裡的判定(F1)。`loop next` 依編號分流與修正關卡提醒是指名迴圈,會先補取,不受影響。
- **`Systems/推送排隊`**:不影響。取出鎖是各工作樹自己的另一把鎖,最多等 60 秒,不改排隊的判定與時限。
- **`Systems/reversibility-governance-ledger`**:不影響。入口把關排在指令執行之前,不改治理帳的寫法,也不改不可逆標記的檢查。

**總結:最嚴重 blocker;blocking 5 條(F1–F5),不擋 3 條(F6–F8)。**
