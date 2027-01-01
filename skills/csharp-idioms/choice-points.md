# C# 選擇點(csharp-idioms 的參考檔)

改到 `.cs` 正式碼、要跑選擇點,或要寫 `run_cmd` 與測試綁定名時讀;`SKILL.md` 是入口。

## 選擇點

「改動選擇點」這道檢查([[Projects/改動選擇點都要有需求守住_計劃]]):改到的每一行,工具挑一個「長得很像、編得過、行為卻不同」的壞寫法換上去(例:`>` 換成 `>=`、`First` 換成 `FirstOrDefault`),跑這次碰到的計劃條款綁的測試。測試紅了表示有需求守住這一行;照綠表示沒有需求在看,推送前要人處置。操作流程(`choice-points` → `choice-kill` → 存活判讀與處置)跟 Kotlin 同一套,寫在 lumos-code-loop 的 `choice-points.md`;這一節只寫 C# 專屬的部分([[Projects/CSharp選擇點回指_計劃]])。C# 的選擇點表在同資料夾的 `checks-catalog.md`(列號 `CS-` 開頭,乾節點 `CA-` 開頭)。

**怎麼打開**:要在 `.lumos/config.json` 明寫 C# 測試平台才會被要求。沒有設定檔、沒寫、profile 名打錯的專案,工具內部雖然會退回 `csharp-xunit` 當預設,但那不算宣告:選擇點不要求、不判,列出選擇點時會講幾支沒查。

單平台(設定檔是標準 JSON,工具用 `json.loads` 讀,不能寫 `//` 註解——照抄下面的區塊就好):

```json
{ "test_profile": "csharp-xunit",
  "test": { "run_cmd": "dotnet test --filter FullyQualifiedName~{method} --blame-hang-timeout 120s --blame-hang-dump-type none" } }
```

多平台(`platforms` 裡每個平台的 profile 名都要是工具認得的,有一個打錯就整份不算宣告):

```json
{ "default_platform": "api",
  "platforms": {
    "api": { "profile": "csharp-xunit", "root": ".",
             "run_cmd": "dotnet test --filter FullyQualifiedName~{method} --blame-hang-timeout 120s --blame-hang-dump-type none" } } }
```

另外要裝 ast-grep(`brew install ast-grep`);沒裝時 `choice-points` 回 3、推送那一道會擋(訊息第一行就是安裝指令)。

**生效日**:C# 有自己的生效日(工具裡的常數),碰到的計劃都比它早就不要求。以前可以用環境變數 `LUMOS_CHOICE_SINCE_CSHARP` 改這一天,現在只有 lumos 自己的測試認;還設著的話,推送時會印一句「這個設定已無效」。

**`run_cmd` 怎麼寫**:

- 一整條 shell 命令字串,用 `{method}` 放測試名;讓 `dotnet test` 自己還原、自己建置。暖身、基準跑的都是這條指令原樣。跑壞法時只有一種情況工具會動它:同一處壞法配第二支以後的測試、而且工具確定上一次建置的就是同一份壞版(上一次有結果、沒逾時、沒有編譯錯誤、檔案修改時間有錯開),會在 `dotnet test` 後面加 `--no-build` 沿用那次建置,省掉重複編譯;沿用那一次沒有結果就照原指令重跑,判定只看原指令那一次。整套一起跑(沒有 `{method}`)、包裝腳本、一條指令裡有兩處 `dotnet test` 的寫法不沿用。懷疑沿用判錯時設 `LUMOS_SKIP_CHOICE_CS_REUSE=1` 關掉重跑(只認 `1`)。你自己在 `run_cmd` 寫 `--no-build` 照舊會被開跑前檢查擋下(見下)。
- **存活寫回成子條款時父條款怎麼來**(`situation-rule --point`):C# 不做逐測試覆蓋,帳上沒有「經過這一行的條款」,所以父條款候選來自**計劃範圍**——這支檔的家節點(Systems 底下管這支檔的那篇筆記)連到計劃〈範圍〉的哪幾項、那幾項底下帶 `[scope:N]` 的條款。恰好一條就自動寫成它的子條款,兩條以上會擋下請人帶 `--parent S<n>`(候選照跟這次條款文字的相似度由高到低列,前 5 條印全文、其餘只列編號);範圍項沒有連到這支檔的家節點、或那幾項底下沒有帶 `[scope:N]` 的條款時沒有候選,**也會擋下**、列出這份計劃的頂層條款(不再安靜寫成最後一條):照訊息在範圍項補上家節點連結與 `[scope:N]` 再跑,或直接帶 `--parent S<n>`,真的要寫成頂層條款就明講 `--parent none`。需求缺口那一道(判讀第 1、2 層才寫、`--gap`)跟 Kotlin 相同。
- **開跑前檢查擋四樣**(只管選擇點這條路:`choice-kill` 與 `situation-rule --point`;合約測試閘與一般的 `guard kill` 不檢查)。擋下時不跑、離開碼 2、計劃與治理帳都不動:
  1. `--no-build`:壞法編不過時會拿上一次的舊 dll 跑出綠燈。`dotnet build && dotnet test --no-build` 這種自己先建置的寫法也擋。
  2. `--no-restore`:隔離工作樹沒有 `obj`,第一次跑一定要還原套件。
  3. `--blame-crash`、`--blame-crash-dump-type`、`--blame-crash-collect-always` 任一個:崩潰傾印沒有「不傾印」的寫法,壞法造成堆疊溢位時會寫出幾 GB 的檔。
  4. 帶了 `--blame-hang`、`--blame-hang-timeout`、`--blame-hang-dump-type` 任一個,卻沒有 `--blame-hang-dump-type none`;或任何一個 `--blame-hang-dump-type` 的值不是 `none`(先寫 `none` 再寫 `full` 也擋);值加了引號也擋(`--blame-hang-dump-type "none"`、`'none'`:這道檢查不解析引號、照字面比,值不要加引號,寫成 `--blame-hang-dump-type none`):每個掛住的壞法會寫一個幾 GB 的傾印檔。
