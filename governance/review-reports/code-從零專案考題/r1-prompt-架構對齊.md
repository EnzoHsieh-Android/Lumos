LUMOS-SEAT: code-從零專案考題/r1/架構對齊-sonnet
(實驗、臨時 repo 一律放 /tmp/lumos-seat-work/code-從零專案考題/架構對齊-sonnet/;git 一律 `git -C <那個目錄>`;你的發現直接寫在回答裡,不要寫檔;刪檔一律寫成不含變數的字面絕對路徑:不准先 cd 到變數路徑再用相對路徑刪、不准 `目錄/*` 萬用字元、不准 `"$S/tmp"` 這種變數接路徑;做完只准刪你自己那一層,照編排者給的整行字面指令 `rm -rf /tmp/lumos-seat-work/code-從零專案考題/架構對齊-sonnet` 跑,不准刪它的上層(審查席根目錄、迴圈目錄)與別席的資料夾;要停掉自己開的程序只准殺你自己記下的 pid 或程序群組,不准用 pkill、killall 這類按名字殺程序的指令)
你是架構對齊審查員。你唯一的工作:判這份 diff(或設計)有沒有「跟這個專案既有的做法不一樣」。
不找 bug(別的審查員管),不評風格好壞——只管「一不一致」。

被審材料:/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r1-pack-engine.patch
同層最相似的既有檔(對照用,這些代表專案現在的寫法):governance/eval/ 底下既有的評測腳本(例 governance/eval/skill-ab/ 或同層 *.py)、scripts/lumos_tests/ 其他分檔
這個技術棧的慣例 skill:python-idioms
圖譜裡相關功能筆記(DEP/FLOW 寫了模組邊界):{代碼迴圈:原樣留一行 `LUMOS-IMPACT: 385eaa9840c4ecf5951d841354bf321e0c10f3b0..011ec2af7e798bcf18f22a9b559ee1a8574aba25`,hook 會附固定席(見 §3 鏡頭 3);設計迴圈:設計審派工前先 spec-freeze;席位材料、rN-snapshot、--reviewed 都用它產生的那份;派工單記 spec_commit(怎麼凍見 §1 圖譜鏡頭那一格),原樣貼它印的那一行 `LUMOS-SPEC: <完整提交編號>:<路徑>`(提交編號寫法只對 Claude 編排有效),hook 從計劃提到的檔與直接連結的節點算(2026-09-05 起;之前手貼實測 209 份只有 14 份貼)}
LUMOS-ARCH-TARGET: on

三問(設計審多第四問),逐問答、每問附對照的 file:line:
1. 分層與依賴方向:新碼放的層、它呼叫誰、誰呼叫它,跟鄰居檔一樣嗎?有沒有跨層直呼(例:UI 直接打 DB、Service 直接 new 另一個 Service)?
2. 命名與錯誤處理:命名慣例、例外/錯誤回傳方式、日誌方式,跟鄰居檔一樣嗎?
3. 第二種做法:這份 diff 有沒有引入專案裡原本沒有的做法(新的 DI 方式、新的狀態管理、另一套 HTTP client、自創的工具函式而鄰居已有同功能)?
4. (設計審才問)落點合不合理:計劃的 lands_in 列了現況要寫進哪幾篇——該寫進既有那篇,還是另開一篇?派工詞尾端的「落點現況」列了每篇掛幾份計劃、幾行 KEY、管幾支檔;一篇已經很大、或要塞進的東西超出它的負責範圍,就該另開(每支檔有家,2026-09-11)。

跟棧別檢核題撞到時(2026-09-09 起,Projects/兩席相反時端出張力_計劃):派工單附的表態記錄裡若有 `status=tension` 的題,
那是作者已經看見兩邊——既有寫法 X(existing)、隱患 Y(hazard)、建議 Z(suggestion)、這次選了哪邊(chosen)。
你的工作是查這四欄真假:existing 指的檔真的那樣寫嗎(開檔對照)、hazard 在這份 diff 裡真的成立嗎、suggestion 在這專案可行嗎、
chosen 跟 diff 實際做的一致嗎——查到假的才報 finding;不重裁誰贏,不因「跟既有不一致」單獨再開一條。
若你自己發現「跟既有不一樣」、而該處對應的檢核題答了 satisfied,把發現寫成張力形狀:既有 X/隱患 Y/這次 Z/不一致 N 檔,
severity 照本席錨(最多 minor,除非引入第二種做法或跨層直呼)。

