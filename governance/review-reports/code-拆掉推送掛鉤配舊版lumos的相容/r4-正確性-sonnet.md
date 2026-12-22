severity: minor

## 發現

### F1 ⚠ 寫到一半的四欄行會被當成舊掛鉤的三欄擋下行

引句:「elif len(parts) == 3:」

**哪個輸入**:擋下檔裡有一行在第三欄之後被截斷,例如磁碟滿時的部分寫入,只留下 `passed<tab>home<tab>refs/heads/x`,第四欄的 tab 沒寫進去。這個前提很窄,我是直接手寫這種檔重現的,沒有真的把磁碟寫滿。

**走到哪一段**:`_push_summary_rows` 的三欄分支不檢查第一欄,把狀態詞 `passed` 當成閘名、補成 `blocked`。

**壞在哪**:掛鉤記的擋下筆數是 0(不擋,接著跑全套),彙總卻印「共有 1 筆擋下」,閘名是 `passed`,還說「全套測試這次沒跑」。依程式,有治理帳的 repo 還會記一筆 `prepush-summary` blocked(我的臨時 repo 沒有帳,帳這一步沒實跑)。擋不擋本身不受影響,壞的是彙總與帳。舊掛鉤不會寫出以 `blocked`、`passed`、`skipped` 當閘名的三欄行,所以這種行可以直接丟掉。

歸因:未判定。修前版本沒有實跑。靜態上,`git diff --stat 2451f4548..452dc5765 -- scripts/` 只列出 `scripts/test_lumos.py`,這一段不是這輪修補改的。

severity: minor
blocking: 否
依據: repro: `printf 'passed\thome\trefs/heads/x\n' > t; python3.14 scripts/lumos push-summary --blocks-file t --count 0 --refs 1 --repo <空的臨時 git repo>`
```
══ 這次推送共有 1 筆擋下(1 道閘)══
  1. passed:refs/heads/x
每一道怎麼處理看上面那一段;全套測試這次沒跑(便宜的閘先擋下了),修好之後重推會再從頭跑一次。
rc=0
```
file: `scripts/lumos:88028`

除此之外,沒有找到會讓擋下變放行、漏記或重複記、或計數錯的輸入。

## 本案特定鏡頭

- **握手判讀**:
  - 回 0 但格式不對、版本太小、回 2,都講「版本對不上」;其他非零講「跑不起來」;128 以上停下。
  - `\r` 有先去掉,空輸出印「沒有輸出」,超過 9 位數字不符合樣式所以擋下,前導零照十進位比。
  - 失敗訊息叫人跑的 `python3 scripts/lumos hook-api`,我用系統的 3.9.6 實跑,回 0、印得出版本。
- **逐 ref 九道閘**:逐條路徑看過,擋、沒擋、這次沒檢查各記一筆。
  - 代碼審擋下依種類記多筆,這是刻意的,閘數仍只算一道。
  - 範圍是空的、沒有知識庫、空樹算不出、沒有非刪除的推送行,都有記 skipped。
  - 被中斷時直接停下,不會走到彙總。
- **push-summary 計數**:N 取 `--count` 與 blocked 行數的大者,M 與帳上閘名只數 blocked。全是三欄時不印「其他閘」,沒擋下只印一行。除 F1 外沒有發現錯。
- **`have_vault` 與規格閘**:`main` 只用 `--vault` 或 `find_vault` 找知識庫,掛鉤沒帶 `--vault`,兩邊候選規則一致。沒有知識庫時跳過規格閘,沒看到原本會擋、現在放行的情形。

## 修補與保留案例

這一輪 `scripts/` 底下只改了 `scripts/test_lumos.py`,掛鉤與 lumos 沒改。

- **repair(旗標檢查器)**:在被審版本上跑 `-k prepush_hook_api`,21 過、0 紅,含旗標檢查那一支。修前版本沒有實跑,「修前會紅」**未判定**。
- **preserve**:
  - `-k push_summary` 57 過、0 紅;`-k t_push_gates` 20 過、0 紅。
  - `scripts/test_lumos.py` 沒有同名的 `def t_` 函式。
  - 舊掛鉤配新 lumos:修前主線掛鉤用 grep 探的 9 個字樣,新 lumos 裡都還在。舊掛鉤整支沒有實跑。
- 計劃〈回退〉節、舊計劃與 Issue 的文字不在本席範圍(另有別席看),**未判定**。

## 圖譜鏡頭

- **bound-tests-gate(合約)**:不影響。`code-loop check` 本體沒改,掛鉤只是固定帶 `--keep-going` 等旗標,擋下仍看 rc1。
- **lumos-cli-read(search 合約)**、**guard-kill(rc 與 JSON 合約)**:不影響,差異沒碰到這兩段程式。
- **測試假綠形態(合約)**:本席只看到旗標檢查那支有 ⑥⑦ 兩條前置斷言。其他測試由別席看。
- **code-loop 守衛 main-direct 盲區**:不影響,代碼審那道仍逐 ref 讀推送行判範圍。
- **pitfalls-code-loop、reversibility-governance-ledger、loop-convergence-recording**:不影響。帳只是多一個 `skipped` 欄,沒動分級與收斂判定。
- **超出上限只列名的其他節點**:沒有逐篇打開。
- **這次新增的殘留**:沒有。`969ff7a35..6647b7c77` 的差異沒有動 `governance/residual-index.json`,`docs/.governance-log.jsonl` 新增的列裡 grep `residual` 是 0 筆。因此沒有換編號或改字重問的問答,也沒有第二個代理需要比對。

我的臨時目錄 `/tmp/lumos-seat-work/code-拆掉推送掛鉤配舊版lumos的相容/正確性-sonnet` 已刪。pitfalls 沒有附角色卡,第 5 項略過。

總結:整份最高嚴重度為 minor