- 檢查是在**整條指令字串上找字**(不解析 shell):選項名前後只要不是字母、數字、底線、連字號就算一個整詞,所以包裝指令、`cd x &&`、`bash -lc '…'`、括號子殼 `( … )`、緊接 `;`、`|`、`&&` 的都看得到(`--no-buildx`、篩選值 `Name~--no-build` 不算);代價是多擋:註解或引號字串裡剛好出現這些字(例:行尾註解寫「不要加 --no-build」)也會擋,把那個字拿掉就過。反方向:選項寫在專案自己的包裝腳本裡(`run_cmd` 是 `./test.sh {method}`)時工具看不到——`--no-build`、`--no-restore` 會讓暖身不過(基準不綠),傾印選項則擋不到,自己要顧。
- **強烈建議加 `--blame-hang-timeout <秒數> --blame-hang-dump-type none`**(兩個一起,過得了開跑前檢查)。有些壞法會讓測試掛住(迴圈條件換掉、等待換掉取消權杖);不加的話每個掛住的壞法要等到工具的逾時才收(基準耗時的 5 倍、下限秒數、暖身那次的耗時三者取大;冷建置慢的專案多半就是暖身那次的耗時,可能是幾分鐘),幾個掛住的壞法就會吃掉大半總時限,而且工具自己被強殺時,掛住的測試會變成孤兒一直佔著 CPU,要手動收掉。
- **多測試專案的方案不要帶 `RunConfiguration.TreatNoTestsAsError=true`**。專案骨架的預設指令 2026-12 起不再帶它(合約測試改讀結果檔判綁的那支有沒有跑過),舊設定自己帶的要從 `run_cmd` 拿掉;方案含兩個以上測試專案時,篩選對不到的那個專案會回離開碼 1,基準一定紅。基準不綠而 `run_cmd` 把它設成 true 時,工具會多印一句「多測試專案的方案帶這個旗標會讓基準變紅(篩選對不到的那個專案回離開碼 1),拿掉 TreatNoTestsAsError 再跑」。拿掉之後「篩選對不到測試卻離開碼 0」由下面「跑不出結果」那一道接住,不會被當成存活。
- 平台設定寫 `compile_check: true` 或 `coverage: true` 對 C# 平台沒有作用,各印一行提醒、其餘照跑(C# 不做合批編譯、不做逐測試覆蓋;合併快篩也只認 Gradle,每次印一行「這次不合併」)。

**選擇點這條路額外帶六個環境變數**(暖身、基準、每個壞法的子程序都帶;專案原本設了同名變數時以工具帶的為準,只有記憶體上限 `DOTNET_GCHeapHardLimit` 例外:你的環境已經設了就用你的值;合約測試閘帶其中五個、不帶記憶體上限那一個——那個上限是替跑壞法設的,合約測試跑的是正常程式;一般的 `guard kill` 六個都不帶):

