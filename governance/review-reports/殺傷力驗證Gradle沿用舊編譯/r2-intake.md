# r2 收貨紀錄

## 席報告收貨

四席(正確性、邊界、整合、架構對齊,皆 sonnet,全新派)從逐字稿存檔;四份都已是正規化格式;refcheck 全 ok;seat-check 只觀測。quote-check:正確性、邊界、整合全數錨定;架構對齊 3 句有 1 句錨不到(第三條開頭多一個「若」字,其餘逐字在快照〈做法〉),見下方機械重現。

編號:c=正確性 1–4,b=邊界 1–4(第 5 段是「已讀無 finding」),i=整合 1–9(第 10 段是「已讀無 finding」),a=架構對齊三條(a1 命名、a2 模組層計數、a3 字面掃描)依報告出現順序。

## 機械重現

| id | 命令 | 結果 |
|---|---|---|
| a3 | `sed -n 30600,30625p scripts/lumos`;`grep -n "_CHOICE_CS_OPT_L" scripts/lumos` | HIT:`_CHOICE_CS_OPT_L, _CHOICE_CS_OPT_R` 定義在 C# 開跑前檢查旁,`_choice_cs_cmd_problem` 用它在原始字串上認整詞;計劃另訂邊界屬實。採信 |
| c1 b1 i1 | 實驗專案 `env JAVA_OPTS= GRADLE_OPTS=-Xmx1g ./gradlew -i help` | HIT:印 enabled(專案設定開監看時,改寫 `GRADLE_OPTS` 就沒有關監看) |
| b2 | 實驗專案 `env JAVA_OPTS=-Dorg.gradle.vfs.watch=false ./gradlew -i -Dorg.gradle.vfs.watch=TRUE help` | HIT:印 enabled(大寫 TRUE 也開) |

## 先查世界

