severity: major

臨時資料夾裡的實驗:改壞測試共 16 種,修前版取自 `969ab2a5` 的 `scripts/lumos`。`-k finding_rules` 在未改壞的複本上是 583 passed、0 failed。做完已刪掉我自己那一層臨時目錄,repo 沒有改任何檔。

## F1 舊報告裡第一個編號標題之前的真發現,不再算進「沒抽到」

severity: major
blocking: 是
引句:「top_lines = 1 + (legacy and len(sev_no) > 1 and sev_no[1] < first)」
依據: repro: 在臨時 git repo 的 `governance/review-reports/code-x/r1-s2.md` 寫入 `# 報告` / `## 1. 沒編號的一條` / `severity: major` / `## F2 乙` / `severity: minor`(各行間空一行),再跑 `python3.14 scripts/lumos finding-rules stats --repo <該目錄>`
```
修前:沒抽到:合格席報告裡另有 1 行等級宣告沒掛在編號標題底下(`### 1.` 這類),不算進上面的數字
修後:沒抽到:合格席報告裡另有 0 行等級宣告沒掛在編號標題底下(`### 1.` 這類),不算進上面的數字
```
歸因:有證據的修復回歸。修前印 1 行、修後印 0 行。

**失敗場景**:判法只看「第二條等級宣告在第一個編號標題之前」,沒看它是不是掛在某個沒編號的小節底下。這種真發現(上例是 major)既沒抽出,也不再算漏抽,使用者會以為全讀到了。這違反計劃範圍 1「沒掛上編號的等級行照既有的漏抽數印出」。

**本 repo 的實際卷證**,有抽出發現的舊格式檔裡也有這種情況:
- `折入去重留痕/r1-arch-架構對齊.md`:`### 讀 fold.json+驗證三條要不要抽 helper,未表態` 底下的 major 從計數消失(5→4)。
- `node-restore-sop/r2-s3.md`:`## 步驟 1` 底下唯一的 minor 消失(1→0)。

**建議**:只有當第二條宣告之前沒有任何 `##` 以下的小節標題時,才當成檔級。測試補一例「沒編號的小節排在 F1 之前」;現有的兩例都只把沒編號的段放在 F1 之後。

## F2 專案身分只取一個根提交,兩個不同專案會被併成一本帳,一邊記不收會撤掉另一邊的登記

severity: major
blocking: 是
引句:「rid = None if _git_is_shallow(root) else _secev_project_id(root, "HEAD")」
依據: repro: 造 A、B 兩個專案(各有自己的根提交),各用 `git merge --allow-unrelated-histories` 併入同一個共用歷史,且共用歷史的根雜湊排序最小;兩邊各 `note lifecycle --lang kotlin --from 糾正 --ref 同一句話 …`,之後 B 執行 `note --skip 喜好 --ref 同一句話 …`;每一步後跑 `finding-rules candidates --repo A --also B --lang kotlin --all`
```
修前 登記後: kotlin lifecycle:登記 2 筆、來源 2 個,符合:2 個不同來源
修前 B 記不收後: 還沒到條件的登記 1 組 … 登記 1 筆、來源 1 個
修後 登記後: 還沒到條件的登記 1 組
修後 B 記不收後: (只剩「合計:…B 讀到 2 筆」,A 自己的登記整個不見)
```
歸因:有證據的修復回歸。同一組 repo,修前兩個專案分得開,修後併成一本。

**失敗場景**:用 subtree 併入同一個共用庫、或併入同一段範本歷史的兩個專案,根提交集合不同,但排序後第一個相同。結果有兩個:
- 來源數少算,候選不出現。
- B 的「不收」撤掉 A 的登記。這違反 S10「甲專案記不收應不影響乙專案同文字的出處」。

計劃〈依據來源〉只接受「fork 併成同一專案時只會少算」,沒有涵蓋跨專案撤登記。純 fork(根集合完全相同)在修前就會併,不是這次新增的。

**建議**:合帳用的身分仍用全部根提交的集合。要共用既有函式,就讓它回整份清單。

## F3 全形斜線改成半形也套到自由文字出處,舊紀錄撤不掉

