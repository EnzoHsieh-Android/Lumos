# Android 情境題盲判(lumos-code-loop 的附檔)

表態檔裡有 `kt-situation` 時照這份做,排在 `finish.md`〈收尾順序〉第 4 步;入口是 `SKILL.md`。

**Android 情境題要盲判**(表態裡有 `kt-situation` 時;跟 tier 無關,推送前那一道會核):

①`lumos code-loop blind-judge --template --missing > /tmp/<分支>-bj-1.json`(只印還缺第一盲判的段;不帶 `--missing` 會連已判過的格也印。超過 30 段會分份,stderr 會說共幾份,用 `lumos code-loop blind-judge --template --missing --part 2 > /tmp/<分支>-bj-2.json`… 各印一份、每份寫到各自的檔(同一個檔名會讓後一份蓋掉前一份)——印其餘份要帶同一個模式旗標,不然分份對不上;份數照還缺的算、寫回一份後會變,所以先把每一份都印出來,全部派完、全部收回才逐份寫回)

②每份派一個全新的 sonnet 代理,派工詞只放那份材料與它自帶的作答格式,寫明不得讀表態檔與 `governance/code-loop/`、不准附你自己的答案(材料已附型錄那列的出處給它當依據)

③`lumos code-loop blind-judge <結果.json>`

④`code-loop check` 說作者與第一盲判對不上時,`lumos code-loop blind-judge --template --disagreements > /tmp/<分支>-bj-arb-1.json`(分份時同樣先把每一份都印出來,其餘每份各自的檔:`lumos code-loop blind-judge --template --disagreements --part 2 > /tmp/<分支>-bj-arb-2.json`…)再派全新代理,全部收回才逐份用 `lumos code-loop blind-judge <結果.json> --arbiter` 寫入。

缺盲判、缺仲裁會擋;兩位盲判一致判沒照做(多數判作者沒照做)與三方各異(沒有多數,要人裁)只提醒並記帳(升擋前要人抽樣,見 [[Projects/Android寫法語意情境表態與盲判_計劃]] 的 REVISIT);盲判紀錄只在治理帳,寫錯撤不掉,同一格重跑不算數(整份都是已有的格會回 2),票面要重判只能等段材料變,確定寫對就用提醒後面附的 `lint-waive kt-situation:<段身分>` 關掉那段提醒。推 `HEAD:別名` 時每步加 `--branch 別名`。

**情境題要引規格**(表態寫於生效日之後):作者答適用的列 `spec` 填 `Projects/<計劃>#S<n>`、`quote` 從那條逐字引至少 10 個實字,沒出處、計劃不在對應名單、引句對不上都擋;盲判材料頂層附 `specs`(派工詞照舊只放材料),盲判判適用時依它填 `spec`、引不到留空。作者答不適用而盲判引到存在的條款判適用會擋(捷徑擋:依那條重答或段放行),兩邊出處不同只提醒。

規格沒寫就交人裁:在對話裡把要寫回的條款講給使用者,使用者同意後跑擋下訊息印的 `lumos situation-rule --seg … --row … --plan Projects/<計劃名> --clause "<條款>" --test <測試> --file <檔> --old "<原文>" --new "<壞法>" --consent "<使用者原話>"`(殺傷力驗證要真跑測試,放背景跑;兄弟寫法要多一行 import 才編譯得過就加 `--import "import <套件>.<名稱>"`,算不出主線分岔點加 `--diff <起點>..HEAD`,Android 的 run_cmd 要是 `:<模組>:test<Variant>UnitTest` 變體任務——Android 模組的 `<模組>:test` 會在跑之前被擋,事前認不出的在 Gradle 回報任務不收 `--tests` 時說明會講改法);寫回後提交計劃、重答那一列引新條款、重跑表態(`--carry`)與代碼審留痕。

沒有測試平台或沒有計劃的專案,出口是段放行。
