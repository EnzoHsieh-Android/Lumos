severity: major
claude-sonnet-5-6

## F1 事件編號的產生函式放進秘密掃描的延後載入模組,記帳指令反過來依賴這道閘
severity: major
blocking: 是(跨層直呼:核心帳本依賴單一閘的配套模組,壞掉時的行為沒定義)
引句:「前綴表只有一份,放在新模組。產生編號與產生窄規則都用它。」
file: `scripts/lumos:118946`
file: `scripts/lumos:26771`
file: `scripts/lumos:109761`
- 輸入:`scripts/secret_scan_guard.py` 缺檔或內容指紋對不上(例如 lumos update 只更新到一半)。接著跑 `canary record`、spec-gate、escape、fix-check 或選擇點任一支。
- 經過:範圍 1 要求這些指令寫編號時「統一走一支函式」,而前綴表在新模組裡。計劃只講了閘那一側的載入點:「放在閘有沒有開算出來之後」。記帳指令根本沒有「閘有沒有開」這件事。
- 壞在哪:既有的配套模組壞掉只影響自己那一支功能。`scripts/lumos:118946` 的註解寫明「配套任何錯誤都只讓 test-quality 回部署不完整,不拖垮其他指令」。補取模組另外有模組壞掉的退路(`scripts/lumos:118855`)。照這份計劃做,秘密掃描的模組壞掉會讓沒開這道閘的專案也記不了帳,或者實作者臨時在主程式抄一份前綴表當退路,變成兩份。
- 怎麼改:計劃要二選一並寫明。一是前綴表與產生函式留主程式,把表當參數傳給模組產生規則;這時範圍 9 靠模組路徑升高風險的理由要另找守法,例如受保護測試釘住表的內容。二是表留在模組,寫明記帳端怎麼載入、載不到時做什麼,並加一條驗收。

## F2 新模組怎麼用主程式的既有函式沒講
severity: minor
blocking: 否(⚠ 計劃寫比照補取模組,但只寫了裝法,沒寫依賴方向)
引句:「比照 `scripts/evidence_sparse.py` 的裝法:登記進安裝清單與防竄改清單,主程式核對內容指紋後才載入」
file: `scripts/evidence_sparse.py:5`
file: `scripts/lumos:72304`
file: `scripts/lumos:118707`
- 探針、打開壓縮檔、合併提交要用到 `_ss_spawn_wait`(底下是 `_lint_spawn`、`_lint_wait`)、暫存登記 `_ss_tmp_register`、指紋 `_ss_fp`、錯誤行解析 `_ss_tool_lines`、總量常數 `_SS_READ_TOTAL` 與例外 `_SsNotScanned`。
- 鄰居的做法是「這支不匯入主程式:跑 git 與開鎖檔都用主程式傳進來的那一份」,自己定義例外 `Unavailable`,由主程式接住轉譯。
- 計劃沒講這一層。照「主程式只留接線」實作,容易在模組裡另寫一套開程序與收尾,或反向匯入主程式。
- 怎麼改:寫一句「模組不匯入主程式;開程序、git、暫存登記、指紋由主程式注入;例外在模組定義、主程式轉成沒掃」。

## F3 工具檔列舉漏了提交後掛鉤
severity: minor
blocking: 否(清單同步不一致)
引句:「另外兩處列舉也要加:提交前掛鉤的工具檔白名單、雲端流程的舊版 Python 語法檢查」
file: `scripts/hooks/post-commit:82`
file: `scripts/hooks/pre-commit:277`
- `evidence_sparse.py` 在 post-commit 的同一串 case 清單裡也有一列。照「兩處」做會漏掉這一處。
- 怎麼改:改成三處,把 post-commit 加進去。

## F4 `--ci` 與既有同名旗標意思不同,跟 `--json` 的關係也沒講
severity: minor
blocking: 否(命名不一致)
引句:「`--ci` 是新旗標,只給手動模式用,做三件事」
file: `scripts/lumos:119075`
file: `scripts/lumos:72611`
- `doctor --ci` 的意思是嚴格、無色彩、全列,推送前掛鉤在本機也用它。這裡的 `--ci` 是遮蔽輸出加「沒檢查也回 1」。
- 秘密掃描已有「判定照舊、只換出口」的 `--json`。計劃沒講 `--ci` 是否照同一個形狀(收在 ctx、最後統一出口)、能不能跟 `--json` 併用、寫不寫治理帳。
- 怎麼改:寫明上面三點。

