severity: minor

### A1 健檢建議用步驟編號指到技能文件,鄰居只用節名常數指路
severity: minor
blocking: 否,結構相同,只是指路寫法跟鄰居不一致
引句:「設定檔引用別份設定的,照技能文件第 3 步再驗那一份」
依據: file: `scripts/lumos:44779`

- **既有做法**:Kotlin 那組建議要指到別處時,用具名常數 `_KT_LINT_TEMPLATE_HOME`(`scripts/lumos:44694`)寫出「哪一篇的哪個〈節名〉」。Swift 這邊原本也用 `_SWIFT_LINT_TEMPLATE_HOME`(`scripts/lumos:44724`),而且 S4 測試的⑤會核對節名在文件裡真的有。
- **哪裡不一樣**:這次在建議字串裡另寫了「技能文件第 3 步」。它沒寫是哪一份技能文件(要靠下一句的常數才知道),步驟編號也不在常數裡。我在 `scripts/lumos` 裡沒找到別的輸出文字用步驟編號指技能文件。
- **沒守到的地方**:⑦只檢查文件第 3 步的內容,沒檢查建議文字講的「第 3 步」對不對得上。
- **建議**:改成指節名,例如「照 `{_SWIFT_LINT_TEMPLATE_HOME}` 的驗法再驗那一份」,併進下一句「細節與已知的洞看…」。

**問 1,分層與依賴方向:對齊。**
- 建議文字仍在 `_swift_lint_advice` 裡(`scripts/lumos:44743`),呼叫者與被呼叫者沒變,位置跟 `_kt_lint_advice`(`scripts/lumos:44776`)平行。
- 測試新增直接取 `m._lint_new_config` 與 `m._PITFALL_DIFF_TEST_PAT`,鄰居本來就這樣取(`scripts/test_lumos.py:143529`、`:130212`)。
- 問題單的 `about_code` 改列技能文件與掛鉤,別的問題單也這樣列(`回頭重讀排在表態之後會讓表態與留痕重來.md`、`shell掛鉤取git根吃掉結尾換行.md`)。

**問 2,命名與錯誤處理:只有 A1 不對齊。**
- 測試的 `check` 編號⑦⑧、docstring 的「翻紅」說明,照原有寫法延續。
- 建議文字的輸出方式沒變。
- 問題單與計劃審查紀錄的格式,跟同類段落一致(對照 `新增告警閘把報告裡沒編碼的百分號檔名解碼錯.md`,以及計劃裡 r1、r2 兩段)。

**問 3,第二種做法:沒有引入。**
- 測試抽 json 圍欄用的是 `split`,鄰居用 `re.findall`(`scripts/test_lumos.py:159268`、`:187801`)。兩邊都是就地寫、沒有共用函式,我當作寫法偏好,不列。
- 技能文件教的 `python3.14 scripts/lumos` 與設定 json,沒有另起一套。

不對齊共 1 條,其中 major 0 條
