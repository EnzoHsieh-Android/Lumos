severity: clean

沒有 finding,所以沒有引句。下面是我實際對過的東西。

**合併後的 README、ARCHITECTURE、手冊 06、reference.md**
- `python3.14 scripts/lumos --help` 的頂層命令數出來是 110。`ARCHITECTURE.md` 的標題、流程圖根節點、圖後注腳、`skills/lumos-project-notes/reference.md` 第 120 行,四處都寫 110,沒有互相矛盾。
- `test-tools` 在 `--help` 的說明表有一列(第 112 行)。`ARCHITECTURE.md` 的「巡檢/治理」節點也列了。
- `README.md` 與 `README.en.md` 第 342 行各有一條,中英內容對得上,各只出現一次,沒有重複或殘留。`ARCHITECTURE.md`、`README.md`、`README.en.md` 三個檔裡都找不到衝突標記。
- 手冊 06 第 26 行那一列講的行為都對得上程式。三種用法 `--file`、`--stack`、`--situation` 存在,`LUMOS_TEST_TOOLS_HINT=0` 關閉也存在,「不擋、不安裝、不改專案」也成立。
- `skills/lumos-project-notes/commands/06-代碼審與推送.md` 把 situation-rule 的觸發寫成「綁的測試沒紅時」。計劃寫的是「殺傷力判定是存活」,兩者指同一件事,只是措辭不同。我判定不構成 finding。
- 手冊、README、reference.md 全都沒有舊的「整行註解」說法。

**修補本身的行為證據**
- 我用 `--stack kotlin --situation ui` 實跑 `lumos test-tools`,回傳碼 0。輸出有「專案還沒有」和「要另外裝」兩種標示、查證日期、「只是建議」的結尾句。
- 建議表第一個放 Maestro 的 `install` 說明,建議表和調研筆記的工具清單一致(`t_test_tools_note_in_sync` 過)。
- 我在臨時目錄複製了建議表,把 `=== stack kotlin` 改成 `=== stak kotlin`。回報是「內文第 5 行……(行號從檔頭的授權行與說明註解之後起算)」。對照檔案,`=== meta` 在第 17 行、壞塊頭在第 21 行,所以第 5 行正確。
- 建議表(`scripts/templates/test-tools.md`)的檔頭說明那句「內文第 N 行是從這段說明註解之後的第一行起算」與程式一致。
- `t_test_tools_project_scan`(21 過)、`t_test_tools_note_in_sync`(5 過)、`t_test_tools_data_format`(32 過)都是全綠。
- `_VENDORED_TREE_FILES`(`scripts/lumos` 第 39308 行)帶了 `scripts/templates/test-tools.md`。

**建議表的事實**
我只上網核對了 Google 官方 Compose 預覽截圖測試那頁,內容符合,沒有說錯的地方:
- 頁面有「standalone plugin 不再維護、改用 AGP 9.5 以上的測試套件」的警告。
- 完整 IDE 整合要 AGP 9.0 以上。
- 只跑 Gradle 任務要 AGP 8.5.0 以上。

調研筆記第 93 行、建議表 Roborazzi 的 `avoid`、計劃的補充說明三處的版本門檻互相一致,而且與官方頁一致。

**未驗範圍**
- 沒有逐一查其他工具的套件座標與版本。
- 沒有實測新舊版 lumos 互讀(消費專案沒有建議表或只更新了 lumos 沒更新 templates)。
- 沒有跑修前版本對照。這一輪我沒找到會讓修前修後結果不同的失敗案例,所以也沒有可歸因的 finding。

**三問**
1. 原問題的修復效果:我看到三項行為證據,分別是行號說明實跑、註解案例的測試全綠、註解剝法已經分流。
2. 修補處的正常、錯誤與相鄰路徑:我讀過的部分都成立。
3. 新發現的同一案例修前修後結果:無新發現,不適用。

臨時目錄 `/tmp/lumos-seat-work/code-寫不出測試時跳出工具建議/整合-sonnet` 已刪除。
