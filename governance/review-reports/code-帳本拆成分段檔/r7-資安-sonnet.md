severity: minor

這次修補把上一輪的重大問題修好了。同一個沒有 `.git` 的專案在真的提交掛鉤裡少了分段,修前離開碼 0(放行),修後離開碼 2(擋下)。我沒找到重大的可利用洞,只有兩條 minor,都不是這次修補造成的回歸。

## 發現

### F1 專案自己指定儲存庫時,掛鉤先 cd 再叫 lumos,少了分段仍然放行
severity: minor
blocking: 否
引句:「GIT_WORK_TREE 照目前資料夾解開再比,不是接在 root 後面:git 進掛鉤前會把它改寫成」
依據:修後版實跑得到離開碼 0。

- **攻擊路徑**
  - 誰:使用者本人,或照常操作的 AI。
  - 從哪:專案沒有 `.git`,靠 `GIT_DIR` 加 `GIT_WORK_TREE` 兩個絕對路徑指到自己的儲存庫,它的提交掛鉤先 `cd docs`(或任何子資料夾)再叫 lumos。
  - 送什麼:一次少了一個已提交分段的提交。
  - 拿到什麼:`ledger cat` 離開碼 0,缺檔檢查沒有發作。
- **原因**:git 在掛鉤裡把 `GIT_WORK_TREE` 改成 `.`。cd 之後 `.` 解開是子資料夾,不等於專案根,整組變數被清掉。清掉後這個專案變成「不在 git 裡」,缺的分段看不出來。
- **派工詞的已接受限制寫錯了一半**:它說「掛鉤裡先 cd 到別的資料夾又帶著一個點的工作樹(會多擋、不會放行)」。這個情境是專案自己的掛鉤時,結果是放行。
- **節點的 PITFALL 也沒講到**:`Systems/分段帳` 的「不適用」沒有寫 cd 這個情況。
- **範圍**:我只實跑了 `ledger cat`。各閘讀帳走同一支 `_ledger_inherited`,這一點是讀程式碼推得的,沒逐閘跑。lumos 自帶掛鉤是 cd 到工作樹頂端,不受影響。
- **歸因:有證據的原有漏查**。在臨時目錄建無 `.git` 專案、刪一個分段,掛鉤內容為 `cd docs` 加 `lumos ledger cat canary --repo <專案>`,用 `git -c core.hooksPath=… commit --allow-empty` 觸發。`cd docs` 與 `cd sub` 兩種,修前 92939a288 都是離開碼 0,修後 b19d3dfa2 也都是 0。

### F2 掃描守衛的例外理由不完整,也掃不到經別支函式問 git 的寫法
severity: minor
blocking: 否
引句:「只有 ledger check 會在別人的掛鉤裡叫它們,由 cmd_ledger 入口清」
依據:`grep` 呼叫點,加上修前修後實跑。

- **理由不成立的部分**:例外名單裡的 `_ledger_at` 還被合併留痕與殘留比對那幾處呼叫(帳本區外)。`_ledger_tamper_report` 被 `code-loop check` 呼叫。這兩條路都不經 `cmd_ledger` 入口。
- **攻擊路徑**
  - 誰:照常操作的 AI 或使用者。
  - 從哪:別的儲存庫的掛鉤裡跑 `lumos code-loop check --repo <目標>`。
  - 送什麼:目標的推送範圍裡刪掉一個分段。
  - 拿到什麼:「動到已經寫好的紀錄」那段提醒整段不出現,離開碼照舊是 0。
- **影響有限**:那本來就只是提醒、不擋。整支閘的其他 git 呼叫在那種環境下也沿用繼承的變數,不是帳本區獨有。
- **掃描的缺口**:我拿測試裡的正規式比對 `_push_rev(root, "HEAD")` 與 `_codeloop_no_remote(root)`,兩個都不命中。帳本區新寫一處經這類函式問 git,測試不會紅。
- **歸因:有證據的原有漏查**。同一個實跑案例(目標刪掉分段後跑 `code-loop check --diff <起點>..HEAD --repo <目標>`):
  - 不帶 `GIT_DIR`:修前、修後都有提醒。
  - 帶別的儲存庫的 `GIT_DIR`:修前、修後都沒有提醒。
  - 掃描缺口是測試新寫法的限制,不是產品行為。

