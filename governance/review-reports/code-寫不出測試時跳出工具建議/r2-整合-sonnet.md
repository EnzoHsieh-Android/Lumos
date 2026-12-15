severity: minor

這一席沒有找到會讓人做錯操作的文件不一致,只有兩條 minor 的說明問題。

## F1 驗收條款 S6 的字面跟修補後的行為不符
severity: minor
blocking: 否
引句:「- [S6] 當檔名帶控制字元、建置檔超過 200 支、單檔超過 512 KiB,短建議 應 不把控制字元原樣印出,而且 應 只讀到上限為止不出錯 [test:t_test_tools_bounds] [scope:3]」
file: `docs/lumos-toolchain-knowledge/Projects/寫不出測試時跳出工具建議_計劃.md:107`

- **文件怎麼說:** S6 寫「只讀到上限為止」,綁的測試 `t_test_tools_bounds` 的說明也是「單檔超過 512 KiB → 只讀到上限」。
- **實際行為:** 修補後超過 512 KiB 的檔整支不讀。同一份計劃的〈實務隱患〉和 `Systems/test-tool-hints` 都寫「整支不讀」。
- **綁定測試分不出兩種行為:** `t_test_tools_bounds` 只驗大檔後段的字樣認不到,新舊兩種讀法都會過。「整支不讀」只有 `t_test_tools_read_limits` 守,而它沒綁到任何條款。三個月後接手的人照 S6 讀,會以為是讀前 512 KiB。
- **歸因:** 有證據的修復回歸,前提是條款是這次修補才變不準的。修前版本(`d9830836b`)的 `_test_tools_blobs` 是 `buf[pos:pos + min(size, _TEST_TOOLS_MAX_BYTES)]`,確實只取前 512 KiB,所以修前條款是準的。修補改了行為但沒改條款。
- **查證:** 我在修後版本跑 `python3.14 scripts/test_lumos.py -k test_tools`,結果 144 過 0 失敗。這證明測試沒紅,不證明條款貼切。

## F2 建議表壞掉時的錯誤行號對不上檔案行號
severity: minor
blocking: 否
引句:「行號從載入時剝掉授權行與開頭說明註解之後起算(_test_tools_load 走 _note_template_fill),所以訊息寫「內文第 N 行」。」
file: `scripts/lumos:75628`

- **怎麼重現:** 我把消費專案副本裡的 `=== stack kotlin`(檔案第 20 行)改成 `=== stak kotlin`,再跑 `python3.14 scripts/lumos test-tools --stack kotlin`。
- **輸出:** 印出「擋下:建議表 scripts/templates/test-tools.md 讀不了:內文第 5 行:塊頭看不懂」。
- **落差:** 實際壞在第 20 行,差了授權行加表頭註解的長度。建議表檔頭只說明格式,沒說行號怎麼算,照訊息去找的維護者會找錯行。
- **歸因:** 有證據的修復回歸。修前版本自己讀檔,行號是檔案行號;修補改走 `_note_template_fill` 剝掉檔頭後才起算,是這次修補引入的。

## 三問的回答

**1. 原問題的修復有什麼行為證據?** 只能說修補後的行為有測試守,不能說修前的問題已獨立量過。
- 超過 512 KiB 的檔:`t_test_tools_read_limits` 驗證整支不讀,字樣在開頭也認不到。
- 被點名的檔:十二支檔只用兩批讀完,spy 驗證每批都帶單支與整批上限。
- 路徑淺的建置檔先讀:兩百支深層模組加一支 `gradle/libs.versions.toml`,仍認得到 Robolectric。
- Maestro:`lumos test-tools --stack kotlin --situation ui` 實跑印出「要另外裝 Maestro 命令列工具,建置檔裡認不到」,不再標「不用裝」。
- 我沒有重跑修前的記憶體與耗時數字,那些是計劃裡轉述上一輪的量測,未判定。

**2. 正常、錯誤與相鄰呼叫路徑是否仍成立?**
- **三種用法:** 唯讀指令的 `--file`、`--stack` 加 `--situation`、不帶參數都跑得起來;`--stack kotlin --situation ui` 與 `--situation db` 的輸出符合文件。
- **choice-kill 與 situation-rule:** 它們的測試(S5、S4 那幾組,含弱證據與例外照吞)全過。
- **消費專案副本:** 把 `scripts/lumos` 連同 `scripts/templates/test-tools.md` 複製到暫存 repo,能讀到表。拿掉表時回 2,並講「少了就重跑安裝或 lumos update」。
- **新舊互讀:**
  - 新 lumos 搭修前舊表時,Maestro 會標成「不用裝」。
  - 舊 lumos 讀新表時,表裡的 `install` 鍵不被認得,印「第 41 行:tool 塊不認得的鍵」並回 2。
  - 這兩種只在 lumos 與表版本分開更新時發生,兩者隨同一批安裝複製,我不當 finding。
- **其他核對:**
  - 指令總數、README 中英兩份、`ARCHITECTURE.md`、`reference.md`、手冊 06 那一列和 `_VENDORED_TREE_FILES` 都對得上。
  - `CHANGELOG.md` 與 `INDEX.md` 沒提,但 CHANGELOG 本來只記發版。
  - 調研筆記跟建議表在 Maestro、Room、Roborazzi 的說法一致。

**3. 同一案例在修前、修後的結果?**
- **F2:** 修前行號是檔案行號,修後是剝掉檔頭後的行號。我沒用修前版本實跑,這條是讀碼判斷。
- **F1:** 修前的讀法是取前 512 KiB,修後是整支不讀。
- **大檔字樣在開頭:** 修前認得,修後認不到,這是故意的。

**已查的建議表事實,沒發現講錯:**
- Maestro 要 Java 17 以上(官方頁原文「Java version 17 or higher」)。
- NuGet 套件名:`Microsoft.AspNetCore.Mvc.Testing`、`Microsoft.Extensions.TimeProvider.Testing`、`Testcontainers.MsSql`、`NSubstitute.Analyzers.CSharp`、`Microsoft.EntityFrameworkCore.Sqlite`。
- 其他:`room-testing` 是測資料庫升級用的,`mockwebserver3` 是 OkHttp 5 的新名,`ktor-client-mock`,Moq 4.20.0 的 SponsorLink 事件。這幾項只比對了自己的知識,沒上網逐條查。

**未驗範圍:**
- 本席沒有重跑修前版本的記憶體與耗時。
- 沒有逐項核對驗證紀錄的「53 種」改壞數字。紀錄內 54 減 2 等於 52、其餘 49 加重跑 4 等於 53,算式對不上,但我無法判斷是不是中途多加了一種。
- 沒有網查 Roborazzi、Turbine、1.11.0 這類版本號。
- 圖譜鏡頭沒有固定席節點,我自己翻 diff 判斷:
  - **`Systems/test-tool-hints`:** 只新增一條 WHY(認「專案已經有」)並改寫一條 WHY(批次讀取)。必有的 `[出處:]`、`[因:]`、`[test:]` 都在,測試名也都存在。
  - **新增的殘留:** 行尾註解與區塊註解仍會被當成已經有,已寫在 WHY 的 `[代價:]` 與計劃〈實務隱患〉,沒有新增沒登記的殘留決策。
  - **REVISIT:** 原有的 REVISIT 仍在,沒新增要補的。

我已刪除自己的暫存目錄 `/tmp/lumos-seat-work/code-寫不出測試時跳出工具建議/整合-sonnet`,沒有改 repo 裡任何檔。
