severity: minor
严重度:以下結果最高為 minor。

severity: minor

先答你點名的幾類(各項都標了對應的 K 編號):

**入口與出路。** 這道閘有四個入口:
- 推送前掛鉤,逐 ref 呼叫一次。
- 手動 `lumos contract-diff --diff`。
- `lumos lint-waive contract:<指紋>` 放行。
- `lint-waive --ack` 與 doctor 的計數。CI 不接。

誤擋時使用者有四條出路:

| 出路 | 留下什麼痕跡 | 副作用 |
|---|---|---|
| `lint-waive` 逐筆放行 | 寫進放行檔,記一筆 `waived` 帳 | 放行檔不是簿記檔,放行後要重做代碼審留痕 |
| `LUMOS_SKIP_CONTRACT_DIFF=1` | 版控帳記 `skipped-env` | 只關這一道 |
| `gate` 設 `warn` | 設定檔改動 | 要上主線才算數 |
| `git push --no-verify` | 無痕 | 所有閘一起關,不只這一道 |

有兩點 spec 沒講清楚:「沒比到」沒有指紋可放行,出路要寫明(K7);降級與再開的行為沒寫(K3、K10)。

**設定降級後,舊放行和舊帳怎樣。** spec 沒寫,見 K3 與 K10。

**新舊版本混用。** 新掛鉤配舊 lumos 有處理;舊掛鉤配新 lumos、消費專案沒更新時,沒有任何偵測(K6)。

**oasdiff 升版。** 輸出變了會判「沒比到」並擋下;沒有版本上限,也沒有會自動變紅的真工具測試(K7)。

**拆除接點與撤除條件。** 〈回退〉漏列接點(K4);撤除條件的度量現在算不出來(K1)。

---

### K1:〈RETIRE-IF〉的度量現在算不出來,且分子分母單位不齊
severity: minor
blocking: 否 這只影響日後判斷要不要撤,實作者不會做出壞系統。
引句:「而同期新增告警閘的 `waived` 事件裡 `extra.scope` 是 `contract-diff` 的」
- spec「現值:都是 0」暗示算得出來,但沒有任何一支程式用 `extra.scope` 去數,也沒有算比例或「每週都多過」的指令。範圍 5 只寫了「記」,沒寫誰來讀。
- 單位不齊:`blocked` 是每次推送、每個 ref 一筆,重試會重複記;`waived` 是每個指紋一筆。一次擋下列出 3 個指紋、全放行,就是 3 筆對 1 筆,「八成」會被誤判成立。
- file: `scripts/lumos:5198-5240` `_doctor_metric_lines` 只認 `度量 <閘>.<種類> <比較> <整數> 近N週`,只數 (閘, 種類),不看 scope、不算比例。
- file: `scripts/lumos:20174-20223` 現有讀端只認 `choice-kill`、`kt-situation` 兩種 scope。

### K2:「沒開」到底印不印字,spec 前後矛盾
severity: minor
blocking: 否 這是兩條 spec 互相衝突、不是系統設計錯,實作時挑一邊並讓測試對得上即可。
引句:「近名的鍵(例 `contract-diff`、`contractDiff`、少一個字或兩字對調)只印一行提醒、那一版照沒開判」
引句:「不擋;推送前一個字都不印」
- 範圍 2 說近名鍵「照沒開判」但要印一行提醒;〈結果種類〉的「沒開」列、S8、S27 卻要求一個字都不印、輸出與加這一段前相同。
- 秘密掃描是印的:file: `scripts/lumos:61020-61022` `if mode == "off":` 先印 `cfg["notes"]` 才回 0。照「抽共用、行為不變」做,S8 與 S27 會紅(設定檔裡有近名鍵,或有 `contract_diff` 段但缺 `gate` 時)。
- spec 要先決定「沒開 + 有提醒」算哪一格。

### K3:放行沒有失效條件,關閘再開、欄位改回再破壞,舊放行照樣生效
severity: minor
blocking: 否 這是設計取捨沒寫明,不是字面實作會出錯。
引句:「放行之後同一指紋不再報」
- 指紋五欄不含基準或提交。例:刪掉必填欄位 `amount` → 放行 → 之後欄位加回 → 下個版本再刪,指紋完全相同,靜默放行。
- `gate` 設 `off` 再設回 `block`,放行檔原封不動繼續生效。〈回退〉專案層只講設定,沒講放行檔與舊帳。
- 前例:`cmd_lint_waive` 註解寫明「放行綁指紋不綁版本」,新增告警閘接受這點,契約閘的代價更高(呼叫端已部署)。
- 缺的是一句明講:接受此行為,或放行要記下「放行當時的基準」。
- file: `scripts/lumos:47918`

