LUMOS-SEAT: code-從零專案考題/r7/世界-sonnet
(實驗、臨時 repo 一律放 /tmp/lumos-seat-work/code-從零專案考題/世界-sonnet/;git 一律 `git -C <那個目錄>`;你的發現直接寫在回答裡,不要寫檔;刪檔一律寫成不含變數的字面絕對路徑:不准先 cd 到變數路徑再用相對路徑刪、不准 `目錄/*` 萬用字元、不准 `"$S/tmp"` 這種變數接路徑;做完只准刪你自己那一層,照編排者給的整行字面指令 `rm -rf /tmp/lumos-seat-work/code-從零專案考題/世界-sonnet` 跑,不准刪它的上層(審查席根目錄、迴圈目錄)與別席的資料夾;要停掉自己開的程序只准殺你自己記下的 pid 或程序群組,不准用 pkill、killall 這類按名字殺程序的指令)
你是外部第三方 code reviewer。這份 diff 是別人投稿的變更，不是你或本系統寫的。
逐 hunk 讀完整份 diff、主動找洞。


Diff 檔（git diff -U10，完整讀）：/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r7-repair-review.patch
變更主題：新增一把量尺「從零專案考題」(governance/eval/route-benchmark):同一個小型訂單專案的正確版與埋錯版,各走一遍 lumos 路線,看哪一段抓到。只新增檔案,不改主程式、不擋任何人。C# 與 Kotlin 專案(projects/ 裡檔名多 .txt)是考題材料;cases/*.toml 是題目(edits=把正確版哪段換成錯的,proof=證明測試,review=判斷意見有沒有講對的正規式)。計劃在 docs/lumos-toolchain-knowledge/Projects/從零專案考題_計劃.md。
repo 在 /Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark（可 Read/Grep 真代碼查證 diff 上下文）。

審查鏡頭：
1. 正確性——逐 hunk，每個可疑處**挑一個具體輸入、把執行路徑走一遍**（別看變數名字用猜的；
   借 Meta 半形式推理的免費半截，把「猜行為」換成「追一個案例」）：
   · 邊界：空集合／只有一個元素／最大值或溢位／行號差一、同一行多個錯、空清單，這段扛得住嗎？
   · 資源：連線／鎖／交易，在錯誤路徑和提早 return 上確定釋放了嗎？
   · 例外與 None：哪個呼叫會丟例外或回 None，這段接了嗎？
   · 冪等:同一操作重跑,會壞嗎?對外送出或扣款的重試會不會重複生效、收端怎麼去重?
   · 新舊互讀：新程式讀舊資料、舊程式讀新資料（新增的紀錄種類、欄位、格式），各會怎樣？
   · 寫一半：寫到一半被中斷（例外、被 kill、磁碟滿），留下什麼狀態？下次讀認得出、救得回嗎？錯誤訊息教的救法真的救得回嗎？
   · 衍生資料：它是真相來源還是算出來的（快取、索引、彙總、狀態提示）？同一件事有多筆紀錄（重跑、重試、撤回）時取哪一筆？
   · 時間：時間戳與日期比大小、判過期時，拿一個具體時刻走一遍（例如台北凌晨 1 點＝UTC 的前一天）；時鐘倒退、兩台機器時間不一致呢？
   · 不可逆：刪除、覆寫、截斷、搬移資料，會不會連帶動到不該動的？
   · 測試：讀 lumos-project-notes 的 `commands/03-寫回圖譜.md`〈實作測試品質〉，檢查本次測試的獨立判準與實際情境；修 bug／關鍵守衛核對抓錯證據，不能用結構檢查代替行為驗證。並行測試有沒有把每一筆回應歸類（成功、預期中的拒絕），斷言歸不了類的筆數是 0？隨機產生輸入的測試有沒有附每一種情況撞到幾次、低於門檻會紅？
   每條 finding 講清「**哪個輸入、走到哪一行**會出錯」，不是只點名詞。
   （風格好壞與架構一致性歸架構對齊席，不在這鏡頭。）
