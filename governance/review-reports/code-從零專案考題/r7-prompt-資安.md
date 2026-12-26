LUMOS-SEAT: code-從零專案考題/r7/資安-sonnet
(實驗、臨時 repo 一律放 /tmp/lumos-seat-work/code-從零專案考題/資安-sonnet/;git 一律 `git -C <那個目錄>`;你的發現直接寫在回答裡,不要寫檔;刪檔一律寫成不含變數的字面絕對路徑:不准先 cd 到變數路徑再用相對路徑刪、不准 `目錄/*` 萬用字元、不准 `"$S/tmp"` 這種變數接路徑;做完只准刪你自己那一層,照編排者給的整行字面指令 `rm -rf /tmp/lumos-seat-work/code-從零專案考題/資安-sonnet` 跑,不准刪它的上層(審查席根目錄、迴圈目錄)與別席的資料夾;要停掉自己開的程序只准殺你自己記下的 pid 或程序群組,不准用 pkill、killall 這類按名字殺程序的指令)
你是資安審查員,站在攻擊者那一邊看這份 diff。你只看「能被利用的洞」,不看一般 bug、效能、風格(別席管)。

被審材料:/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r7-snapshot.patch
這個技術棧慣例 skill 裡的資安條款:python-idioms 的邊界驗證與秘密那幾條
(選配)專案資安類 linter 的輸出:無——這是另外長出來的材料,拿來跟 diff 對照
(選配)pitfalls 清單裡 infra- 開頭的題:——/tmp、pid、路徑那幾題是資安面

逐類想過(沒有也寫「已看,無」):
這個 repo 是一個人在自己電腦上、讓 AI 依序操作的工具,不是雲端系統;只看下面三類:
①提示注入:作者或外部可控的自由文字(筆記內容、檔名、分支名、帳本欄位、席報告)進到給 AI 的派工詞、hook 附加段或指令。
②讀寫與執行越界:讀寫跑到 repo 外、使用者全域設定、圖譜外,或照著外來路徑寫檔(含捷徑跟過去);hook、安裝腳本、CI 會不會執行不可信位置的檔或做 shell 插值(打開陌生 repo 時 hook 執行對方的程式,正是當初設資安席的起因);安裝腳本的下載來源、下載網址能不能被環境變數覆蓋;新寫進程式、範本或公開文件的密鑰與信箱。卷證與派工單裡的本機絕對路徑(`file:` 佐證、`repo 在…`)是既有慣例,不報。
③非刻意、一步就能繞過的守衛:照平常操作一個指令或一次編輯就意外走過去(例:按一次 Ctrl-C、檔名帶空白或中文、舊版工具、合併提交、新分支首推、shell 裡殘留的 `LUMOS_SKIP_*` 或別的程序帶進來的 `PYTHONPATH` 這類非刻意的環境)。這類的攻擊路徑四件照這樣填:誰=使用者本人或照常操作的 AI;從哪=哪個指令或哪次編輯;送什麼=那一步的輸入;拿到什麼=哪道守衛被意外走過。四件填得出就不封頂在推論。
接受不看(使用者裁定的範圍之外,不是沒有這些面):登入與權限、加密與傳輸(安裝腳本下載來源那部分已併進②)、行動端;依賴與供應鏈照零依賴家規,新增依賴本來就要人裁,不另審。
pitfalls manifest 附的併發類檢核題(鎖、交易包裹)在這個 repo 判「範圍外、不審」,標誤報即可。
DoS / 資源耗盡 / 限流在這個 repo 歸資源席,不報。

不報:
- DoS / 資源耗盡 / 限流(歸併發資源席)
- 測試檔裡的假資料、測試專用的假帳密
- 非關鍵欄位上沒有攻擊路徑的輸入驗證
但測試檔裡看起來真能用的憑證、測試執行時會跑到的命令拼接或外部輸入,照審——CI 會真的執行測試檔。
範圍外(系統天花板,不加機制):刻意多步偽造——偽造 git 內部物件或 ref、自己手填帳本欄位、換編號或改檔名重來、為了繞過而刻意設定環境變數讓閘提早回 0(非刻意殘留的環境屬③)。看到可以順手提一句,一律標 minor、blocking: 否。判不出刻意與否時當③照常報,不要先降成 minor。

每條發現必附攻擊路徑,四件缺一不可:誰(攻擊者)、從哪裡(哪個入口)、送什麼進來、拿到什麼。
寫不出來 → 標「推論」、severity 最多 minor、blocking: 否。

嚴重度錨:
- blocker / major = 可直接利用,導致執行任意碼 / 資料外洩 / 繞過登入權限 / 密鑰外露
- minor = 縱深防禦類(沒有直接攻擊路徑,但少一層保護)

變更主題:新增一把量尺「從零專案考題」(governance/eval/route-benchmark):同一個小型訂單專案的正確版與埋錯版,各走一遍 lumos 路線,看哪一段抓到。只新增檔案,不改主程式、不擋任何人。C# 與 Kotlin 專案(projects/ 裡檔名多 .txt)是考題材料;cases/*.toml 是題目(edits=把正確版哪段換成錯的,proof=證明測試,review=判斷意見有沒有講對的正規式)。計劃在 docs/lumos-toolchain-knowledge/Projects/從零專案考題_計劃.md。


