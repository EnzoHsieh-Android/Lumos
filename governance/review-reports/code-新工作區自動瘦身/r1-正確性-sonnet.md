severity: major

## F1 推主線時遠端舊值在本機找不到,證據大小閘只查最後一個提交,什麼都不講就放行

severity: major

blocking: 是

引句:「if start == _EMPTY_TREE_SHA or (trunk and _ZERO_SHA_RE.fullmatch(a)):」

依據: repro: `python3.14 <scratch>/a/scripts/lumos evidence check --diff <舊值>..36a2e800 --push-remote origin --pushed-ref refs/heads/main --repo <scratch>/t`

小 repo 的提交依序是 init、big(加 6 MB 證據檔)、small(改無關檔),設定 `review_evidence.gate=block`。

```
--- unknown old sha (force)        舊值=1234567890123456789012345678901234567890
rc=0                               (沒有任何輸出)
--- control: real old sha          舊值=init
擋下:證據大小上限——超過了:
  單檔超過 5.0 MB(5,000,000 位元組) 的證據有 1 份:
      6.0 MB(6,000,000 位元組)  governance/review-reports/L/big.bin
rc=1
```

- **走法**:推的是主線,所以 `_es_judge` 把舊值交給 `_push_range_start`。`origin/main` 是被推的那條,被跳過,因此沒有分岔點。舊值又不在本機,它就走 `_push_no_mainline`,退到「頂端的第一個父提交,只查最後一個提交」,回傳一個普通的提交編號。
- **壞在哪**:`_es_judge` 只在起點是空樹、或舊值全零時才印說明,所以這次退路完全沒講。更早提交帶進來的大檔直接通過,帳上記的是「沒超過」。
- **何時會發生**:沒先 fetch 就 `--force` 推主線;或強推後雲端的 `before` 抓不到。本 repo 的 main 有保護,別的開了這道閘的專案不一定有。
- **違反什麼**:計劃第 102 行寫「照那支既有的退路算,並印出它的說明」。S15 寫「判不出起點與大小,系統應照樣擋下」。
- **建議修法**:推主線、舊值非零、而且 `_lens_full_sha(root, a)` 是 None 時,回「判不出」讓它擋下,訊息叫人先 fetch。回頭重讀那道現成就是這樣做。至少要印出 `said`。測試要加「舊值不在本機」這個案例。

## F2 開複本時,照 git 範本裡的捷徑寫掛鉤,會覆蓋使用者自己的檔

severity: major

blocking: 是

引句:「(hooks / hook.name).write_bytes(hook.read_bytes())」

依據: repro: 全域設定 `init.templateDir=<tpl>`,`<tpl>/hooks/post-checkout` 是指到使用者檔 `mine.sh` 的捷徑,再跑 `lumos evidence clone <目的地>`

```
複本開在 .../c2,停在 2404110c…,不放審查證據(要用時 lumos 會自己取回)。…
rc=0
lrwxr-xr-x  .../c2/.git/hooks/post-checkout -> .../mine.sh
#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Enzo Hsieh      ← mine.sh 原本是一行 MY OWN HOOK MANAGER
```

- **走法**:`git clone` 套用範本時把捷徑原樣建到複本裡。`write_bytes` 與 `chmod(0o755)` 都跟著捷徑走,改到目的地以外的 `mine.sh`。
- **壞在哪**:使用者的檔內容和權限被蓋掉,離開碼 0,沒有任何提示。觸發條件窄(要用 `templateDir` 放捷徑型掛鉤,例如自己的掛鉤管理器),但一踩到就是檔案遺失。
- **建議修法**:寫之前先 `(hooks / hook.name).unlink(missing_ok=True)`,或 clone 帶 `--template=`(空值)。

## F3 照 repo 自己的安裝腳本設掛鉤路徑,新工作區永遠不會瘦身

severity: minor

blocking: 否

引句:「if at.is_relative_to(os.path.realpath(self.root)) and not at.is_relative_to(common):」

依據: repro: 小 repo 設 `core.hooksPath scripts/hooks`(相對路徑)後 `git worktree add`

```
擋下:沒有瘦身:git 掛鉤用的是這個工作區自己的檔(.../w2/scripts/hooks),切到舊提交時 post-checkout 會跟著不見,證據就不會放回來。
這個新工作區沒有瘦身(原因在上面),審查證據都在,照常可用。
rc=0
```

- **問題**:`scripts/install-hooks.sh` 走 `lumos init --force`,裡面的 `_set_hooks_path` 寫的正是相對路徑 `scripts/hooks`。新 clone 的 Lumos 照腳本裝完,這個功能永遠不生效;在既有主目錄重跑一次安裝,也會把現在的絕對路徑改掉。拒絕本身符合 S21,缺的是安裝端和手冊沒對上。
- **建議修法**:工具鏈本 repo 安裝時寫主目錄的絕對路徑,或在 [[Systems/審查證據補取]] 與推送手冊寫明要設絕對路徑。

## 角色卡
- **be-api-compat**:掛鉤介面版本從 1 升到 2。新掛鉤配舊 lumos 會在握手時整次擋下,這是既有機制的預期行為。舊掛鉤配新 lumos 照常。`_ss_cfg_parse` 等新增的參數都有預設值,秘密掃描的行為不變。沒有發現。
- **be-authz**:這次沒有任何端點或多使用者資料,不適用。

## 固定席筆記逐組判定
- **bound-tests-gate(★INVARIANT★)**:不破壞。合約測試的判定碼沒動。掛鉤多了舊提交擋下和第 13 道閘,擋下仍走 `pp_record_block`。舊提交那道在彙總之前直接 `exit 1`,屬刻意提早擋。
- **guard-kill(★INVARIANT★)**:回傳碼順序和 `--json` 輸出都沒改。guard kill 開的工作樹沒有覆蓋掛鉤路徑,在本 repo 會觸發自動瘦身;它的 stderr 走 capture,不污染 JSON。我沒找到測試直接讀本 repo 真證據的地方,但沒有實跑 guard kill 驗證。
- **lumos-cli-read(★INVARIANT★ search)**:搜尋邏輯沒動。讀證據的指令多持一把共享鎖,不影響結果。
- **lumos-cli-lifecycle(★INVARIANT★ re-inject)**:沒碰注入段。`post-checkout` 不進安裝清單,卸載時跳過。
- **審查證據補取(家)**:F2、F3 落在這裡。
- **pitfalls-code-loop、每支檔有家、筆記內容閘等掛鉤相關節點**:這次只在掛鉤裡新增段落,既有閘的呼叫與範圍沒改。
- **anchor-integrity**:`post-checkout` 已有簽章,`anchor verify` 通過。消費專案的清單取交集後不含它。
- **code-loop 守衛盲區(事故)及其餘只列名的節點**:與本次改動的行為沒有交集;只列名的那些我沒有逐篇打開。

## 證據與驗證
- **E876b46d7022a(py-external na)**:同意。新增的外部呼叫都是本機 git。
- **跑過的測試**:`-k t_evslim` 169 過、0 失敗;`anchor verify` 通過。
- **小 repo 實測沒出問題的部分**:開新工作區瘦身、`commit -a` 與指名路徑提交時擋下加不進去的新報告、從連結工作區開複本。
- **過程中的一次擋下**:審查席守衛因為同一指令含 git 和推送參數名而擋過一次,我照它的說明拆成兩次呼叫。
- **清理**:沒改 repo 任何檔,自己那層暫存已刪。

最高等級 major,blocking 2 條(F1、F2),另有 1 條 minor。
