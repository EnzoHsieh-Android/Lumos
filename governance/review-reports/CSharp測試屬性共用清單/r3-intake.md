# r3 收貨紀錄(CSharp測試屬性共用清單)

## 席位收貨(六席全部交回後一次寫入)

審材:`r3-snapshot.md`(sha256 98a60f482997ef9aea048e167a68f2667c3f53bc567898c57595dd81abea31b5,253 行);修訂輪另附 `r3-delta.patch`(第二輪折入的計劃差異,279 行)。這是上限的最後一輪。

席位與報告(全部 sonnet;外家未派,結論是「只有同一家模型審過」):正確性 5 條(major 0)、邊界 3 條(major 0;第 4 項是「已跑、不是 finding」的參考,不入帳)、整合 6 條(major 0)、資源併發 6 條(major 3)、回滾 6 條(major 1)、架構對齊 0 條(clean;⚠ 2 條交編排者)。共 26 條,major 4。

圖譜鏡頭:派工前一刻暖鏡頭,逐席依序派;六席逐字稿都有「lumos 自動附加」段(各 2 處)。

收貨四道:
- report-normalize:五份已是正規化格式。架構對齊席檔首寫成 `severity: none`(不在允許值內),退回該席,它只把第一行改成 `severity: clean` 重交,其他一字未改;重存後正規化通過。
- quote-check:六份全數錨定。
- refcheck:五份 missing 0;整合席 missing 1 是 `configs/ast-grep/csharp-choice/rules-choice/api.yml`(只在選擇點那批,`git cat-file -e cdd0f361d:` 確認存在),已知。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

席位越界:邊界席自承用 `git -C <l3> grep` 查函式名時,輸出順帶印出禁讀的 `r1-intake.md` 一行與 `r2-delta.patch` 幾行;它說結論沒用到。`r2-delta.patch` 的內容已包含在本輪可讀的 `r3-delta.patch` 範圍之前的版本裡,`r1-intake.md` 那一行是第一輪的重現紀錄;編排者判不影響獨立性,照收。下一次派工詞補一句「`git grep` 一律帶路徑限制排除 `governance/review-reports/`」。正確性席在自己的臨時目錄留了原型檔(准許範圍內);編排者收齊後先 `lsof +D` 確認沒有程序開著,再用字面路徑刪掉整個迴圈臨時目錄。資源併發席的記憶體實驗最高 3084MB,在 4GB 紅線內。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾。架構對齊 0 條,⚠ 兩條見〈判讀〉。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現 | 結果 |
|---|---|---|---|
| R3 | 照規格形狀的屬性本體(每個字元一個分支、字串有自己的量詞)會讓記憶體隨屬性內容線性膨脹 | 自寫照規格形狀的正則(本體 `(?:一般字元\|字串\|一層方括號){0,1000}`),餵 N 支各含 400 個 1000 字字串的 `[TestCase(…)]` 再接方法,量 `ru_maxrss` 增量 | HIT:N=1 47MB、N=2 94MB、N=4 185MB(約每 0.4MB 輸入 47MB);本 repo `scripts/lumos` 的 `_strip_c_comments` 上方註解記過同型事故(32MB 字串要 4GB,改展開式) |
| R1、R2 | S4 的倍率判法對上限大小沒有分辨力、牆鐘在機器忙時會翻紅 | 推理核對:輸入行數超過鏈上限後耗時正比於「輸入×上限」,加倍比恆為 2,上限選 128 或 4000 都過 | HIT(邏輯成立,編排者沒重跑耗時;結論不依賴精確秒數) |
| RB1 | 比對那份退掉時,共用的 S5 測試裡比對那半的斷言沒人清 | 讀 `Projects/CSharp測試比對_計劃.md` 〈回退〉(第 545 行起)與全文找 `t_bound_tests_cs_attr_names_single_source` | HIT:兄弟全文 0 處提到這支測試;〈回退〉第 5 項只拆 `t_tq_guard_cs_*` |
| I1 | 規格閘留痕推送閘對 NUnit、MSTest 綁定會從「找不到、只記一句」變成「真跑、可能擋」 | 讀選擇點那批 `scripts/lumos` 規格閘留痕段:`"real" if m in methods_for(pl) else "dangling"`,`done and gone` 時只記「留痕裡的測試找不到」並把 dangling 剔除 | HIT |
| I2 | `attr_hint` 只在 `doctor` 印,推送閘的偽證據訊息不印 | 選擇點那批 `git grep attr_hint`:讀者只有 `cmd_doctor` 一處;`_run_bound_tests` 的 fake 訊息是固定字串 | HIT |
| I3 | `slim/` 已凍結,另有測試釘住它的行 | 讀 `slim/FROZEN.md` 首行;`scripts/test_lumos.py` 有 `t_slim_skill_reference_scan_assertions` | HIT |
| I4 | 兄弟寫出的預篩全文少 `SkippableFact` | 讀兄弟第 83 行 | HIT:名字清單沒有 `SkippableFact`,靠前面 `[[:alnum:]_]*` 吃掉 `Fact` 結尾的名字,實際是常數的超集 |
| C1 | 「`[TestCase]` 連 87 行」與語料不符 | corpus-cs `Sonarr.git` 的 `SingleEpisodeParserFixture.cs`:緊鄰連續 `[TestCase` 行最長 87;略過空行與註解行後,`should_parse_single_episode` 前共 181 個 | HIT(兩個數字都對,口徑不同;剝完註解後讀者看到的是 181 個連在一起) |
| RB4 | 「release 線只前滾」沒有出處 | `git branch -r` 有 `Lumos/release`,最後一次提交 2026-09-07;`Projects/全repo審視_計劃` 第 7 項寫明對外發布線(release 分支、tag)裁定後未落地 | HIT:這句沒有依據,實際分發以安裝方式為準 |

