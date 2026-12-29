severity: minor

## F1
severity: minor
blocking: 否
引句:「_isolated_worktree_sweep(root, _REVIEW_COVER_BOX)」
依據:實驗重現(下方);位置在 `scripts/lumos` 的 `_ReviewCoverBox.__init__` 和 `_isolated_worktree_sweep`。證據包沒有涵蓋這點。

**問題**:凍結和判定現在會先清暫存殘骸。只要清到任何一個舊的 `lumos-cover-*` 資料夾,那支清理函式就在**使用者原專案**跑一次 `git worktree prune`。隔離環境本身沒有任何工作區,這個 prune 沒有必要。
這種 prune 不看年齡:只要某個工作區的資料夾此刻不在(外接碟沒掛、資料夾被搬走),它的登記、HEAD 和索引(含已暫存的改動)就會被刪。

**攻擊路徑(非刻意類)**:
- **誰**:照常操作的使用者或 AI。
- **從哪**:`lumos code-loop freeze`,或任何會建隔離環境的判定。
- **送什麼**:前一次被強殺留下、超過一天的暫存資料夾,加上一個暫時不在的工作區。
- **拿到什麼**:原專案的 git 資料被工具刪掉,過程不印任何訊息。

**重現**:
1. 開專案 `p`,`git worktree add wtx`,在 `wtx` 裡 `git add` 一支檔。
2. 把 `wtx` 改名,模擬暫時不在。
3. 在 TMPDIR 放一個舊時間戳的 `lumos-cover-old`。
4. 在 `p` 跑 `code-loop freeze`。

**歸因:有證據的修復回歸。** 同一案例兩版比:
- 修前 `3635fc65`:跑完 `git worktree list` 仍列著該工作區(標 `prunable`)。
- 修後 `ef1e2bce`:該工作區的登記消失,`.git/worktrees` 整個不見。

**建議**:隔離目錄的清殘骸只刪資料夾,不要呼叫 `worktree prune`。清理函式本身是舊的,別的呼叫端有同樣行為;這句與這次改動無關。

## 三問
**① r7 的問題有沒有修好**
- **G1(語系、使用者與系統設定改變材料)**:有行為證據。`t_cover_freeze_ignores_git_settings` 24/0,每一列另有沒隔離的對照組;`ignores_committed_settings` 3/0;`any_clone` 12/0(含原專案 `.git` 檔案指紋不變);`box_is_removed` 3/0。
- **G2(提示與材料說法打架)**:`mixed_sides` 21/0。
- 這些新測試我沒有拿到修前版本上跑,所以「修前紅、修後綠」**未判定**。

**② 正常、錯誤與相鄰路徑**
- **補抓路徑(S45)**:`t_cover_freeze_fetches_missing` 原樣在本機是 8 過 6 紅。原因是本機 git 2.54 的伺服端沒有照專案設定宣告 `filter`,手動 clone 也印 `filtering not recognized by server`,所以複本根本沒缺內容。我只在自己的複本裡讓測試改用 `--upload-pack` 帶上這兩個設定,結果 14/0。這是測試環境問題,不是安全發現;根因沒有查清,建議編排者留意。
- **清殘骸**:這條相鄰路徑不成立,見 F1。
- **最要緊那題(沒看到卻當成看過)**:我讀過隔離環境的環境變數、設定、屬性檔、索引和 alternates(借物件庫的指向檔)這幾段,沒找到可走的路。除上列測試外,沒有另造新的漏看輸入,不做整體無回歸保證。

**③ 新發現在修前修後的結果**:只有 F1,見上。

## 三類鏡頭
- **①提示注入**:已看,無。本次改的提示文字是固定字串,檔名仍走原有的跳脫。
- **②讀寫與執行越界**:只有 F1。
  - 隔離環境合出的物件寫在暫存目錄。
  - 補抓會把物件寫進原專案,這是設計本意。
  - 遠端名取自本機 `.git/config`,傳給 `git fetch` 前沒擋 `-` 開頭。能改這個設定的人本來就能執行命令,所以不列發現。
- **③一步繞過守衛**:已看,無。
- **測試檔的命令拼接與憑證**:已看,無。
- **併發類題**:範圍外,標誤報。

## 固定席筆記與表態
派工詞尾端沒附,我讀了 `r8-lens.txt`。
- **canary-record 未落盤事件、vendored 測試套件假紅**:本次修補沒動到對應路徑。
- **loop-convergence-recording**:記帳路徑沒改。
- **design-loop 合約(處置閘第五步)**:沒改。
- **lumos-cli-read 合約(search 預設排除)**:沒改。
- **pitfalls-code-loop、測試執行器**:沒看到違反。
- **測試假綠形態(還原翻紅要配前置斷言)**:新測試有前置斷言。S45 的前置斷言在本機正確翻紅,沒有假綠。
- **只列名的其餘筆記**:超出上限沒附內文,我沒有逐篇打開,**未驗**。
- **殘留**:用 `git diff` 複核,`residual-index.json` 和 `.governance-log.jsonl` 無改動,帳本差異裡 `residual-ask` 0 筆。沒有新增殘留,因此沒有要逐條答的合約。
- **表態**:
  - `py-eventloop`、`py-parallel` 的 na 成立(同步、逐個跑 git)。
  - `py-external`(總預算 180 秒)和 `py-memory`(大小上限)指到的行相符。
  - `py-hotpath` 是風格取捨,不在資安範圍。

## 證據包逐條
**Ea6f3bdba04a6(資源)**:誤報。該處是 `with open(...)`,只讀 4096 位元組。
**py-eventloop、py-parallel**(Efd5da2dd1c6e、Ec13ee3166176):不適用。
**py-external、py-hotpath、py-memory**(E876b46d7022a、Ef346573f6e5f、Eec3e726527a6):見上,無資安發現。

**密鑰命中 42 筆,全是誤報。** 我逐行取出命中內容,命中的都是 `token` 欄。
- `CANARY-<8 碼>` 是審查帳的隨機識別碼,由 `secrets.token_hex(4)` 鑄出,不授權任何東西:
  - `01fa1fe0` 那支:Eb3185f7acf84、Ebe2390231e6e、Effddc0a3fa39、E4f5cebdc2559、E13f485019fdf、Efab42dc5adfb、Ee85582885eeb、Ed77750c2f7fa、E5ae83692f405、E73b0161d8d1d、E4b5b124895a2、Ed77945070f39、Ebab278c73c3e、E3f8c807f64a4
  - `c701fd36` 那支:Ebf5899562cd0、E81f36b1cca58、E3dae829d3d3d、E2bdecc49f1cb、Ef5549a3d605d、Edc9b1a4f337d
  - 其他:E9fb498afdb8f、E7317c9a5900d、E8396dba1fa3a、E91f3672626dd、E607e029cbcb9、E018ad0af84b7、E7a57cb06d2d7、E455fe90ebee8、Eb0b0f698e5ff、Ecdb5ac692270、E0e1e4bb66153、Eb1e4240ed69f
- 治理帳的 32 碼十六進位是留痕去重用的 `uuid4().hex`,不是憑證:Edc7eb159b664、E212a25f1fad7、E5fed4ef99611、E2844f0ad2105、Ebaa2bc99aa3d、Eb5d9bc1c23fa、E163770b20799、Ed32125b94417、E1b800aaed003、Ed9b5d8e61eef
- 證據包另註明有 1 支太大或讀不到的檔、3 筆合併提交沒掃,這部分**未驗**。

我的席位目錄已用指定的字面指令刪除。原專案工作樹只讀,沒有改動。
