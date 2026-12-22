severity: minor

## F1 讀只在提交裡的筆記時,時間用完沒有回報「算到一半」
severity: minor
blocking: 否
引句:「only_lines = _lens_spec_only_lines(root, vault_rel, only_nodes, cidx, deadline)」

佐證:
- file: `scripts/lumos:95024`(`_lens_spec_only_lines` 只回傳行,不回傳有沒有截斷)
- file: `scripts/lumos:94947`(`_nodehome_landing_sizes` 回傳 `(out, truncated)`)
- file: `scripts/lumos:95106`(`_lens_spec_code_files` 回傳值含截斷旗標)
- file: `scripts/lumos:95142`(`_lens_spec_linked` 回傳值含截斷旗標)
- file: `scripts/lumos:95250`(`budget_truncated` 只合併 `tr_code`、`tr_link`、`tr_land` 與 `cidx is None`)

依據:同一支指令裡,其他吃同一份時間預算的讀取步驟都回傳旗標,讓開頭印「超過時間預算」那行、JSON 帶 `scan_truncated`。新步驟因逾時讀不到時,只在各篇印「內容沒讀到」,這句跟「超過 1 MB」共用,開頭與 JSON 都看不出是預算用完。觸發窗口窄:連結分類要先在期限內跑完,之後的批次讀取才逾時;有 `lands_in` 時,後面的落點步驟多半會補上旗標。這是靜態讀碼的判斷,沒有實跑重現。

## 三問

**1. 分層與依賴方向:對齊。**
- `_lens_spec_only_lines`(`scripts/lumos:95024`)由指令入口先做讀取,再把現成的行交給 `_lens_spec_notes`(`scripts/lumos:95056`)排版。說明行那支沒有因此開始自己跑 git。
- 讀內容走既有的 `_nodehome_cat_blobs_capped`,上限沿用 `_LENS_SPEC_MAX_BYTES`,期限往下傳。渲染重用 `_lens_render_body`。沒有另開 `cat-file` 或 `git show` 子行程。
- `_spec_commit_present` 的值從「是/否」改成「內容編號/否」。原有使用處只看真假,沿用同一次 `ls-tree` 的輸出,沒有多一套查法。
- 解碼用 `decode("utf-8", "replace")`,跟會談目錄節點經 `_vault_node_read` 預設的讀法一致。
- 出處提示(`_PLAN_SRC_SELF_HINT`)接在 `_plan_sources_problems` 既有的 `hint` 字串後面,規格閘與推送前共用同一路。

**2. 命名與錯誤處理:除 F1 外對齊。**
- `_LENS_SPEC_ONLY_NODES`、`_LENS_SPEC_ONLY_CHARS`、`_PLAN_SRC_SELF_RE`、`_PLAN_SRC_SELF_HINT` 都照同檔的前綴慣例,常數放在使用它的函式旁邊。
- 讀失敗回 `None` 後印明講的字串,不丟例外,跟鄰居的「沒去讀」寫法同型。
- `_LENS_SCHEMA` 加一並同步更新釘值測試,照既有做法。
- 新測試沿用 `_lr_repo`、`_lr_commit`、`_lr_lens`、`_psrc_repo`、`_psrc_gate` 與 `_load_lumos_inproc`。

**3. 有沒有第二種做法:沒有。**
- 行截斷標記直接重用 `_LENS_NAME_CUT`(`scripts/lumos:94587`)。這個常數名字帶 NAME,現在也用在合約行,但沒有另寫一份格式。
- 「讀全文」給 `git show <內容編號>` 是新的提示寫法。鄰居用的是「開那篇節點筆記看」或 `lumos show`,但會談目錄沒有那篇,這兩種都讀不到,計劃筆記也寫了理由。我不算它是第二套做法。
- 「最多 3 篇」沿用另外兩段(`_LENS_EXTPICK_MAX`、`_ARCH_TARGET_LENS_NODES`)的同一個形狀。

第四問只適用設計審,本次是代碼審,不答。派工詞裡沒有目標架構段,也沒有 `status=tension` 的表態記錄,所以全部比鄰居。

## 圖譜鏡頭與殘留必答

**固定席合約:** 就我讀到的差異,下列合約對應的程式路徑都沒有被改到:search 排除 superseded、guard kill 的 rc 與 JSON 輸出、處置閘第五步、bound-tests 閘、re-inject 保留外部內容。「測試假綠形態」那條針對修 bug 的還原翻紅釘;NFD 案例有前置斷言證明現場成立。我沒有做還原翻紅實驗。

**殘留:** 鏡頭說「這次新增的殘留」算不出來,所以我照它的指示翻了差異:沒有新增。憑據是被審差異的檔案清單裡沒有 `governance/residual-index.json`,`docs/.governance-log.jsonl` 新增的幾列(design-loop、drift-check、note-reread)含 `residual` 字樣的有 0 列。因此沒有任何一條合約需要回答「問答有沒有換編號或改字重問」或「第二個代理是不是另一個代理」。

## 執行紀錄

只讀,沒跑測試,沒改 repo。結束時照指定指令刪了 `/tmp/lumos-seat-work/code-未合併筆記規則行/架構對齊-sonnet`。

不對齊共 1 條,其中 major 0 條。
