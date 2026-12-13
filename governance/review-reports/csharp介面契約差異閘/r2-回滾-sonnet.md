severity: major

整份已讀完,範圍是修訂稿的回退、撤除條件、放行、新舊版混搭與沒檢查的累積。範本外的函式、常數、指令參數我都開檔核對過,spec 引用的名字都存在。主要問題出在撤除條件的度量文法。

## V1 撤除條件的度量式有兩條以上寫不進現有度量文法
severity: major
blocking: 是(照字面把這三條寫成 `[retire:度量 …]` 會被提交檢查拒絕,或 doctor 永遠不判;撤除條件形同虛設)

引句:「下面三條都寫成 doctor 度量文法(`度量 <閘>.<種類> <比較> <整數> 近N週`)數得出的絕對數」

- ①②③ 三條各自對照文法,結果如下。
  - ① `skipped-env >= 10 近12週`:週數 12 超過上限 8。
  - ② `not-scanned >= 5 近4週`:`not-scanned` 不在允許的種類裡。
  - ③ 的 `passed >= 1 近8週`:`passed` 同樣不在允許的種類裡。
  - 只有 ③ 的 `blocked == 0 近8週` 合法,`==` 有支援。
- 允許的種類只有 `blocked`、`warned`、`skipped-env`、`hinted`、`acked`。
- 週數上限 8 是因為治理帳只讀檔尾 24MB,12 週的資料本來就讀不到。
- 不合法的度量式會被判「度量寫法不合,不判」,所以不會有任何一天報出「該撤」。
- 實作者若為了過檢查把 ③ 的 `passed` 條件拿掉,只剩 `blocked == 0 近8週`,就會在專案把閘關掉或沒開時誤報該撤。`_metric_gate_off` 只認有自己開關的幾道閘,`contract-diff` 不在裡面(見 V2)。
- file: `scripts/lumos:5361` 是 `_SLOT_METRIC_KINDS`,`scripts/lumos:5363` 是 `_SLOT_METRIC_MAX_WEEKS = 8`,`scripts/lumos:5482` 起的 `_slot_retire_err` 對種類與週數各有一道檢查。
- file: `scripts/lumos:4901` 的 `_gov_tail_bytes` 只讀檔尾,這是 8 週上限的原因。

## V2 度量的單位是每個 ref 一筆,而且 `_metric_gate_off` 沒登記這道閘
severity: minor
blocking: 否(不影響閘本身的行為,只是撤除門檻的意思會偏掉)

引句:「③上線後 `度量 contract-diff.blocked == 0 近8週` 而且同期 `度量 contract-diff.passed >= 1 近8週`」

- 掛鉤對每個 ref 叫一次 lumos,`skipped-env`、`not-scanned`、`passed` 都是每個 ref 一筆。
- 一次推 10 個 tag 並設 `LUMOS_SKIP_CONTRACT_DIFF=1`,就單獨湊滿 ① 的「>= 10」;預算用完時一次推 5 個 ref 也能湊滿 ② 的「>= 5」。門檻的單位是「事件數」,不是「推送次數」。
- ③ 的 `passed` 屬於 `_GOV_LOCAL_PAIRS`,只寫在各機器自己的本機帳。REVISIT 那個人只讀得到自己機器的 `passed`。
- 連帶要改的清單沒有列 `_metric_gate_off`。它對沒有分支的閘一律回 False,所以這道閘關掉後,度量照樣數。
- file: `scripts/lumos:5148` 的 `_metric_gate_off` 只有六道閘的分支。

## V3 「沒檢查」「沒有基準」只進本機帳,沒有任何人回頭看的辦法
severity: major
blocking: 是(這是無聲失效路徑,spec 預設的回頭機制按字面做不出來)

引句:「看每個推送者的機器有沒有 `contract-diff` 的事件(任一種)」

- 三條路都會變成「放行但沒人知道」:oasdiff 沒裝(離開碼 3、記本機 `skipped`)、限制⑰ 的 `no-base`(記本機 `passed`)、限制⑲ 的舊掛鉤。本機帳不進版控,別台機器的看不到。
- CI 不跑這道閘,所以沒有第二層補抓。
- REVISIT⑲ 的做法是翻治理帳,看有沒有機器從沒有 `contract-diff` 事件。但版控帳只有擋下類事件(`blocked`、`not-scanned`、`warned`、`skipped-env`),健康的機器一年可能一筆都沒有。
  - 沒裝工具的機器若有 `passed`,在本機帳也是「有事件(任一種)」,檢查會把它當正常。
  - 所以這個檢查分不出「閘在跑且乾淨」和「閘無聲失效」。
- RETIRE-IF 的三條沒有任何一條數 `skipped`。
- 這已經是 spec 自己承認的風險,按專案規則要附回頭條件。目前那一條按字面執行不出來。

引句:「有推送紀錄卻從沒有這道閘事件的機器有 1 台以上」

## V4 回退步驟的清單漏列幾樣
severity: minor
blocking: 否(拆完會留下殘渣,不會讓拆掉後的工具讀到崩)

引句:「指令與分派、`HELP_WHEN`、`_KNOWN_GATES`、`_GOV_LOCAL_PAIRS` 兩組、掛鉤那一段」

- 回退節說「照〈連帶要改的既有守衛與文件〉那張清單逐項反向拆」,但列出的項目少了下面幾樣。
  - `_metric_gate_off` 的分支。若照 V2 補了分支,拆時也要拿掉。
  - 要還原的數字:`_CI_TEST_TOOL_STEPS` 五支改回四支;`gh release download` 步驟 8 個改回 6 個;說明字「各四支」改回「各三支」。
  - 新 Systems 節點 `contract-diff` 與其他五篇補的句子,尤其是 `secret-scan` 那篇的「共用骨架」說明。
  - `reference.md` 在 `secret-scan` 旁補的 `contract-diff` 字樣。
