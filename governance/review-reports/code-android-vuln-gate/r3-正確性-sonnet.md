severity: major

### F1 合成一份只問一次後,工具輸出超過 32 MB 就整批讀不懂,每一份有洞的鎖定檔本機都放行
severity: major
blocking: 是
引句:「got, why = _gl_ask(run, exe, want)」
file: `scripts/lumos:76887`
依據: repro: `python3.14 osv/r.py`(真的 osv-scanner 2.5.1、本機已快取的 Maven 資料庫、拿掉下載旗標;分別載入修前與修後的 `_gl_*` 函式)
```
輸入:四份鎖定檔,各 8 個舊版 tomcat-embed-core,共 32 個版本
call 1 rc 1 bytes 58401600 limit 33554432
call 2 rc 1 bytes 29133191 limit 33554432
call 3 rc 1 bytes 29268535 limit 33554432
before files with hits ['a/gradle.lockfile','b/gradle.lockfile','c/gradle.lockfile','e/gradle.lockfile'] checked 4 undecided 0
call 1 rc 1 bytes 58400976 limit 33554432
after files with hits [] checked 0 undecided 4 ['osv-scanner 的輸出讀不懂', ...]
```
1. `_dn_read` 最多讀 `_DN_READ_MAX`(32 MB),超過就截掉,JSON 解析失敗,`got` 變成空的。
2. 修前第一次問也超限,但對半分開後兩半各約 29 MB,四份都擋下。修後沒有任何退路。
3. 本機結果是「沒查到」並放行(離開碼 3)。雲端是紅的,但一則公告編號都沒印,使用者不知道要升哪個套件,沒查到也不能逐筆放行。
4. 觸發量:實測每筆漏洞紀錄約 12 到 18 KB,全部鎖定檔的不重複漏洞紀錄合計約 1900 筆以上就超限。五個舊套件是 200 筆、3.5 MB。舊的多模組大專案才碰得到。
5. 現有測試抓不到:假工具的每筆紀錄很小。

歸因:有證據的修復回歸

### F2 一份鎖定檔裡有超過 64 KB 的版本字串,合成後整批失敗,別份的洞也不擋
severity: minor
blocking: 否
引句:「專案自己的檔不交給工具,所以沒有哪一份能讓整批沒結果」
file: `scripts/lumos:76886`
依據: repro: `python3.14 osv/r.py` 的 long line 段
```
輸入:app 有 log4j 2.14.1;odd 是 a.b:c:<70000 個 1>=releaseRuntimeClasspath
before files with hits ['app/gradle.lockfile'] checked 1 undecided 1
call 1 rc 127  ... osv-all.lockfile: failed to read: bufio.Scanner: token too lon
after files with hits [] checked 0 undecided 2
```
1. `_GL_LINE_RE` 對版本長度沒有限制,這一行算「讀得懂」,原樣寫進合成檔。
2. 工具整批失敗,修前只有 odd 那份沒查到。
3. 正常的 Gradle 不會寫出這種行,所以列次要。但筆記那句「沒有哪一份能讓整批沒結果」跟實測不符。

歸因:有證據的修復回歸

### F3 有洞套件那一行只有工具讀得懂時,修前本機擋下,修後放行
severity: minor
blocking: 否
引句:「want = {k for pkgs, _o, _b in read.values() for k in pkgs}」
file: `scripts/lumos:76886`
依據: repro: `python3.14 osv/v.py`(跟 F1 同一套跑法)
```
LINE 'org.apache.logging.log4j:log4j-core:2.14.1=releaseRuntimeClasspath # keep'
before files with hits ['app/gradle.lockfile'] undecided 1
after  files with hits [] undecided 1
LINE '...:2.14.1=releaseRuntimeClasspath, debugRuntimeClasspath'
before files with hits ['app/gradle.lockfile']
after  files with hits []
```
1. 這兩種行我們的正規式讀不懂,工具讀得懂。
2. 修前工具直接讀原檔,認得出漏洞;`pkgs.get(..., True)` 把不認得的當成隨 App 出去,所以擋(離開碼 1)。
3. 修後這個套件不會送去查,本機是離開碼 3 放行。畫面仍講「第 1 行讀不懂」,雲端紅。
4. 只有手改或合併弄壞的檔會長這樣。

歸因:有證據的修復回歸

### F4 閘沒開、核對那一步寫在別支雲端檔時,初始化仍不講雲端會紅
severity: minor
blocking: 否
引句:「steps = ["核對鎖定檔"] * (on or not (cx.root / CI_FILE).is_file() or "verifyDependencyLocks" in cx.read(CI_FILE)) + ["套件漏洞"] * on」
file: `scripts/new_project.py:229`
依據: repro: `python3.14 osv/w.py`(直接呼叫修後的 `_write_locking`,閘設為沒開)
```
輸入:ci.yml 沒有核對步驟;build.yml 有 ./gradlew verifyDependencyLocks
▶ 還差三步,沒做完之前套件漏洞那道查不了(套件漏洞那道現在沒開)(專案根):
```
1. 這裡只看 `CI_FILE`,同檔的 `_ci_lack` 看的是 `ci_texts`(所有雲端檔)。
2. `build.yml` 那一步照樣會紅,訊息沒講。
3. 另一個組合(閘開著、自己的 `ci.yml` 沒有核對步驟)仍說「核對鎖定檔」會紅。這是修前就有的行為。

