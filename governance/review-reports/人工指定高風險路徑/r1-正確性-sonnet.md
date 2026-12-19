severity: major

審查範圍:逐節讀完 r1-snapshot.md,並對照 `scripts/lumos` 與 `scripts/hooks/pre-push`。〈量測〉表的百分比與提交數內部算得通,已讀無發現。〈現況〉所列函式經查都存在,行為也如所述。引用的 Issues 與 `Systems/hook信任邊界` 等節點只確認了連結目標存在。

## c1 〈做法〉6、7:提醒寫到標準錯誤,推送前掛鉤把它丟掉,實際推送時看不到
severity: major
blocking: 是 不改的話整個「長相只對帳」一半在生產路徑上是死的,而〈量測〉與裁定的理由都建立在「提醒會被人看到」上。

引句:「印一行以「提醒:」開頭的字到標準錯誤(推送前掛鉤會轉印)並放進 JSON 輸出」

〈做法〉7 的付款、並行提醒也是同一做法:印到標準錯誤,而且不升級。

spec 說掛鉤會轉印,但掛鉤的實際行為相反:

- file: `scripts/hooks/pre-push:597` 取分級用 `pitfalls --diff ... --no-lint --json ... 2>/dev/null`,標準錯誤整個丟掉。
- file: `scripts/hooks/pre-push:609` 只有 tier=high 時才重跑一次人讀版,同樣 `2>/dev/null`,輸出再用 `sed` 縮排印出。
- file: `scripts/hooks/pre-push:756` 的 tag 推送路徑也是 `2>/dev/null`。

會出事的輸入如下:

- S12、S22 的情境:standard 分級,只改清單外的 `OrderService.cs` 並加 `RefundAsync` 那行。
- S11 的情境:清單裡有拼錯的樣式。
- 測試直接呼叫 `pitfalls` 看標準錯誤會綠。但實際 `git push` 時,使用者與 AI 都看不到任何提醒。
- 這正是 spec 自己引為依據的 CODEOWNERS「寫錯的行被靜默略過」的問題,只是換了形態。
- 〈實務隱患〉最後一條說「提醒不擋:…每十個提交出現一次,看多了會被忽略」,但實際是一次都看不到。
- S11 說「JSON 的 risk_paths 欄應列出那一條」,但掛鉤只對 JSON 做 `grep` 取 tier 與 suite,不讀 `risk_paths`。

另有一處連帶問題:掛鉤在 high 時印的固定文案是「程式碼裡有高風險寫法(像是沒包交易的寫入…)」(`scripts/hooks/pre-push:603` 附近)。靠敏感路徑升 high、而且沒有任何命中行時,這句話講的理由是錯的。

做法需要補三件事:

- 指定提醒的實際出口。
- 補一條覆蓋掛鉤那一層的條款,不只測 `pitfalls` 本身。
- 改掛鉤的 high 文案。

## c2 〈做法〉2:單一版本範圍(沒有 `..`)取不到起點,spec 沒說用哪支函式
severity: minor
blocking: 否 只影響手動單一版本範圍,推送前掛鉤與 CI 都用 `a..b`。

引句:「用 `_lens_trusted_ref` 取版本與原因碼:有分岔點就讀那一版」

spec 沒有指定起點從哪支函式取。

- file: `scripts/lumos:81643` `_range_base` 對單一版本(例如 `lumos pitfalls --diff HEAD~1`)回 None。`_pitfall_tier` 現有程式就是用它取起點。
- file: `scripts/lumos:43527` `_diff_range_ends` 明確支援「單一版本」,起點是那個版本。
- file: `scripts/lumos:79676` `_lens_trusted_ref(root, None)` 會把 None 當作 merge-base 的參數。
- 照字面接上 `_range_base` 的話,None 會落到 git-failed,再走 spec 的第 5 點第三條,導致任何改動都被升 high。反過來接 `_diff_range_ends` 就是另一種行為。
- spec 該指定用哪支,並補一條條款。

## c3 〈做法〉2:沒有主線時讀起點,等於替「主線叫別的名字」的專案重新打開兩次推送繞過
severity: minor
blocking: 否 需要專案的主線不叫 main 或 master,而且要刻意分兩次推送。

引句:「no-mainline 讀起點(跟既有宣告的預設一樣)」

- file: `scripts/lumos:79684` `_mainline_ref` 只認 `main`、`master` 與它們的 upstream。主線叫 `develop` 或 `trunk` 的專案,每次都回 no-mainline。
- 這時第二次推送的起點是分支自己上次的遠端頂端。第一次推送拿掉清單並簽名,第二次推送改付款檔,讀到的就是已被改掉的清單。
- 這正是〈審查帶過來的問題〉「讀哪一版設定」要擋的兩次推送繞過。
- 既有的目標架構宣告沿用同一預設,是因為它只標檔、不升級。這份是拿來升級的閘,沿用同樣預設的理由不成立。
- 同檔 `_push_mainlines` 已認遠端 HEAD,spec 沒提到要用它。