## 核對三問

**① 原問題修好的行為證據**(真的經過 `git commit` 掛鉤,`GIT_WORK_TREE` 由 git 改寫成 `.`):

| 提交方式 | 修前 | 修後 |
|---|---|---|
| 從專案根提交 | 0 | 2 |
| 從子資料夾提交 | 0 | 2 |
| 帶路徑提交 | 0 | 2 |

**② 正常、錯誤與相鄰路徑**

- **別人的掛鉤讀沒有 `.git` 的資料夾**:一般 clone、附加工作樹、`--git-dir=.git --work-tree=.` 三種,修前修後都讀到目標自己的帳,離開碼 0。
- **別人的掛鉤讀另一個少了分段的儲存庫**:三種都是修前 2、修後 2。
- **測試**:`-k t_lsplit` 265 過 0 失敗,涵蓋 init 與三個 ledger 子指令。
- **`test_autonomous_loop.py` 拿掉建儲存庫那一步**
  - 在臨時複本的附加工作樹裡帶它的 `GIT_DIR` 跑整支(196 支,跳過 1,全過)。跑完主目錄 `config`、全部 ref、`HEAD` 都沒變。
  - 「帳讀不到要報錯」仍成立,因為靠的是不認得的 `FORMAT`,不需要 git 儲存庫。
  - 另外重現了修前的壞法:帶附加工作樹的 `GIT_DIR` 跑 `git init` 別的資料夾,主設定 `bare = false` 變成 `true`。
- **推送掛鉤跑的其他測試**:`test_lumos.py` 入口先清掉 `GIT_DIR` 等變數。`test_autonomous_loop.py` 就是上面整支實跑那一次。

**③ 新發現案例的修前修後**:見 F1、F2,兩條修前修後結果相同。

## 三類逐項

- **①提示注入**:已看。
  - 分段檔名要過格式比對,印出前清控制字元。
  - `FORMAT` 的異常內容不回顯。
  - 竄改清單的路徑清過才印,拿回指令有加引號。
  - `ledger cat` 原樣印帳內容,跟以前直接讀舊帳檔是同一個面。
- **②讀寫與執行越界**:已看。
  - 分段資料夾、`FORMAT`、分段檔遇到捷徑都擋。`ledger cat` 的舊帳不跟捷徑。
  - 外部腳本執行的是本 repo 自己的 `scripts/lumos`。
  - 對新增的帳本資料、重放判定與重讀判定做機械掃描,沒命中密鑰、信箱或注入字樣。
- **③非刻意繞過**:見 F1、F2。
- **併發類檢核題**:依派工詞視為誤報。

## 圖譜固定席筆記

判斷依據是鏡頭清單,加上用 `grep` 抽出的部分合約行與責任行,沒有逐篇讀全文。結論「不會破壞」指就我讀到的改動而言。

