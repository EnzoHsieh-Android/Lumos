severity: minor

**上一輪 5 條逐條驗(對 r2 計劃字面,並開檔查證)**

| 上一輪 | 結果 | 查證 |
|---|---|---|
| d1 另立一套匯入判法 | 已補到 | 計劃改用 `SWIFT_TEST_IMPORT_RE`(`scripts/lumos:7856`)加 `_cs_choice_test_name`(`scripts/lumos:107011`),與走訪那側同一套(`scripts/lumos:8958`)。原型的 `_tg_sw_is_test_text` 與 `_tg_sw_parse` 也已改用。 |
| d2 剝註解兩套沒有回頭條件 | 已補到 | 計劃加了 `REVISIT:2027-03-31`。 |
| d3 路徑判法沒指名 | 已補到 | 指名 `_cs_choice_test_name`,也寫明不用 `_sw_choice_test_name` 的原因。 |
| d4 換說明文字沒有路 | 已補到 | 改寫共用說明、用括號附註指明,走 `_tg_cand` 既有的 `extra`(`scripts/lumos:74073`)。 |
| d5 借用 C# 名字的輔助、另留一支剝註解 | 計劃已補到 | 計劃寫明輔助函式不改名、在說明裡註明,剝註解走 `_strip_c_comments` 入口。原型裡仍是自己的 `_tg_sw_strip`,這是原型與計劃不一致,搬進正式碼時刪掉即可,不另列。 |

**四問逐答**
1. **分層與依賴方向:** 一致。引擎仍只透過 `_TG_LANG_OPS` 呼叫語言函式。兩版比較放在既有的 `extra` 格,換框架對齊放在「一支檔怎麼比」那層,沒有跨層直呼。
2. **命名與錯誤處理:** 一致。`tq/data-row-removed` 把 `[InlineData]` 那串搬到 C# 的 `why`,既有的 `_tg_cs_extra_cands` 本來就傳 `lang="csharp"`(`scripts/lumos:76202`),接得上。
3. **第二種做法:** 沒有 major 等級的。只有下面 F1 一處小的。
4. **落點:** `lands_in` 三篇沒變,合理。

## F1 小表的副檔名欄沒指名沿用既有的單一來源
severity: minor
blocking: 否(minor;文件精度,照字面做不會做錯行為)
引句:「改成一張小表,每列寫副檔名、內容判法、路徑判法、一支檔怎麼比;C# 與 Swift 各一列,同一支迴圈跑。」

- **既有做法:** `_tg_kind` 認 `.cs` 不是自己寫字面值,而是呼叫 `_choice_lang_exts("csharp")`。那支函式的說明寫明副檔名由測試平台表衍生,不另寫一份(file: `scripts/lumos:107180`)。
- **失敗情境:** 照「每列寫副檔名」字面實作,小表會直接寫 `(".cs",)`、`(".swift",)`,同一件事多出第二份來源。平台表日後加副檔名時,防竄改這一道不會跟上。
- **建議:** 寫明副檔名欄取自 `_choice_lang_exts(<語言>)`。

最嚴重等級 minor,blocking 0 條。

本席只讀檔查證,沒有建臨時目錄,也沒有寫任何檔。
