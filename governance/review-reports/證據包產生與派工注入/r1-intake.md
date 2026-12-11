preflight-4: ran

# 第一輪收貨紀錄(證據包產生與派工注入)

## 前掃(2026-12-11,sonnet 一席,只讀)

四項固定清單:①未定義的詞 1、②壞引用 1、③範圍自相矛盾 3、④機械宣稱驗語意 9(語意不符 8、名字不對 1)。①②③ 直接修真檔、不算發現;④ 逐條修真檔並記在下面。沒有任何一條動到決策(本計劃沒有自己的決策,沿用總綱 d2、d7),不升級成正式發現。編排者抽查三條(掛鉤 `_opt_flags`、`_LENS_FAIL_CODES`、`_lens_emit_with_extra`),都對得上程式。

### 語意類(改前 → 改後)

| # | 改前 | 改後 | 程式實況 |
|---|---|---|---|
| 1 | `--evidence` 加進 `_opt_flags`,舊版不認時拿掉重叫 | 重叫前把 `--evidence` 與它的值一起拿掉;S11 驗 argv 兩者都不在 | 掛鉤 `main()` 的 `_opt_flags` 只逐元素比對,帶值旗標的值會留下 |
| 2 | 狀態不是 clean 或 flagged 記沒檢查 | clean、blocked、warn 才算有檢查;其餘含 env-unavailable 記沒檢查;S7 加 env-unavailable | `_lint_new_verdict` 沒有 flagged 狀態 |
| 3 | 照 choice-kill 用 `_lint_wt_begin`/`_lint_wt_end`,並裝兩段式 SIGTERM | `_lint_wt_begin(handler=False)` 借登記表;兩段式處理另裝 | `handler=True` 裝的是單段處理器、直接強殺 |
| 4 | 範圍版把 lintbase 目錄與子程序群組登記進去 | 只把 lintbase 目錄寫進登記表 `work`;子程序群組本來就由 `_lint_spawn` 登記 | `_lint_spawn` 兩版共用、登記表有值即登記 |
| 5 | `_lens_emit_with_extra` 加前置段 | 新增 `prefix` 參數、`evidence_text` 不進 `parts`;掛鉤 `_extra_text` 多讀 `evidence_text` 排最前 | 現行函式只接在原輸出後面 |
| 6 | 原因代碼加進 `_LENS_FAIL_CODES` | 另立 `_LENS_EVIDENCE_FAIL_CODES`,掛鉤另立原因句表 | `_LENS_FAIL_CODES` 會讓 dispatch-lens 非零結束,且有測試守它跟掛鉤 `LENS_FAIL_REASONS` 相等 |
| 7 | 讀檔沿用 LUMOS-SPEC 防護 | 沿用 spec-freeze 工作樹讀檔防護(逐段 lstat、O_NOFOLLOW、讀上限加一),上限 1 MB | dispatch-lens 讀工作樹 spec 那條路會跟符號連結、沒上限 |
| 8 | 圖譜段失敗時證據包照附 | 分成 lumos 自己逾時(有 JSON,照附)與掛鉤外層逾時(沒輸出,附不上,寫進〈不做〉) | 掛鉤外層逾時時角色段與架構段現在也附不上 |
| 9 | 收圖譜鏡頭的合約與外部事實行(`impact --json`) | 只收 `results[].contract`;外部事實行寫進〈不做〉 | `impact --json` 沒有外部事實行 |

### 非語意類(直接修)

- ① 「內容指紋」沒定義 → 編號改成對來源、規則、檔、行、欄、提交六欄串接後 sha256 前 8 字;六欄全同的併成一筆(S1 與預期值表同步)。
- ② `Systems/證據包`、`Systems/secret-scan` 節點不存在:前者是本計劃要新開、後者計劃已寫在別的分支,不改。
- ③ 同時寫同一 `--out`:內容不同一成一敗、內容相同兩個都成功(範圍 2、S4、預期值表同步)。
- ③ 證據包沒有訊息欄,S16 改成規則代號、檔名、driver 名帶偽造框線;範圍 5 同步。
- ③ 回退節「掛鉤在 off 時無作用」改成「掛鉤照傳旗標、lumos 端不附,輸出逐字相同」。

## 機械收貨(四席)

