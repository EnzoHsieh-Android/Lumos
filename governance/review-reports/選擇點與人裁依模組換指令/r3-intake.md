## 第三輪收貨(2026-12-16,七席)

為什麼開第三輪:第二輪處置閘已過,但折入又改了一條判定路徑(依覆蓋判存活的捷徑)與紀錄欄位的形狀(`modules` 每項兩格、run 事件加 `cross_left`),這些改法沒有審查席看過。這是上限的最後一輪,定位是驗收:會擋的問題與上一輪修法有沒有修對優先。

席位:正確性、邊界、整合、資源併發、回滾、架構對齊、世界(全部 sonnet,全新代理)。七席全部交回之後才一次從逐字稿原樣存檔;`report-normalize` 六份已是正規格式,架構對齊那份的每條等級行寫成清單項,用 `--write` 只搬格式(5 處,等級與內容沒變);`quote-check` 七份全數錨定;`refcheck` 七份 missing 0、out_of_range 0;`seat-check` 只有觀測提醒。圖譜鏡頭有附上(各席都答了 Systems/guard-kill 兩條合約,判不影響)。席位臨時目錄收貨後已刪。

發現編號加 3 字頭:3zq=正確性 F1、3bj=邊界 F1–F5、3zh=整合 F1–F6、3zy=資源併發 F1–F6、3hg=回滾 F1–F8、3jg=架構對齊 F1–F5、3sj=世界 F1–F3。共 34 條,席位宣告 blocking 4 條(3zq1、3zh1、3jg1、3hg2;3zh1 與 3jg1 是同一件)。

### 編排者機械重現

| 編號 | 指令 | 輸出 | 結果 |
|---|---|---|---|
| 3zq1 | `sed -n '33790,33816p' scripts/lumos` | 未提交警告的查詢在 `(plat, str(proot)) not in dirty_seen` 守衛內、`with _isolated_worktree(` 之前,同平台第一組就跑 | HIT 重現:改用同一支函式後,替身的第一次呼叫會被警告那次用掉 |
| 3bj1 | 同上 | 同上 | HIT 重現:與 3zq1 同一件,兩席獨立一致 |
| 3zh1 | `sed -n '99576,99606p' scripts/lumos` | `_CHOICE_SHARD_RESULT_KEYS` 七個鍵;讀端 `set(d) != set(...)` 回 None、前六個要是非負整數 | HIT 重現:結果檔是封閉格式,清單過不去 |
| 3jg1 | 同上 | 同上 | HIT 重現:與 3zh1 同一件,兩席獨立一致 |
| 3hg2 | `sed -n '96003,96022p' scripts/lumos`;`sed -n '96343,96352p' scripts/lumos` | `_choice_disposition` 對最新一筆是殺掉、殺掉它的測試仍被條款綁著的回 `killed`;`_choice_kill_pick` 的 `if disp in ("waived", "killed")` 在 `only` 判斷之後直接跳過 | HIT 重現:殺掉列沒有重判的路,`--only` 也不解除 |
| 3bj4 | `sed -n '99140,99146p' scripts/lumos` | 中斷那一支印 `file=sys.stderr`,時限那一支印標準輸出 | HIT 重現:3zh6、3zy3、3jg2 同一件,四席獨立一致 |

其餘各條的佐證行號由 `refcheck` 核過存在;語意由折入時逐條開程式核對。沒有重現不到而不採的發現(refuted 0 條)。

### 分組(依根因)與跟前兩輪的關係

1. 驗收列造不出來或沒殺傷力(3zq1、3bj1、3bj2、3bj3、3bj5):前兩輪都有同類(預期值列),這一輪有 major。
2. 改到封閉格式或既有讀寫者而沒列(3zh1、3jg1、3zh2、3jg3、3jg4):「漏列讀寫者、另寫專案已有的做法」三輪都有,這一輪有 major。
3. 截斷提示的輸出流與內容(3bj4、3zh6、3zy3、3jg2、3zy2):上一輪新加的東西第一次被審。
4. 回退與舊帳(3hg2、3hg3、3zy6、3hg1、3hg7、3hg8):回退類三輪都有,這一輪有 major。
5. 回頭條件數不準、欄位定義不齊(3hg4、3zy1、3hg5、3hg6、3zh4、3jg5、3zy5):上一輪新加的欄位第一次被審。
6. 殘留樹的清理說明(3zy4)。
7. 文件同步與依據(3zh3、3zh5、3sj1、3sj2、3sj3)。

### 先查世界