其餘條目(C2–C5、B1–B3、I5、I6、R4–R6、RB2、RB3、RB5、RB6)是讀計劃本文或讀席位附的 file:line 就能確認的缺漏與實測;編排者逐條讀過。B1、C2、R5 的行為是席位用照規格自寫的原型與選擇點那批 `_cs_strip_spans` 副本跑出來的,編排者沒重跑;失敗方向都已寫明。

### 判讀

- 觀察與判準分開:
  - R3 觀察成立(編排者重現)。判準不採「加記憶體斷言就好」,改形狀:本體與字串改寫成展開式(一般字元一段一段用單一字元類吃,只有遇到內層方括號或字串時才進群組),這樣每個迭代吃的是一整段、不是一個字元,狀態格數只跟內層方括號與字串的個數有關;同時把內層方括號與字串的個數也設上限。這是 repo 自己記過的解法(`_strip_c_comments` 上方註解);佔有式在這裡仍不採(`TEST_METHOD_RE` 是模組層常數,舊 Python 載入要能印出版本說明),展開式本身不用佔有式。S4 另加一列記憶體:用 `tracemalloc` 量峰值,最壞輸入不超過固定上限。
  - R1 觀察成立。判準:改用 `time.process_time()`(只算這個程序的 CPU 時間,別的程序搶 CPU 不會算進來)、取三次最小值、輸入放大 4 倍時耗時少於 8 倍(對齊本 repo 先例 `t_arch_target_rule_show_many_fields_linear` 的倍率,不另立 2 倍配 3 倍)。
  - R2 觀察成立。判準不採絕對秒數(絕對秒數同樣受機器影響),改成上限寫成具名常數,S4 斷言每個常數落在「下限 ≤ 值 ≤ 天花板」(天花板=下限的 2 倍),這是確定性的、不受機器忙閒影響。
  - R4、C3、R5(計數口徑)合併:所有上限一律數「字元」(本體=方括號之間的全部字元,含名字與小括號;指令行=從 `#` 到行尾、不含換行字元);屬性鏈數的是「屬性」個數,夾在屬性之間的預處理指令行不占名額,但每兩個屬性之間至多 2 行。
  - C4 觀察成立:有界量詞清單補上命名空間前綴段數、名字長度、空白。
  - I1 觀察成立,判準照席位:同步清單補「經 `methods_for` 間接讀同一份集合」的讀者,預期值表加規格閘留痕那列,發布說明提一句。
  - I2 觀察成立。判準:推送閘偽證據訊息也帶 `attr_hint`(只多印一句說明、不改擋放行),讓被擋的人在推送當下就看到自設正則這條出口。
  - R6 觀察成立:S3 與 `attr_hint` 的說明寫明自設正則要用有界量詞才過得了 `_safe_user_regex`,S3 加一列「用範例寫法的自設正則被採用」。
  - RB1 觀察成立:這份〈回退〉補反方向(比對那份退時,S5 測試裡比對那半的斷言由比對那份的回退一起拿掉),兄弟〈回退〉第 5 項同步補一句。
  - RB4 觀察成立:「release 線只前滾」刪掉,改寫成「回退何時到消費專案看安裝方式」。
- 架構對齊 ⚠ 兩條:
  - Java 那列不動、只在 C# 列加 `custom_regex_strip`:維持第二輪代裁(已寫回頭條件)。
  - 範圍 3 新增的 `WHY:` 行要帶 `[出處:]`、`[因:]`:不算發現,折入時順手寫明欄位(改稿時照專案格式寫齊)。
- 重複報的同一件:R4=C3(1000 字元單位);R5=C3(指令行算不算鏈);C4 與邊界席效能提醒同族;RB6 與 I6 同指總綱第十一、十八項。

### 先查世界

這是第三輪。組一(效能與上限)與組三(回退)三輪連續出現,本輪都有 major,加方向行。