- PRIOR-ART:查 Gradle 官方文件 build_environment、file_system_watching、gradle_daemon 三頁(https://docs.gradle.org/current/userguide/build_environment.html 、https://docs.gradle.org/current/userguide/file_system_watching.html 、https://docs.gradle.org/current/userguide/gradle_daemon.html):官方明寫的關法只有 `--no-watch-fs` 與屬性檔;`JAVA_OPTS`、`GRADLE_OPTS` 給用戶端、帶 `-D` 系統屬性;沒有一頁明寫環境變數帶 vfs.watch 有效。採用:同時放兩道環境變數(實測 `JAVA_OPTS` 那道在 `GRADLE_OPTS` 被改寫時仍有效),並在計劃寫明靠實測、加 REVISIT 換主版本重測。整合席 i3 說官方優先順序是「環境變數最低」:那一層講的是 `ORG_GRADLE_PROJECT_` 這類環境變數設的屬性,`-D` 屬於系統屬性那一層、排在屬性檔之前,跟實測一致;仍照它要求補版本範圍與回頭條件。
- PRIOR-ART:Gradle 論壇討論 CI 上的監看(https://discuss.gradle.org/t/watching-the-file-system-at-ci/37241):維護者說監看的狀態只在同一個背景程序跨建置重用;選擇點正是同一個背景程序連跑,所以關監看對症。
- PRIOR-ART:字面判斷沿用本 repo 既有 C# 開跑前檢查的整詞邊界(`scripts/lumos` 的 `_CHOICE_CS_OPT_L`/`_R`),判錯只多擋。
- 方向:對 — 「測試指令自己把工具的設定蓋掉」這組連兩輪出現(r1 b5、r2 c1/b1/i1),這輪有 major。業界做法是工具自己掌握的那一層把設定放在使用者指令改不到的地方或在命令列帶旗標(官方文件 https://docs.gradle.org/current/userguide/file_system_watching.html 列命令列旗標最優先;https://docs.gradle.org/current/userguide/build_environment.html 列 `JAVA_OPTS`、`GRADLE_OPTS` 兩個用戶端參數入口);我們不改指令字串(r1 已否決,包裝腳本與多段指令拆不乾淨),改成兩道環境變數加「兩道都可能被改寫就記錯誤」的多擋看門,讓字面判錯的代價從漏判變成多擋。

## 處置(全部折入,無放行、無重現不到)

| id | 一句 | 去向 |
|---|---|---|
| c1 b1 i1 | 測試指令自己寫 `GRADLE_OPTS=` 會整個換掉工具加的屬性,沒錯誤 | 折:同時放進 `JAVA_OPTS`;兩個都寫到就記錯誤;S4 加兩列 |
| a2 | 模組層計數是第二種把環境送進 `_kill_run` 的做法 | 折:改成 `_kill_run` 參數 `nowatch=True` 預設開,三處沒改壞程式的呼叫明講關 |
| a1 | 計數命名跟鄰居不一致 | 折:計數拿掉 |
| i7 | 全域計數不是執行緒安全 | 折:計數拿掉,改參數 |
| a3 | 字面掃描自訂邊界,專案已有一套 | 折:沿用 `_CHOICE_CS_OPT_L`/`_R` |
| b2 | 大寫 TRUE、引號拆字漏判 | 折:不分大小寫(實測大寫也開);引號拆字寫進實務隱患 |
| b3 c4 | `--watch-fs` 後接 `--no-watch-fs`、echo 字串會誤擋 | 折:做法與實務隱患寫明判錯方向是多擋 |
| i6 | 錯誤列的統計鍵是 error、推送會被擋沒寫 | 折:做法與實務隱患寫明 |
| c3 i9 b4 | 「打開這個選項」沒定義;S3 會被假函式繞過;只有空白的原值 | 折:改成 nowatch 參數;S1 加只有空白一列;S3 寫明打真的 `_kill_run` |
| c2 i2 | 關監看有效的證據只有 6 次;沒有修後重跑原案例 | 折:問題節寫明證據不足;加 S5 實跑驗收(最小專案 80 次、原案例 10 次);Issue 修好條件逐條註明 |
| i3 | 環境變數有效只靠 8.13 實測、官方沒寫 | 折:PRIOR-ART 與實務隱患寫明;REVISIT 加換主版本重測 |
| i4 | Slack 連結沒驗、macOS 是推論 | 折:拿掉該連結;RETIRE-IF 寫「目前只在 macOS 上觀察過」 |
| i5 | RETIRE-IF 第三句統計力不足、不是撤除 | 折:改成在該專案拿掉、至少 200 個壞法、關監看那批當正確答案 |
| i8 | 同步清單漏 `t_cs_choice_run_env` 說明與 Issue〈現在怎麼繞〉 | 折:同步舊句補上 |

## 鏡像核對(sonnet 一席,唯讀)

報 7 條,編排者逐條查屬實,全修進計劃:
1. 屬性名套 C# 整詞前界,`-Dorg.gradle.vfs.watch=TRUE` 裡 `org` 前緊接 D,永遠比對不到。HIT:`python3.14 -c` 用 `_CHOICE_CS_OPT_L` 比 `./gradlew -Dorg.gradle.vfs.watch=TRUE test` 回 False。改成屬性名只套後界。
2. 合約測試閘的 C# 跑法經 `_cs_trx_run` 轉進 `_kill_run`,會吃到預設的關監看。HIT:`scripts/lumos` 的 `_run_bound_tests` 內 `_one` 對 C# 那列呼叫 `_cs_trx_run`。改成 `_cs_trx_run` 加同名參數轉傳,合約測試閘那次傳 False;S3 與預期值表加一列。
3. S5 沒涵蓋 Issue 第三條的 Android library 與 app 模組:S5 加兩組。
4. 實務隱患「只剩兩道環境變數…壓不過的只有命令列」與做法矛盾:補包裝腳本 export 改寫兩道。
5. S3 預期值表只驗合約測試閘:補程式檢查與冒煙探針一列。
6. 架構對齊席兩個 ⚠(為什麼不學 C# 開跑前檢查;要不要補 INVARIANT):做法寫明為什麼記 error 列、回傳碼走既有優先順序、不新增合約行。這兩點席位標 ⚠ 沒給 severity,不算發現。
7. i3 版本範圍、i4 macOS 出處只折一半:RETIRE-IF 改成看消費專案的 Gradle 版本;實務隱患寫明 6.5 起才有監看、哪些版本沒測;問題節寫明觀察都在同一台 macOS。
