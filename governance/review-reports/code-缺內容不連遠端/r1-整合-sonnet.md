severity: major

### 1. 缺物件訊息叫人拿掉部分複製的記號,照做之後 Lumos 再也看不出缺內容

severity: major

blocking: 是

引句:「本機沒有的舊版內容讀不到就算沒查成,不自動補抓」

依據: repro: 本機部分複製加一條遠端已刪掉的分支,照訊息打指令(腳本節錄與輸出如下)
```
# 來源專案有 main 與 side;部分複製(遠端是本機路徑)後,來源刪掉 side 分支
git fetch --refetch --no-filter origin
== 側支提交的內容補得到嗎
缺
== 補齊後 lumos
lumos impact --diff main..<side>   rc=1,印「沒查成:[缺物件]」,並印:
  補齊之後還看到這段,是在找一個遠端也沒有的版本;拿掉部分複製的記號就好:git config --unset remote.origin.promisor;git config --unset remote.origin.partialclonefilter;git config --unset extensions.partialclone
== 照訊息拿掉記號
lumos impact --diff main..<side>   rc=0,缺物件行數 0
lumos note-shape --diff main..<side>   rc=0 「筆記形狀擋:git 算不出這次的改動,跳過(fail-open)」
(同樣提交的完整複本:note-shape rc=0,沒有任何輸出)
git gc
fatal: unable to read 9247eaab43a43e6cf77be10c0ca2b76f3e7ab146
fatal: failed to run repack
git for-each-ref → 還留著 refs/remotes/origin/side
```

- **位置**: `scripts/lumos` 的 `_git_missing_report`,約第 122735 行。
- **觸發**: 合併後在遠端刪掉的分支,本機追蹤分支還在,`--refetch` 只抓遠端現有的分支,所以那幾份補不回來。使用者看到訊息,就照下一句做。
- **後果一**: 拿掉記號後,git 不再嘗試補抓,事件記錄裡沒有東西可認。「沒查成:[缺物件]」從此不會出現,`note-shape` 這道閘讀不到內容卻回 0。這違反必守條件①。
- **後果二**: git 把缺的物件當成專案損壞,`git gc` 直接失敗。使用者看不懂 git,也不會知道要把三個設定加回去。
- **建議**: 拿掉「unset」那一句。改成講「遠端上找不到這個版本,重新做一份完整複製」。

### 2. 別處的舊句與新公開文字跟改後的行為對不上

severity: minor

blocking: 否

引句:「lumos 的指令讀到時只從本機補取、補不到就擋」

依據: file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:56`

這次把「讀到時連網補抓」改掉了,下面幾處沒跟著改:

- `Systems/測試執行器.md:56` 的 `[不選:]` 寫著「設 GIT_NO_LAZY_FETCH 讓臨時連網直接失敗(工具自己補取審查證據也靠它)」。工具補取證據現在不靠臨時連網,這個否決理由已不成立。
- `Projects/審查證據不隨工作區取出_計劃.md:227` 寫著「部分複製的版本庫補取時 git 會向原本的遠端抓檔」。現在不會了。
- `scripts/lumos:87303` 給人看的原因仍是「partial clone 讀舊版本會去網路抓,不讀」。`scripts/lumos:18429` 一帶的註解同樣寫「讀分岔點那一版會自動連遠端」。
- `Issues/體檢在部分複製裡逐篇連網抓舊筆記.md` 的摘要 PITFALL 行沒標作廢,`[repro:]` 照做已經重現不出連網。只有正文加了一節,但查詢先看到的是摘要。
- `docs/指令參考.md` 與 `docs/command-reference.md` 無條件寫「讀不到時它會印沒查成、不回成功」。筆記的 FACT 行自己寫了 git 2.22 以前看不出缺,公開文件沒提。

### 3. 流程檔新加的補抓步驟,筆記綁的測試沒有守到

severity: minor

blocking: 否

引句:「沒加會看到測試紅、訊息是缺物件] [test:t_evslim_ci_shards_fetch]」

依據: repro: 在複本把 `.github/workflows/ci.yml` 整個「補上全套測試會讀的舊版內容」步驟刪掉,再跑那支測試
```
$ git diff --stat
 .github/workflows/ci.yml | 20 --------------------
$ python3.14 scripts/test_lumos.py -k t_evslim_ci_shards_fetch
8 passed, 0 failed
```

- **現況**: `Systems/審查證據補取.md` 新增的 WHY「雲端跑全套的機器在開頭一次補齊」綁的是這支測試。它只驗稀疏取檔的規則,位置在 `scripts/lumos_tests/test_evidence_slim.py:1153`。
- **影響**: 步驟被刪或改壞時,本機與推送前都不會紅,要到雲端全套才會發現。
- **附帶**: 同一步最後印的「補了 N 份」是清單上要的份數,裡面含本機本來就有的,不是實際下載的份數。遠端給不出某一份時 fetch 會失敗、步驟變紅,這點看得出來。

### 4. 補齊指令沒講在哪個專案跑

severity: minor

blocking: 否

引句:「**先確認你信任這個專案、遠端網址是你認得的**，再自己補齊一次」

依據: file: `scripts/lumos:122733`

- **現況**: `_git_missing_report` 上面列出最多三個「專案 <路徑>,遠端 <名>」,下面只給一句不帶 `-C <路徑>` 的 `git fetch`,遠端名也只取第一個。
- **壞法**: 用 `--repo` 或 `--vault` 指到別的專案時,照著打會在目前目錄執行,補到錯的專案,或回「不是 git 專案」。缺的專案有兩個以上時,只補得到第一個。
- 這條是讀程式得出的,沒有另外跑實驗。

### 圖譜固定席與 pitfalls 清單逐條判定

- **lumos-cli-lifecycle(re-inject 只動標記之間)**: 不影響,這份差異沒動注入那段。
- **guard-kill(離開碼優先序、`--json` 一行 JSON)**: 缺物件時出口會把離開碼改掉,說明走 stderr,stdout 的 JSON 不受影響。完整複製的行為不變。沒有另跑它的綁定測試。
- **lumos-cli-read(search 預設排除作廢筆記)**: 不影響,沒動搜尋。
- **審查證據補取**: 行為有變(只從本機補),該篇已寫新 WHY;問題見第 2、3 條。
- **graph-sync-coverage、回合結束寫法檢查**: 鉤子只多了「沒查成」提示,仍然不擋,跟必守條件④一致。
- **測試執行器**: 舊句過期,見第 2 條。
- **pitfalls-code-loop 與只列名的其餘節點**: 我的鏡頭沒看到這份差異改到它們宣稱的行為,沒有逐篇全文讀。
- **pitfalls 清單**: 列的是 ruff 在新測試檔的寫法告警,跟筆記和文件同步無關。派工詞說新增告警已查乾淨,我沒有重查。
- **殘留問答**: 固定席說算不出來。我翻了差異裡的帳本新增行,只有 bound-tests、drift-check、anchor、anchor-approve 幾類,沒有 residual-ask,`residual-index.json` 也沒改。
- **公開文字是否寫出攻擊佈置方法**: 在筆記、說明文件與流程檔註解裡沒看到,只有「遠端設定可以是別人寫的指令」這類概括說法。

我自己的臨時複本與實驗資料夾(`/tmp/lumos-seat-work/code-缺內容不連遠端/整合-sonnet/r`)已刪除。被審的工作目錄我沒有改動。