severity: minor
blocking: 否
引句:「.replace("\uff03", "#").replace("\uff0f", "/").split())」
依據: repro: 用修前版 `note lifecycle --lang kotlin --from 糾正 --ref "12/20 金額／折扣那次" --named …`,再用修後版 `note --skip 喜好 --ref "12/20 金額／折扣那次" …`,最後 `candidates --lang kotlin`
```
✓ 記下不收(喜好):12/20 金額/折扣那次
登記候選(… 1 組):
  kotlin lifecycle(生命週期):登記 1 筆 … 出處:12/20 金額／折扣那次
```
歸因:有證據的修復回歸。修前兩次存的字串相同,不收有效;修後存的是半形,對不上舊紀錄。

**失敗場景**:程式印「記下不收」,候選卻還在。自由文字的內容也被工具改寫了。目前功能還沒併主線,舊紀錄應該很少,所以列 minor。

**建議**:只有判成審查出處時才做斜線替換。

## F4 `code-` 開頭的自由文字帶 `--from` 時,第一個錯誤訊息指錯方向

severity: minor
blocking: 否
引句:「不是審查發現的話,開頭別用 code-」
依據: repro: `python3.14 scripts/lumos finding-rules note lifecycle --lang kotlin --from 糾正 --ref "code-review 會上主人糾正" --bad a --good b --by x --repo <臨時 repo>`
```
修前:✓ 登記了(rc=0)
修後:擋下:審查發現的出處不用帶 --from(來源就是審查)(rc=2)
照訊息拿掉 --from:擋下:出處 … 看起來是審查發現、寫法卻不對;…開頭別用 code-
```
歸因:有證據的修復回歸。修前收、修後擋。

擋下本身符合規格。問題是使用者要試兩次才看得到真正原因。建議出處寫法不對時,先報寫法錯誤,再檢查 `--from`。

## F5 保留行首縮排後,用 tab 縮排的壞例與好例印成 `\u0009`

severity: minor
blocking: 否
引句:「行首縮排留著:有些壞例只差縮排」
依據: repro: 呼叫 `_fr_out("壞例:"+_fr_first_diff("a\n\tfoo()","a\n\tbar()")[0])`
```
修後:      壞例:\u0009foo()
修前:      (修前)壞例:foo()
```
歸因:有證據的修復回歸。

用 tab 縮排的 Kotlin、C# 專案,每個例子前面都會多出 `\u0009\u0009`。建議印之前把 tab 換成空白。

## F6 標題的長空白只修了編號後面那段,編號前與 `Finding`、`發現` 後面仍是平方級

severity: minor
blocking: 否
引句:「先把連續空白併成一個、再限長度:等級樣式裡相鄰的可空空白會各自重掃整段」
依據: repro: 對 `"# 報告\n\n### F1 甲\nseverity: major\n\n### Finding" + " "*20000 + "x\n內文\n"` 呼叫 `_fr_legacy_text` 並計時
```
修後 Finding+空白 8.91s / 編號前空白 11.47s / 發現+空白 8.46s
修前 Finding+空白 11.06s / 編號前空白 13.97s
```
歸因:有證據的原有漏查。修前、修後都慢,同一族的位置沒掃完。

`_FR_HEAD_RE` 的 `\s*#?\s*`,以及既有的 `_SEV_HEADING_DECL_RE`,各要約 3 秒。長度放大十倍就會卡住 `code-loop pass` 的收尾提醒。這需要很反常的輸入,所以列 minor。建議整行先併空白,再做任何樣式比對。

## F7 印給人照抄的 `decide` 指令接了 `--also`,但沒接 `--repo`

severity: minor
blocking: 否
引句:「"--trial-hits <命中> --trial-fp <誤報> --note <理由> --by <誰>" + also)」
依據: repro: 在別的 repo 裡跑 `candidates --repo <work> --lang kotlin`,照印出的指令執行 `decide lifecycle --lang kotlin --reject --note 先不收這一類 --by y`
```
✓ 記下了:kotlin lifecycle 拒絕
    寫入 …/other/docs/.finding-rules-log.jsonl
```
歸因:有證據的原有漏查。修前、修後印的指令都沒有 `--repo`。

決策寫進目前目錄那本帳,`work` 的候選照樣列出。輸出有講寫到哪支檔,所以列 minor。建議有帶 `--repo` 時也接回指令。

## F8 `decide` 擋下訊息接回 `--also` 這個新分支沒有測試守著