## c4 〈做法〉1:非 UTF-8 算讀不懂,但讀版本的函式預設不檢查
severity: minor
blocking: 否 不影響主流程,但條款抓不到。

引句:「不是 UTF-8、不是 JSON,整份算讀不懂」

- file: `scripts/lumos:86781` `_json_at_ref` 預設是寬鬆解碼,非 UTF-8 會被換成替代字後照常解析,只有 `strict=True` 才當壞。
- spec 說「用 `_lumos_config_at_ref` 帶 `rel`」,沒說要帶 `strict=True`。
- 照字面接上的話,一份 Latin-1 編碼的宣告檔(樣式只含 ASCII)會被當成合法讀進來。
- 〈預期值表〉S8 的七組沒有非 UTF-8,所以沒有任何條款守。
- 工作目錄讀的那一條路徑(spec 說同樣分三態)也沒說要接受 BOM。現有 `_json_at_ref` 是接受的,兩邊會不一致。

## c5 〈做法〉各分支與〈驗收條款〉:有幾個分支沒有條款守
severity: minor
blocking: 否 屬覆蓋缺口,不改也不會做出錯的行為。

逐條對照〈做法〉的分支與 S1 到 S23,下列沒有任何條款:

- 〈做法〉2 的 no-mainline 讀起點。
- 〈做法〉5 第三條的「讀那一版時 git 失敗」。S9 只測 no-common-ancestor。
- 〈做法〉6 的「清單從工作目錄讀的不印」。
- 〈做法〉9 的 `state: untrusted`。
- S12 的 C# 只驗付款。並行的 `.cs` 詞組(RowVersion、Interlocked、SemaphoreSlim 等)與 `.kts` 沒有條款。〈量測〉表裡 eShop 的並行提醒佔 3.1%,主要就是 .NET,最需要驗的恰好是這組。
- 「其他副檔名不比並行」沒有負面案例。

## c6 〈做法〉5:同樣是「讀終點那一版」,no-base 看命中、no-common-ancestor 與 git-failed 卻一律升 high
severity: minor
blocking: 否 屬失敗時偏嚴的取向,spec 在 S9 明確選了,但跟 no-base 路徑不一致。

引句:「改看範圍終點那一版(終點是工作目錄就看工作目錄)有沒有宣告檔,有就升 high」

- 〈做法〉2 的 no-base(S19)讀終點清單、再比命中的檔。
- 〈做法〉5 第三條對 no-common-ancestor 與 git-failed 卻是只要終點有宣告檔就 high,不管這次改了什麼。
- 結果:`merge-base` 逾時或失敗時,有宣告的專案連只改 README 的推送都升 high。
- 同樣讀終點清單、用命中判定,就能少誤升,又不比 S9 寬鬆。
- spec 沒有說明為什麼兩條路刻意不同。

## c7 〈做法〉7 最後一點:「沒有宣告檔」的措辭在分支新增宣告時是錯的
severity: minor
blocking: 否 只影響提醒文字,而且受 c1 牽制,目前根本看不到。

引句:「沒有宣告檔的說「專案還沒有敏感路徑清單」並給檔名」

- S5 的情境:主線版沒有宣告檔,分支自己新增了宣告,同時在清單外的檔加付款字樣。
- 依「讀哪一版」的判斷是沒有清單,於是提醒會寫「專案還沒有敏感路徑清單」,但宣告檔其實已經在分支裡。
- spec 沒有區分「這一版沒有」與「專案根本沒有這個檔」。

## 計劃連結節點判讀

對 `Systems/pitfalls-code-loop`、`Systems/bound-tests-gate`、`Systems/design-loop` 與兩份 slim 節點的合約:這份設計不會破壞它們宣稱的行為。

- 它們的合約都是在 high 之後才啟動,這份只增加升 high 的來源。
- 它不改 high 之後的編制與下游閘,也不改 slim 安裝與卸載寫的檔。
- 錨點清單多一項,影響的是 `anchor approve` 與 `anchor verify`。這兩個節點掛在 `governance/anchor-baseline.json` 只是因為牽連同一支檔。
- 對 `Systems/hook信任邊界`:外來檔名印出前過 `_kill_esc` 的做法與它一致。但 c1 指出的 stderr 被掛鉤丟棄,會讓「提醒的出口」在這節點宣稱的掛鉤層沒有對應。

整體等級:重大,blocking 共 1 條(c1)。
