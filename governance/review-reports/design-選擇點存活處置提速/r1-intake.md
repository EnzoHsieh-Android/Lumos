# design-選擇點存活處置提速 第 1 輪收貨

preflight-4: ran

## 前掃(首輪,四項;代理只讀,編排者逐條實測後改真檔)

- ① 未定義的詞:簿記檔、命中風險型樣(claims)、第 4 層、守的測試沒變不重跑、實驗專案批 4b 補進〈用詞〉;TCE 原句保留在〈不做〉(已附研究出處)。
- ② 壞引用:〈做法〉4 原指「commands/ 裡 choice 那一篇」→ 改指 commands/06-代碼審與推送.md 選擇點那幾列;choice-layer 作答說明是程式常數 `_CHOICE_LAYER_ANSWER`,補進〈落點〉;related 拿掉不在本工作樹的第五段連結。
- ③ 範圍矛盾:〈白話〉補「沒命中的照舊」;S4 分開「命中而沒有程式檔 → 照舊 high」與「沒命中只改測試 → light」。
- ④ 語意(修改前→後,留痕):
  - 乾節點補記 log:原〈做法〉2、S2 → 整項刪除。實測 configs/ast-grep/kotlin-choice/rules-arid/arid.yml 的 A-1 regex `^(Log|Timber|logger|log)\s*\.` 早已判乾;S2 的反例(logger.debug、Log.isLoggable)現在也判乾,照條款實作會反向改壞。
  - `--only` 互斥:原寫「跟 --no-cov、--max-mutants、--no-merge 的互斥照舊」→ 實測 `_choice_reach_only_clash` 只擋 --reach-only;手冊教 `--no-merge --only` 同給。改成只有 --reach-only 互斥,S3 加「兩個 --only 加 --no-merge 照跑」。
  - 「只改測試」原用 `_is_code_file` → 它開頭就排除測試檔,條件永遠不成立;改用 `_nodehome_code_kind` 加分級用測試判法。
  - 分級用測試判法:原寫 `_nodehome_is_test(f, layout)` → 實測不帶版面時 androidTest、testDebug 判 False,而 src/main/java/x/test/Foo.kt 判 True;改成 `_choice_is_test(f, ({}, {}))` 且路徑沒有 src/main(不列整棵樹,保持熱路徑便宜);S4 加 testDebug 正例與 src/main/.../test 反例;〈實務隱患〉刪「Kotlin/Android 不會發生」改列誤判形狀。
  - skip_dirs:補讀範圍起點那一版設定(照 `_trusted_decl_ref`)、過濾放 `_choice_changed`、多回傳略過行數、新參數名跟既有 skip 區分。
  - `--only` 多行:補下游四個函式與已放行行的處理。
- 沒有動到核心裁定(使用者 2026-11-28 裁的四件事的方向);乾節點 log 那件是「已存在、不用做」,不是改裁定。

## 機械收貨

- 4 份已正規化;通才 9 條、正確性 7 條、邊界 6 條、架構對齊 3 條,四份檔級都是 major。引句除一句外全錨定。

| id | 引句 | 重現 | 結果 |
|---|---|---|---|
| A2 | 「`_nodehome_code_kind` 認得是程式的檔非空、而且每一支都是測試檔。不用 `_is_code_file`…」 | `grep -n "認得是程式的檔非空、而且每一支都是測試檔" r1-snapshot.md` → 第 45 行,原文多「(分級用)」三字,席位漏抄 | HIT,採信 |

## 發現與處置

全部折入(本輪 0 放行、0 重現不到)。最大一群是第 4 件事「只改測試降分級」,編排者依睡前授權整項拿掉(另查:批 4b 存活處置改動 e3ec417..47b6162 除測試外還改了 EntryFormScreen.kt、DebugSettingsScreen.kt,這項就算做了也用不上)。

