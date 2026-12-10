severity: major

本輪我用 ast-grep 0.51.2 在自造規則包上實跑,規則形狀照計劃寫的:`kind: invocation_expression`,呼叫頭綁 meta 變數,`constraints` 加 `AHEAD` 正則。臨時目錄已按指定的字面指令刪掉。

**驗收結論**
- 斷言收法換形狀:`var ex = Assert.Throws<…>(…)`、`Assert.All` 的 lambda 內層、`NUnit.Framework.Assert.That`、`Assert.Equal<int>` 都收得到。字串與註解裡的假呼叫不收。`Is.EqualTo(3)` 不收。
- 約束式移出:本計劃已無殘留依賴。`tg-constraint` 已不在規則表,`NU_EQ` 與約束式訊息位置都已拿掉,S5 列與 `_TG_LIMITS` 都已改成「不判」。
- 回退:`no_baseline` 不退的理由與主線讀者對得上。`scripts/lumos` 的 `_lint_new_guard_new`(約 47785 行)直接讀 `g["no_baseline"]`,`_cl_say_lint_ok` 與 `_cl_say_lint_guard_notes` 讀 `get("no_baseline")`。`t_lint_new_test_guard_failure_blocks` 確有 4 處替換 `_tg_analyze` 加 1 處直接呼叫。
- 計劃引用的 `_choice_sample_marks(samples_dir, ext)` 在 csharp-l2b 的 cdd0f361d 確實存在,標記正則 `[\w -]+?` 認得 `tg-call`。

1. 多行寫法的 FluentAssertions 斷言收不到,期望值被改會靜默漏報
severity: major
blocking: 是 — 照〈範圍 2〉「錨點照原型原樣」實作,最常見的 FluentAssertions 排版會漏掉期望值竄改,而〈範圍 3〉明列這類 API 會比。
引句:「清單是 `scripts/lumos` 的一個具名常數(例如 `_TG_CS_CALL_HEADS`,名字照實作定),內容是原型 `AHEAD` 的斷言頭樣式加範圍 4 跳過呼叫頭那條正則」
重現:樣本 `result.Should()⏎    .Be(1);`。呼叫頭文字是 `result.Should()⏎    .Be`,`AHEAD` 的 `\.Should\(\)\.\w+` 要求 `)` 後緊接 `.`,比不中。
- 實跑只回了 `result.Should()` 那一筆(第二個備選 `\.Should\w*(<[^()]*>)?$` 比中它的頭),`Be(1)` 那層沒回來。
- 回來的呼叫引數清單是空的,而〈範圍 3〉規定 FluentAssertions 期望值是 `x.Should().Xxx(y)` 的第一個引數,所以 `Be(1)` 改成 `Be(2)` 不報。
- 這一句仍算一句斷言,「沒有斷言」也不會誤報,所以漏報沒有任何徵兆。單行的 `result.Should().Be(1)` 正常。
- 原型也有這個缺口,但計劃拿它的準度數字當依據,抓不到清單也沒列這一項。⚠ 交編排者確認原型語料(工作三十六)有沒有量過多行排版。

2. 「長流暢串裡的非斷言呼叫不收」不成立,輸出仍可對串長平方
severity: minor
blocking: 否 — 輸出上限、記憶體看門與時限都已把它歸成 `cs-scan-timeout`、只報不擋,結果是慢和漏看,不會做出壞系統。
引句:「長流暢串裡的非斷言呼叫不收(第二輪擔心的 `a.B().C().D()…` 平方輸出不再成立,r2 資源席實測全收時 63KB 的串輸出 299MB)」
重現:正則比的是整串的呼叫頭文字,鏈的前綴比中,後面每一節都跟著比中。
- `AssertX.Go()` 後接 3000 個 `.B()`:檔案約 12KB,輸出 129MB,ast-grep 常駐記憶體約 148MB。〈範圍 2〉只承認 FluentAssertions 的 `.And.`。
- `x.Should().Be(1)` 後接 2000 個 `.Foo()`:檔案 12KB,輸出約 86MB。
- 純非斷言的 20000 節鏈(80KB)無輸出,但單檔掃描約 1.6 秒,時間也對串長平方。
- 〈範圍 2〉的 `A_INV` 第一個備選 `^([\w.]+\.)?\w*Assert\w*\.\w+` 沒有結尾錨點,任何以含 `Assert` 的識別字開頭的鏈、或中途出現 `.Should().`、`.Received().` 的鏈都中。
- 後果是整批輸出超過 `_LINT_SARIF_MAX_BYTES`(64MB)時,整批作廢、退回逐檔重掃。這點計劃已寫成「常態」,但 S24 的長呼叫串樣本若用純 `a.B().C()` 就測不到這條路。

