severity: major

## F1 只問「在不在」的地方漏了工作目錄路徑清單,稀疏工作樹的 `drift scan` 與 `lint` 答錯

severity: major
blocking: 是
引句:「補不到時答案也要跟完整版相同」
file: `scripts/lumos:81612`
依據: repro: 小 repo 放 `governance/review-reports/a/probe.py` 與一篇計劃筆記,筆記含 `REVISIT:[when-gone:governance/review-reports/a][by:2027-12-31] 改讀別處`,提交後分別在完整版、稀疏版跑 `lumos drift scan`;再追加一行未提交的 `REVISIT:[when-gone:governance/review-reports/a/probe.py][by:2027-12-31] 新的一行`,兩版各跑 `lumos lint Projects/P`
```
=== full : drift scan
存量漂移健檢(工作目錄):c1 0、c2 0、c3 0、c4 0、c5 0、c6 0、c7 0、count 0、changed 0
=== lean : drift scan
[probe] 回頭條件成立了:1
  Projects/P.md:7  REVISIT:[when-gone:governance/review-reports/a][by:2027-12-31] 改讀別處
      條件已經成立,該處理了(期限 2027-12-31)
=== lean lint new line
  ⚠ 第 8 行的回頭條件寫下就已成立([when-gone:governance/review-reports/a/probe.py] 現在就成立)——推送時漂移檢查會擋下。
=== full lint new line
✓ lint Projects/P.md — 0 問題
```

1. 輸入是稀疏工作樹,加上一行指向證據資料夾的 `when-gone` 條件。
2. `drift scan` 與 `lint` 走 `_drift_probe_tree(root, "disk")`,再走 `_drift_disk_list`。
3. 那裡用 `os.path.lexists` 把磁碟上沒有的路徑全部扣掉,沒取出的證據因此被當成不存在。
4. 兩支指令都登記在 `EVIDENCE_FREE`,入口不補取,也沒有改問 `_evidence_absent`。
5. 結果是 `drift scan` 叫人把還沒成立的回頭條件刪掉,提交前的 `lint` 印出假警告。
6. 同一份清單也給 `drift fix` 的數量標記與 `when-changed` 指紋用。這兩條我只讀了程式,沒有實跑。
7. 這違反 S11。S13 的函式清單只認字面字串,抓不到這種「任意路徑問磁碟」的函式。`doctor` 我比對過,這個案例兩版輸出相同。

## F2 「照迴圈編號認寫入目標」那兩行拿掉,相關測試照綠

severity: major
blocking: 是
引句:「在沒取出的舊迴圈裡寫:先補那個迴圈,同名不同內容照樣拒絕,寫完直接加得進 git。」
file: `scripts/lumos:117119`
依據: repro: 在複本拿掉 `_evidence_fetch` 的 `if "/" not in loop and (base / loop).is_dir(): writes.add(loop)`,跑 `python3.14 scripts/test_lumos.py -k <名> --serial`;再用小 repo(迴圈甲只有 `r1-a.md`,稀疏後 `git sparse-checkout add '/governance/review-reports/*/*.md'`)跑 `lumos loop next 甲 --repo <repo>`,寫 `甲/b.json` 後 `git add`
```
== evsp_new_loop   3 passed, 0 failed
== evsp_write      8 passed, 0 failed
== evsp_ledger     3 passed, 0 failed
== evsp_right      5 passed, 0 failed
mutated: git add rc=1
original: git add rc=0
```

1. 情境是某個迴圈的檔已經被樣式補齊(例如跑過 `finding-rules stats`),資料夾卻不在取出範圍。
2. 接著只用迴圈編號叫指令(`loop next`、`canary record` 不帶路徑、回顧骨架),能把資料夾加進範圍的只有這兩行。
3. 拿掉之後,之後寫出的 json 用 `git add` 會失敗,也就是 S12、S18 要守的行為壞了。
4. S12、S18 的測試全部用路徑參數觸發寫入。S12 的回顧骨架只測「已有回顧不蓋掉」,沒測新建後加得進 git。
5. `t_evsp_same_result_full_and_sparse` 只比輸出與離開碼,不做 `git add`。這支我沒有在改壞版上實跑。

