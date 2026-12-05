severity: major

審查範圍:我主審 r4-pkgC-docs.patch(文件與筆記),並對照真代碼和真的 dotnet 9.0.117 實跑。我只在自己的臨時目錄跑實驗,沒碰 `lumos-csharp-port` 裡的任何檔。臨時目錄已用字面路徑刪掉,只刪我自己那一層。

## i1 建置紀錄檔裡不符合標準格式的錯誤行,會把行首的節點編號留在訊息裡,平行建置時編號每次不同

severity: major
blocking: 是

引句:「`return {"rule": "LUMOS-BUILD-ERROR", "file": None, "rel": None, "line": 0, "message": ln} if re.search(r"\berror\b", ln, re.I) else None`」

file: `scripts/lumos:70598`(`_dotnet_build_log_line` 的 `if m is None:` 分支;節點編號只在 `_DOTNET_BUILD_LINE_RE` 比對成功時才被吃掉,兜底分支會把整行原樣收進訊息)

失敗場景:
- 專案檔裡有建置前步驟(`Exec`),它印出 `<路徑>/x.txt error: bad`。MSBuild 把它轉成 `2:7>EXEC : P5/x.txt error : bad [P5/P5.csproj]`。
- 行首 `2:7>` 是節點與實例編號,平行建置時每次建置的分配不同。
- 這一行因為 `x.txt` 帶 `/`,對不上 `_DOTNET_BUILD_LINE_RE` 的子類別格式,走兜底分支,編號被留在 `message` 裡。
- 閘用(代號、檔、訊息)比兩邊。改動前就存在的同一條錯誤,因為編號不同而被判成「這次新增」。
- `lint-waive` 的指紋含訊息,所以放行也不穩。每次重跑指紋都換,放行等於無效。

重現(實測):
1. 建 6 個獨立專案 `P1..P6`,各有 `BeforeTargets="CoreCompile"` 的 `Exec`,命令是 `echo $(MSBuildProjectDirectory)/x.txt error: bad && exit 1`。
2. 提交 base,再提交 head(只改 `P1/C.cs`)。兩邊的建置錯誤完全相同。
3. 連跑四次 `python3.14 scripts/lumos lint-new --diff HEAD~1..HEAD`。
4. 每次都是「擋下:… 新增告警」,列的專案不同,放行指紋也每次不同:第一次列 P5、P6 的 `c6598cbbee0df9fa`、`a53a33adb607c5e7`,第二次列 P4、P5 的 `32b124ed21132f09`、`c8be3febc88c3209`。
5. 直接跑四次 `dotnet-sarif`,同一專案的前綴會變。P2 依序是 `5:6>`、`3:6>`、`3:6>`、`4:6>`。

歸因:有證據的修復回歸。
- 修前 `7c46de2`:同一個情境 `lint-new` 回「沒檢查到…整專案命令:現在那一版沒有產出任何報告(狀態 env-unavailable)」,自動放行,不會擋。
- 修後 `de7bdb3`:隨機擋下,而且放行不穩。
- 因為建置紀錄檔的解析是 r4 才新加的。

建議:兜底分支也先去掉 `^\d+(?::\d+)?>`,再放進訊息。

我試過的另外兩種情形不是根因,不另報:
- 單一專案改加 `ProjectReference` 或加專案,前綴沒有變。
- 我用 `${DateTime.Now.Ticks}` 讓訊息帶時間值,也會永遠對不起來。這是我自己造的極端輸入,不算漏洞。

## 其餘「特別要看」各點的結果

① 建置失敗卻判乾淨或放行:以下情形都沒有重現乾淨。
- 整個方案編譯前失敗,例如 `Exec` 失敗 `MSB3073`、套件找不到 `NU1101`、`net10.0` 的 `NETSDK1045`:合成檔有錯誤,rc 為 2。
- 多目標框架:同一條錯誤去重成一條。
- 報告資料夾路徑含空白、`'`、`&`、`(`、`#`、`[`、`$`:紀錄檔正常寫出,合成檔正確。
- 路徑含 `"` 或 `=`:`-flp9:LogFile=` 解析壞掉、沒有紀錄檔,退成通用的 `LUMOS-BUILD-FAILED`。這仍然擋、不會判乾淨,只是訊息比較籠統,所以我不列 finding。
- 編譯器報告已有的 `CS0103`:去重成功,沒有重複合成。

