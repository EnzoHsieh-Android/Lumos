severity: clean

未發現與既有做法不一致、也未發現修正帶進新的不一致,所以沒有逐條發現。以下是 A–D 各項查了什麼、結果如何。

**A. 說明檔與清單檔的形態:對齊,沒有不一致**
- `manifest.json` 是扁平的「相對路徑: sha256」物件,縮排 1 格(尾端 `}` 無逗號)。這跟 `test-quality-native-consumers-20261008/manifest.json` 與 `android-unit-standard-drill-20261101/manifest.json` 是同一形狀。
- 新目錄的清單含 `README.md`,與 android-unit-standard-drill 做法相同(該目錄 manifest 含 README.md 為 True)。
- test-quality-native-consumers 的清單不含 README,它的 README 明寫「README 在證據清單之外」。既有目錄本來就有這兩種做法。
- 新 README 在「有什麼」裡寫明「manifest.json:上面每個檔與本說明檔的 sha256」,說明與實作一致,沒有第二種做法。
- 既有的清單檔都不列自己,新清單也不列自己,一致。
- 我只比了清單形狀和是否含 README,沒比 README 的段落結構。既有 README 長短與語言各異,不構成基準。

**B. 雜湊:全部對得上**
- 我用 python `hashlib.sha256` 對 `governance/eval/results/csharp-unwired-oos-20261208/` 的 14 個檔(除 `manifest.json` 本身)逐一重算,跟清單比對。
- 結果是零不符、零漏列、零多列(清單裡沒有目錄中不存在的檔)。
- 清單含 `README.md`、`group-A/B/C.json`、5 份 `scan-*.jsonl`、`verdict-A/B/C.md`。

**C. 路徑前綴:拿乾淨了,描述與實際一致**
- 我在整個目錄 grep `/private/tmp`、`/Users/`、`/tmp/`、`/var/folders`、`lumos-seat-work`。
- 唯一的命中是 `group-B.json`、`scan-gothinkster_aspnetcore-realworld-example-app.jsonl`、`verdict-B.md` 裡的 `Features/Users/SigningKeyTests.cs`。這是外部專案原本的目錄名 `Users`,不是量測機路徑,屬誤報。
- 五份 scan 檔的 `file` 欄位都以 `repos/` 開頭,沒有不以 `repos/` 開頭的絕對路徑。`group-*.json` 的 `file` 欄位也是 `repos/<專案>/…` 的相對路徑。
- 說明檔與驗證筆記第 68 行都寫:拿掉的是掃描輸出與抽樣清單的暫存區前綴,其他內容沒動;三份判讀報告是原文。
- 修正差異(`r2-repair.patch`)的檔案清單裡沒有 `verdict-*.md`,所以「判讀報告沒動」成立。
- 補充:`r2-repair.patch` 內的 `verdict` 字串共 6 處出現,那是筆記與 README 文字,不是 verdict 檔被改。
- 驗證筆記第 68 行的描述與 README「動過什麼」一致,兩處都沒有宣稱拿掉卻還在。

**D. 新的不一致:沒有**
- 目錄落點、檔名風格(`scan-`、`group-`、`verdict-`、`manifest.json`、`README.md`)都沒有跟既有目錄衝突。
- 驗證筆記與說明檔在名詞上一致,都用「圖譜筆記〈怎麼量的〉」「〈天花板〉」。
- ⚠ 一處交編排者參考,不算發現:README 稱 ast-grep 0.51.2 與主線提交 `468c4547…` 是量測條件,我沒有對照筆記〈怎麼量的〉逐字核。這不屬於本輪「跟既有做法不一樣」的範圍。

不對齊共 0 條,其中 major 0 條
