severity: major

對照過的項目:跑了 `lumos test-tools` 的 `--help`、`--stack kotlin --situation ui`、不帶參數、`--file`、`--file` 加 `--stack`、`--situation` 單獨給、情境打錯、`../x.kt`,以及「只有新 lumos、沒有 templates」的舊消費專案。跑了 `-k t_test_tools`(95 項全過)和 `-k t_docs_command_count`(紅)。另外讀完整份 diff,逐項核對 README 中英、ARCHITECTURE.md、reference.md、06 手冊、計劃、系統節點、驗證紀錄、調研筆記與建議表。固定席節點沒有附上,所以圖譜鏡頭的逐條必答不適用。

## F1 `t_docs_command_count` 在這個提交上是紅的:reference.md 一檔同時寫 109 和 110
severity: major
blocking: 是
引句:「**`commands/INDEX.md`**(本 skill 目錄下)是 109 個指令的總目錄」
file: `skills/lumos-project-notes/reference.md:1267`

reference.md 第 120 行改成「110 個頂層命令」,但第 1267 行還寫 109,這行不在 diff 裡。`lumos --help` 的 choices 實數是 110。

重現:
```
python3.14 scripts/test_lumos.py -k t_docs_command_count
```
輸出:`✗ skills/lumos-project-notes/reference.md 命令數與 argparse 同步  claim={'109', '110'} actual=110`

這支測試屬文件子集,推送前閘與 CI 都會跑,所以會擋推送。順帶一件:`commands/INDEX.md` 第 38 行「代碼審與推送」那列的指令清單沒有加 `test-tools`。06 手冊那列有加,但從索引找不到它。這件只算 minor。

## F2 Maestro 在完整說明裡被標成「不用裝」
severity: major
blocking: 是
引句:「name: Maestro(在模擬器或實機上跑整條操作流程)」
file: `scripts/templates/test-tools.md:1158`

建議表檔頭規定:`have` 不寫就等於「不用裝的做法」。Maestro 沒有寫 `have`,實際輸出是 `▸ Maestro(...) [不用裝;查證時最新 CLI 2.14.0]`。Maestro 要另外裝 CLI,`cost` 欄只提到裝置和 APK,沒提到要裝 CLI。同一個畫面上 Robolectric 標「專案還沒有」,Maestro 標「不用裝」,會讓人以為 Maestro 零成本。這是建議表的技術事實錯誤。

重現:
```
python3.14 scripts/lumos test-tools --stack kotlin --situation ui
```
(輸出:`▸ Maestro(在模擬器或實機上跑整條操作流程) [不用裝;查證時最新 CLI 2.14.0]`)

## F3 Room 記憶體資料庫的「專案已經有」判斷依據錯了
severity: minor
blocking: 否
引句:「have: androidx.room:room-testing | room-testing」
file: `scripts/templates/test-tools.md:1252`

`room-testing` 是 Room 的 MigrationTestHelper 那個套件,不是 `inMemoryDatabaseBuilder` 需要的東西。`inMemoryDatabaseBuilder` 在 `room-runtime` 裡,同一列的 `cost` 也寫「不用多裝」。

兩種情境都會出錯:
- 專案沒有 room-testing:會被標「專案還沒有」。
- 專案有 room-testing(只做 migration 測試):會被當成「已經有記憶體資料庫方案」,而這個情境的短建議因此不印。

這是建議表裡的事實問題,不是文件不一致。

## F4 reference.md 說「110 個」,INDEX 說「109 個」的總目錄,加上 06 手冊新增一列,三處沒對齊
severity: minor
blocking: 否
引句:「`test-layers` `test-tools`(寫不出會紅的測試時,依棧別與情境列可以考慮的測試工具)」
file: `skills/lumos-project-notes/reference.md:120`

這一條只是補充 F1:新指令登記了 HELP_WHEN、reference.md 第 120 行和 06 手冊,但漏了 reference.md 第 1267 行與 INDEX.md 的指令列。

## F5 舊消費專案只更新 lumos、沒更新 templates 時,錯誤訊息沒有指路
severity: minor
blocking: 否
引句:「建議表讀不了回 2 並講原因」
file: `docs/lumos-toolchain-knowledge/Projects/寫不出測試時跳出工具建議_計劃.md:316`

我把新 lumos 單獨複製到沒有 `templates/` 的目錄再跑。`lumos test-tools --stack kotlin` 回傳 2,訊息是「建議表 scripts/templates/test-tools.md 讀不了:讀不到建議表(FileNotFoundError)」。

這個行為符合計劃,而且兩個自動時點在這種情況下靜默不印,是對的。但使用者看到的是 `FileNotFoundError`,沒有提示跑 `lumos update` 補檔。

## F6 Roborazzi「不該用」欄的 AGP 版本只寫 9.0,調研筆記是 9.0 與 9.5 兩個數字
severity: minor
blocking: 否
引句:「Google 官方的 Compose 預覽截圖測試要 AGP 9.0 以上」
file: `scripts/templates/test-tools.md:1173`

調研筆記寫的是:獨立外掛已停止維護,建議改用 AGP 測試套件,要 AGP 9.5 以上;外掛本身要 9.0 以上。建議表只留了 9.0,沒說外掛已不再維護,精度比調研筆記低。

## 其他核對結果

- 隨工具複製的清單 `_VENDORED_TREE_FILES` 有帶上 `test-tools.md`。`_vendored_pending` 會把它帶進消費專案,位置與 `Path(__file__).parent/templates` 對得上。
- 計劃 S1 到 S7 綁的測試名在測試檔裡都找得到,對應的測試全過。
- 建議表與調研筆記的 21 個工具代號、推薦順序與「不該用」說法沒有互相矛盾。
- 計劃範圍、不做、回退、天花板之間沒有矛盾。
- 新筆記的 WHY、PITFALL 必有鍵、REVISIT 與家節點都符合 CLAUDE.md 規則,沒有逐字可引的違規。
- WebApplicationFactory 的 Program 可見性、SQL Server 映像的 arm64 支援兩項:調研筆記自己標了「沒驗」,我也沒能查證,所以不報。