| id | 席 | 一句 | 處置 |
|---|---|---|---|
| G1 | 通才 | standard 在推送閘上不強制審查,還讓綁定測試變只提醒 | 折:第 4 件整項拿掉,改寫成第二條 WHY 與〈不做〉 |
| C1 | 正確性 | 同 G1 | 折:同 G1 |
| G2 | 通才 | 只看程式副檔名清單,命中在 .xml 等正式檔也被降級 | 折:隨第 4 件拿掉 |
| C2 | 正確性 | 同 G2(.dart) | 折:同 G2 |
| B2 | 邊界 | 同 G2 | 折:同 G2 |
| G3 | 通才 | 測試判法套到全棧,commonMain、testimonials 等被當測試 | 折:隨第 4 件拿掉 |
| C3 | 正確性 | 同 G3(src/testnet 等 flavor) | 折:同 G3 |
| B3 | 邊界 | 同 G3 | 折:同 G3 |
| A2 | 架構對齊 | 另寫一套程式檔定義,跟 _is_code_file 對不上 | 折:隨第 4 件拿掉 |
| C4 | 正確性 | 程式檔集合比 _is_code_file 寬,多判 high | 折:隨第 4 件拿掉 |
| B6 | 邊界 | 同 C4 | 折:同 C4 |
| A1 | 架構對齊 | 設定讀法另起一套(版本、首推退法、壞值、比對) | 折:改讀 _trusted_decl_ref 加 _lumos_config_at_ref、首推與讀不出當沒設、沿用 _arch_targets_config 回傳形狀;不用 glob 的理由寫進〈做法〉1 |
| G4 | 通才 | 讀哪一版自相矛盾,首推讀工作目錄、分支設定不生效沒寫 | 折:同 A1;寫明要先進主線、S1 加只在分支與首推兩案、〈實務隱患〉與〈回退〉補 |
| B1 | 邊界 | 同 G4 | 折:同 G4 |
| C6 | 正確性 | 同 G4,另含路徑正規化、--only 指到被略過的行 | 折:同 G4;形狀檢查、錯誤訊息補 |
| G5 | 通才 | 空字串、.、結尾斜線等壞設定能吃掉整個專案 | 折:dir 只收 `<模組>/src/<source set>` 形狀、擋 main、結尾斜線先去掉;S1 加各壞形狀 |
| B5 | 邊界 | 同 G5,另含計數方式、範圍過大、警告走哪一路 | 折:同 G5;計檔不計行(讀檔前就略過)、推送前印略過、警告走標準錯誤 |
| G9 | 通才 | 略過行數沒定義;撤除條件只涵蓋兩件 | 折:改計檔;RETIRE-IF 補 --only 與反證 |
| G6 | 通才 | 反證照字面做不出來(要乾淨工作目錄、只跑綁定測試) | 折:反證改在獨立工作樹、暫用條款綁測試、一批一個代理、--only 多行一次驗 |
| G7 | 通才 | 殺得掉固定改判第 3 層是錯判 | 折:殺掉用 choice-layer --redo 依規格重判 1/2/3 層 |
| C7 | 正確性 | 同 G7 | 折:同 G7 |
| A3 | 架構對齊 | --only 多行沒指明沿用 _choice_loc_parse 與 --redo 寫法 | 折:〈做法〉2 寫明 |
| C5 | 正確性 | --only 多行的截斷、合併記帳、部分錯誤、_choice_kill_base 沒寫 | 折:先全驗列壞行 rc 2、截斷印提示、合併照預設、下游補 _choice_kill_base |
| G8 | 通才 | 同 C5,另含空集合與重複 | 折:同 C5;沒給是 None、給了非空、去重 |
| B4 | 邊界 | 同 C5 | 折:同 C5 |

## 先查世界

- PRIOR-ART:Meta RADAR(https://arxiv.org/html/2605.30208)只有整份改動都在安全類別才自動審,前提是有對應的自動閘;本工具 standard 在推送閘上不強制審查,條件不同,所以不採「只改測試降分級」。排除。
- PRIOR-ART:設定讀被審分支自己的版本會讓分支改判準——本工具目標架構宣告已用 `_trusted_decl_ref` 解過(讀主線分叉點、首推當沒宣告),直接沿用,不另查。
- PRIOR-ART:反證寫測試要在隔離的工作區驗,Meta ACH(https://arxiv.org/html/2501.12862v1)交給人的測試先保證能建置、穩定通過、殺得掉壞法;這份改成獨立工作樹裡驗完才帶回,採用。
- `--only` 多行的驗證、截斷提示是本工具參數處理,沿用 `choice-layer --redo` 的既有寫法,不另查。