- report-normalize:四份都已是正規化格式。
- quote-check:四份全數錨定。
- refcheck:正確性 21/21、整合 21/21、架構對齊 23/23;資源併發 12/13,錨不到的一筆是 `scripts/hooks/_hookevent.py:176`,實際檔在 `scripts/hooks/claude/_hookevent.py`(少寫一層目錄),該條主張(`guard` 在 swallow=False 時重丟例外)不靠這行也成立,照採。
- seat-check:四份都只提示「報告沒寫出快照路徑」,屬觀測不擋。

## 先查世界

- PRIOR-ART: 證據包綁住範圍兩端(i1、r3、c7)——in-toto 驗證先核對 subject 指紋、對上才讀內容(https://github.com/in-toto/attestation/blob/main/docs/validation.md);sigstore-ruby 漏核對讓錯配證明被當有效(https://osv.dev/vulnerability/GHSA-mhg6-2q2v-9h2c)。採用:讀端核對檔頭 base、head 跟派工範圍相同。
- PRIOR-ART: 截斷保留高優先結果(c6、i2、r1、r8)——GitHub code scanning 超過上限時只顯示優先度最高的結果(https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/troubleshoot-sarif-uploads/results-exceed-limit)。採用:來源狀態列與密鑰命中永遠全寫,其他來源各自從尾端截並記筆數。
- PRIOR-ART: 沒掃與乾淨分開(c4、i7)——gitleaks 預設離開碼分不出命中與錯誤,AWS ASH 另設離開碼區分(https://awslabs.github.io/automated-security-helper/main/docs/plugins/builtin/gitleaks/)。採用:`--json` 一律帶 `status` 欄,離開碼不再承載意思。
- PRIOR-ART: 寫檔、讀檔防護、兩段式中斷(a1、a3、r4、r6、c8、c10、i6)——本 repo 既有 spec-freeze 寫讀檔與 `_situation_rule_signals`;架構對齊席點出硬連結是第二套原子寫入。採用:全部照抄既有,不另寫;硬連結的「同時寫只一個成功」改成跟 spec-freeze 同一個已知邊界。
- 方向:對 — 本輪是這份子計劃第一輪,沒有連兩輪同組;修法都是借既有機制。

## 新機制的最小解理由

- 範圍兩端核對(`range_mismatch`):不加它,sha256 只擋得到檔被改,擋不到貼錯輪;沒有更小的做法。
- `--evidence=<值>` 單一參數:不加它,帶值參數在舊版退路要多寫「連值拿掉」的特例,且值以 `-` 開頭時會被 argparse 當選項;寫成一個元素兩件事一起消失。
- `secret-scan --json` 的 `status` 欄:不加它,off、略過、零命中都是空清單加 0,證據包分不出沒掃。
- `_EVIDENCE_PACK_FAIL_CODES`、`_LENS_EVIDENCE_FAIL_CODES`、`_evidence_pack_config`:照 spec-freeze、dispatch-lens、note_lint 既有形狀各一份,不加就沒有失敗代碼與開關讀法。

## 發現與去向(全部折入)

| 發現 | 嚴重度 | 一句 | 去向 |
|---|---|---|---|
| c1 | major | ③④欄位對應沒定義,會併筆 | 範圍 3:pitfalls 每欄對應寫明;④圖譜節點整個不收(〈不做〉) |
| c2 | major | 只看狀態字串會把部分沒跑算有檢查 | 範圍 3:照跑了哪些命令判,多一種「部分沒檢查」;S7 |
| c3 | major | 作弊候選沒有 source,沒宣告工具時狀態被蓋成 blocked | 範圍 3:只收帶 source 的;只有防竄改候選算沒檢查 |
| c4 | major | secret-scan --json 沒有狀態通道 | 範圍 6:`status` 欄;S17、S18 |
| c5 | major | S9 預期「只跑一次」與實作不符 | S9 改成跟只跑新增告警閘時次數相同 |
| c6 | major | 1 MB 截斷先砍密鑰 | 範圍 2:來源優先序截斷;S5 |
| c7 | major | 讀檔沒涵蓋解析失敗、版本、範圍不符,沒寬接 | 範圍 4:bad_json、bad_version、range_mismatch、internal,整段寬接;S14 |
| c8 | minor | 兩段式第二段、登記表副作用細節不足 | 範圍 3:`_situation_rule_signals`、第二段先收群組;SARIF 上限寫進〈實務隱患〉 |
| c9 | minor | 〈範圍〉5 引錯 | 範圍 3② 改指〈範圍〉6 |
| c10 | minor | 寫檔暫存位置、路徑檢查、既有目標型別沒寫 | 範圍 2:照抄 spec-freeze 三支函式 |
| c11 | minor | 8 字編號碰撞、分隔字元歧義 | 範圍 1:JSON 陣列序列化、12 字、撞號加尾碼;S1 |
| c12 | minor | 必答指示句放框內還框外 | 範圍 5:指示句框外;S16 |
| i1 | major | 沒核對證據包範圍 | 範圍 4:range_mismatch;S14 |
| i2 | major | 寫檔截斷先丟密鑰 | 同 c6 |
| i3 | major | 新增告警閘結果沒逐項對應 | 同 c2、c3 |
| i4 | major | ③④輸出形狀假設不符、④讀工作樹圖譜 | 同 c1;④不收 |
| i5 | minor | 借登記表讓 SARIF 套 64 MB 上限 | 〈實務隱患〉已知差異,證據包偏保守 |
| i6 | minor | 中斷例外型別、巢狀處理器 | 範圍 3:用 `_situation_rule_signals`(KeyboardInterrupt),內層照舊 |
| i7 | major | secret-scan 狀態與寫帳面 | 同 c4;任何路徑都不寫帳 |
| i8 | minor | 原因句表沒輸入、路徑相對誰、rc2 誤判 | 範圍 4:lumos 組句、`evidence_fail` 欄;路徑相對 repo 根、只收卷證目錄;單一參數 |
| i9 | minor | 開關預設值沒寫 | 範圍 7:預設 on、看不懂當 on 加警告;S19 |
| r1 | major | 截斷先砍密鑰 | 同 c6 |
| r2 | major | blocked/warn 下部分沒跑記成有檢查 | 同 c2 |
| r3 | major | 不驗證據包屬於這次範圍 | 同 i1 |
| r4 | minor | 例外型別、第二段、SIGHUP | 同 i6;第二段先收群組;S8 |
| r5 | minor | 三個來源程序內或子程序沒寫 | 範圍 3:同一程序內呼叫;secret-scan 暫存殘骸寫明 |
| r6 | minor | 硬連結暫存檔名與清理 | 範圍 2:改用 `_write_bytes_atomic` |
| r7 | minor | 叫人刪舊檔沒提醒派工詞引用 | 範圍 2:訊息加提醒 |
| r8 | minor | 必答小節加狀態列可能超過段上限 | 範圍 5:上限只管其他證據,必答小節筆數與檔名長度有上限 |
| r9 | minor | 標記值含 NUL 會讓掛鉤丟例外 | 範圍 4:NUL 不傳;S10 |
| r10 | minor | 〈範圍〉5 引錯 | 同 c9 |
| a1 | major | 硬連結是第二套原子寫入 | 範圍 2:改照抄 spec-freeze |
| a2 | minor | `--out` 路徑檢查與失敗代碼沒寫沿用 | 範圍 2:`_spec_freeze_out_path`、`pack_fail` |
| a3 | minor | 兩段式寫成另裝 | 範圍 3:`_situation_rule_signals` |
| a4 | minor | 開關預設與壞值 | 同 i9 |
| a5 | minor | 原因代碼缺相等守衛、傳遞方式不清 | 範圍 4:代碼與句表在 lumos 一處、鍵集合相等由測試守;S14 |

席位代號:c=正確性-sonnet、i=整合-sonnet、r=資源併發-sonnet、a=架構對齊-sonnet。

## 鏡像核對(折入後,sonnet 一席,材料含本目錄席報告)

10 處沒跟上的說法,全部改進計劃:範圍 1 圖譜節點殘留刪掉、密鑰命中另帶指紋(範圍 1、S2);`internal` 原因代碼補進 S14 與預期值表;撞號加尾碼補進 S1;密鑰命中檔內上限 2000 筆與截斷先後順序寫明(範圍 2、S5);S17 前提改成呼叫 `--json`、八個狀態都有輸入列;S7 預期值表補 env-unavailable 與只有防竄改候選;`pack_fail` 代碼列齊且範圍檢查的 rc 2、rc 4 也印(範圍 2、S3);PRIOR-ART「轉旗標」改「轉參數」。
- a5 的空白路徑:查過 `_spec_freeze_out_path` 不擋空白(擋空白的 `_spec_commit_path_bad` 只用在提交寫法),寫端與讀端都收含空白的路徑,S10 照留。
- 架構對齊席 ⚠B(`evidence` 跟安全證據閘撞字):接受、不改名;範圍 1 寫明 `Systems/證據包` 節點要註明兩者不同。