② 誤擋:
- 樹的路徑、`/private/var` 的符號連結路徑:去掉了,兩邊對得起來(`NETSDK1045` 兩邊相同時 `lint-new` 回 `not-checked`,沒有誤擋)。
- 行首節點編號:只有走兜底分支時才漏,見 i1。

③ 空涵蓋清單與合成報告的接法:兩邊都編不起來時,改到的檔被列成「沒檢查到」,不是乾淨。這符合 S16。

④ 只刪三個固定檔名:`.sarif` 另用修改時間加大小比對,這次沒新寫的報告不算。閘每次都建新的空資料夾,所以資料夾被重用的情形沒有走到,我沒有找到失敗場景。

## 圖譜固定席

- guard-kill、bound-tests-gate、design-loop、lumos-cli-read、lumos-cli-lifecycle 等 INVARIANT 節點:這份 diff 沒碰 guard kill 的 rc 優先序或 JSON 純度、`search` 的 superseded 過濾、`code-loop check` 逐支真跑綁定測試、`re-inject` 的 sentinel 保留、設計審處置閘第五步。
- 不影響的依據:這些行為的程式路徑沒出現在 diff 裡。唯一碰到 guard-kill 的是 `_isolated_worktree` 在例外路徑多跑 `remove -f -f` 與 prune,不改 guard kill 的 rc 或 JSON 輸出。
- 殘留索引:派工的機器附註說「這次新增的殘留算不出來」,所以我沒有逐條答殘留問答。

## 文件與實作對照

- 計劃 S16、〈用詞〉、csharp-idioms〈檢查閘接法〉、兩篇 Systems 筆記的 WHY 與 PITFALL 行:我對過 `scripts/lumos` 與實跑結果,沒有發現會讓人做錯的不一致。「建置工具自己的錯誤也擋」「兩邊都失敗抵掉」「改到的檔列沒檢查」都能用實跑對上。
- 實機驗收紀錄:`valid_under` 寫的 `38ea3bb8d4bbd0c5` 與 HEAD 的 `scripts/lumos` sha256 前 16 碼一致。
- 計劃的〈審計修正紀錄〉只寫到 r3,沒有 r4 的條目(minor)。這輪還在進行,可能只是尚未補。

## 三問與證據

1. 原問題(建置失敗卻判乾淨)的修復效果:
   - claim:編譯前失敗不再判乾淨。
   - input:`BeforeTargets="CoreCompile"` 的 `Exec exit 3` 加 `NU1101`。
   - expected:`rc 2`、合成檔有錯誤、空涵蓋清單同時寫出。
   - case_source:我自己建的臨時方案,不是作者的案例。
   - before:作者自報、我沒另外在修前版本重跑這個合成路徑。
   - after:`rc=2`,`MSB3073` 與 `NU1101` 合成成功,另有 `lumos-build-errors.covered`。
   - comparison:修前版本沒有紀錄檔與合成。
   - attribution:有證據的修復效果,修前部分未判定。
2. 正常、錯誤與相鄰呼叫路徑仍成立:
   - 單一編譯錯誤 `CS0103` 去重成功。
   - 多目標框架去重。
   - 特殊字元路徑。
   - 以上只在 `dotnet-sarif` 層驗過,閘層我只驗了 `NETSDK1045`(兩邊相同,回「沒檢查到」)與 i1 的情境。
3. 新發現的同一案例修前與修後:i1 見上方歸因。修前 `env-unavailable`(放行),修後隨機擋下,放行不穩。

沒驗到:逾時被砍時紀錄檔寫一半的行為、方案篩選檔 `.slnf`、使用者用額外參數改紀錄器與詳細度。這些我沒有跑,留未判定。
