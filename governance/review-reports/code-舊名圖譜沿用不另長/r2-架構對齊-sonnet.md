severity: minor

整份沒有比 minor 更重的發現。我判斷是新碼自己守住一致,不是新開第二條路。有兩條 minor,第二條帶 ⚠ 交編排者。

## 問 1:分層與依賴方向
對齊,沒有跨層直呼。
- 新函式 `_vault_rel`、`_slug_of_vault` 是純函式,只用 `Path`,不碰檔案系統、不呼叫別的命令。跟 `_slugify_vault`(`scripts/lumos:39744`)和 `_expected_claude_body`(`scripts/lumos:37409`)一樣是模組層級工具函式。
- 呼叫端都是原本就自己拼路徑的那幾處:`cmd_init`(`scripts/lumos:39779`)、`cmd_update`(`scripts/lumos:38272`)、doctor Check D(`scripts/lumos:3807`)、`_scaffold_project`(`scripts/lumos:38396`)、`_expected_claude_body`(`scripts/lumos:37417`)。它們原本就各自直接拼路徑,這次只是換成共用函式,方向沒變。
- doctor 在檔案前面(約 3800 行)呼叫定義在 37k 行的函式。這跟既有的 `_expected_claude_body` 呼叫方式相同(`scripts/lumos:3808`)。
- 我 grep 過整個 `scripts/lumos`:沒有殘留的 `f"docs/{slug}-knowledge"` 或去尾碼寫法(只剩 `_slugify_vault` 內部的去尾碼)。轉換規則已收成一處。
- `_vault_in` 的候選規則沒動,`cmd_init` 的 `existing != root` 排除也沿用它的「根目錄本身是圖譜」判定(`scripts/lumos:39835`)。

## 問 2:命名與錯誤處理
大致對齊。命名有一個前綴問題(見 F1)。
- 印出格式:`cmd_init` 兩處印 `{_vault_rel(slug)}/`,跟原本的 `docs/{slug}-knowledge/` 是同一個格式(`scripts/lumos:39800`、`scripts/lumos:39823`)。
- 修補(update 開頭那行改印圖譜路徑)沿用該行的 `lumos update — ... → 本專案 ...（…）` 格式,只換括號內容,行尾說明註解的寫法跟鄰居一致(`scripts/lumos:38284`)。沒有引入新的不一致。
- 錯誤處理:新函式不丟例外也不印訊息,跟 `_slugify_vault` 一樣是純轉換,對齊。

## 問 3:第二種做法
沒有新開一條路,但有一個 ⚠ 要交編排者(見 F2)。
- `_vault_in`、`find_vault` 找圖譜的規則沒被重寫。
- 「資料夾去尾碼成 slug」原本在 cmd_init、cmd_update、doctor 各寫一份,現在收成 `_slug_of_vault`,這是在減少做法。
- `_slugify_vault`(`scripts/lumos:39744`)仍保留自己的去尾碼邏輯,但它處理的是 repo 目錄名,不是圖譜資料夾,輸入域不同。

## F1 新增的路徑轉換函式命名與位置跟同族不同
severity: minor
blocking: no
引句:「def _vault_rel(slug: str) -> str:」
file: `scripts/lumos:37420`
說明:同檔裡「圖譜相對路徑」這類函式都帶用途前綴:`_ns_vault_rel(root, lst)`(`scripts/lumos:55590`)、`_drift_vault_rel(root, where)`(`scripts/lumos:63096`)、`_arch_target_vault_rel(root, ref)`(`scripts/lumos:69283`)。新的 `_vault_rel(slug)` 沒帶前綴,簽名和語意都不同(slug 進、路徑出,另三個是 root 加提交進、從 git 樹找路徑),讀的人容易以為是同一族。另外,同主題的圖譜解析函式 `_vault_in`(`scripts/lumos:39835`)、`_slugify_vault`(`scripts/lumos:39744`)集中在 cmd_init 前後;這一對卻放在 37k 行的 `_expected_claude_body` 旁邊,相隔約兩千行。結構沒錯,只是命名和擺放跟鄰居習慣不同。

## F2 ⚠ 「舊名圖譜的 slug」有兩套回傳值
severity: minor
blocking: no
引句:「docs/knowledge 回空字串、<名>-knowledge 回 <名>、其他(獨立圖譜 repo 根)回資料夾名。」
file: `scripts/lumos:37429`
說明:`_vault_slug_of(path, bare=True)` 對 `docs/knowledge/` 回 `"knowledge"`(`scripts/lumos:70135`、`scripts/lumos:70142`),新的 `_slug_of_vault` 對同一個舊名佈局回 `""`。兩者輸入域不同:前者吃 git 路徑字串,回完整資料夾名如 `<名>-knowledge`;後者吃檔案系統 `Path`,回去掉尾碼的 slug。所以我按「結構對」判成 minor,不是 major。

⚠ 判不準的是:這算不算「同一件事兩套轉換規則」。若算,依定義會升成 major。理由是專案裡同時存在 `"knowledge"` 和 `""` 兩種「舊名」的表示法,而且 `_slug_of_vault` 的 docstring 沒指向 `_vault_slug_of`。我傾向 minor,交編排者裁。

不對齊共 2 條,其中 major 0 條