- 組一(效能、上限、記憶體;R1–R5、C3、C4):
  PRIOR-ART: CPython `re` 對重複群組每個迭代都存一格回溯狀態(https://github.com/python/cpython/issues/80040 、https://www.python.org/pipermail/python-checkins/2022-April/175775.html);regular-expressions.info 寫明量詞每次重複前都存一個回溯位置,解法是佔有式或展開式(https://regular-expressions.info/catastrophic.html);Sonar 規則 RSPEC-5852 建議已知次數時用有界量詞(https://rules.sonarsource.com/python/type/Security%20Hotspot/RSPEC-5852)。時間量測:PEP 418 寫明 `time.process_time()` 是這個程序的使用者加系統 CPU 時間(https://peps.python.org/pep-0418/)。採用:展開式、有界量詞、CPU 時間、常數範圍斷言。
  方向:判不準 — 三輪都在同一支大正則上補量詞與判法,形狀本身(一支正則同時做括號配對、字串跳過與屬性鏈)是複雜度的來源;另一種形狀是先用簡單正則找屬性起點、再用線性掃描器跳過屬性鏈、最後用簡單正則取方法名。但 `method_re` 是 profile 的介面(專案可用 `test.method_regex` 換掉、讀者都呼叫 `findall`),換成掃描器要改 profile 介面與所有讀者,超出這份範圍。查了「regex vs hand-written scanner balanced brackets attributes」「Roslyn source generator test discovery attribute scanning」,沒找到在零依賴前提下的現成做法。這一點攤給人裁(見本輪收尾回報)。
- 組三(回退;RB1–RB6、B2):
  PRIOR-ART: 拿掉功能開關時要連設定、用到它的程式與只為它寫的測試一起清(https://martinfowler.com/bliki/FeatureFlag.html);有依賴的變更先退依賴者(第二輪引的 https://support.liquibase.com/hc/en-us/articles/43904501295643)。
  方向:對 — 兩個來源都支持「回退清單逐項列連帶物、雙向都列」;兄弟〈回退〉已是這個形狀(https://martinfowler.com/articles/feature-toggles.html 、https://martinfowler.com/bliki/FeatureFlag.html),這份照抄形狀補齊反方向。
- 組二(下游讀者與出口提示;I1、I2、R6):repo 內查證,沒有對外查。
- 組四(文件與兄弟一致;I3–I6):repo 內查證,沒有對外查。
- 組五(正則細節;C1、C2、C5、B1、B3):`global::` 別名限定詞依 C# 規格(https://learn.microsoft.com/dotnet/csharp/language-reference/operators/namespace-alias-qualifier)。

### 處置

26 條全折,放行 0 條。

### 代決(工具內部取捨,編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核)

1. 本體與字串改展開式,內層方括號與字串個數設上限;S4 加 `tracemalloc` 峰值列。
2. S4 改 CPU 時間、三次取最小、4 倍輸入對 8 倍門檻;上限寫成具名常數,測試斷言落在下限與天花板(下限 2 倍)之間。
3. 上限一律數字元;屬性鏈數屬性,指令行不占名額、兩屬性間至多 2 行。
4. 推送閘偽證據訊息也印 `attr_hint`。
5. `slim/` 不改(已凍結)。
6. `_cs_test_attr_pattern()` 加一個選填參數放額外名字(比對那半的自訂屬性用)。
7. 屬性名前綴認 `global::`。
8. 總綱第十一、十八項把「懸空」改成「偽證據」(只改這兩處用字)。

### 折入後核對(改稿代理交回後)

- 五組都折進計劃;兄弟 `CSharp測試比對_計劃` 只改第 1 步 `git grep -E` 那句與〈回退〉第 5 項;總綱 `CSharp測試守衛_計劃` 只改第十一、十八項的「懸空」用字。三份 lint 0;spec-gate rc0(依據來源 23 列、預期值表 38 列;條款綁的測試尚未寫故懸空只提醒);refcheck missing 0;prose-lint 0。
- 改稿代理照程式改寫、編排者核對後採用的幾處:
  - CPU 時間與三次取最小值不是先例的做法(先例 `t_arch_target_rule_show_many_fields_linear` 用牆鐘、量一次),計劃只把「4 倍對 8 倍」歸給先例,CPU 時間與取最小值寫成這份另加、出處引 PEP 418。本紀錄〈判讀〉的寫法本來就只把倍率歸給先例,不改。
  - REVISIT 加了 RB5 那條後共四條,〈回退〉第 5 步列四條(規格寫三條)。
  - 字串個數上限:記憶體那列要 40 個字串照認,寫成「上限要容得下 40 個」,其餘由實作定。
  - 依據來源兩列原引本紀錄,本紀錄還沒進 HEAD、spec-gate 不收,改成網址與讀碼。
- 改稿代理自承前三處(摘要、白話、RETIRE-IF)是用 python 內嵌腳本替換,超出「只用 Read/Edit/Write」;它有逐條斷言命中次數,編排者讀過 diff,內容與規格一致,照收。
- 預期值表指紋 b9f75da6cb75;實作前要人簽核(`lumos signoff … --expected`),這份現在只做設計,不簽。
