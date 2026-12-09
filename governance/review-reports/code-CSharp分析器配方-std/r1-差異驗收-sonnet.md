severity: minor

**d1 「Directory.Packages.props 同理」放在沒用中央套件管理的分支裡,措辭可以更準**
severity: minor
blocking: 否
引句:「MSBuild 從專案資料夾往上找,找到第一份就停、不會再往上讀,子資料夾另有一份時要放進那一份,或讓那一份匯入上層的;`Directory.Packages.props` 同理」
這一句的事實是對的(見末段實驗)。但它掛在「沒用中央套件管理的專案」那一支底下,這一支根本不用 `Directory.Packages.props`。真正需要「只讀最近一份」的是下一段「用中央套件管理的專案」。那一段只寫「根目錄有 `Directory.Packages.props`」,沒有提這條規則。
失敗場景:讀者在子資料夾另有一份 `Directory.Packages.props` 時,只看 CPM 那一段,不一定會讀到這句,可能把四個套件的 `PackageVersion` 加進根目錄那份。之後子資料夾的專案會讀到內層那份,套件版本找不到,還原失敗。自驗判讀表「兩條都沒有」那一列已補了「更近的同名檔」,所以這個毛病最後會被表攔住,不是照文件做就會做錯。
建議:把「同理」複製一句到 CPM 那一段。

**d2 其餘各處沒有發現問題**
- 核對邊界句與 R3 機檢欄,跟參考檔〈抓得到與抓不到〉和驗證筆記的記載一致,沒有矛盾。
  - 沒有專門壞例的五條:CA1849、CA1851、CA2012、VSTHRD110、AsyncFixer02。
  - AsyncFixer04 對「資源釋放前沒等完」的壞例沒報,那一例是 MA0100 報的。
  - CS4014 有報、VSTHRD110 沒報。
- 「起草者自定」改名為「要人裁」沒有留下舊名的引用。計劃檔裡只剩該節正文的普通敘述「起草者自定,待使用者複核」,不是節名引用,可以接受。兩處〈要人裁〉第 3 項引用都對得上。
- 證據索引新增一段後,`realrun/T1範本全文_補using.cs.txt` 檔案存在。
- 自驗判讀表去掉「前一版只列兩種…」半句後,上下文通順。

**實際驗了什麼**
- 實驗(SDK 9,MSBuild 17.12,不裝套件)在 `root/` 與 `root/sub/` 各放一份 `Directory.Build.props` 和 `Directory.Packages.props`,各設不同屬性,再用 `sub/a.csproj` 用 `dotnet msbuild -t:Show` 印出屬性值。環境變數與旗標照指定:`MSBUILDDISABLENODEREUSE=1`、`DOTNET_CLI_USE_MSBUILD_SERVER=0`、`-nodeReuse:false`、`-p:UseSharedCompilation=false`。
- 結果是 `OB=`(外層的 Build.props 沒讀到)、`IB=yes`、`OP=`(外層的 Packages.props 沒讀到)、`IP=yes`。`DirectoryPackagesPropsPath` 指到內層那份。
- 這證實兩種檔都只讀最近一份、不往上合併,「同理」成立,補丁寫的事實是對的。
- 沒有上網查官方文件。收貨紀錄引的 learn.microsoft.com〈Customize the build by folder〉我沒另外開,以實驗為準。
- 測試 `-k csharp_idioms_analyzer_recipe`:76 passed, 0 failed。
- 對照:SKILL.md 與參考檔、驗證筆記逐句比對(參考檔第 140 與 142 行,驗證筆記第 92、100、106 行)。另用 grep 查舊節名「起草者自定」的殘留引用。
- 暫存目錄已用指定的字面指令刪除。
