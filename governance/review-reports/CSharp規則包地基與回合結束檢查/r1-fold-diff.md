# l4 r1 折入改動對照

檔:docs/lumos-toolchain-knowledge/Projects/CSharp規則包地基與回合結束檢查_計劃.md(frontmatter 未動)

編號|改了哪幾處(節名)|改後關鍵句逐字
---|---|---
a1(+a4)|摘要、為什麼、PRIOR-ART、RETIRE-IF 撤除清單、範圍 1/2/4/6、不做、驗收條款 S1/S2/S11/S14/S16/S17/S20(+新 S21/S23/S24)、預期值表、回退、依據來源、〈舊否決比對〉、附錄 B|「C# 告警包目錄裡不放 `check.py`」「自檢走共用的 `configs/ast-grep/kotlin-android/check.py` 加 `--alert-pack` 參數模式」「預設值讓 Kotlin 行為完全不變」;S21「當不帶 `--alert-pack`(Kotlin 整套自檢)與 `--choice-pack` 跑共用 `check.py` 時,輸出與離開碼 應 跟加參數模式之前逐字相同」;S23「目錄裡 應 不存在 `check.py`」;S24 目錄對應嚴重度
c1|範圍 3、S4、預期值表 S4、要人裁 4、附錄 A、依據來源、實務隱患、摘要拿不準|「只命中「沒寫型別」(`catch { }`)與「型別是 `Exception` 或 `System.Exception`(有無變數名)」、且沒有 `when` 篩選條件的空區塊」;要人裁 4「已裁:不算命中」附 CA1031 與 docs.particular.net 網址;訊息「[SGC-1]接住所有例外的空 catch 把錯誤吞掉;改成記錄後重拋,或只接處理得了的型別」
s1(+r5)|範圍 3(ignores)、範圍 5(先決條件)、S12、新 S22、不做、實務隱患、附錄 A、依據來源|「每條 C# 告警規則檔都帶規則層 `ignores`:`**/obj/**`、`**/bin/**`、`**/*.g.cs`、`**/*.Designer.cs`」;S22;「專案要有 `.gitignore` 排除 `obj/`、`bin/`(`dotnet new gitignore`)」;「不改 `_stack_changed_ok`」
r1|RETIRE-IF 撤除清單、回退|「撤除清單(逐檔列,不再「整個目錄刪」)」「先撤第 5 層」「反向相依:第 2 層的 `.cs` 樣本排除…被撤,本層要先撤,否則…樣本會被當產品碼掃(S14 會紅)」
r2|要人裁 2(A 案代價)、實務隱患、不做|「升接閘後,file-scoped namespace 改寫或整檔重新縮排會讓既有空 catch 被當成新增、一次冒出一批…出口是 `lumos lint-waive` 逐筆放行,不改閘」
c2/e1|範圍 3、S4、預期值表、不做、實務隱患、要人裁 3|S4「含 `/***/`、`/* a **/`、`/** x **/` 三形…只有 `;`、巢狀空區塊、`#if` 包住的空區塊 應 不命中(已知漏,不處理)」
c3/e3|範圍 3、S5、預期值表、實務隱患|S5「方法宣告形式…區域函式、lambda、匿名委派裡的 `async void` 應 不命中(已知漏)」;sender 與自訂委派各一例
c4|範圍 5、S12、實務隱患|「`Shop.Tests/`、`FooTests.cs` 這類 C# 慣用名不算測試路徑、會被掃」
e2|範圍 3、新 S26、附錄 A、不做、實務隱患|SGC-3 訊息「[SGC-3]只抓 .Result:同步等 Task 可能死結或卡住執行緒池;改用 await(只比名字,分不出同名屬性;GetResult()、.Wait() 抓不到)」(85 字);S26
e4|範圍 4/5、新 S25、實務隱患、要人裁 5|S25「`--config` 指到…同目錄的 `sgconfig-review.yml` 或 `sgconfig-unwired.yml` 時,`_lint_wt_allow` 現況 應 放行」;「`cs: []` 時回合結束靜默不查(`lumos lint-check` 會報)」
e5|S14、預期值表 S14|「正向斷言:`_RULEPACK_SAMPLE_RE` 比對得到 `configs/ast-grep/csharp/samples/bad/cs-empty-catch/EmptyCatch.cs`」
i1|範圍 5、S16、預期值表 S16|「型錄檔頭那句「三張表、跟 Kotlin 同名三節」加節後不成立,範圍 5 加一項改那句」
i2|範圍 5|「兩條接法並存:`lint.json`=ast-grep(回合結束與推送前)、`.lumos/lint-project.json`=整專案建置…`Systems/linter精選目錄` 那一行寫成補充、不是取代」
i3/s4/r3|RETIRE-IF 量法、回退|「同時看三樣:`stop-lint` 擋下次數、推送前 `lint-new` 的 C# 擋下次數、同期鉤子 timeout/error 與 deliberate(沒檢查)次數」;回退「退完對每個已宣告專案跑 `lumos lint-check --smoke`」
i4|範圍 5、S12|「新小節用三級標題 `###`,維持在〈機檢接線〉節內」「S12 的測試依〈回合結束檢查〉標題定位那個 json 圍欄,不靠「下一節」」;「下一節」改指名〈檢查閘接法〉
i5|範圍 5、S12|「工具鏈裝在別處(`LUMOS_HOME`)時換成你的路徑;路徑錯會被判環境不可用、自動放行」
s2|S9、範圍 5、實測 T6、預期值表 S9|「這回合改的檔(不分語言,`.md`/`.json` 等除外)超過 50 支」
s3|範圍 5、S12|「檔案清單佔位符明寫 `{LINT_FILES}`、不用 CSV」;S12「應 是 `{LINT_FILES}`(不是 CSV)」
r4|回退、RETIRE-IF 撤除清單|「用 `lumos remove` 撤掉…`about_code` 項…改到 `scripts/test_lumos.py` 與掛鉤測試,撤除要 `anchor approve`」;「把 `lint.json` 的整個 `cs` 鍵刪掉」
r6|摘要、實測 T8、依據來源、〈舊否決比對〉、要人裁 2|「同批調參後 12 筆(形狀命中,不是該不該擋的判斷;舊規則的數字,新規則落地時重量)」
a2|PRIOR-ART、範圍 1、S2、預期值表、依據來源(全文 known-fp- → review-fp-)|「已知誤報好例沿用 Kotlin 的 `review-fp-` 前綴」;「`--fp-must-hit`(預設關,Kotlin 不變)」
a3|審計修正紀錄(放行)|「放行(不改)…a3:一條規則一個檔。理由:計劃已披露…」;PRIOR-ART 同步寫「共用 `check.py` 以規則 id 為單位檢查,不依檔案粒度」
a5|範圍 6|「用 `lumos set` 更新該節點的 `responsibility`,改成也負責 C# 告警規則包;自檢程式仍歸 `Systems/kotlin規則包`」;另加 Systems/kotlin規則包 一行講 `--alert-pack`
審計修正紀錄|新節(附錄之前)|「r1(2026-12-07,6 席):28 條/blocking 5/五條 major 全折,minor 折 22 放行 1(a3)」;「卷證:governance/review-reports/CSharp規則包地基與回合結束檢查/」;新增機制五行「不加它的最小解為什麼不夠」
依據來源|表加列|CA1031 只抓一般型別、取消例外用 when、ast-grep 規則層 ignores、共用 check.py 參數模式(四列,另改兩列)
