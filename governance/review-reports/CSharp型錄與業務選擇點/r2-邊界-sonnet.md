severity: minor

邊界鏡頭,第 2 輪(設計審席位 `CSharp型錄與業務選擇點/r2/邊界-sonnet`)。修訂稿新寫的已知限制、範圍 0、改過的撤除條件與回退步驟,我都照邊界輸入走了一遍。沒有 major 級的洞,以下 8 條都是「照著做會卡住或判錯」的 minor。

我實際動手驗證的只有第 7 條。我把 w44 差異裡的 CS-53、CS-52 規則抽出來,用 ast-grep 0.51.2 在 `/tmp` 底下掃自造樣本。其餘幾條是讀 `scripts/lumos` 與卷證輸出得到的。

## 發現

1. 範圍 5 的「補量一趟推送成本」在 demo 探針上做不出來
severity: minor
   - blocking: 否 — 實作者會卡在這一步、自己決定替代做法,但不會做出壞系統。
   - 引句:「補量一趟推送的成本:拿 biz 與 demo 探針,各跑一趟 choice-kill」
   - 〈用詞〉寫 demo、edge「只看引擎挑法、沒編譯」,所以 demo 沒有基準、沒有守的測試,choice-kill 跑不起來。
   - file: `/private/tmp/claude-501/s/634972713162/scratchpad/w44/out/picks-compare.txt` 寫 demo 有 53 個壞法行,超過既有上限 30 個(`_CHOICE_MAX_MUTANTS`)。就算能跑,一趟也跑不完。
   - 條款 S11 又把這件事列進手動驗收,所以 S11 照字面達不到。

2. 撤除條件要「從放行檔該列扣掉」,但放行檔裡沒有列號
severity: minor
   - blocking: 否 — 照做的人會找不到「那一列」,決定時要自己想辦法補。
   - 引句:「要從放行檔 `.lumos/lint-waivers.json` 那一列的放行理由扣掉」
   - file: `scripts/lumos:47463` 附近的 `_lint_waivers_add` 只寫 `key`(`choice:<檔>:<行指紋>`)、`rule`(固定是 choice-kill)、`file`、`reason`、`by`、`ts`,沒有 `row`。
   - 列號只存在治理帳的 `ck_waive` 事件裡。`lumos gov --stats` 的〈依列號〉只印各標籤的放行數,不列是哪幾行。
   - 要扣就得拿放行檔的鍵,去帳上用(檔,行指紋)反查列號,計劃沒寫這一步。
   - 〈回退〉「只退一列」那條「把掛那一列號的放行列出來讓人複核」是同一個根因,用 stats 列不出來。

3. 撤除條件裡「跑不出結果超過三成」沒有最低樣本數
severity: minor
   - blocking: 否 — 只會讓人過早撤列,撤列可逆。
   - 引句:「是一般編譯錯誤 → 那一列收窄或撤」
   - 第一條「壞法 20 個以上」有下限,這一條沒有。
   - 例:某列八週只有 1 個壞法,剛好是明寫型別的 `IIncludableQueryable<,> q = db.Orders.Include(…)`,拿掉 `.Include` 後 CS0029。分子 1、分母 1,等於 100%,照字面要收窄或撤。
   - 證據裡的編不過本來就集中在少數幾列(cf 探針每列 1 個候選),小樣本會常態觸發。

4. 整批降級的前提沒說跑哪個帳,也沒擋「宣告了但沒資料」
severity: minor
   - blocking: 否 — 錯在判斷依據,降級可逆。
   - 引句:「前提:這八週裡至少一個專案在設定裡宣告了 C#;沒有就順延八週,不撤」
   - 工具鏈 repo 自己的 `.lumos/config.json` 是 `test_profile: python`,沒宣告 C#。在這裡跑 `lumos gov --stats`,壞法必為 0,前提不成立,結果是永遠順延。
   - 帳是每個 repo 各一份,計劃沒說在哪個消費專案跑,也沒說多個專案怎麼加總。
   - `cmd_gov` 預設只看近 90 天(`since_days=90`,`scripts/lumos:19587`)。2027-03-05 那幾個回頭條件離上線日 88 天,晚幾天跑就會丟掉最早的事件。
   - 前提只擋「沒人宣告」,不擋「宣告了但八週沒改到 C#」或「基準一直不綠」。基準不綠沒跑的壞法不計入〈依列號〉(`_gov_choice_count_verdict`),壞法就 <5,照字面會降級。

5. 順延只涵蓋 `9999-12-31` 這一種關法,且沒人能機械記帳
severity: minor
   - blocking: 否 — 日期會漂移,不會做出壞系統。
   - 引句:「有人用 `LUMOS_CHOICE_SINCE_CSHARP=9999-12-31` 臨時關掉選擇點的天數」
   - file: `scripts/lumos:84292`(`hint_exit`)引擎自己教專案的做法是「設成未來的日期再推」,日期隨意,不是 9999。
   - file: `scripts/lumos:84334` 起的 `_choice_lang_since` 還有另一個總開關 `LUMOS_CHOICE_SINCE`,也會關掉 C#,計劃沒提。
   - 在消費專案臨時關的人不會去改這份工具鏈計劃的〈審計修正紀錄〉。固定寫死的 REVISIT 日期也沒有機制跟著順延,doctor 會照原日期唸。