- 治理帳舊事件、`_KNOWN_GATES` 拿掉後的統計我查過:`gov --stats` 對不認得的閘名只當一般列顯示,不會崩。這部分沒問題。
- file: `scripts/lumos:19779` 附近的統計迴圈對任何閘名都照列。

## V5 逐筆放行這條出路,緊急時其實不是一般人能用的那條
severity: minor
blocking: 否(spec 在別處已自己承認,只是擋下訊息的出路沒講)

引句:「改回來、逐筆放行(清單裡每一筆底下那一行)、這一次整道略過」

- 放行檔不在帳本檔清單,放行後必須提交它。
- 代碼審通過之後才提交放行檔,會讓已記的留痕失效。
- 緊急推送真正能用的只有環境變數略過。這一點寫在〈實務隱患〉最後一條,範圍 4 的出路段沒帶。

引句:「放行檔不是簿記檔,推送前才放行會讓已記的代碼審留痕失效」

- file: `scripts/lumos:47990` 附近的 `cmd_lint_waive`,放行成功後印的提示有同一句。

## V6 放行永久有效、可被舊版整批標看過,spec 兩處都接受了風險但沒有回頭條件
severity: minor
blocking: 否

引句:「`gate` 關掉再開,放行檔原封不動照樣有效」

- 限制⑬ 的永久放行沒有任何到期、列舉待複審或回頭條件,只說這一版不做。
  - 放行過 `lumos-document-removed` 的路徑,日後無論重建幾次再刪都不再報。
  - 同一筆欄位破壞補回再刪也一樣。
- 限制⑲ 說舊版 `--ack --all` 會把 `contract:` 條目一起標成看過,而且「推廣期間就會發生」。一旦標過就無法回復,「AI 放、沒人看過」的訊號會永久消失。spec 沒有任何緩解。
  - file: `scripts/lumos:47864` 的 `_lint_waive_ack` 目前只跳過 `secret:` 前綴,舊版必然會標到 `contract:`。

引句:「舊版 lumos 的 `lint-waive --ack --all` 會把 `contract:` 條目當新增告警一起標成看過(推廣期間就會發生,不只在回退)」

## V7 新掛鉤遇到拿掉指令的 lumos,會每次推送印一句不準確的提醒
severity: minor
blocking: 否

引句:「治理帳閘名 `contract-diff` 的事件留著;設定檔的 `contract_diff` 區塊舊版不讀」

- 回退說設定檔留著無害。但掛鉤現行的做法是:找不到註冊字樣、而被推那一版設定含 `"contract_diff"` 字樣,就印提醒。
- 照抄的話,階段②之後仍有舊掛鉤的機器,每個 ref 都會印「lumos 太舊」。這句話是錯的,是工具鏈拿掉了。
- 回退又規定 lumos 與掛鉤同版一起拿掉,但限制⑲ 說兩者會分開更新,這兩句互相矛盾。
- file: `scripts/hooks/pre-push:826` 的 `elif` 分支,提醒文字寫「太舊,或這一版工具鏈把它拿掉了」,文字本身已涵蓋兩種,所以只是持續出現,不會誤導。

## 其餘逐節回報
- 摘要、白話、為什麼、用詞、實測、範圍 1 到 4、結果種類、沒裝沒比到表:已讀,除上列外無 finding。
- 新舊版混搭:
  - 舊 lumos 配新設定:設定鍵被無視,沒有全域設定驗證器,不會崩。
  - 新 lumos 配舊掛鉤:限制⑲ 已寫明,但見 V3。
  - 舊 lumos 讀到 `contract:` 放行:會落進新增告警那一桶,見 V6。

## 固定席節點判定
- `Systems/bound-tests-gate`:不影響。它的合約是 code-loop check 對綁的測試逐支真跑,rc 非 0 就擋。
  - spec 新增的真工具測試在沒裝 oasdiff 時以 `_SrcOnly` 當跳過。
  - 帶 `-k` 子集時跳過數檢查不生效,rc 為 0,所以不會被合約判成紅。
  - 缺點是本機沒裝 oasdiff 時合約看起來過了、其實沒真跑;CI 有裝,所以最終擋得住。
- `Systems/reversibility-governance-ledger`:不影響。新增的兩組本機帳配對會以字面登記,既有的漂移測試會抓不一致。
- `Systems/pitfalls-lint-adapter`:不影響,新增第五桶且前四份順序不動。實作要把 `scripts/lumos` 裡所有用到 `_lint_waivers_split` 的地方一起改,spec 的清單已列。
- `Systems/csharp規則包`、`Systems/room-guard`、`Systems/test-guard`、`Systems/棧別提問表態閘`:不影響,這份只引用它們的既有決定,沒改它們。

## 實務隱患逐類
- **誤擋後的出路**:四條都做得出來,環境變數略過與逐筆放行可用;「設 `warn`」要上主線才算數,緊急時用不上,spec 已寫明。出路在這一節沒有永久性的洞,除了 V5、V6 兩處。
- **永久的洞**:放行綁指紋、不綁版本(限制⑬),見 V6。
- **併發**:無新增問題。狀態檔只活在這次推送的暫存資料夾,放行檔寫入沿用既有的上鎖函式。
- **對外送出、個資、金流**:無新增,spec 已把 `--open` 與外部參照關住。
- **資源釋放**:無新增。`_lint_wt_reap` 對 `work` 欄用 `rmtree`,對 `temps` 欄用逐檔刪除,spec 登記在 `work`,這個選法正確。

最高等級:major;blocking 共 2 條