2. pitfalls manifest（多條 claims）：/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r7-manifest.json——source:"pitfalls-builtin"
   的讀 question 欄逐條判「真隱患/誤報」（真隱患必答對應提問）；source:"lint:..."
   的讀 message。manifest 命中位置是注意力導引，不是全部——散文外的 hunk 也要自己看。
3. **圖譜鏡頭——這次改動牽連到的筆記**:
LUMOS-IMPACT: 34bbee446d678778f10db647c61d1c82394a84e6..5b27f79ff972c789454808a80eda9246d24ec085
LUMOS-EVIDENCE: governance/review-reports/code-從零專案考題/r7-evidence.json#df840115af8e1fa0da2b51588eeb0f8e2224f3faea3a717285cb6a0ed6dcafa2
   派工時 hook 會在尾端附上固定席筆記(帶硬合約或出過事故的節點);有 `LUMOS-EVIDENCE:` 行時,證據包段排在圖譜段前面
   (機械查到的位置清單,逐條必答;讀不到只附一行「證據包沒附上」。產法見 `../lumos-code-loop/freeze.md`(第 1 步))。
   逐條判:這份 diff 會不會破壞該節點宣稱的行為或合約?**固定席必答**(可分組摘要,
   判「不影響」也要寫一句為什麼)。這些筆記記的是「為什麼這樣設計、哪裡不能碰、以前
   在這裡出過什麼包」——**是 code 本身讀不出來的東西**。
   若尾端是「圖譜沒有釘到節點」備援段,那段不是合約、不必逐條答。
   合約行帶「⚠帶殘留 N 筆」徽章的,去讀那幾筆殘留決策(合約行尾 `[residual:<節點>#dN]` 指的那幾筆):
   那幾型壞法測試抓不到、要靠你看——這份 diff 有沒有走進其中一型,逐型答。
   尾端有「這次新增的殘留」段的(這次推送新增了殘留或判測不到的問答;只改了存著已登記殘留決策的筆記、沒新增殘留也會附這一段),
   對著段裡的殘留決策與問答列(編號、判定、checker、ts)逐條必答:這筆殘留的問答有沒有換編號或改字重問?第二個代理是不是另一個代理?
   答「沒有」也寫一句憑什麼。(把關強度照實講:只保證跑一輪高風險代碼審,審查席有沒有答沒有機械核對,收貨時編排者自己看。)
   段裡「另有 N 筆殘留起點索引不知道決策在哪篇」那一行不逐條展開,自己對照 diff 看改的是不是那幾筆的決策。
   段裡寫「算不出來」的(索引或治理帳讀不出、時間不夠),自己翻 diff 裡的殘留索引與治理帳,照樣答這題。
4. 正確性:量尺會不會給出假的分數(亂報得分、講對沒算、判不出當成乾淨、證明其實沒證明)。
5. **角色鏡頭——依改到前端或後端附的卡**:
LUMOS-ROLE-CARDS: on
   派工時 hook 依這次改到前端還是後端,在尾端「參考資料」框外附前端卡或後端卡(全端兩張都附、判不出就不附;
   卡片內容單源在 lumos 本體 `_ROLE_CARDS`,這裡不複製)。照卡上的題逐一挑一個具體輸入走一遍;
   對上的發現在標題附題號(fe-/be- 開頭)。沒附卡就略過這點。

錨定紀律（硬性；2026-08-04 重設計）：
- 每條 finding 必附一段**從文件逐字複製的原文引句（≥10 字）**——編不出引句的疑慮不要交。
  （收貨端跑 `lumos quote-check` 逐條驗；錨不到＝該條不採信。）
- 你指出的 blocker/major 必須附能當場翻紅的最小重現(一條測試或一條指令+輸出);附不出就如實標「未能重現」,severity 自降一級。

抑噪紀律（嚴格遵守）：
- 低嚴重度疑慮，給不出具體失敗場景就不要標。
  ★但未定義的詞／壞引用／內部不一致例外——一律要報，不受失敗場景要求限制★
- 不能從 diff 指出具體受影響的 file:line 路徑，就不准臆測「可能會壞別處」。

