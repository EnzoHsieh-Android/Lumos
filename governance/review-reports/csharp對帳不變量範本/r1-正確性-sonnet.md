severity: major

我把範本草稿與夾具複製到臨時目錄,另埋了六種變體實跑,.NET 9.0、CsCheck 4.9.1。〈預期值表〉S4 的九列在每個埋錯版各跑 6 次、全部穩定重現。S1、S2 的程式碼假設也核對過,沒找到洞。臨時目錄已刪。

## 逐節
- 檔頭、〈用詞〉、〈兩題原文〉、〈範圍〉1、〈不做〉、〈回退〉、〈要人裁〉:已讀,無 finding。
  - 引用到的 10 個圖譜節點全部存在。
  - `_STACK_QUESTION_SPECS` 實數是 79 題,其中 cs 有 10 題,所以「cs 10→12」成立。
  - `_disp_test_only_err` 只檢查證據是否以 `test:` 開頭,S2 的回 2 與錯誤句成立。
  - 觸發比對是 `re.I`,`\bDebit` 對 `IsDebit` 不亮,成立。
- 〈範圍〉2、〈範圍〉3、〈範圍〉4、〈預期值表〉、〈驗收條款〉:見下列 finding。

## Findings

**1. R01 只數「落了幾類」,不核對「是哪一類」,標錯類的對帳器照綠**
- 位置:〈範圍〉2 的八條性質、〈兩題原文〉的 `cs-recon`、〈預期值表〉S4 的 `double`、`dropTheirs` 兩列。
- 問題:
  - 題目原文要求「每一筆差異落在且只落在一類(我有他無、他有我無、金額不符、狀態不符)」。
  - 草稿 R01 的斷言是 `Assert.Equal(same ? 0 : 1, kinds.Count)`,只比個數,不比 `Kind`。
  - 所以「我有他無」與「他有我無」互換、或金額不符報成狀態不符,R01 都不紅。
  - 〈照實講的限制〉只列了「配錯鍵」「重送金額不同」,沒提標錯類這一種。
  - 這是該性質最核心的失敗模式,卻在正確版與埋錯版都沒被測到。
- 佐證(實跑):`swapkind`(金額不符報成 `StatusMismatch`)與 `swapside`(`OursOnly` 與 `TheirsOnly` 互換)兩種埋錯,八條全過(`Passed: 8`)。
- 判準:照此實作,`cs-recon` 的 `test:` 證據可以指向一支抓不到標錯類的測試,而題目原文宣稱它抓得到,所以實作者會做出壞系統。
severity: major
- blocking: 是

引句:「每一筆差異落在且只落在一類(我有他無、他有我無、金額不符、狀態不符)」
file: `/private/tmp/claude-501/s/775841488459/scratchpad/csmod/recon-spike/LedgerProperties.cs:176`

**2. 草稿含 `Assert.True`,與 S3 的形狀守衛互相抵觸,S4 的紅綠是用這份草稿量的**
- 位置:〈範圍〉4、〈範圍〉2 末條、S3、〈預期值表〉末段說明。
- 問題:
  - 〈範圍〉2、4 與 S3 要求 T4 程式碼不得含 `Assert.True`、`Assert.False`。
  - 〈預期值表〉末段又說 S4 是用「範本草稿」量的。
  - 草稿 L03 有 `Assert.True(now.Count >= before.Count)`,R01 有 `Assert.True(ours.ContainsKey(r.Key) || …)`。
  - 照草稿原樣貼進 T4,`t_cs_recon_template_shape` 當場紅。
  - 要改寫就得重新確認 S4 九列,尤其是 R01 那條「不得出現兩邊都沒有的 key」。目前九個埋錯版沒有任何一個靠它翻紅,改壞也沒人發現。
- 判準:實作者第一次跑就會發現,改寫不難,但 S4 的來源與 T4 的實際內容對不上。
severity: minor
- blocking: 否

引句:「程式碼不用 `Assert.True` 與 `Assert.False`」
file: `/private/tmp/claude-501/s/775841488459/scratchpad/csmod/recon-spike/LedgerProperties.cs:125`、`/private/tmp/claude-501/s/775841488459/scratchpad/csmod/recon-spike/LedgerProperties.cs:176`