## F5 「照檔名略過」沒有進既有的看不到欄位
severity: minor
blocking: 否(回報方式跟鄰居不一致;只提醒本身是需求指定的)
引句:「印一行短提醒,列前 3 個檔名與總數;同一次推送只印一次」
file: `scripts/lumos:72606`
file: `scripts/cloud_run.py:573`
- 既有慣例:工具看不到的東西一律在 `--json` 的 `unseen` 記筆數,證據包任一欄非零就記部分沒檢查。
- 計劃刪掉 `merges` 欄,但沒替新認出來的「照檔名略過」加欄。被略過的檔經 `--json` 出去是 0,證據包會記成有檢查。
- 同一個問題(工具內建略過某些檔名),雲端試跑既有的解法是「原檔名與中性檔名各掃一份」,真的掃到內容。計劃改用探針偵測加提醒,沒寫為什麼不借這一招。⚠
- 怎麼改:`unseen` 加一欄並讓證據包跟著改;在計劃補一句不選中性檔名重掃的理由。

## F6 落點漏了編號格式改動的家,新模組歸哪篇沒寫
severity: minor
blocking: 否(落點不完整)
引句:「修正檢查兩處(現在是 32 個十六進位字)改用 `FCHK`。選擇點帳十處」
file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:8`
file: `scripts/lumos:30852`
- `lands_in` 只列四篇。`FCHK` 的現況歸 `Systems/代碼審修正關卡`;選擇點帳歸 `Systems/規格閘` 與 `Systems/guard-kill`,這三篇都沒列。
- 怎麼改:補進 `lands_in`(新舊兩種編號並存的說明寫在各自的家),並寫明 `scripts/secret_scan_guard.py` 列進 `Systems/secret-scan` 的 `about_code`。

## 四問

**1. 分層與依賴方向:不對齊。**
- 新模組放 `scripts/` 底下、主程式核指紋後載入、只留接線,跟補取模組一致(`scripts/lumos:118694`)。
- 依賴方向計劃沒講(F2)。
- 記帳端反向依賴秘密掃描模組,跟鄰居不一樣(F1)。

**2. 命名與錯誤處理:大致對齊。**
- `require_tool` 放在 `secret_scan` 段、三版任一為 true 就算、值型別錯判讀不懂、擴充既有近名提醒,跟 `_ss_settings`、`_ss_cfg_parse`(`scripts/lumos:71525`、`scripts/lumos:71566`)一致。
- 沒掃回 1、沒檢查回 3 沿用既有對映。
- `FCHK`、`CHOICE` 跟既有大寫前綴一致。
- 不一致的是 `--ci`(F4)。新模組的例外類別沒講(併在 F2)。

**3. 第二種做法:沒有找到夠得上 major 的。**
- 下列都沿用既有的:敏感路徑宣告、`lint-waive`、推送狀態檔、暫存資料夾、64 MiB 總量常數、第 28 條的範圍計算。
- 設定合併與近名提醒沿用 `_ss_` 那一套。
- `git ls-remote` 是秘密掃描第一次對外問遠端。我在主程式與雲端試跑裡沒搜到既有的同功能呼叫,主線候選名跟 `_push_mainlines`(`scripts/lumos:96243`)一致。
- 「照檔名略過」的處理跟雲端試跑不同,列 F5 並標 ⚠。

**4. 落點:四篇本身合理,但不齊(F6)。**
- `secret-scan` 約 39KB,新模組仍在它的負責範圍內,不必另開。
- `bound-tests-gate` 約 97KB,只寫 CI 接線那一步符合它的職責;掃描行為不要寫進去。
- `證據包`、`雲端試跑` 只需寫欄位與行為的連帶改變。

實務隱患各類不在本席範圍,本席只看一致性。附加的固定席節點裡,`審查證據補取` 的合約不受這份設計破壞,新指令沒有多讀審查證據。`檢查全綠總結` 的工作名與判定計劃明寫不動。`loop-convergence-recording` 受編號格式改動影響,讀取端相容由 S6 要求。

本席沒有做實驗,也沒有建立臨時目錄。

整份最高等級 major,blocking 共 1 條。

不對齊共 6 條,其中 major 1 條
