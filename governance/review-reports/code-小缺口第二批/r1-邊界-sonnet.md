severity: major

## F1 — 在倉庫子目錄記帳時,照根目錄寫的材料路徑全部讀不到,合法的拆包席被擋
severity: major
blocking: 是
引句:「讀法同 seat-check:先照目前目錄、再照派工單所在目錄」
依據: repro: 在臨時 git 倉庫的 `docs/` 子目錄跑 `python3.14 -B <被審倉庫>/scripts/lumos canary record none --loop code-x --round r1 --auditor sonnet --severity clean --findings 0 --report <絕對路徑>/r1-sonnet.md --snapshot <絕對路徑>/r1-snapshot.patch --scope-lines 2000`。整份 2000 行,兩包 1200 與 800 行,派工單用 `governance/review-reports/code-x/r1-pkg-a.patch` 這種根目錄相對路徑,兩包都給這一席。
```
擋下:--scope-lines 填 2000 是整份審查材料的行數,但派工單只給 sonnet 這一席下面這幾份(帳寫了改不掉,所以寫之前先擋):
    governance/review-reports/code-x/r1-pkg-a.patch:讀不到
    governance/review-reports/code-x/r1-pkg-b.patch:讀不到
  這一席只看了這幾份 → --scope-lines 改填這一席那幾份加起來的行數(wc -l);--snapshot 照舊(好幾份,改成其中一份會讓引句錨不到)
  真的把整份給了這一席 → 先在 r1 的派工單把整份快照補進它的 materials,再記一次
rc=2
```
file: `scripts/lumos:28836`

- **路徑怎麼走**:`_under_root(None, mp)` 照目前目錄找,`_under_root(f.parent, mp)` 照派工單所在目錄找。函式手上有 `repo_root`,卻沒拿它解析材料路徑。
- **後果**:同一張派工單在倉庫根跑會放行(實測),在子目錄跑就擋。S2 寫明「各份加起來的行數剛好也是這個數字時照舊寫帳」,這裡破了。
- **常見度**:我掃了本倉庫的派工單,根目錄相對路徑是最常見的寫法(`.patch` 約 5191 次,子目錄相對只有約 302 次)。
- **測試沒抓到**:`t_canary_scope_lines_vs_dispatch` 的材料都用裸檔名,靠派工單目錄就找得到,沒走過這個形狀。

## F2 — 材料帶說明文字或讀不到時照樣擋,還叫人填一個只算了一部分的行數
severity: major
blocking: 是
引句:「fix = f"--scope-lines 改填 {sum(known)}" if known else」
依據: repro: 直接呼叫 `_scope_lines_dispatch_block(root,"code-x","r1","s",2000)`。整份 2000 行,兩包 1200 與 800 行。C 案材料為 `["r1-pkg-code.patch","r1-pkg-docs.patch(圖譜部分)"]`;D 案材料為 `["r1-snapshot.patch(全份,2000 行)"]`。
```
===== C 兩包都給,其中一包路徑後面帶說明文字
擋下:--scope-lines 填 2000 是整份審查材料的行數,但派工單只給 s 這一席下面這幾份(帳寫了改不掉,所以寫之前先擋):
    r1-pkg-code.patch:1200 行
  這一席只看了這幾份 → --scope-lines 改填 1200;--snapshot 也改成那一份
===== D 整份帶說明文字
擋下:--scope-lines 填 2000 是整份審查材料的行數,但派工單只給 s 這一席下面這幾份(帳寫了改不掉,所以寫之前先擋):
    r1-snapshot.patch(全份,2000 行):讀不到
```
file: `scripts/lumos:28832`

- **C 案**:帶說明的那一包副檔名變成 `.patch(圖譜部分)`,被踢出清單,訊息裡完全沒提到它。擋下訊息叫人把行數填 1200、快照改成單包,照做就在改不掉的帳上寫進假數字(實際看了 2000 行)。任何一包打錯字、被壓成 `.xz` 或被清掉,也走同一條路。
- **D 案**:派工單明明列了整份快照,只因後面帶括號說明,檔名比不中就被擋。
- **本倉庫真的有這種寫法**:`code-改檔題庫擴充/r2-dispatch.json` 的 `"r2-snapshot.patch(完整改動,776 行)"`,以及 `code-後端情境出題` r2、r3 的 `"…-snapshot.patch(只需讀檔名清單…)"`。
- **和函式自己的說明不合**:說明寫「判不出來一律放行」。有材料讀不到時加總根本算不出來,應該放行,至少不能給具體數字。