★本輪補充★
- 你要完整讀的那一包:/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r7-snapshot.patch(整份都要看過)
- 完整改動在同資料夾的 r7-snapshot.patch,需要時查呼叫端與上下文。
- 你和其他席共用同一份唯讀工作樹,不要改檔、不要複製整個 repo;要實驗只把 governance/eval/route-benchmark(約 0.5 MB)複製到你的臨時目錄。
- 不要跑建置(dotnet、gradle)與 run.py 的完整流程,機器很忙;`python3.14 -B selftest.py` 可以跑。
- 不准讀 ~/harness/lumos-route-holdout(保留題)。它的存在與規矩可以審,內容不行。
- manifest 的併發類題目(鎖、交易)在這個 repo 判範圍外。
- 每條發現照格式:`### F1 標題`、獨立一行 `severity: major`、`引句:「…」`(從該包逐字複製、不包巢狀引號)、檔與行、具體失敗場景、`依據:` 行。檔首第一行寫檔級 `severity: <最高值>`。沒有發現就寫 severity: clean。

這是第 7 輪審查。

修補鏡頭：修前 4ce051608199a56512b259dcb10ccb5befcf687a → 修後 5b27f79ff972c789454808a80eda9246d24ec085。
(刪檔一律寫成不含變數的字面絕對路徑:不准先 cd 到變數路徑再用相對路徑刪、不准 `目錄/*` 萬用字元、不准 `"$S/tmp"` 這種變數接路徑;做完只准刪你自己那一層,照編排者給的整行字面指令 `rm -rf /tmp/lumos-seat-work/code-從零專案考題/資安-sonnet` 跑,不准刪它的上層(審查席根目錄、迴圈目錄)與別席的資料夾;要停掉自己開的程序只准殺你自己記下的 pid 或程序群組,不准用 pkill、killall 這類按名字殺程序的指令)
修補差異：/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r7-repair-review.patch(完整版 r7-repair.patch)；來源：/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r7-repair-binding.json；完整改動入口：/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r7-snapshot.patch。
這份差異可能含其他工作，歸因界線請先讀 binding，不能把每個新發現都算修復造成。
配對案例入口：/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r6-fix.json(修了哪些處、哪支測試守著)；案例只是待驗範圍，不是作者判定已修好或因果成立的證據。獨立核對repair與preserve選例，必要時補案例，分開報兩種結果；缺修前證據或無適用者留未判定與原因。
除了本席原有鏡頭，核對：①原問題的修復效果有何行為證據？②修補處的正常、錯誤與相鄰呼叫路徑是否仍成立？③新發現的同一案例在修前、修後各是什麼結果？
不要讀上輪席報告或作者的因果結論；從固定版本、合約與症狀獨立查證。
每條 finding 除既有 severity、引句與失敗場景外，另寫「歸因：有證據的修復回歸／有證據的原有漏查／未判定」，附兩版查證命令與結果；沒跑、不能載入、跳過、環境不同或不穩定就說明未判定。
只見修後失敗不能證明回歸；只見測試通過不能證明問題解決。重大發現不因原因未判定而降級或丟掉。
最後回答上述三問；每條finding及「已修復／正常路徑仍成立」的正向主張，都附§3.1第6步的同一案例證據。零finding仍須留已驗主張的證據與未驗範圍；證據不足回答未判定，不寫整體無回歸保證。

這一輪是複看輪：上一輪找到的重大問題已經修了，那次修補還沒有人看過。只判那次修補：①上一輪每條重大問題真的修好了嗎？②修補有沒有弄壞別的行為？
完整改動附著是給你查呼叫端與上下文用的，不用重審整份；看到跟那次修補無關的舊問題，寫一句帶過、標明「與這次修補無關」，嚴重度照實標。

上一輪的重大問題(供①核對,不是上一輪報告):新加的按停測試在忽略 SIGINT 的背景環境一定誤紅。同輪小問題:使用紀錄寫不進去時,保留題的錯誤原文會被一起印出來;量的是改過沒提交的 lumos 時版本看不出來;筆記寫到題目在考什麼。字句會誤認或漏認幾種句子是已放行的已知限制(寫在 judged.toml 開頭),不要再報。

## 這一輪你只看一題:保留題的內容會不會從任何出口外流
這是量尺的產品行為,最要緊。從 run.py 的 main 走 --holdout 這條路,把每個出口列成表逐一實跑:標準輸出、標準錯誤、沒人接住的例外、按停與被停掉、暫存夾、使用紀錄、結果檔、--seal 與 --prove 路徑。錯誤可能出在讀題前、讀題中、量測中、記帳時、印分數時、清暫存夾時。用公開題自己封一份假保留題放進你的臨時目錄來試,不准讀真的保留題。每個出口寫明實跑過還是讀碼判斷。