3. Python 端巢狀扣除沒定演算法,C# 也沒有每支方法的斷言數上限
severity: minor
blocking: 否 — 超時走「後處理超過總截止就記沒跑完」的既有路徑,不會靜默放行。
引句:「收回來的斷言呼叫裡,位元組範圍落在另一筆斷言呼叫之內的扣掉不另算(照原型 `as` 的 `not inside` 條件)」
- 照字面做成兩兩比對,單一方法 20000 句斷言實測 17 秒。`_TG_MAX_BYTES` 是 5MB,理論上可到十萬句。
- 主線 Kotlin 路徑有 `_TG_MAX_STMTS = 2000`(約 57583 行),C# 路徑在快照裡一次都沒出現。
- 外框類例外又讓「一句包住另一句」的判斷多了一道分支,更容易寫成平方。

4. `global::` 前綴與「錨點照原型原樣」互相矛盾
severity: minor
blocking: 否 — S3 的自檢測試會在實作時紅,但實作者得自己裁寫法。
引句:「錨點照原型原樣(原型就是拿 `AHEAD` 當 ast-grep `regex` 用);前面另容 `global::` 與命名空間前綴」
- 實跑:原樣的 `AHEAD` 讓 `global::Xunit.Assert.Equal(1, 2)` 整句不被收。第一個備選的 `[\w.]+\.` 認得命名空間,但不認 `::`。
- 計劃沒給最終正則。跳過呼叫頭那條 `SKIPCALL` 同樣是 `^([\w.]+\.)?…$` 的形狀,同樣收不到 `global::`。

5. 放行率的撤除機制在典型單人、AI 操作的場景下很可能永遠不會觸發
severity: minor
blocking: 否 — 只會多一直延期,不會誤撤;REVISIT 有掛。
引句:「**最小樣本(逐規則):** 那一條規則去重後擋下至少 20 個指紋、而且來自至少 2 個專案,才判那一條」
- 逐規則 20 個指紋加 2 個專案的門檻,對 `tq/not-run`、`tq/skip-added` 幾乎湊不到:預期值表自己寫「沒被執行 20/20 但有效樣本只有 2」。
- 整段撤回要求三條同時達標,實際等於不可達。延期沒有終止條件,REVISIT 會一直往後延 12 週。
- 分子只算人確認過的放行。主線 `_lint_waivers_add` 在非互動時 `origin` 是 `ai`、`acked` 是 `False`,AI 單人操作下大多數放行是這種,分子被壓低,八成門檻更難到。
- 事件被 `_gate_event_fit` 截到 4096 位元組時,被截的指紋進分母、進不了分子。大量誤報的規則常常正好是一次推送候選數很多的規則,比值被系統性壓低。
- 「截掉的筆數 = 該規則放行後候選筆數減清單長度」寫的是整份清單長度,應是該規則在清單裡的筆數。
- 三條擋下規則同時達標時,整段撤回同時拿掉七類提醒與 `.cs` 沒檢查到的回報,計劃沒說明為什麼這比「三條都降成提醒」好。

已讀,無 finding 的段落
- 暫存與殘骸:改用主線既有的 `_isolated_worktree_sweep(repo, prefix)` 後,不依賴專案底下有沒有 `.lumos`。同前綴、修改時間超過一天才收,兩次推送同時跑不會互相誤刪(各自的暫存夾是隨機名)。
- 該函式的 `d.is_dir()` 會跟符號連結,也沒檢查檔案擁有者,比舊稿「只刪自己的、真目錄不跟符號連結」鬆。`shutil.rmtree` 本身拒絕符號連結,單人模型下不構成問題。
- 新舊兩版交錯的鍵、單檔上限、收尾政策兩個暫存目錄一致,都核對過。
- 事件 kind 改名 `blocked`、`noted`:主線沒有既有的 `lint-new` 擋下事件,「block 時只有 C# 的 `blocked` 一筆」成立。

這輪折入碰到的風險類
- 金流、對外送出、不可逆:無。理由是比對與掃描只讀版控內容、寫系統暫存夾與治理帳,放行檔是人決定才寫。
- 守衛面:有影響,對應 finding 1 與 5。

最嚴重 severity:major,blocking 共 1 條(第 1 條)。
