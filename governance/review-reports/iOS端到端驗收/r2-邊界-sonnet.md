severity: major

### q1
severity: major
blocking: 是,條款 S15 明寫要擋的子模組指標改動,在一種合法的 git 設定下整個不出聲,推送直接放過。
引句:「所以本地套件、子模組指標、」

1. 輸入:`.gitmodules` 裡某個子模組寫了 `ignore = all`(使用者端的 `diff.ignoreSubmodules=all` 走同一條路),子模組不在 `app_dirs`,這次推送只換了它的指標。
2. 走到:推送前沒涵蓋的檔要先列出改了哪些檔。照鄰居做法就是 `_e2e_gate_changed`,它跑的是 `git diff --name-only --no-renames`,沒有帶 `--ignore-submodules=none`。
3. 實測(git 2.54.0,臨時 repo,兩個提交只差 gitlink 編號):同一條指令輸出是空的,加上 `--ignore-submodules=none` 才列出 `Packages/Pay`。
4. 壞在哪:指紋只算 `app_dirs`,兩端指紋相同;沒涵蓋清單又是空的,判定落到不要求。子模組裡的 App 程式換了版,沒驗就推出去。
5. 這個 repo 別處已經知道這個坑,別的差異指令有帶這個旗標。這一道要明寫帶上,S15 的測試要加 `ignore = all` 這一例。子模組在 `app_dirs` 裡時指紋走 `ls-tree`,不受影響。

file: `scripts/lumos:64739`
file: `scripts/lumos:91361`

### q2
severity: major
blocking: 是,刪除或改名一個本來就有涵蓋的本地套件,照字面做會被當成沒涵蓋擋下,照訊息走會把整個上層永久列進清單。
引句:「找得到、而且不是專案根,就跟改到一樣擋,訊息講明要列的是還在的那一層。」

1. 輸入:`app_dirs: [App, Packages/Pay, Packages/Other]`,這次把 `Packages/Pay` 整個刪掉,或改名成 `Packages/Payments`。
2. `app_dirs` 裡的 `Packages/Pay` 一定要跟著拿掉,否則指紋那步回 `app_dirs 的 … 在檔案樹裡不存在`。
3. 拿掉之後,舊路徑的刪除檔不再被任何一項包住。往上找還在的資料夾找到 `Packages`,它不是專案根,於是擋下,訊息叫人列 `Packages`。
4. 這批檔在分岔點本來就在驗收範圍內,而且設定變了已經要求整套重驗。這一擋沒有多守到任何東西。
5. 出路只有把 `Packages` 寫進 `app_dirs`(之後整個上層每次改都要驗),或寫進 `non_app_dirs`(宣告它不進 App,跟事實相反)。走後者,之後在 `Packages/` 下新增、沒有自己 `Package.swift` 的資料夾改了都不出聲。
6. S19 只寫了沒涵蓋的檔被刪掉,沒講用哪一版設定判沒涵蓋。要明寫:分岔點的 `app_dirs` 包住的刪除路徑不算沒涵蓋。

file: `scripts/lumos:63601`

### q3
severity: minor
blocking: 否,有截圖時比對會紅;只有沒截圖的專案會在錯的機型上留下通過紀錄。
引句:「順序是環境變數 `LUMOS_E2E_SIMULATOR`(UDID)、設定的 `simulator`(名字要整個相同)、剛好只開一台。」

1. 輸入:設定寫 `simulator: iPhone 17`,電腦上只開著一台 `iPad mini`,沒有環境變數。這是最常見的開機狀態。
2. 照順序往下退的寫法:設定名字對到零台,接著走剛好只開一台,挑中 iPad。緊接著那句對到零台就擋,指的是整條順序還是設定名字,看不出來。
3. S9 的條件是零台或多台,S22 只列挑得中的三種。這個輸入兩條都沒蓋到。
4. 要明寫:設定有寫 `simulator` 時名字對不上就擋,不往下退;S9 補這一例。

### q4
severity: minor
blocking: 否,最壞是多擋一次舊分支,合主線就解。
引句:「跟分岔點相同、但主線已經換了平台,就叫人先把主線合進來。」

1. ⚠ 輸入:主線第一次接上 iOS 驗收;另一個分支在那之前分出去,只改了 `README.md`,分岔點與這個提交都沒有 `e2e` 段。
2. 全文只說沒寫 `platform` 就是 Android,沒說整個 `e2e` 段不存在時算什麼。照同一條預設,分支兩端是 Android、主線是 iOS,會被判成主線換了平台而擋下。
3. 現在的程式對這種只改文件的舊分支是不要求,註解寫明這一點。
4. 要明寫:兩端都沒有 `e2e` 段時不比平台。S23 預期值表補一列。

file: `scripts/lumos:65063`