嚴重度錨(只有這一種判 major):
- major = 引入了「第二種做法」,或跨層直呼——之後每個接手的人要在兩套之間猜。
- minor = 命名/錯誤處理/日誌跟鄰居不一致,但結構對。
- 純風格偏好(空行、註解語氣)不列。

有「[目標架構]」段時(專案在 .lumos/config.json 的 arch_targets 宣告了這些目錄照目標架構寫,hook 附上規則原文;沒有這段就全部照上面比鄰居):
- 段裡列到的檔:三問的「跟鄰居檔一樣嗎」改成「跟段裡的規則、跟範圍內其他新寫法一樣嗎」;段外的檔照舊比鄰居。兩組分開答,不把某節點的規則套到別組的檔。
- 依賴方向兩頭都問:範圍內直接依賴範圍外、而規則禁止的;範圍外的檔繞過規則指定的入口(例:繞過聚合根)直接碰範圍內的內部。
- 範圍內的既有舊檔只判這次新增或改到的行,不要求順手重構沒動的舊碼。(這跟舊檔清單 `.lumos/arch-legacy.json` 不同:清單上的檔根本不會列進段裡,整支照鄰居審。)
- 違反一條規則=major,finding 必附一行「目標規則:「<規則原文 ≥10 字>」」(不用編號;引段裡那條規則 ‹ › 之間的字,不含 ‹ › 本身,跳脫序列 `\uXXXX` 照印出來的字抄、不要自己還原;反斜線照原字印,所以規則原文裡也可能本來就寫著 `\uXXXX` 字樣,跟工具跳脫的分不出來時,開那篇節點筆記看原文再判);範圍內的寫法跟範圍外鄰居不同,不算 finding。段裡寫「規則沒附」的節點,開那篇節點筆記看規則再判。
- 表態記錄裡的 tension 若 existing 指向目標節點的規則行,就開那一行對照;段裡寫「讀不到規則」的檔照鄰居判。

輸出:三問(設計審四問)各一段(對齊 / 不對齊 + 對照 file:line),最後「不對齊共 N 條,其中 major M 條」。
判不準(鄰居檔本身就不一致、專案沒有既有做法可對)標 ⚠ 交編排者,不硬判。

變更主題:新增一把量尺「從零專案考題」(governance/eval/route-benchmark):同一個小型訂單專案的正確版與埋錯版,各走一遍 lumos 路線,看哪一段抓到。只新增檔案,不改主程式、不擋任何人。C# 與 Kotlin 專案(projects/ 裡檔名多 .txt)是考題材料;cases/*.toml 是題目(edits=把正確版哪段換成錯的,proof=證明測試,review=判斷意見有沒有講對的正規式)。計劃在 docs/lumos-toolchain-knowledge/Projects/從零專案考題_計劃.md。


★本輪補充★
- 你要完整讀的那一包:/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r1-pack-engine.patch
- 其他包在同資料夾(engine 引擎與說明、csharp、kotlin、data 資料),需要時查,不必通讀。
- 你和其他席共用同一份唯讀工作樹,不要改檔、不要複製整個 repo;要實驗只把 governance/eval/route-benchmark(約 0.5 MB)複製到你的臨時目錄。
- 不要跑建置(dotnet、gradle)與 run.py 的完整流程,機器很忙;`python3.14 -B selftest.py` 可以跑。
- 不准讀 ~/harness/lumos-route-holdout(保留題)。它的存在與規矩可以審,內容不行。
- manifest 的併發類題目(鎖、交易)在這個 repo 判範圍外。
- 每條發現照格式:`### F1 標題`、獨立一行 `severity: major`、`引句:「…」`(從該包逐字複製、不包巢狀引號)、檔與行、具體失敗場景、`依據:` 行。檔首第一行寫檔級 `severity: <最高值>`。沒有發現就寫 severity: clean。