| 變數 | 值 | 做什麼 |
|---|---|---|
| `MSBUILDDISABLENODEREUSE` | `1` | 關掉常駐的編譯程序:不關的話,上一個壞法的建置被逾時砍掉之後,常駐程序還會把壞版的 dll 寫回去,下一個壞法就在壞版上判定 |
| `DOTNET_CLI_USE_MSBUILD_SERVER` | `0` | 同上 |
| `UseSharedCompilation` | `false` | 同上 |
| `VSTestLogger` | `trx` | 讓測試平台把每支測試的結果寫成結果檔;工具讀檔裡的類別全名、方法名與結果來判「哪支測試紅了」,不讀主控台文字(語系、`-v q`、自訂顯示名稱都不影響) |
| `VSTestResultsDirectory` | 每次跑新建的暫存資料夾 | 結果檔寫到這裡,讀完就刪 |
| `DOTNET_GCHeapHardLimit` | `100000000`(十六進位,4GB) | .NET 的 GC 堆積上限:刪掉一句陳述的壞法可能讓測試一路吃記憶體(實測每秒約 1.7GB)直到逾時,有上限就提早失敗。大型方案編譯需要更多記憶體時,在自己的環境設一個更大的值(十六進位、不加 0x),工具不會蓋掉;設的是 `DOTNET_GCHeapHardLimitPercent`(百分比)或舊前綴的 `COMPlus_GCHeapHardLimit`、`COMPlus_GCHeapHardLimitPercent` 也算,工具就不帶這一個;設成空字串或空白不算(.NET 當成沒設,工具照帶) |

**綁定的測試名建議寫成 `類別.方法`**(例 `[test:OrderTests.Total_Negative]`;類別段可以再帶命名空間,巢狀類別寫 `Outer.Nested.方法`)。骨架指令的篩選是包含式的(`FullyQualifiedName~`),只綁 `Total` 會連別的類別的 `Total` 一起跑:只綁方法名、而基準那一次同名方法跑到兩個以上類別時,這條綁定**一律是弱證據**(不算殺掉、要人處置),訊息會請你改綁 `類別.方法`。泛型測試類別在結果檔裡的類別全名寫法沒有實測過,綁 `類別.方法` 對不上時同樣落到弱證據,這種類別先只綁方法名。

**會記成「跑不出結果」的情形**(都要人處置,不會記成殺掉也不會記成存活):

- **壞法編不過**:那一次的輸出有 `….cs(行,欄): error <代碼>` 這種錯誤行。C# 不像 Kotlin 會自動換同一行的下一個候選,每一筆都要人看:壞法本身不適用就 `lumos lint-waive choice:<檔>:<行> --note "不適用:<理由>"`。
- **沒有讀到任何測試結果**(不看離開碼,離開碼 0 也算)。工具印的原因:「沒有讀到任何測試結果:可能是篩選對不到測試、`run_cmd` 自己帶了 `--logger` 或 `--results-directory`、專案用的是 Microsoft.Testing.Platform、測試主機當掉、或綁定的測試被跳過(例如連線字串沒設定時的 SkippableFact)」。逐項:
  - 篩選對不到測試:綁定名打錯、或測試不在 `run_cmd` 跑得到的專案裡。
  - `run_cmd` 自己帶了 `--results-directory`,或自己帶了 trx 以外的記錄器(例 `--logger console`):結果檔不會寫進工具的資料夾。實測 `run_cmd` 自己帶 `--logger trx` 時工具的資料夾仍有結果檔、照常判(訊息字樣沒有分這兩種);最省事是兩個選項都不要帶。
  - 專案用 Microsoft.Testing.Platform(新的測試平台):這一版不認,它不走上面那兩個環境變數。
  - 測試主機當掉。
  - **綁定的測試全部被跳過**:結果檔裡被跳過的(`NotExecuted`)不算有結果;全部都是被跳過的就記跑不出結果,原因後面多一句「這一次有 N 筆結果、全部是被跳過的」。常見於要連資料庫的 `SkippableFact`:本機沒設連線字串時整支跳過,等於沒有測試在守。
- 逾時、基準不綠:跟 Kotlin 相同。落在暖身或基準的「沒有結果」照基準不綠記。

**沒碰到計劃被擋「無規格」時的出口**:生效日起,宣告了 C# 平台的專案改到 `.cs` 正式碼、卻沒碰到任何進行中計劃,推送前會擋「無規格」(跟 Kotlin 相同;這一擋在讀放行檔之前,逐行放行救不了)。