6. 範圍 8 與 S14 用 bundle 還原探針重跑 `choice-points`,沒寫要帶的範圍
severity: minor
   - blocking: 否 — 還原者看到 rc 2 後可以自己補,但會浪費一輪。
   - 引句:「9 個探針的 `choice-points`,對照卷證 `evidence/w44-out/picks-compare.txt`」
   - file: `scripts/lumos:84067` 的 `_choice_range`:沒給 `--diff`、而目前分支是 main 或 master 時 rc 2,訊息是「目前分支就是主線」。`git clone <探針>.bundle` 出來的預設分支很可能是這兩個名字之一。
   - 每個探針要帶的 A..B 只存在 `evidence/w44-out/b-<探針>-points.txt` 的第一行,例如 biz 是 `90453d8c2090..41924c7b4533`。計劃沒說從那裡讀。
   - biz 的右端在 w40 是 `8b27f6442f89`,在 w44 是 `41924c7b4533`,代表探針 HEAD 在兩次實跑之間動過。範圍 0 沒寫 bundle 要在哪個狀態打。
   - ⚠ 我看不到探針本身,判不了 `.lumos/config.json` 的 C# 宣告(`_platform_declares`)有沒有被提交進探針。沒提交就會在 bundle 裡缺這個檔,`_choice_manual_langs` 當成沒宣告。請編排者確認。

7. CS-53 對「接收者是呼叫或 await」的唯一一句,刪掉的是整個請求,不只是檢查
severity: minor
   - blocking: 否 — 殺掉紀錄的意義變了,但不會讓系統壞掉。
   - 引句:「區塊唯一一句 `EnsureSuccessStatusCode();` → 刪掉」
   - 我用 w44 的 CS-53 規則掃自造樣本,`(await http.GetAsync(u)).EnsureSuccessStatusCode();` 與 `Send().EnsureSuccessStatusCode();` 單獨站在大括號裡時,都命中 CS-53。
   - 套壞法是刪整句,會連 GET 或 Send 一起刪,測試只要驗「有送出請求」就殺得掉。
   - 那一列要問的業務題是「非成功回應要不要丟出去」,殺掉的原因卻是「沒送請求」,所以分不出測試有沒有守到狀態碼。
   - CS-52 對同形狀是保留接收者、只拿掉呼叫,所以沒這個問題。計劃只講 CS-52 的接收者判法,沒處理 CS-53。
   - file: w44 差異 `/private/tmp/claude-501/s/634972713162/scratchpad/w44/w44-catalog-27rows.diff` 的 rs.yml CS-53 段(約第 445 行起),`pattern` 是 `$A.EnsureSuccessStatusCode();`,`$A` 不限。
   - 探針的 `Rs.cs:19` 是 `r.EnsureSuccessStatusCode();`,接收者是單純變數,所以實跑沒碰到。

8. 整批降級(退回)沒要求同時收掉這份的 REVISIT 與 RETIRE-IF
severity: minor
   - blocking: 否 — 只是 doctor 到期後會唸一堆已無意義的提醒。
   - 引句:「整批降成只留情境題條列。前提:這八週裡至少一個專案在設定裡宣告了 C#」
   - 降級最早發生在 2027-02-01,但〈不做〉與〈實務隱患〉有約 10 條 2027-03-05 的 REVISIT,讀的是 `CS-48` 起各列的帳,整批退回後那些列已撤、不再產生事件。
   - 〈回退〉的整批退回清單只列型錄、規則、樣本、測試、圖譜 WHY/PITFALL/RULE、skill,沒列「刪或結案這些 REVISIT 與其餘 RETIRE-IF」。

## 已讀、無 finding

- 範圍 1 的 S9、S3 字串常數做法:行指紋只取各行去空白後的文字加相對路徑,我檢查過 w44 全部壞法行,沒有反斜線或三引號,沒看到會讓內嵌字串走樣的輸入。
- 範圍 4 的測試清單與〈回退〉清單:10 個新測試名一致。
- 對「CS1717 / `TreatWarningsAsErrors`」的已知限制:`compile_err_re` 是 `\.cs(行,欄): error [A-Za-z]+\d+`(`scripts/lumos:84235`),分析器代號 CA、IDE 也吃得到,所以「一律記成壞法編不過」成立。
- 新增的〈用詞〉項(卷證、w42、w60、m7、依列號的數)與〈審計修正紀錄〉等內部交叉引用,目標都存在。
- 空號 `CS-57` 與整批退回的撤號行寫法:`_choice_retired` 用集合解析,重複列號不會出錯。

## 風險類(邊界角度)

- 守衛面:碰到,見第 2、3、4 條,都是撤除判準會判錯的方向。
- 效能:碰到,見第 1 條。
- 併發、外部呼叫、不可逆、資安、金流:無,這份不新增這類路徑。

最嚴重 severity:minor;blocking 共 0 條(8 條 finding,全為 minor)。
