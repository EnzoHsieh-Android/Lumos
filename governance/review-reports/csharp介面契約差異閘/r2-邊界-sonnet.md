severity: major

我把 spec 逐節讀完。實測用的是 oasdiff 1.43.0,輸入是我自己造的小檔。git 行為在臨時 repo 驗過,並對照 `scripts/lumos` 與 `scripts/hooks/pre-push`。

## E1:判讀要求每筆都有 `operation`、`path`,但真的 ERR 與 WARN 沒有這兩欄
severity: major
blocking: 是。照字面實作,真的破壞會被判成「輸出讀不懂」,擋下後沒有逐筆放行的辦法。

- spec 位置:範圍 4〈判讀〉、範圍 5 指紋五欄(規則代號、方法、API 路徑、文件路徑、說明)、〈實測〉E4。
- 引句:「每一筆要有字串的 `id`、`text`、`operation`、`path` 與 `level`」
- 重現 1:把 `components.securitySchemes.key` 從 `apiKey` 改成 `http basic`。`oasdiff breaking --fail-on ERR --format json` 回 `api-security-component-type-changed`,level 3,離開碼 1。這筆沒有 `operation` 也沒有 `path` 鍵,只有 `baseSource`、`revisionSource`、`section`、`fingerprint`、`id`、`level`、`text`。
- 重現 2:oauth2 的 `authorizationUrl` 與 `tokenUrl` 改網址。`breaking` 回兩筆 level 2,`api-security-component-oauth-url-changed` 與 `api-security-component-oauth-token-url-changed`,同樣沒有 `operation`、`path`。
- 後果 1:這兩類都會讓整份文件判「沒比到」。「沒比到」沒有指紋可放行,出路只剩整道略過。
  - ERR 類的真破壞(安全方案型別被改)擋下來卻放行不了。
  - WARN 類本該只印提醒,卻變成擋下。
- 後果 2:指紋公式需要「方法」「API 路徑」兩欄,這類沒有,spec 沒定義缺欄時怎麼算。
- 順帶回答〈實作前還要補的實跑〉①:WARN 是 level 2。
  - 我造出來的案例:刪請求欄位 `request-property-removed`。
  - `breaking` 確實會報它,離開碼 0。
- 要改的地方:`operation`、`path` 改成選填。缺的時候指紋與印法要有寫死的代用值,S6 也要補「缺這兩欄不算讀不懂」的案例。

## E2:狀態檔「不寫 `tips`」跟共用的讀寫函式互相矛盾
severity: major
blocking: 是。照字面實作,跨 ref 的共用預算會無聲不累計,而 S43 抓不到。

- spec 位置:範圍 1〈時間預算〉狀態檔、〈重用與抽共用〉第 224 行(`_ss_state_*` 抽成 `_pushgate_state_*`)。
- 引句:「這道閘只寫 `used` 與 `timed_out`,不寫 `tips`」
- file: `scripts/lumos:60708` 的 `_ss_state_load` 要求 `tips` 是 list,缺了或不是 list 就回 None,也就是「當成沒有狀態」。
- file: `scripts/lumos:60717` 的 `_ss_state_save` 永遠把 `tips` 寫出去。
- 兩種做法的後果:
  - 抽共用時照字面把 `tips` 拿掉。載入端會把自己存的檔判壞,每個 ref 都拿滿預算,「整次推送共用」就失效。
  - 照現狀保留 `tips`,則 spec 這句是錯的。
- S43 的假資料是人手寫的 `{"tips": [], "used": 10.0, ...}`,不經過存檔函式,所以測不出這個落差。S43 第三列只測單一 ref 內的兩支文件,也沒有「兩個 ref 靠存檔累計」的案例。
- 另外 S43 的「狀態檔記的已用秒數加這一個 ref 要用的超過 `budget_sec`」裡,「這一個 ref 要用的」事前算不出來,對不上範圍 1 的「剩下 0 秒就直接判沒比到」。
- 要改的地方:二選一。載入端把 `tips` 改成選填,或 spec 改成「寫空的 `tips`、讀端不看」。再補一條兩個 ref 靠存檔累計用掉秒數的測試。

## E3:YAML 檔頭是註解再接 `---` 的合法單文件被判「不是 OpenAPI 3」
severity: minor
blocking: 否。擋錯但失敗方向安全,刪掉 `---` 就過。