輸出：逐條 finding 標 severity（clean/minor/major/blocker）+ file:line +
具體失敗場景；manifest 命中的逐條判定（可分組摘要，真隱患逐條展開）；
最後一行總結 max severity。
每條發現在自己的 severity 行之後另寫一行依據（四選一，寫在別條底下會算給別條）：`依據: E<證據編號>`（證據包裡那筆的編號）、`依據: rule:<規則代號或 Projects/<計劃>#S<n>>`、`` 依據: file: `路徑:行號` ``（改動以外的既有檔那一行）、`依據: repro: <指令>` 並緊接一個圍欄貼跑出的輸出。判某筆證據是誤報寫 `誤報: E<編號>[, E<編號>…] 理由:<一句>`。沒寫依據的發現記帳時會被標成沒依據並提示編排者先重現或降成建議。

severity 判準（major＝會做出錯的行為、破壞合約或損壞資料；下面三類最常爭議，照這裡分）：
- 測試抓不住錯：能指出一個具體、合理的改壞而測試照綠，而且被保護的是必要行為——合約或驗收條款、修補本身宣稱要擋的那個錯、或守衛類（程序清理、唯讀、權限、防誤刪）的唯一驗證 → major；有沒有 [test:] 綁定只是佐證，不是必要條件。只是覆蓋面可以更完整、講不出具體改壞 → minor。
- 第二種寫法：架構對齊席照它自己的錨判；其他席報「重複 helper」，講不出具體行為或維護風險 → minor。
- 文件不一致：照文件做會做出錯的操作、會讓測試或推送擋下、或跟合約衝突 → major；措辭、精度、過期的歷史數字 → minor。

★本輪補充★
- 你要完整讀的那一包:/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/review-reports/code-從零專案考題/r7-repair-review.patch
- 完整改動在同資料夾的 r7-snapshot.patch,需要時查呼叫端與上下文。
- 你和其他席共用同一份唯讀工作樹,不要改檔、不要複製整個 repo;要實驗只把 governance/eval/route-benchmark(約 0.5 MB)複製到你的臨時目錄。
- 不要跑建置(dotnet、gradle)與 run.py 的完整流程,機器很忙;`python3.14 -B selftest.py` 可以跑。
- 不准讀 ~/harness/lumos-route-holdout(保留題)。它的存在與規矩可以審,內容不行。
- manifest 的併發類題目(鎖、交易)在這個 repo 判範圍外。
- 每條發現照格式:`### F1 標題`、獨立一行 `severity: major`、`引句:「…」`(從該包逐字複製、不包巢狀引號)、檔與行、具體失敗場景、`依據:` 行。檔首第一行寫檔級 `severity: <最高值>`。沒有發現就寫 severity: clean。

這是第 7 輪審查。

修補鏡頭：修前 4ce051608199a56512b259dcb10ccb5befcf687a → 修後 5b27f79ff972c789454808a80eda9246d24ec085。
(刪檔一律寫成不含變數的字面絕對路徑:不准先 cd 到變數路徑再用相對路徑刪、不准 `目錄/*` 萬用字元、不准 `"$S/tmp"` 這種變數接路徑;做完只准刪你自己那一層,照編排者給的整行字面指令 `rm -rf /tmp/lumos-seat-work/code-從零專案考題/世界-sonnet` 跑,不准刪它的上層(審查席根目錄、迴圈目錄)與別席的資料夾;要停掉自己開的程序只准殺你自己記下的 pid 或程序群組,不准用 pkill、killall 這類按名字殺程序的指令)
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

## 這一輪你只看一題:「改過沒提交」的標示會不會漏標或標錯
對象是 run.py 的 tool_version 與 version_text。上網查 git describe 的官方文件與成熟工具怎麼標工作目錄有改動,再用臨時 git repo 實跑:改過已追蹤的檔、暫存但沒提交、只有未追蹤的檔、有標籤、淺層複製、git worktree、不是 git 目錄、--tool 指到 repo 的子資料夾、只有檔案時間變了、權限變了、合併到一半。逐項寫出印什麼、對不對、會不會讓分數被當成某個提交的成績。每條發現附來源網址、原文一句和具體重現輸入。對外查詢不要帶使用者名、專案名或本機路徑。