歸因:有證據的原有漏查(症狀②在這個組合沒修到)

### F5 ⚠ 專案自己先有同名工作時,雲端核對改跑專案那支,由大聲失敗變成可能照綠
severity: minor
blocking: 否
引句:「if (!p.tasks.names.contains('verifyDependencyLocks')) p.tasks.register('verifyDependencyLocks')」
file: `configs/new-project/kotlin/dependency-locking.gradle:18`
依據: file: `configs/new-project/kotlin/dependency-locking.gradle:18`(只讀程式,不准跑 Gradle,**未能重現**)
1. 單模組 JVM 專案在 apply 這支檔之前已有自己的 `verifyDependencyLocks`(做別的事)。
2. 修前建置失敗,看得到衝突。修後靜默不登記,雲端叫到專案那支,鎖定檔過期沒人核對,也沒有任何提示。
3. 子模組在 apply 之後才登記同名工作的情況,照舊整個建置失敗,所以症狀③的「專案先有同名工作」只修到一半。
4. 本次加的測試只比對範本裡的字串,證明不了建置行為。需要編排者用 Gradle 代跑:接兩次、根專案先有同名、子模組有同名三種。

歸因:未判定

## 五項修補核對
| 症狀 | 結果 |
|---|---|
| ① 中間那份有洞被放過 | 二十份的案例修好了,`t_vuln_gradle_one_bad_file` 5 過 0 失敗。大輸出與超長行會整批沒結果(F1、F2) |
| ② 閘沒開沒講核對會紅 | 預設雲端檔的情形修好了,別支雲端檔沒有(F4) |
| ③ 接兩次建置失敗 | 只讀程式,接兩次看起來成立,沒實跑(F5) |
| ④ 全形空白、控制碼 | `t_newproj_kotlin_locking` 20 過、`t_vuln_folder_name_cannot_speak` 4 過。全形空白資料夾在提示裡印成 `我的\u3000App/`,只影響顯示 |
| ⑤ 舊版 lumos 的誤報 | 有行為測試且通過 |

## 合成一份的其他查核(實跑,沒發現問題)
- 套件名大小寫不同、同名多版本、`01.0` 與 `1.0`、`v1.0`、`+build`、`${x}`、版本含 NUL 或 ESC:工具原樣回報,跟讀到的鍵對得起來。
- 工具少列時,只有用到那個套件的份算沒查到。工具多列的套件現在不看,只有上面 F3 那類行會受影響。
- 放行清單與點名檔案的邏輯沒改,仍由 `add` 收集。
- 每次呼叫仍帶離線比對與空設定檔,送出去的只有下載資料庫的請求。
- 沒看到夾帶無關改動。

## 清單與證據包判定
- 誤報: E849b47a95498 理由:`kotlin-hints.yml:29` 的 `open` 包在 `with` 裡。
- 誤報: Ef0676b7270bf 理由:`_dn_read` 的 `open` 用 `with`。
- manifest 四條非 lint:
  - `kotlin-hints.yml:29`(資源):誤報,同上。
  - `scripts/lumos:76653`(併發):誤報,本 repo 併發類判範圍外。
  - `scripts/lumos:76662`(資源)與 `scripts/lumos:76897`(資源):誤報。清單行號是舊版的,本次改動已把 `open(conf,"w").close()` 換成 `_write_lf`。
- 固定席節點:
  - 套件漏洞閘:受 F1 到 F3 影響。新增的 PITFALL 講「一份讓它失敗就整批沒結果」,合成一份後仍有 F2 這條路。
  - bound-tests-gate、guard-kill、lumos-cli-read 的合約:這次沒動 `code-loop check`、`guard kill`、`search` 的程式,不影響。
  - 回合結束寫法檢查、kotlin規則包、pitfalls-code-loop、code-loop 守衛事故:本輪改動沒碰那些檔,不影響。
- 角色鏡頭:be-api-compat,帳本欄位 `lock_checked`、`lock_red`、`lock_undecided` 名稱與意義沒變。be-authz,這次沒有端點。
- 資料五問:合成檔與空設定檔寫在本次的暫存區,每次重寫,沒有新舊互讀、時間或刪除使用者資料的問題。

## 未驗範圍
- 沒跑任何 Gradle 或 dotnet,也沒跑整套測試。
- 沒有端到端跑 `lumos vuln-scan` 接真工具,F1 到 F3 是直接呼叫函式驗的。
- 資安面沒有另外深查。

自己的臨時目錄 `/tmp/lumos-seat-work/code-android-vuln-gate/正確性-sonnet` 已照指定指令刪除。

最高等級:major