**3. 〈實務隱患〉「正確帳本每條性質對任何輸入都成立」只對夾具成立,對合理的其他正確設計會誤紅**
- 位置:〈實務隱患〉「隨機測試會不會偶發紅」、〈範圍〉2 的使用前提。
- 問題:
  - 產生器會產出同一筆交易裡同帳戶多腿的交易,也會產出金額為 0 的腿。
  - L00 要求「每筆分錄原樣進帳」。一個把同帳戶多腿合併的帳本,在沒有任何 bug 時就會被 L00 打紅。
  - R01 的產生器固定造 `±0.01` 的金額差,並要求該差一定被報告。有容差的對帳器(十題第 6 題就是要專案回答容差)對 `0.01` 的差不報,R01 誤紅。
  - R01 同時把「金額與狀態都不符」限定只報一類。
  - 使用前提只列了沖正編號規則與金額單位,沒提這幾個假設。
- 佐證(實跑):
  - `merge` 變體(合併同帳戶腿)紅 L00。
  - `tol` 變體(容差 0.01)紅 R01。
  - `zeroskip` 變體(略過 0 元腿)八條全綠,是因為 0 元腿的機率太低,不是設計保證。
- 判準:實作者不會做出壞系統,但會把紅燈歸給「帳本寫錯」。範本使用前提要補上這三個假設。
severity: minor
- blocking: 否

**4. 產生器永遠只用 `r-<原 id>` 沖正已入帳的交易,L05 沒測到「同一筆被沖兩次(不同沖正編號)」與「沖正未入帳的交易」**
- 位置:〈範圍〉2 的 L05、〈照實講的限制〉。
- 問題:
  - `ReverseOp` 只在 `posted.Contains(tx.Id)` 時產生,編號固定是 `$"r-{tx.Id}"`。
  - 對不同編號重複沖正會讓淨額變成 -原額的帳本,L05 不會抓到;沖正未入帳交易的行為也沒有被走到。
  - 〈照實講的限制〉沒列這兩種。
- 判準:這是已知性質的覆蓋缺口,要寫進限制,不改的話實作者會高估 L05。
severity: minor
- blocking: 否

**5. 夾具的專案檔會補上範本沒寫進套件圍欄的屬性,守衛抓不到「接入專案編不過」**
- 位置:〈範圍〉3「①的套件行原樣放進夾具的測試專案檔」、使用前提。
- 問題:
  - ③ 程式碼只有 `using CsCheck; using Xunit;`,其餘靠 `ImplicitUsings`。
  - 夾具專案檔自己帶 `ImplicitUsings`、`Nullable`,使用前提也沒列這兩項。
  - 接入專案若沒開 `ImplicitUsings`,貼上就編不過。實跑測試用的是夾具的專案檔,看不出來。
- 佐證(實跑):拿掉 `ImplicitUsings` 後建置,22 個 `CS0246: IReadOnlyList<> 找不到`。
- 判準:接入時一眼能看出錯在哪,不會做出壞系統,補一句使用前提即可。
severity: minor
- blocking: 否

**6. 文件同步清單漏列幾處同樣列舉「流程證據四題」的檔**
- 位置:〈範圍〉5。
- 問題:
  - 清單列了 `lumos-code-loop/SKILL.md`、`reference.md`、`06-代碼審與推送.md`。
  - `skills/csharp-idioms/checks-catalog.md` 的第 5、11 行與 `skills/csharp-idioms/SKILL.md` 的第 8 行也寫了「流程證據四題」。
  - 那些句子講的是 D-3、D-11、D-14 對應四題,新增兩題後仍然成立,不改也不錯。
  - 只是清單沒說明這幾處為何不動,實作者會在「改或不改」上猶豫。
- 判準:不影響行為。
severity: minor
- blocking: 否

## 固定席:對圖譜節點行為與合約的影響
- 不影響 `shape_only`、`test_evidence_only` 兩個既有旗標的語意:
  - 兩題都用既有旗標。
  - `_disp_test_only_err`、`_stack_applicability` 的 `shape_only` 分支不改。
  - 行數門檻不會讓新題亮,符合 S1 最後一列。
- 影響 `t_stack_question_triggers` 的 id 集合釘:新增兩個 id 必須同步改,spec 已列在〈範圍〉5 末條。
- 與「`test:<名>` 只驗前綴」的現況一致,不破壞既有合約。證據存在與否本來就不核對,spec 在〈不做〉第一條也承認。

## 實務隱患鏡頭
- 誤亮、漏亮:spec 已逐項講清楚,無新增。
- 資安、資料遷移、不可逆操作:無,只改題目表、文件與測試。實跑在臨時目錄且跑完刪除。
- 版本錯開、在途分支:無新增,沿用既有 RULE。
- 跑測試的環境:需要 .NET 9 與網路。spec 已寫明,且只在設了環境變數時才實跑。
- 判錯紅綠:見 finding 1、3、4,這是本次主要風險。

最嚴重 severity:major,blocking 條數 1(finding 1)。
最高等級:major