- PRIOR-ART:(第 1 組,連兩輪同類且有 major,查方向)替身依呼叫順序回值,實作多一次呼叫就錯位。Python 標準庫的替身文件兩種都支援:回值給一串就依呼叫順序吐,給函式就依傳入參數決定;社群討論指出順序式的容易誤用。採用:替身改成依傳入路徑分流。來源 https://docs.python.org/3/library/unittest.mock-examples.html 、https://discuss.python.org/t/feat-unittest-mock-side-effect-fails-on-improper-usage/31003
  方向:對 — 問題在個別驗收列的寫法,不在用預期值表驗收這個形狀;同類工具也是一個模組一份設定各跑各的(https://mutants.rs/workspaces.html 、https://github.com/szpak/gradle-pitest-plugin/blob/master/README.md)。
- PRIOR-ART:(第 2 組,連三輪同類且有 major,查方向)平行執行器的子程序怎麼把結果交回:pytest-xdist 走結構化通道由主程序重播,另建議每個子程序各寫各的紀錄檔;結構化通道的代價是格式與大小限制。這裡既有的結果檔是刻意封閉的七個數,主程序本來就逐行轉印子程序輸出。採用:不擴結果檔,提示由子程序自己印、主程序轉印。來源 https://pytest-xdist.readthedocs.io/en/latest/how-to.html 、https://pytest-cov.readthedocs.io/en/stable/xdist.html
  方向:對 — 這一類的根因是折入時沒把新資料要經過的既有通道與讀寫者盤點完,不是設計形狀錯;對策是折入前先列讀寫者(專案既有規矩),這一輪照做而且不擴格式。世界席三輪都判整體方向對。
- PRIOR-ART:(第 4 組,連三輪同類且有 major,查方向)快取的「殺掉」結果什麼時候能沿用:一個公開的變異測試工具把每筆殺掉綁在產生它的測試上,測試增刪改時只作廢受影響的那幾筆;增量變異測試的研究指出只看字面變動會漏掉語意變動;另一篇研究指出跨程序殘留的狀態會污染結果、最保守是隔離執行。採用:殺掉列多一個作廢條件(記的模組已不在這一行現在的模組清單裡就重跑),讓「拿掉表再跑一次」成為撤掉錯誤殺掉列的路。來源 https://github.com/ericodx/swift-mutation-testing/discussions/59 (專案發布說明,不是官方規格)、https://cs.unibg.it/esecfse_proceedings/fsews15iwpse/p73-bajada.pdf 、https://arxiv.org/html/2501.01873v1
  方向:對 — 沿用舊結果要綁條件、條件變了就作廢是通行做法;這裡缺的是殺掉那一側的條件,補上即可,不用換形狀。
- PRIOR-ART:(第 5 組)回頭條件要數得到:世界席查金絲雀分析的做法,樣本下限與實測後校正是通行要求,沒有來源直接說沒有基準線的比例門檻會大量誤觸發。採用:第一個觸發條件降成「回頭檢查表」的訊號、按行去重,不當退版條件。來源 https://spinnaker.io/guides/user/canary/best-practices/ 、https://sre.google/workbook/canarying-releases/
- PRIOR-ART:(第 7 組)世界席親自開頁核對:StrykerJS 增量頁只列環境變動不偵測,沒有點名設定;Python 標準庫 `ExitStack` 文件講可變數量的資源與依登記反序收,沒有「壽命定不下來」這句。採用:照原文改寫,把自己的推論與文件原話分開。來源 https://stryker-mutator.io/docs/stryker-js/incremental/ 、https://docs.python.org/3/library/contextlib.html
- 第 3、6 組是專案內部的輸出流與清理說明,沒有外部做法可對照;查的是程式現況(`_choice_kill_unrun_hint` 的兩個輸出流、`_isolated_worktree_sweep` 怎麼認保留標記)。

### 處置

- 折入 33 條:3zq1、3bj1–3bj5、3zh1–3zh6、3zy1–3zy6、3hg1–3hg7、3jg1–3jg5、3sj1–3sj3。
- 附理由放行 1 條(minor):
  - 3hg8:舊版寫的存活列碰到被拒的測試時會一直被帶過去。不改:這種行停在存活,推送時照樣要人處置,不會被當成守住;人處置時補測試或改綁定,守衛測試指紋一變就會重跑。計劃〈實務隱患〉記現況。
- 這一輪准加的新東西只有一樣:殺掉列的一條讀帳規則(記的模組已不在這一行現在的模組清單裡就重跑)。不加它的最小解(只在〈回退〉寫說明)不夠:帳只增不改、殺掉列永遠照認,錯的放行撤不掉。其餘一律用改寫說法、改預期值列、重用既有函式解決;平行結果檔的格式不擴。

### 折入核對(折入者逐條開程式後回報)

- 折入後計劃 840 行;預期值表 83 列;依據來源 29 列;六道機械檢查(lint、refcheck、prose-lint、pitfalls、fold-check、spec-gate)都過,條款綁定懸空 10 條是測試還沒寫。
- 3zh1、3jg1:讀平行主程序的轉印段確認做得到——子程序在寫完 run 事件之後自己印提示,主程序逐行加份數前綴轉印到標準輸出;結果檔七個鍵與讀寫函式不動,清單不經交給收尾的那包資料,直接在收尾那一步從執行現場算。
- 3zh2:整合席點兩支,折入者用同樣搜法多掃到一支(`t_cs_choice_guard_same_lang_judge`,同樣手造資料沒有 `rows`),是第二輪誤列在不用改的;清單新數字:掃到 59 個函式,要改 38 個(54 處加釘舊行為 3 支),命中但不用改 24 個。
- 3zy2:單行仍跑不完改印調大時限的例外只套在不是子程序時;子程序的單行是主程序分的,照印原提示。
- 3bj3:`t_choice_kill_merge_isolate_solo` 那條斷言在改鍵之前就沒有殺傷力(那本存活表本來是空的),計劃照實寫並改成先加輸入。
- 3hg5:跨組行的新數法依賴「依覆蓋判的事件沒有快篩種類欄」,這是照計劃自己的設計寫的、沒有對程式核過,計劃標成近似。
- 3hg2:讀帳規則放在挑要跑哪些行的那一支(`_choice_kill_pick`),判帳上狀態的那一支(`_choice_disposition`)不動,推送前那一道照舊;預期值 S4 加三列、S7 加一列。