### q5
severity: minor
blocking: 否,結果只是多要求重驗,不會漏擋。
引句:「沒寫 `exclude`、而 `app_dirs` 底下有名字以 `Tests` 結尾的資料夾時」

1. 語料實數:路徑以 `Tests/` 結尾的資料夾,bitwarden 約 102 個、ddg 約 133 個、telegram 約 178 個(含巢狀,且是全 repo 數)。
2. 提醒只列 10 個;使用者把這 10 個寫進 `exclude` 之後,寫了 `exclude` 就不再提醒,剩下的永遠看不到。
3. `exclude` 上限 200 項,巢狀的子資料夾沒有先併到最外層時,10 個名額會被同一棵樹佔掉,總數也虛胖。
4. 要改成只列最外層的 `Tests` 資料夾,並且只扣掉 `exclude` 已蓋住的、照樣提醒其餘的。

file: `scripts/lumos:63164`

### q6
severity: minor
blocking: 否,只是要多推幾次才分完類。
引句:「一次列出、加一行設定就解,`non_app_dirs` 不用重驗。」

1. 輸入:一次推送改到五個沒列的資料夾,第一個資料夾裡就有 10 支以上。
2. 〈推送前〉定的是列檔、最多 10 支。排序後 10 個名額全在第一個資料夾,另外四個要下一次推送才看得到,跟一次列出不符。
3. Android 那邊列的是模組,天然有分組;iOS 這邊要按第一層(或還在的那一層)分組列,每組附一支例檔。

file: `scripts/lumos:64865`

### 逐節結果
- **白話、名詞、需求原話、實測**:已讀,無 finding。
- **範圍、設定**:除 q5 外無 finding。
- **執行腳本**:除 q3 外無 finding。查了下面幾項:
  - 本機 `maestro --version` 只印 `2.14.0`。
  - `xcode-select -p` 會照 `DEVELOPER_DIR` 回。
  - 截圖工具包的 iOS 範本確實認 `MAESTRO_UDID` 與 `DEVELOPER_DIR`。
  - `app` 路徑含空白,既有路徑規則收。
- **判定與紀錄、筆記落點、第一次接入**:已讀,無 finding。
- **推送前**:q1、q2、q4、q6。語料推演如下:
  - 根層項目最多的是 bitwarden(48 項),其餘 9 到 37 項,200 項上限夠用。
  - 根層就有 `Package.swift` 的 elementx、firefox、wordpress:歸屬函式不認根層,不會因此全部失效;根層的 `Package.swift` 自己要列一次。
  - signal、kickstarter 的工具資料夾裡有自己的 `Package.swift`,要逐套件列,這是 S18 要的行為。
  - 語料的 `.gitmodules` 沒有看到 `ignore = all` 或 `dirty`,q1 是合法設定下的邊界。
- **不做、舊否決比對、驗收條款、預期值表、依據來源、回退、審計修正紀錄**:除上面各條指到的缺例外,無 finding。
- **總表位置切換**:無 finding。
- **三份雜湊**:無 finding。`Info.plist` 格式沒有另外實跑。

### 實務隱患逐類
- **併發**:同一台模擬器有鎖,外部重裝靠三份雜湊發現,無 finding。兩台模擬器同時跑兩個 Maestro 是否搶埠,我沒有查。
- **效能**:只看檔名加三次雜湊,無 finding。
- **資源釋放**:共用函式照抄,中斷由 S11、S16 蓋到,無 finding。
- **回滾**:〈回退〉寫了環境變數出口,無 finding。
- **安全**:`build` 與 Android 同樣的信任,無新增。
- **資料**:只寫被忽略的產物資料夾與紀錄,無 finding。
- **外部呼叫**:無,不連網。
- **守衛面**:漏擋見 q1,誤擋見 q2、q4。

### 附帶圖譜節點
- `android-e2e-acceptance`:Android 行為照 S4 不變,共用字樣是明寫的例外。q1 的旗標如果加在共用函式上,Android 推送也會多看到子模組指標,那篇要記一筆。
- `codex-harness`:只改開場掛鉤字樣,計劃已寫要跟著改,不破壞。
- `lumos-cli-lifecycle`:不影響,沒動 sentinel 覆蓋 CLAUDE.md 的路徑。
- `design-loop`:不影響,沒動處置閘。
- `lumos-cli-read`:不影響,沒動搜尋濾網。
- `reversibility-governance-ledger`:不影響,帳本格式不變。
- `check-j-regen-guard`:不影響,沒動重建守衛。
- `pitfalls-code-loop`:不影響分級;推送掛鉤只改字樣,由 S24 守。
- `cross-family-audit` 與兩篇 Issues、一篇 Verification:只列了名字,我沒有逐篇讀,不判。

我的臨時目錄已刪除,被審 repo 沒有改任何檔。

總結:最高等級 major,blocking 2 條(q1、q2)。