- spec 位置:範圍 3〈取檔〉第 6 步。
- 引句:「另外整份除了第一行以外不能有以 `---` 或 `...` 開頭的文件分隔行」
- 實測:檔案內容是 `# header`、`---`、一份正常的 OpenAPI 3.0.3,oasdiff 比得出 level 3 與離開碼 1。字面規則會因為 `---` 落在第二行而判不是 OpenAPI 3。`%YAML 1.2` 指令加 `---`、檔尾 `...` 也一樣。
- 這是「YAML 開頭有註解」這個正常輸入。限制⑫與 S41 只講多文件 YAML 判不出,沒涵蓋這種情況。
- 要改的地方:把「第一行」改成「第一個非註解、非空白行」。

## E4:`specs` 路徑允許 `./`、`//`,但 git 會正規化,查表對不上
severity: minor
blocking: 否。只會多擋並誤說「路徑打錯」,不會無聲放行。

- spec 位置:範圍 2 `specs` 驗證、範圍 3〈取檔〉第 1、2 步。
- 引句:「每個是 repo 相對路徑、用 `/` 分隔、不以 `/` 開頭、不含 `..` 段、副檔名是 `.json`、`.yaml` 或 `.yml`(大小寫不分)」
- 實測:`git --literal-pathspecs ls-tree -r -z --full-tree HEAD -- ./api/o.json` 與 `api//o.json` 都回 `api/o.json`。回傳字典的鍵是正規化後的路徑,用原字串查會落空。
- 落空後的歸類:被推那一版列的歸「兩版都沒有」,點名那條設定,訊息說路徑打錯。只有基準那一版列的則歸「不比、不印」。
- 另一個誤分類:`subm/api.json` 這種子模組內部的路徑,ls-tree 什麼都不回(沒有 gitlink),也走「路徑打錯」,不是 S42 說的「子模組」。
- 要改的地方:驗證階段禁 `.` 段與空段,或查表前先正規化。

## E5:要比的文件是空集合時,`_ls_tree_items` 會退成整棵樹列表
severity: minor
blocking: 否。只影響效能與逾時,結果仍是放行。

- spec 位置:範圍 1 判定順序第 8、9 步、範圍 3〈取檔〉第 1 步。
- 引句:「全部不用讀(每支不是兩版編號相同、就是新加的、就是兩版都沒有而只有基準那一版列它)而且沒有被刪的」
- file: `scripts/lumos:52417` 的 `_ls_tree_items` 在 `spec` 為空時走 `... if spec else [... "ls-tree", "-r", "-z", "--full-tree", rev]`,也就是整棵樹。
- 觸發情境:主線候選那一版 `block`,被推那一版與基準都沒有設定(S38 類情境),此時「要比的文件」為空。
- 後果:若實作沒先短路,大型 repo 會列兩次整棵樹,可能撞 `_ss_git_each` 的上限。
- 要改的地方:spec 要寫明空集合直接走「沒有要比的」,不呼叫 ls-tree。

## E6:舊版取法沒有秘密掃描的 `known` 遠端名檢查
severity: minor
blocking: 否。多半退化成「沒找到候選」,影響限於極端的遠端命名。

- spec 位置:範圍 3〈舊版取法〉第 1 步。
- 引句:「叫 `_push_range_start(根, 全零, 被推那一筆, 遠端名, 被推的 ref)`」
- file: `scripts/lumos:61015-61016`,`_ss_main` 先確認 `push_remote` 在 `git remote` 清單內,不在就把遠端名改成 None 再叫 `_push_mainlines`。
- spec 直接把原始 `--push-remote` 字串傳進去。直接推網址時,會拿網址去組 `refs/remotes/<網址>/HEAD` 當候選。
- 遠端名互為前綴(`team` 與 `team/old`)的情況,秘密掃描另有 `_ss_remote_trust` 處理,這份 spec 沒涵蓋。
- 要改的地方:寫明沿用 `_ss_main` 的 `known` 判法。

## E7:版本字串解析的兩個邊角
severity: minor
blocking: 否。

- spec 位置:範圍 4〈找工具〉。
- 引句:「從 `oasdiff version 1.43.0` 這種輸出取版本號」
- file: `scripts/lumos:60773` 的 `_ss_tool_version` 用 `\d+(?:\.\d+)+` 抓第一個點分數字,再用 `_semver_parse`。
  - 兩段式 `1.43` 會變成 (1,43),小於 (1,43,0),被誤判「太舊」。這方向是沒檢查,不擋。
  - `1.43.0-rc1` 因為後綴被丟掉,等於 1.43.0,放行。
- 我實測 `oasdiff --version` 不受 cwd 的壞 `.oasdiff.yaml` 或 `OASDIFF_CONFIG`、`OASDIFF_FORMAT` 影響。所以問版本這一步不會被 repo 或環境設定弄成「讀不出版本」而無聲略過。