## F3 新迴圈名是 NFD 編碼時,寫出來的檔加不進 git

severity: minor
blocking: 否
引句:「資料夾名含樣式字元、空白、中文兩種編碼:補到剛好那一個。」
file: `scripts/evidence_sparse.py:149`
依據: repro: 稀疏小 repo 裡呼叫 `Tree.fetch(writes={unicodedata.normalize("NFD","é新")})`,寫 `b.json` 後 `git add`;一般模式與目錄模式各一次
```
NFD write False ('ok', 0) 1 The following paths and/or pathspecs matched paths that exist
outside of your sparse-checkout definition
NFD write True ('ok', 0) 1 (同上)
```

1. `_outside` 與 `_add` 把路徑參數裡的 NFD 原樣寫進稀疏規則。
2. macOS 的 git 會把 `git add` 的參數轉成 NFC,跟規則對不上。
3. `fetch` 回報成功,`git add` 卻失敗。S20 只測讀,沒測寫。
4. 要手上的名字剛好是 NFD 才會碰到,所以列 minor。

## F4 根目錄散檔的「內文提到就補」沒有測試

severity: minor
blocking: 否
引句:「loose.setdefault(_key(p.split("/")[2]), set()).add(p)」
file: `scripts/evidence_sparse.py:131`
依據: repro: 在複本拿掉 `files |= _starts(rest, loose)`,跑 `-k evsp_ledger`、`evsp_right`、`evsp_write`、`evsp_new_loop`、`evsp_names`
```
ledger / right / write / new_loop 全綠
names 紅兩條(來自同一輪另一個改壞:_key 拿掉正規化,與本條無關)
```

1. 版本庫在 `governance/review-reports/` 根目錄有 5 份散檔。
2. 帳列或席報告內文提到散檔時,靠這一行補回來。
3. 測試用的小專案沒有任何根目錄散檔,拿掉這行抓不到。我只跑了上列幾支。

## 證據包與 pitfalls 逐條判定

- 誤報: E3506760ea913 理由:那是有 60 秒上限的檔案鎖輪詢,每 0.1 秒試一次,不是效能隱患。
- 誤報: E0b6483d54831 理由:`_EVIDENCE_TREES` 是單一程序內的快取,每支指令開始時清掉;併發類在本 repo 屬範圍外。
- 誤報: Eb67ca222e0db 理由:`_evidence_fetch` 的複雜度警告屬風格,講不出具體錯誤行為。
- Efd5da2dd1c6e(py-eventloop):不適用,同意表態。
- E876b46d7022a(py-external):本次在這個 repo 不成立問題。補取不設逾時,如果將來改用部分複製、要上網抓物件,可能一直卡住,那時要回頭看。

## 固定席節點

- **lumos-cli-read(search 預設排除 superseded)**:不影響。改動只在分派前補檔,沒碰 search 的濾網。
- **design-loop(處置閘第五步)**:判定邏輯沒改。入口只多補取或擋下。
- **guard-kill(離開碼優先序、`--json` 一行)**:不影響。補取訊息走標準錯誤,`guard kill` 不在需要證據的表上。
- **bound-tests-gate**:判定邏輯沒改。`code-loop check` 在推送掛鉤名單上,擋下時回 1。
- **lumos-cli-lifecycle(re-inject)**:不影響,沒碰注入區塊。
- **pitfalls-code-loop、loop-convergence-recording**:只在讀帳與讀卷證前加補取,沒改寫帳行為。
- **vendored測試套件假紅(事故)**:`t_evsp_samples_live_in_fixtures` 有先呼叫 `_need_src`。其他 evsp 測試在消費端會不會跑,我沒有驗。

## 驗證範圍與清理

- 沒跑全套,也沒跑整個 evsp 分檔。
- 實驗用的複本已刪(`/tmp/lumos-seat-work/code-審查證據補取/邊界-sonnet`)。
- `-k evsp_names` 紅的那次,測試執行器保留了現場 `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-atiuyljn`。派工限定我只能刪自己那一層,所以沒動,請編排者處理。

結束