severity: minor
blocking: 否
引句:「"看目前狀態:lumos finding-rules candidates --all" + _fr_also_flags(pool)」
依據: repro: 把這一行的 `+ _fr_also_flags(pool)` 拿掉,跑 `-k finding_rules_also_projects`、`_decide_lang`、`_three_gates_cli`
```
also_projects:15 passed, 0 failed
decide_lang:21 passed, 0 failed
three_gates_cli:70 passed, 0 failed
```
歸因:未判定。這是新分支的測試覆蓋缺口,沒有修前版可比。

## F9 計劃筆記對「專案身分」前後寫法不一致

severity: minor
blocking: 否
引句:「不只一個時取排序後第一個),沿用資安證據那支的識別」
依據: file: `docs/lumos-toolchain-knowledge/Projects/檢查規則收錄條件與通道_計劃.md:61`
歸因:有證據的修復回歸。這次修補只改了〈依據來源〉那一列。

第 61 行的名詞定義仍寫「所有沒有父提交的提交的集合」,第 168 行寫「取排序後第一個」。照 F2 的結果,建議保留「集合」。

## 修補三問

**① 原問題修好了嗎**(自己造輸入或跑改壞確認)

| 項目 | 結果 |
|---|---|
| 編號後兩萬個空白 | 修好,0.00 秒;其他位置仍慢,見 F6 |
| `code-` 沒斜線、全形斜線、同編號多條記不收 | 有效;副作用見 F3、F4 |
| 全部讀不出的 `pending` | 有效 |
| `--lang` 時 `unread_reports` 寫 null | 有效 |
| 檔首檔級等級不算漏抽 | 過度扣除,見 F1 |

**② 相鄰路徑**
- 專案身分:純 fork 修前修後都併成一本;多根且最小根相同的兩個專案是新壞掉的,見 F2。
- 空 repo 與問不到 git 時會退回資料夾身分。我只讀了程式,沒有實跑。
- 標題長度:2000 可讀,2001 整份算沒讀。原因會印成「等級寫得不一致或認不準」,對超長標題不太貼切。本 repo 卷證修前修後抽出的發現集合完全相同(14292 條,零增減),沒讀的份數也相同。
- 同編號記不收之後,`pending` 清單確實清掉(既有測試涵蓋)。
- 帳列時間沒帶時區一律排最前。工具自己寫的帳都帶時區。

**③ 新發現在修前、修後的結果**:見各條的歸因行。

## 改壞實驗表

| 改壞的地方 | 跑的測試 | 結果 |
|---|---|---|
| `code-` 沒斜線不認 | note_review_ref、note_skip | 紅(4 與 1) |
| 不換全形斜線 | note_review_ref | 紅 |
| 拿掉 `dup_ok` | note_skip | 紅 |
| 拿掉「同編號幾條一起」字樣 | note_skip | 紅 |
| 拿掉 `pending` 全讀不出分支 | pending | 紅 |
| `--lang` 份數照算 | registered_candidates | 紅 |
| 印出的 decide 指令不接 `--also` | three_gates_cli(另兩支綠) | 紅 |
| decide 擋下訊息不接 `--also` | also_projects、decide_lang、three_gates_cli | **全綠**(F8) |
| 拿掉淺層判斷 | also_projects | 紅 |
| 帳列時間恆為 0 | also_projects | 紅 |
| 決策不排序 | also_projects | 紅 |
| 壞例好例改回 `strip()` | registered_candidates | 紅 |
| 不併空白 | unread_explained | 紅 |
| 拿掉長度上限 | unread_explained | 紅 |
| `top_lines` 恆為 1 | legacy_reports | 紅 |
| 拿掉同名登記組提醒 | decide_lang | 紅 |

**計時斷言**:本機那 100 份實測 0.10 秒,上限 3 秒,當時系統負載 15 到 25,不太會因機器慢而紅。新案例的時間字串都明寫 `+08:00`,看不出時區相依。

## 圖譜筆記判定

派工詞說這次沒有附固定席節點,我只看了計劃的兩個落點。
- **`Systems/審查發現收成規則`**
  - 「三條 fr/ 規則只報不擋」「平台類別不給關鍵字、門檻不放寬」兩條 RULE:不影響,修補沒動接閘與分類關鍵字。
  - 「舊格式讀不可靠就整份不讀,並講幾份、為什麼」:整份不讀仍成立;部分讀出時的漏抽數被 F1 破壞。
  - 「分不出就要 `--confirmed`」:不影響,`_fr_ref_state` 沒改。
- **`Systems/pitfalls-code-loop`**:修補只加一行 `SEE:` 連結;留痕與推送判定沒動,不影響。

===報告結束===