## 各節
- 摘要、白話、為什麼、用詞:已讀,無 finding。
- 〈實測〉:除 E1 外已讀,無 finding。
- 範圍 5 放行檔讀寫點:我只核對了清單裡的函式都存在,`_lint_waivers_split` 現況四份、順序與 spec 一致。其餘 `_lint_waivers_load` 的讀取點(例如 `scripts/lumos:47527`、`:49458`)是各自查自己的指紋,沒看出會被 `contract:` 條目影響,無 finding。
- 範圍 6、7、8、9:已讀,無 finding。我核對了掛鉤註解「11 道閘」「10 支」、`_CI_TEST_TOOL_STEPS` 四支、`_SS_PPC_REG` 都存在。
- 結果種類、沒裝沒比到、限制、自建、不做、依據來源、驗收條款、預期值表:已讀,只有 E1、E2、E3 牽連到的條款(S2、S6、S41、S43)。
- 落地順序、回退、要人裁、審計修正紀錄:已讀,無 finding。內部交叉引用目標都在。

## 邊界輸入對照(spec 字面落到哪一列)
| 輸入 | 實測或推導 | 落點 |
|---|---|---|
| 空檔 | oasdiff 回 `[]`、離開碼 0 | 先被「認 OpenAPI 3」擋下,判沒比到,正確 |
| 兩版 `{}` | 同上 | 沒比到,正確 |
| 開頭 BOM | spec 已處理 | 照常 |
| `openapi: 3.1.0` | oasdiff 比得出 level 3 | 通過,正確 |
| 副檔名 `.JSON` | oasdiff 比得出 | 通過,正確 |
| YAML 鍵帶引號 `"openapi": 3.0.3` | oasdiff 比得出 | spec 判沒比到(多擋,限制⑫已寫) |
| 註解加 `---` | oasdiff 比得出 | spec 判沒比到(E3) |
| 改名搬家、只在新舊版有、兩版相同 | 範圍 3 四格涵蓋 | 對得上 |
| 符號連結、子模組、目錄、100755 | ls-tree 都有收 | 對得上 |
| 中文、空白、開頭 `-` 的路徑 | `-z` 加 `--` 後原樣回傳 | 沒問題 |
| 零支、重複、超過 50 支、`..` | 範圍 2 驗證 | 讀不懂,判沒比到 |
| 刪除分支 | 掛鉤第 533 行跳過 | 不跑 |
| 新分支、tag | 範圍 3 走 `_push_range_start` | 對得上 |
| 淺層版本庫 | 只在 c 路判 | 對得上 |
| 預算剛好用完 | 剩 0 秒、直接判沒比到 | 對得上 |
| 工具輸出空白、非 JSON、物件、缺欄、level 異常、上千筆 | spec 判讀逐條涵蓋 | 唯一漏洞是 E1 的缺欄 |

## 實務隱患
- 對外送出:`--open` 與網址參照都已封。`--allow-external-refs=false` 的旗標與離開碼我沒重驗,沿用 E6。我確認 `--version` 不受設定影響(E7)。
- 守衛面:E2 與 E1 是兩個會讓閘無聲失效或誤擋的缺口。其餘隔離項目(空 `--config`、拿掉 `OASDIFF_` 變數)與 spec 描述一致。
- 資源:`_lint_spawn` 的 RLIMIT_FSIZE 是 `_LINT_SARIF_MAX_BYTES` 加 1 MiB,與 spec「64 MiB 多一點」相符。
- 併發、個資、不可逆:無新增問題。理由是狀態檔在每次推送自己的 `$_PP_TMP`、文件不含使用者資料,放行檔沿用既有寫入函式。

## 固定席節點
- `Systems/bound-tests-gate`(★INVARIANT★ code-loop check 對固定席合約綁的測試逐支真跑):這份設計新增閘與測試,不改該合約的判法與擋法,不影響。唯一牽連是 `t_prepush_interrupt_stops_every_gate` 的清單筆數與假 lumos 註冊字樣要同步,spec 範圍〈連帶〉第 1 項已列。
- `Systems/secret-scan`、`room-guard`、`test-guard`、`pitfalls-lint-adapter`、`csharp規則包`、`reversibility-governance-ledger`、`棧別提問表態閘`:不影響。理由是這份只抽共用函式並保留舊名包裝,秘密掃描行為不變,但 E2 的 `tips` 要在抽共用時處理。

最高等級:major;blocking 共 2 條