### K4:〈回退〉列的接點跟實際接點對不上
severity: minor
blocking: 否 這不影響功能設計,但照字面「一起拿掉」會漏接點,留下半拆狀態。
引句:「lumos 與掛鉤那一段在同一版一起拿掉」
漏列的接點如下,每一處都是拆掉時會被測試或讀端抓到的:
- `_KNOWN_GATES`:`scripts/lumos:19120`。
- `_GOV_LOCAL_PAIRS` 兩組:`scripts/lumos:1984`。`t_gov_split_pairs_drift` 照字面找寫入點,只拆一邊會紅。
- `HELP_WHEN`:`scripts/lumos:95185`;`add_parser("contract-diff"`(約 96698 一帶)與分派(約 97088 一帶)。
- 掛鉤的 `# 中斷就停:contract-diff|…` 清單行:`scripts/test_lumos.py:91781-91783` 要求清單筆數等於 `pp_stop_if_signaled` 行數。範圍 6 也沒提要加這一行。
- `_lint_waivers_split` 回傳形狀:呼叫端有四個,位置在 `scripts/lumos:47775`、`47828`、`47847`、`60910`。
- 另外,推送前掛鉤的時間說明,spec 指定寫進 `Systems/hook逾時預算`,但那篇是 Claude hook 的天花板節點,見 K10。

### K5:範圍 5 的放行分桶漏列幾處文字與計數接點
severity: minor
blocking: 否 用這個清單實作會漏改提示字樣、計數會錯,但 S20 能抓到大部分。
引句:「分桶改成前綴對照表,現有四桶之外多第五桶 `contract:`」
- `_lint_waive_show` 用「總未看過數 − secret 數」當「可 `--ack --all` 標」的數:file: `scripts/lumos:47775-47776`。`contract:` 未看過的會被算進去,但 `--all` 不標它,提示說謊。
- `_lint_waive_origin` 的提問(`scripts/lumos:47790`)會把 `contract:` 當成「這條新增告警」。
- `_lint_waive_ack` 的 `n_left`、`kind` 字樣寫死秘密掃描:`scripts/lumos:47866-47873`。
- 放行成功後的 AI 提示分支:`scripts/lumos:47962`。AI 放的 `contract:` 會掉進「用 `--ack --all` 看過」那句,照做標不到。
- `_lint_waivers_doctor_bits` 的分開數(`scripts/lumos:47828`)spec 有提 doctor,但沒列這一支。

### K6:新舊版本混用只處理了一個方向
severity: minor
blocking: 否 這是推廣風險,不是字面實作會錯。
引句:「掛鉤先找指令註冊字樣,舊 lumos 不叫;只有被推那一版的設定有 `"contract_diff"` 才提醒一行。」
- 新掛鉤配舊 lumos:有 grep 探測加提醒,掛鉤端正確。
  - file: `scripts/hooks/pre-push:811` 與 `826`。
- 舊掛鉤配新 lumos:沒人叫它,`contract_diff.gate: block` 在這台機器靜默失效,沒有提醒。
  - `lumos enforcement`(`scripts/lumos:43831`)與 doctor 都沒新增「掛鉤有沒有這一段」的檢查。
- 消費專案是整份複製 `scripts/lumos` 加 `scripts/hooks/pre-push`:file: `scripts/lumos:39106`、`41378` 的清單。沒更新的同事推送時沒有任何提醒,同一個專案不同機器的閘不一致。
- 舊版 lumos 的 `--ack --all` 會把 `contract:` 條目當新增告警一起標成人看過(file: `scripts/lumos:47864`)。這發生在推廣期間,不只在回退。〈回退〉只在回退段提到。

