severity: minor

## F1 稀疏規則沒擋換行:版本庫裡的資料夾名能插進排除規則,把工作樹的程式檔撤掉

severity: minor

blocking: 否

引句:「return "".join("\\" + c if c in "\\*?[" else c for c in name)」

file: `scripts/evidence_sparse.py:201`

依據: 我在臨時 repo 實跑重現(見下)。屬派工類別②(照著外來名稱寫檔)。它要刻意做檔名、再手寫帳列,落在「刻意多步偽造」那一側,所以只標 minor。

攻擊路徑:
1. 誰:能讓提交進到這個 repo 的人,例如送 PR 的人。
2. 從哪裡:兩樣東西。一是 `governance/review-reports/` 下名字含換行的資料夾,例如 `x\n!scripts`;二是 canary 帳裡掛在某個正常迴圈名下的一列,`report_path` 指向那個資料夾。
3. 送什麼:使用者在開著稀疏取出的工作樹跑帶該迴圈的指令,例如 `lumos loop status code-a`。`_evidence_ledger_rows` 讀到帳列,`mentioned()` 認出那個資料夾名。`_add` 把名字原樣串進 `sparse-checkout add --stdin`;`_escape` 只處理 `\ * ? [`,換行後面的 `!scripts` 因此成了獨立的排除規則。
4. 拿到什麼:git 把沒改動過的 `scripts/` 從工作樹撤掉。指令雖然回「補不到」並擋下,規則已經寫進 `.git/info/sparse-checkout`,傷害留著。
   - 本 repo 的掛鉤在 `scripts/hooks/`。`core.hooksPath` 指向那裡的話,之後的提交與推送大概不會跑任何閘。這一步是推論,我只驗到檔案消失。
   - 資料夾名也原樣進了「擋下」訊息,AI 會讀到。

重現方式:臨時 repo 放 `scripts/hooks/pre-push`、`governance/review-reports/code-a/r1.md` 與 `…/x\n!scripts/r1.md`,提交後設 `sparse-checkout set --no-cone '/*' '!/governance/review-reports/'`,再用 `Tree.mentioned` 加 `Tree.fetch`,餵一列指向惡意資料夾的帳。

```
before scripts exists True
loops {'x\n!scripts', 'code-a'}
ERR x
!scripts 的審查證據沒取出,補不到(還缺 1 份)。
after scripts exists False
/*
!/governance/review-reports/
/governance/review-reports/code-a
/governance/review-reports/x
!scripts
```

建議修法:寫規則之前,名字含控制字元(至少 `\n`、`\r`)的一律不寫,直接丟 `Unavailable`。直接放在 `review-reports/` 下的散檔路徑走同一條規則。錯誤訊息裡的名字改用既有的消毒函式。

## 證據包逐筆判讀
1. Eb67ca222e0db(C901 複雜度):不是資安面。
2. E3506760ea913(效能):歸資源席。
3. E0b6483d54831(併發):本 repo 範圍外,標誤報。
4. Efd5da2dd1c6e、E876b46d7022a(棧別題):「這次沒有新增網路或第三方呼叫」的表態,就我看的範圍沒有反例。
5. 秘密掃描那一列寫「沒檢查」。我改用樣式比對掃了 patch 新增行的金鑰與信箱,唯一命中是計劃筆記裡一條公開郵件串連結,不是密鑰。這只是樣式比對,不等於 gitleaks 掃過。

## 三類逐項
- **①提示注入**:除 F1 附帶的資料夾名回顯外,已看,無。
- **②讀寫與執行越界**:除 F1 外沒找到可利用的洞。
  - 補取模組載入前會核對內容指紋。
  - 鎖檔走 `_regular_own_fd`,不跟捷徑、只認自己的檔。
  - 只有本機設了稀疏取出的工作樹才會跑寫檔那條路,一般 clone 來的陌生 repo 走不到。
  - CI 與兩支掛鉤的改動只是把新檔名加進清單。
- **③非刻意繞過守衛**:沒找到。
  - 我對照了 pre-push 叫到的閘指令與 `EVIDENCE_PUSH_HOOK` 的離開碼清單,沒看到漏掉會讓閘被當工具錯誤放行的。
  - 我用函式名做靜態呼叫分析,抽查了列在「不用證據」的指令,沒看到哪個閘因此少讀證據後放行。這是抽查,不是逐支實跑。

沒有跑任何 `test_lumos.py` 子集。臨時目錄 `/tmp/lumos-seat-work/code-審查證據補取/資安-sonnet` 已照指定指令刪除,repo 本身沒有改動。

結束
