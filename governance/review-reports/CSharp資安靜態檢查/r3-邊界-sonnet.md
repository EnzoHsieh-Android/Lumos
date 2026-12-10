severity: minor

邊界席 r3 結論:11 條規則的變形寫法和共用自檢的極端輸入我都實跑過,沒有 major 以上的問題。以下 2 條都是 minor。

**環境與範圍**
- 環境:ast-grep 0.51.2,在 r2 補丁和範圍 7 原型的臨時複本上跑。
- 規則實跑:SGC-6 到 SGC-18 的變形寫法逐一掃過。涵蓋最小 API 與控制器、top-level statements、鏈式與換行、方法群組、插值與逐字字串、`#if`、`this.`/`!.`/`?.` 前綴、多個 `app` 變數、擴充方法。
- 自檢實跑:規則檔是 FIFO、同 id 重複、同 id 放進兩級。

**對照結果**
- SGC-8 對 `ServerCertificateCustomValidationCallback` 的 `=> true` 與換行寫法有命中,SGC-8 規則檔頭列的漏也如實。
- SGC-10 的「最外層才中」和 `.Build()` 鏈尾的行為都符合補丁。
- 其餘 SGC-6、7、11、12、14、15、18 的漏與誤報形狀,規則檔頭或 r1 收貨說明都已寫明。
- SGC-13 會誤中設定鍵名,計劃已列為已知誤報。
- 自檢輸入邊界:系統提示的 25 種情況與型錄、技能文件是目錄、壞連結的處理我讀了原型 diff,沒有再發現問題。

**Finding 1**
severity: minor
blocking: 否。具名管道不會被提交進 git,只在人為本機造出來時發生,實作者照字面做出的系統只在這個罕見輸入上卡住。
- 位置:範圍 7 改法二(規則檔讀不了)。
- 問題:規則檔那一路只接 `OSError` 與 `UnicodeDecodeError`,沒有像改法一那樣先 `os.stat` 判斷「不是一般檔」。設計審第二輪才為型錄檔、技能文件補上具名管道防護,規則檔漏掉了。
- 實跑:在 r2 原型複本的 `rules-unwired/` 放一個 `mkfifo cs-zz-fifo.yml`,跑 `--alert-pack` 整包自檢,15 秒逾時仍沒結束,沒有一行問題,也沒有結束碼 1。沒有 FIFO 時同一指令 rc=0。
- 影響:改法二寫的「讀不了回一行問題、不噴 traceback、結束碼 1」在這一種輸入上不成立。自檢會卡住,連 traceback 都沒有。
- 建議:`_load_rule_dirs` 的逐檔讀取前加同一套 `S_ISREG` 判斷,或在 S19 加規則檔為 FIFO 的一例。
- file: `configs/ast-grep/kotlin-android/check.py` 的 `_load_rule_dirs`(套上 `evidence/r2fold/範圍7原型_r2_check.py.diff.txt` 後,逐檔 `f.read_text` 前沒有 `stat`)
引句:「就往清單加一筆、跳過那支檔、繼續讀其他檔」

**Finding 2**
severity: minor
blocking: 否。這是規則檔頭與型錄「已知漏與誤報」欄的文字不全,規則本身不受影響。
- 位置:附錄 B 與規則檔頭的「已知漏與誤報」欄(SGC-17、SGC-8)。
- SGC-17(誤報):`app.UseSecurityPipeline(); app.UseAuthorization();` 被命中,因為認證被包在擴充方法裡,規則只認字面的 `UseAuthentication()`。檔頭只寫鏈式、不比對變數、條件式註冊,沒寫「認證註冊拆到擴充方法」。這是邊界席題目點名的形狀。實跑:該寫法第 3 行命中。
- SGC-17(誤報):`UseAuthorization()` 寫在擴充方法本體裡(`app.UseAuthorization();` 前面沒有 `UseAuthentication`)也命中。同樣是拆擴充方法的形狀。
- SGC-8(漏):`ServerCertificateCustomValidationCallback += (m,c,ch,e) => true;` 0 命中,因為規則要求名稱後緊接 `=`。檔頭已漏列 `+=` 這種事件累加寫法。實跑:該寫法 0 命中。
- 建議:這兩處補進檔頭與型錄;升級前補 `known-miss-` 樣本,與附錄 G 第三道一致。
引句:「SGC-17 鏈式寫法不中」

**實務隱患(逐類)**
- 守衛面(規則靜默漏報):上面兩條加上計劃自己列出的漏,都是「0 命中卻不代表沒有這種錯法」。計劃已明寫停放級零命中不等於安全,這一類無新增。
- 資源釋放與逾時:自檢對 `--inspect entity` 的呼叫有 `SCAN_TIMEOUT`,但規則檔 FIFO 的 `read_text` 沒有,見 Finding 1。
- 回滾路徑:〈回退〉各步與範圍 7 原型函式互相對得上,無衝突。
- 效能:原型自檢 0.39 到 0.42 秒,無新增隱患。
- 併發:不在範圍(單人、AI 依序操作)。

**計劃牽連的節點**
- `bound-tests-gate`、`guard-kill`、`design-loop`、`lumos-cli-lifecycle`、`slim-install-安裝器` 的 ★INVARIANT★ 都不受影響。這份計劃只加規則檔、樣本、文件,以及 `check.py` 共用自檢的選填參數,不碰這些合約的程式或錨檔。
- 計劃要改 `scripts/test_lumos.py`,但〈範圍〉開頭已寫明要走 `anchor approve`,所以對 `governance/anchor-baseline.json` 沒有破壞。

**總結:最嚴重為 minor,blocking 共 0 條。**

臨時目錄 `/tmp/lumos-seat-work/CSharp資安靜態檢查/邊界-sonnet` 已刪。