### K7:「沒比到」沒有出路定義;升版與真工具測試的空洞
severity: minor
blocking: 否 這些是 spec 缺口,不是字面實作會出錯。
引句:「出路印在清單前面(改回來、放行、這一次略過、整個專案先只提醒)」
引句:「任一版超過單檔讀取上限(沿用 `_VAULT_SAFE_FILE_MAX`)→ 沒比到」
引句:「S30、S31 用真 oasdiff,機器沒裝就跳過並印出來。」
- 四條出路只描述在「有破壞」的清單印法。「沒比到」(升版後輸出讀不懂、載入失敗、超過讀取上限、外部參照)沒有指紋可放行,spec 沒定義它印什麼出路。實作者容易照抄一條用不了的 `lint-waive` 指令。
- 最低版本 1.43.0,沒有上限。使用者升版造成輸出格式、`level` 數字或旗標改變時,所有開了閘的專案的每次推送都被擋(fail-closed),只剩單次略過這條出路。spec 在〈實務隱患〉承認這個方向,但沒給出降低爆炸半徑的辦法。
- 單檔上限 2 MB 是常數,不開設定鍵。大 API 的文件超過後永久擋,只能略過或降成只提醒。
  - file: `scripts/lumos:650`。
- 真工具測試只有 S30、S31 寫了「沒裝就跳過」;S34 的真工具那一列、S35 也要真 oasdiff,卻沒寫。CI 多半沒裝 oasdiff,這幾支在 CI 靜默跳過。真工具格式從此只在實作當天被驗過一次,升版後 fake 測試永遠綠。
- 對固定席節點 `Systems/bound-tests-gate` 的 `★INVARIANT★`(合約綁的測試要真跑,紅或懸空或證不出跑過才擋):這份設計不破壞它的字面。但「跳過 = rc 0」會讓 S30、S31、S35 在沒裝工具的機器上給出空殼綠燈,閘只看 rc。

### K8:外部參照偵測的細節沒定
severity: minor
blocking: 否 這是邊界取捨沒寫,實作者各自決定不會做出壞系統,只會有誤擋。
引句:「JSON 文件解開後走訪每個 `$ref`,YAML 文件逐行比 `$ref:` 後面的值」
- JSON 只該看值是字串的 `$ref` 鍵。`properties` 裡有名為 `$ref` 的屬性(值是物件)、`example` 裡有 `$ref` 字串,spec 沒說算不算。
- YAML「逐行比」沒說是只看鍵在行首,還是行內任何位置。`description:` 區塊文字裡寫到 `$ref: https://…`,會誤判成外部參照,並判「沒比到」。
- 巢狀很深的 JSON 走訪必須用迴圈、不能遞迴。spec 沒寫,遞迴溢位會變成「lumos 內部錯誤」類的沒比到。

### K9:「文件被刪」這筆假發現的指紋沒定義,搬家有盲點
severity: minor
blocking: 否 這是定義缺口,實作者要自己補,不影響整體設計。
引句:「基準有、被推那一版沒有 → 文件被刪,判有破壞(規則代號 `lumos-document-removed`),可放行(要人裁第 1 項)。」
- 範圍 5 的指紋五欄是規則代號、方法、API 路徑、文件路徑、`text`。刪檔這筆沒有方法、API 路徑和 `text`,spec 沒說這些欄填什麼。
- 被刪的文件放行後,新路徑因為「基準沒有」判成「新加的,不比」。同一個提交裡「搬家加破壞」不會被抓到,放行訊息也沒提醒使用者這點。

### K10:三版取最嚴與降級的相關記帳,spec 少了一格
severity: minor
blocking: 否 抽共用版自帶這個行為,缺的是 spec 與驗收沒寫它。
引句:「`gate` 的值與讀法跟 `secret_scan.gate` 同形:`block`、`warn`、`off`,三版取最嚴」
- `_ss_settings` 回傳 `relax`,秘密掃描在放寬時記 `relax-deferred`:file: `scripts/lumos:61034`。
- 〈結果種類〉的「一次呼叫只會落在下面一種」沒有這一格,帳的種類表也沒列。抽共用後契約閘會自動繼承這個記帳,spec 與驗收條款都沒提到,測試與節點補寫會漏。
- 引句:「這裡傳 `contract_diff` 與 `specs`」。這道閘需要每一版各自的 `specs` 取聯集,而現行 `_ss_settings` 只回一個 `mode` 和一個 `budget`;共用版新增回傳形狀要怎麼設計,spec 沒寫。S28 只驗 mode 與 budget。
  - 回傳形狀的現況:file: `scripts/lumos:60002-60055`。