## F3 — 拆成兩份 `.diff` 全給同一席會被誤擋,因為加總只認 `.patch` 和 `.md`
severity: major
blocking: 是
引句:「pack = {mp: c for mp, c in counts.items() if Path(mp).suffix in (".patch", ".md")}」
依據: repro: 同上的呼叫。整份 2000 行,材料 `["a.diff","b.diff"]`(1200 與 800 行)。
```
===== F 兩份 .diff 加起來剛好整份
擋下:--scope-lines 填 2000 是整份審查材料的行數,但派工單只給 s 這一席下面這幾份(帳寫了改不掉,所以寫之前先擋):
    a.diff:1200 行
    b.diff:800 行
```
file: `scripts/lumos:28838`

`.diff` 就是補丁,本倉庫派工單裡也常用(絕對路徑加相對路徑約 108 次)。加起來剛好是整份卻被擋,違反 S2 的「各份加起來」。

## F4 — 加總會把同一份檔算兩次,也會把附帶的參考筆記算進去
severity: minor
blocking: 否
引句:「材料 → 寫著它的那份派工單(讀相對路徑要用);保留順序、去重」
依據: repro: 同上的呼叫。整份 2000 行,席位列 `["r1-pkg-small.patch"]`(300 行),最外層用根目錄路徑列同一個檔。
```
    r1-pkg-small.patch:300 行
    governance/review-reports/code-x/r1-pkg-small.patch:300 行
  這一席只看了這幾份 → --scope-lines 改填 600;--snapshot 照舊(好幾份,改成其中一份會讓引句錨不到)
```
file: `scripts/lumos:28829`

- **重複計算**:去重只比字串,同一檔兩種寫法會叫人填 600。我掃本倉庫派工單,只找到 1 張有這種重複,所以列 minor。
- **參考筆記**(只讀程式推得,沒另外跑):材料是兩包補丁加一份 `r1-intake.md` 或計劃筆記時,總和會超過整份。拆包全給的席一樣被擋,建議的數字也把參考文件算進去。

## F5 — 淺複製、計劃還沒提交的高風險計劃,不會照 S3 擋
severity: minor
blocking: 否
引句:「不論風險高低,淺複製時應擋下並只講補齊歷史」
依據: file: `scripts/lumos:16854`

- **走法**:高風險且計劃沒進歷史時 `first` 是 `None`,`if first is not None and shallow` 不成立,改跟 HEAD 比;測試在 HEAD 裡就放行。
- **判斷**:放行本身合理(HEAD 的樹是完整的),是條款和〈做法〉的字面(「兩種風險都擋」)與實作不一致。改字面即可。
- **驗證**:只讀程式,沒實跑。

## 證據包
誤報: Eb3dd44e0245c 理由:`_newline_count` 用 `with open` 開檔,正常與例外路徑都會關檔,而且開檔前先檢查 `is_file()`。

## 固定席筆記(分組判定)
- **loop-convergence-recording**:記帳多了一條寫前擋下,治理事件與統計那格接得上。誤擋問題見 F1 到 F4。
- **kotlin規則包**:改成有列沒查證就回失敗,是計劃範圍 4 要的行為。兩條輸出路都有併入;`check()` 本來就要讀型錄,所以 `--json` 路沒有新增的缺檔崩潰面。
- **design-loop(處置閘合約)**:diff 沒碰處置閘第五步,不影響。
- **lumos-cli-read(search 預設排除合約)**:沒碰 search,不影響。
- **guard-kill(rc 優先序與 JSON 合約)**:沒碰 guard kill,不影響。
- **bound-tests-gate**:沒碰 code-loop check 跑合約測試的路徑,不影響。
- **lumos-cli-lifecycle(re-inject 合約)**:沒碰注入邏輯,不影響。
- **pitfalls-code-loop**:diff 沒改分級與留痕邏輯,不影響。
- **只列名的節點**:沒有逐篇讀。

## 這次新增的殘留
附註說算不出來,所以我自己查了:範圍內 `governance/residual-index.json` 沒有改動,`docs/.governance-log.jsonl` 新增 20 列,其中沒有 `residual-ask`。因此沒有要逐條回答的換號重問或第二代理問題。

## 其他查過、沒列發現的
- **行數邊界**:剛好 1800 不核對,跟條款「超過」一致。
- **沒帶 loop 或 round**:找不到整份快照,放行。
- **派工單壞掉**:材料欄是物件、JSON 壞掉、派工單是目錄,都放行。
- **派工單是具名管線**:`read_text` 沒先檢查 `is_file()`,理論上會卡住;現實中不會出現,沒列。
- **舊照留失效**:寬限日期早已過,拿掉它只改失效原因的字。
- **`[keeps]`**:沒綁測試、綁多支、人裁條款、非 git 目錄,讀程式沒看出問題。
- **沒跑的部分**:沒跑測試總檔。臨時目錄 `/tmp/lumos-seat-work/code-小缺口第二批/邊界-sonnet` 已照指定指令刪除。

總結:最高等級 major(F1、F2、F3,都是行數核對誤擋,其中 F2 會引導人寫進假數字)。