- `Issues/code-loop守衛main-direct盲區`:不破壞,掛鉤只多一個轉印樣式。
- `Systems/autonomous-iteration-loop`:不破壞,讀帳改走 `ledger cat`,讀不到會丟錯。
- `Systems/bound-tests-gate`:不破壞,合約測試執行邏輯沒動。
- `Systems/審查帳離線統計`:不破壞,腳本改讀合併後的內容。
- `Systems/lumos-cli-read`:不破壞,搜尋與合約列舉沒動。
- `Systems/guard-kill`:不破壞,只換帳的寫入落點。
- `Systems/pitfalls-code-loop`:不破壞,F2 只影響提醒。
- `Systems/loop-convergence-recording`:不破壞,記帳仍走讀回自驗。
- `Systems/cross-family-audit`:不破壞,第二判者記錄只換落點。
- `Systems/測試假綠形態`:不破壞,新測試有先證明現場成立的對照。
- `Systems/design-loop`:不破壞,處置閘多一道帳壞先擋。
- `Systems/lumos-cli-lifecycle`:不破壞,re-inject 沒動。
- `Systems/授權與歸屬`:不破壞,檔頭與安裝白名單沒動。
- `Systems/reversibility-governance-ledger`:不破壞,讀寫改走分段帳,節點已同步。
- `Systems/測試執行器`:不破壞,執行入口沒動。
- `Systems/risk-tiered-review`:不破壞,分級規則沒動。
- `Systems/arch-alignment-lens`:不破壞,只新增測試。
- `Systems/test-quality-handbook`:不破壞,手冊試行沒動。
- `Systems/anchor-integrity`:不破壞,只更新指紋基準。
- `Systems/cochange-guard`:不破壞,排除名單加分段資料夾。
- `Systems/lumos-refcheck`:不破壞,指涉核對沒動。
- `Systems/check-r-guard`:不破壞,解析沒動。
- `Systems/節點範圍與索引守衛`:不破壞,抽取邏輯沒動。
- `Systems/check-t-sentinel`:不破壞,沒動到。
- `Systems/lumos-deinit`:不破壞,移除清單沒動。
- `Systems/doctor-irreversible-hint`:不破壞,掃描樣式沒動。
- `Projects/推送前一次列出全部擋下原因_計劃`:不破壞,帳壞提早擋是節點已寫明的例外。
- `Systems/canary-audit`:不破壞,寫入後讀回的合約保留。
- `Systems/slim-get-一行安裝`:不破壞,`.ps1` 沒動。
- `Systems/slim-install-安裝器`:不破壞,安裝器沒動。
- `Systems/slim-uninstall-一行卸載`:不破壞,卸載器沒動。
- `Projects/回頭重讀指紋不因主線前進失效_計劃`:不破壞,指紋算法沒動。
- `Projects/派工鏡頭可指定目標repo_計劃`:不破壞,`_lens_git` 只加選填參數。
- `Projects/逃逸自動記_計劃`:不破壞,逃逸寫入只換落點。
- `Projects/規格閘不把不做節的詞算進風險_計劃`:不破壞,判門沒動。
- `Projects/審查收斂規則_計劃`:不破壞,殘留比對改讀合併後的治理帳。
- `Projects/前端知識與風險詞_計劃`:不破壞,詞表沒動。
- `Projects/雙向門放行_計劃`:不破壞,門判定沒動。
- `Projects/末輪修補複看_計劃`:不破壞,修補複看邏輯沒動。
- `Projects/規格落成可驗收條件_計劃`:不破壞,條款抽取沒動。
- `Projects/撤掉不做清單不算風險_計劃`:不破壞,掃描範圍沒動。
- `Projects/推播附一句重點_計劃`:不破壞,推播內容沒動。
- `Projects/引用座標依實際換行_計劃`:不破壞,切行規則沿用。
- `Projects/異常派工單回報輸入錯誤_計劃`:不破壞,派工單解析沒動。
- `Systems/core-invariant-baseline`:不破壞,該功能尚未實作。
- `Systems/judge-severity-gate`:不破壞,嚴重度對帳只換帳的讀法。
- `Projects/公開精簡版_實作計畫`:不破壞,精簡版沒動。
- `Projects/帳本拆成分段檔_計劃`:本改動的計劃本身,F1 是它沒講到的一個邊角。
- `Projects/code側刪除傳播守衛_實作計畫`:不破壞,刪除守衛沒動。
- `Projects/CSharp誠實層_沒檢查要講_計劃`:不破壞,轉印樣式只是加寬。
- `Projects/卷證壓縮存放與凍結排除卷證_計劃`:不破壞,只改讀帳指令寫法。
- `Systems/規格閘`:不破壞,推送檢查多一道帳壞先擋。
- `Systems/分段帳`:不破壞,但 PITFALL 的「不適用」缺 F1 的情況。
- `Projects/test-layers軟提醒_實作計畫`:不破壞,軟提醒沒動。

## 讀了什麼

- **逐行讀過**:凍結 patch 的新增行,含主程式、外部腳本、掛鉤、測試、圖譜筆記、手冊與架構文件。
- **只做機械掃描、沒逐行讀**:四本舊帳的新增行、分段檔、`FORMAT`、`.gitattributes`、兩份重放判定、重讀判定。
- **沒讀**:完整 patch 的刪除行與上下文行(修補差異裡程式與測試的部分有完整讀)。
- **現場**:本 repo 只讀沒改;我的臨時目錄已刪。

自報模型 ID:`claude-sonnet-5-6`