### K11:時間成本
severity: minor
blocking: 否 spec 自己標了 ⚠,是承認的缺口。
引句:「不收 `--push-state`:oasdiff 實測 0.07 秒,不需要整次推送共用的時間預算。」
引句:「[[Systems/hook逾時預算]] 補這一道的時間」
- 每個 ref 不論專案開不開,都會多啟動一次 lumos(spec 自己引秘密掃描約 1.1 秒)。推多個 tag 時相加。沒有「先看一眼設定再決定叫不叫」的短路,「預設關」的專案也付這個成本。
- 最壞「50 支 × 20 秒」約 17 分鐘,而且逐支走完不提前停。沒有每個 ref 的累計上限,實務上會超過常見的工具逾時。
- 落點錯誤:`Systems/hook逾時預算` 的 about_code 是 `scripts/merge-claude-settings.py`,講的是 Claude hook 的內外層逾時,不是 git pre-push。
  - file: `docs/lumos-toolchain-knowledge/Systems/hook逾時預算.md:7-9`
  - 實際該補的家是 `Systems/bound-tests-gate`(它的 responsibility 寫了「推送前掛鉤的閘順序」)。

---

### 固定席節點逐條判
- `Systems/bound-tests-gate`:不影響字面合約。這份設計沒動 `code-loop check` 對 impact 固定席合約測試的真跑判定,新測試名稱也都可被 `-k` 過濾。實質缺口是 K7 的「跳過等於綠燈」。
- `Systems/reversibility-governance-ledger`:不影響。新增的兩組 `_GOV_LOCAL_PAIRS` 照字面寫入點,沿用 `t_gov_split_pairs_drift`。`extra` 的新欄位(`breaking`、`why` 等)不在 `_GOV_FIELD_TYPES` 內,不會踩型別衝突。
- `Systems/pitfalls-lint-adapter`:不影響既有行為。放行檔分桶按秘密掃描的前例加一類;缺漏是 K5。
- `Systems/room-guard`、`Systems/test-guard`:不影響。spec 只引用它們的否決紀錄當方向佐證,沒改它們的行為。
- `Systems/secret-scan`:行為不變是設計目標。抽共用要確保 `_ss_cfg_*` 的呼叫端與九處測試引用不變(S28 有條款);K2 與 K10 是抽共用後兩條容易偏掉的行為。
- `Systems/hook逾時預算`、`Systems/csharp規則包`:前者見 K11,後者只收採用說明,不影響。

### 逐節檢查
- 摘要、白話、為什麼:已讀,無 finding。
- 用詞:已讀,無 finding。
- 實測:已讀,無 finding。
- 範圍 1:見 K2、K10。
- 範圍 2:見 K2、K10。
- 範圍 3:已讀。我對照了 `_push_range_start`、`_push_mainlines`、`_push_no_mainline`、`_push_pick_base` 的原始碼,a、b、c、d 四個回傳值與推 tag 時不跳過候選的說法都對得上,無 finding。外部參照見 K8,文件被刪見 K9。
- 範圍 4:見 K7、K8。工作目錄、`--config`、`OASDIFF_` 三樣隔離,對照 `_lint_spawn` 的 `env_edit`(`scripts/lumos:48287`)可行。
- 範圍 5:見 K3、K5、K9。
- 範圍 6:見 K4、K6。
- 範圍 7、8:見 K10(抽共用)與 K11(落點)。
- 重用與抽共用:引用的函式與常數都存在;缺口見 K10。
- 每樣接在哪一道、結果種類:見 K2、K10。
- 沒裝、沒比到時怎麼講:見 K7。
- 照實講的限制、自建的機制、不做:已讀,無 finding。
- 實務隱患:逐類我的答案如下。
  - 對外送出:`--open` 與外部參照兩條路 spec 已擋,但外部參照的偵測有誤差(K8)。
  - 不可逆:暫存資料夾、治理帳、放行檔,無額外問題。
  - 守衛面:見 K4、K6。
  - 誤擋:見 K3、K7。
  - 工具升版:見 K7。
  - 新舊混用:見 K6。
  - 併發:無。理由:每次呼叫自己的暫存資料夾,放行檔寫入沿用既有鎖。
  - 資源釋放:無。理由:工具與暫存都登記進既有登記表,同秘密掃描。
  - 大文件:見 K7、K11。
  - 個資、金流:無。理由:只比文件形狀,輸出的只有規則代號與端點。
- 舊否決比對、依據來源:已讀,無 finding。
- 驗收條款、預期值表:見 K2、K7。
- 落地順序:已讀,無 finding。
- 回退:見 K4、K6。
- 要人裁、審計修正紀錄:已讀,無 finding。

最高等級:minor;blocking 共 0 條
