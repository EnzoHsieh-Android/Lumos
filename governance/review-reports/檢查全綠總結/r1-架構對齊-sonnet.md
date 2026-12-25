severity: major

## 四問

**1. 分層與依賴方向:對齊**

- 新碼是 `scripts/` 下的獨立小工具,由 CI 工作呼叫,測試從 `scripts/lumos_tests/` 驅動。這跟 `scripts/push_queue.py:1-20`、`scripts/suite_split.py` 是同一層。檔頭 SPDX 宣告也一致。
- CI 直接跑 `python scripts/…` 是既有寫法,見 `.github/workflows/ci.yml:412`。
- 輸入走 `env:` 也是既有寫法,見 `.github/workflows/ci.yml:39-42`。
- 提醒一下,不算發現:既有四個工作都有 `timeout-minutes`,也都裝 Python 3.14(`.github/workflows/ci.yml:28,33,49,63`)。計劃沒寫 `all-green` 要不要照做,實作時應比照。

**2. 命名與錯誤處理:對齊**

- 檔名 `ci_all_green.py` 用底線,跟 `push_queue.py`、`suite_split.py` 一致。
- 「判不出來就回非 0、講原因、不丟堆疊」跟既有閘的做法一致。
- 工作代號 `all-green` 用連字號;既有工作是 `security_tag` 這種底線寫法。名稱是依使用者協議固定下來的,我不列。

**3. 第二種做法:不對齊**,見 F1。

**4. 落點:對齊**

- 另開 `Systems/檢查全綠總結` 合理。獨立小工具各有自己的節點,例如 `Systems/推送排隊`(管 `push_queue.py`)、`Systems/測試分檔工具`(管 `suite_split.py`)。
- `bound-tests-gate` 的負責範圍是「推送前與 CI 跑哪些測試」(該節點開頭的 `responsibility`)。新節點已寫明「各工作自己跑什麼歸它」,分界清楚。
- `lands_in` 同時列它也合理,因為流程檔多了一個工作。
- 另有一處登記沒做,見 F2。

## F1 另寫一套流程檔工作清單的解析,沒交代既有那份
severity: major
blocking: 是
引句:「腳本自己讀流程檔的工作清單(扣掉 `all-green` 自己)跟收到的清單比。」

- 主程式已經有「從 GitHub Actions 流程檔切出 `jobs:` 下每個工作」的邏輯:`scripts/lumos:86428-86458`(`_ci_jobs_calling_without_full_history`)。它認得加引號的鍵和帶行尾註解的鍵,註解剝除在 `scripts/lumos:86410`(`_ci_workflow_texts`)。該處註解寫明目標是「容錯跟哪些算註解只有一份」。
- 小工具要借主程式的判定時,既有寫法是載入它、不另寫:`scripts/push_queue.py:39-46`(`_load_lumos`,docstring 寫「用它那一份,不另寫」)。
- 計劃的 PRIOR-ART 只比了外部的 `alls-green`,沒提這份既有解析。照計劃做,正式程式碼裡會有兩套「什麼算一個工作」的規則。
- ⚠ 有兩點讓這條沒那麼絕對:
  - 既有那段嵌在「查完整歷史」的函式裡,沒有獨立的「列工作名」函式可以直接呼叫。
  - 測試端本來就各自用正則切工作(`scripts/lumos_tests/test_056_drift_code.py:1336`、`:1427`),`test_056` 還註明刻意不共用主程式的另一支判斷。
- 可行的收法二選一:
  - 把既有的切工作邏輯抽成一支函式,兩邊共用。
  - 在計劃寫明為什麼另寫。例如「認不得的寫法要判紅」跟既有的寬鬆認法不同,而且 CI 判定不想依賴主程式。

## F2 新的 CI 判定腳本沒列入簽章錨點清單
severity: minor
blocking: 否
引句:「新腳本判每個工作的結果對不對,連同漏接、讀不懂都判紅。」

- 既有慣例是自動跑的驗證程式要登記進 `ANCHOR_FILES`(`scripts/lumos` 的 `ANCHOR_FILES` 清單,尾端在 `scripts/lumos:48015` 一帶)。CI 後盾用的 `scripts/test_autonomous_loop.py` 在裡面,只負責排隊的 `scripts/push_queue.py` 也在裡面。
- `ci_all_green.py` 之後是主線保護指名的那個判定。計劃全文沒提要登記它,改鬆它時 `anchor verify` 不會出聲。
- 計劃〈實務隱患〉寫「靠代碼審」。若決定不登記,宜在那裡寫明理由。
- ⚠ 清單沒有寫死「CI 判定腳本一律要列」,這是我從既有成員歸納的。

不對齊共 2 條,其中 major 1 條。

我只讀了檔,沒有改 repo,沒有跑測試,也沒有建立 `/tmp/lumos-seat-work/` 下的暫存目錄,所以沒有東西要清。