- 正路:補 `lands_in` 或連結,讓改動碰到計劃。
- 臨時要推(例如熱修):推送指令前面加 `LUMOS_SKIP_CHOICE=1`,只略過這一次。會留一筆帳、照樣列出要補的行,不算查過;這些行本機之後不會再看;專案的雲端流程接了 `lumos choice-ci` 的話,推分支會在雲端再擋一次、補好才會綠;直接推主線只會紅那一次,下次推送就不再看,當下就要補;沒接就要自己記得補。
- 用圖形介面或編輯器推送、環境變數帶不進去時:補 `lands_in` 讓改動碰到計劃,之後缺紀錄的行可以逐行放行。
- 缺紀錄而 C# 的建置環境在這台機器跑不起來(套件還原不了、開跑前檢查過不了又改不了 `run_cmd`):逐行放行標不適用,或這一次用 `LUMOS_SKIP_CHOICE=1` 略過。
- C# 型錄或規則包壞了(在工具鏈裡、專案修不了):用 `LUMOS_SKIP_CHOICE=1` 略過這一次,並回報工具鏈;圖形介面帶不進環境變數時,改在終端機推這一次。
- 某一支檔工具查不了(編碼不是 UTF-8、太大、掃太久、語法樹看不懂):先修那支檔;修不了就 `lumos lint-waive choice-file:<檔> --note "<為什麼查不了、怎麼確認過>"` 後提交放行檔。只放行這一版內容,檔一改就失效;查得了的檔不收。

**哪些檔不挑**:

- **自動產生的檔**:路徑裡有一段是 `Migrations`、`obj`、`bin`;檔名以 `.Designer.cs`、`.designer.cs`、`.g.cs`、`.g.i.cs`、`.generated.cs`、`ModelSnapshot.cs` 結尾;或檔案開頭的註解裡有 `<auto-generated` 或 `<autogenerated`(只看第一行程式之前的註解)。`choice-points` 與推送前那一道各印一行「略過(自動產生的檔):N 支有改動的檔」。`.editorconfig` 裡「這支檔是自動產生的」那種設定不讀;漏掉的用逐行放行處置。
- **測試檔**:平台版面設定認得的測試資料夾之外,把路徑的每一段(檔名先去掉副檔名)再用 `.` 切開,任一分段以大寫 T 的 `Test` 或 `Tests` 結尾,或某一分段剛好等於 `Testing`、`TestUtilities`、`TestUtils`、`TestHelpers`、`TestCommon`、`TestSupport`、`TestFixtures` 之一,就算測試檔(`OrderServiceTest.cs`、`MyApp.Tests/Orders/PricingFacts.cs`、`UITests.cs`、`MyApp.Tests.Common/Builders.cs`、`MyApp.TestUtilities/Fakes.cs`、`src/Shop/Testing/Fake.cs` 算;`Latest.cs`、`Contest/Foo.cs`、`MyApp.Testimonials/X.cs` 不算)。判法只看名字:不照命名的測試輔助檔(一般專案裡的 `Fixtures/OrderBuilder.cs`)會被當正式碼(多擋,逐行放行);正式碼的檔名剛好以 `Test` 結尾(`ConnectionTest.cs`)、或正式碼放在剛好叫 `Testing` 這類字樣的資料夾裡,會被當測試檔而不挑。
- **不是 UTF-8 的檔查不了,推送前會擋**:C# 編譯器吃得下 Big5、UTF-16 的原始檔,但工具不猜編碼(猜錯會把檔寫壞),只點名「編碼不是 UTF-8,沒檢查」。把檔存成 UTF-8(帶不帶位元組順序記號都可以);真的改不了才逐檔放行(做法見上面「某一支檔工具查不了」那條)。
- `using` 匯入行(`using var`、`using (…)` 這種陳述照算)、`namespace` 開頭的行、註解與字串裡的內容(含內插字串的洞)不挑;`#if DEBUG` 區塊裡的行照挑,存活時用放行處置。

**退版前把綁定改回方法名**:舊版工具(退掉這次改動的版本,或另一台還沒更新的機器)不會切點號,綁成 `類別.方法` 的 C# 條款會被判成懸空、擋下那份計劃。退版前(或要讓舊版的機器也過)先把這些綁定改回只寫方法名。找出它們:

```
grep -rnE 'test:[^]]*\.[^]]*\]' docs/<專案的知識圖譜>/
```

(列出綁定名帶點號的條款行,再挑出 C# 平台的。)改回方法名之後,同名方法跑到兩個類別的那些綁定會回到弱證據,這是退版的代價。只是這一次推不出去不必退版:用 `LUMOS_SKIP_CHOICE=1` 略過這一次。
