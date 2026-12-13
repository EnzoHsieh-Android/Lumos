# r1 收貨紀錄(code-秘密掃描JSON與證據包修補)

七席全數交回(正確性、邊界、整合、資源、通才、架構對齊、資安,皆 sonnet)。資源、架構對齊兩席首交格式不合(總結行以 max severity 開頭;引句用反引號),退回原席原樣重出、內容未改。

## 發現編號

| id | 席 | severity | 一句 |
|---|---|---|---|
| C1 | 正確性 | minor | 範圍有合併提交時 --json 看不出合併內容沒掃,證據包記有檢查 |
| B1 | 邊界 | major | 父程序解除遮罩改成 pass,遮罩測試照綠 |
| B2 | 邊界 | major | --evidence 路徑段超長那條斷言沒走到超長段 |
| B3 | 邊界 | minor | _SS_QUIET 離開時沒設回原值,測試看不出 |
| B4 | 邊界 | minor | 設定讀不出警告、截斷邊界、無指紋、行號非整數、KeyboardInterrupt 等覆蓋缺口 |
| I1 | 整合 | major | ENAMETOOLONG 當不存在,--out 路徑段超長變成內部錯誤或收集後才擋 |
| I2 | 整合 | minor | commands/06 速查沒寫證據包已接 secret-scan |
| I3 | 整合 | minor | 計劃範圍 3 仍說密鑰來源另開分支接;lands_in 缺 Systems/secret-scan |
| I4 | 整合 | minor | 證據包筆記「合進主線才生效」不完整 |
| I5 | 整合 | minor | secret-scan 筆記狀態對映缺「沒有要掃的提交」那種 nothing |
| R1 | 資源 | minor | 強制結束留 lumos-secret-scan-* 暫存(own=False 未登記) |
| R2 | 資源 | minor | 證據包叫 secret-scan 期間的中斷收尾沒有測試 |
| G1 | 通才 | minor | --out 檔名超長訊息誤導,spec-freeze 先建懸空提交(同 I1) |
| G2 | 通才 | minor | 部分沒掃記成有檢查(同 S1) |
| G3 | 通才 | minor | 計劃範圍 3、範圍 7 沒跟上程式 |
| G4 | 通才 | minor | 開關「合進主線才生效」不精確(同 I4) |
| A1 | 架構對齊 | major | 開關讀設定手寫一套,沒用 _lumos_config_at_ref |
| A1b | 架構對齊 | major | 讀哪一版沒走 _trusted_decl_ref,直接用範圍起點 |
| A2 | 架構對齊 | minor | 靜音用模組全域旗標,鄰居用參數或 ctx |
| A3 | 架構對齊 | minor | _SsNotScanned 沒帶 kind,狀態在外層推導 |
| A4 | 架構對齊 | minor | --json 離開碼語意跟鄰居不同(鄰居本身不一致,⚠) |
| S1 | 資安 | major | JSON 丟掉 UTF-16、NUL、太大、合併提交的看不到提醒,證據包記有檢查、乾淨 |
| S2 | 資安 | minor | 已放行命中在 JSON 與證據包連筆數都沒有 |
| S3 | 資安 | minor | 指紋是未加鹽 sha256 前 16 字,低熵秘密可離線猜 |

## 重現表

| id | 怎麼重現 | 結果 |
|---|---|---|
| B1 | 工作樹把 `_lint_spawn` finally 的 `_lint_spawn_unmask(sigs)` 改成 `pass`,跑 `-k t_lint_spawn_child_mask`,跑完 git checkout 還原 | HIT:5 passed, 0 failed |
| B2 | 拿掉 `_repo_walk_lstat` 的 ENAMETOOLONG 分支,跑 `-k t_evidence_too_long` | HIT:只有 spec-freeze 那條紅,--evidence 那條照綠 |
| I1 | `evidence-pack 56bc14706..HEAD --json --out governance/review-reports/<300 個 a>/r1-evidence.json` | HIT:rc=2、「內部錯誤(OSError)」、`{"pack_fail": "internal"}` |
| G1 | 同 I1 | HIT(同 I1) |
| S1 | 讀 `_ss_scan`:`tails`、`merge_line` 只進人讀輸出,`--json` 只帶 status 與 hits;席位以真 gitleaks 8.30.1 實跑 UTF-16 檔得 `{"status": "scanned", "hits": []}` | HIT(程式讀取+席位實跑) |
| C1、G2 | 同 S1 根因;`n_content == 0 and merges` 回 nothing、註解寫明 --json 只有狀態 | HIT(程式讀取) |
| S3 | `grep -n "def _ss_fp" -A8`:sha256 依序 update 各段加 `\0`,回 `hexdigest()[:16]`,無鹽 | HIT |
| 其餘 minor | 文件與程式逐句對照(I2–I5、G3、G4)、讀程式(A2、A3、A4、R1、S2)、覆蓋缺口照席位所列在修補時補案例驗紅(B3、B4、R2) | 採信,修補時逐條補先紅的測試驗證 |

錨不到原文的三句:通才 #1(跨行程式片段,內容由 I1 重現 HIT)、邊界 #4(B4 的轉述,修補時逐項補測試驗)、資安 #3(引的 `_ss_fp` 不在本次 diff,已 grep 驗 HIT)。refuted-set:none。

## 依根因分組與處置

- **甲:機器可讀輸出丟掉「看不到」的範圍**(S1 major;C1、G2、S2 minor)→ 折。`--json` 加一個欄位列出沒看到的種類與筆數(UTF-16、含 NUL、太大沒讀、合併提交沒掃、已放行),證據包遇到任一非零記「部分沒檢查」並列筆數,不寫成乾淨。
- **乙:ENAMETOOLONG 分類改到共用函式、波及寫端**(I1 major;G1 minor)→ 折。讀端(--evidence、spec-freeze 計劃路徑)照舊當不存在;寫端(`--out` 兩處)在收集與建提交之前就擋,回既有的拒絕代碼與正確原因句;補 `--out` 超長中段與末段的案例。
- **丙:開關讀哪一版、怎麼讀沒用共用寫法**(A1、A1b major;I4、G4 minor)→ 折。改走 `_trusted_decl_ref` 算可信版本、`_lumos_config_at_ref` 讀,沒有主線時附說明;筆記改寫「要帶進主線的哪一版才生效」。
- **丁:測試守不住**(B1、B2 major;B3、B4、R2 minor)→ 折。每條先寫會紅的案例:argv 與 shell 兩條開法各自開完量父程序遮罩;--evidence 測試補建上層資料夾讓超長段真的被走到;_SS_QUIET 離開還原;B4 列的五項;證據包叫 secret-scan 期間送訊號驗程序群組與暫存消失。
- **戊:狀態來源與靜音寫法**(A2、A3、A4 minor)→ A3 折(`_SsNotScanned` 也在建構時帶 kind);A2 放行(專案沒有「整條判定不寫帳」的既有開關可對,改成逐層傳參要改動十幾個呼叫點,且 B3 補的測試會守住還原);A4 放行(計劃範圍 6 與 S17 明定 --json 離開碼恆 0,鄰居 pitfalls --json 也回 0)。
- **己:文件沒跟上**(I2、I3、I5、G3 minor)→ 折。
- **庚:殘骸與指紋**(R1、S3 minor)→ R1 折(own=False 時也把暫存登記進登記表,強制結束時一併刪);S3 放行(計劃 S17 明列指紋為允許欄位,放行檔早已存同一種指紋;加鹽要改放行檔格式,另開議題)。

## 先查世界

- PRIOR-ART:甲組——SARIF 把「工具執行時碰到的狀況」放在 invocation 的 toolExecutionNotifications,與發現分開;`executionSuccessful: true` 不代表每支檔都分析過(Qodana 範例同時有成功與錯誤級通知)。採用:機器輸出另帶「沒看到什麼」,不靠狀態字推斷全掃。來源 https://www.jetbrains.com/help/qodana/qodana-sarif-output.html 、 https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support
- PRIOR-ART:乙組——CPython bpo-22759 討論把 ENAMETOOLONG 視為「不存在」(名字建不出來),`os.path.exists` 對任何 OSError 回 False;這是讀端語意。寫端要在動手前擋下而不是靠後面 mkdir 失敗。採用:讀端保留、寫端另判。來源 https://www.python.org/pipermail/python-bugs-list/2014-October/256047.html 、 https://www.python.org/pipermail/python-list/2024-March/912065.html
- PRIOR-ART:丙組——GitHub `pull_request_target` 一律從預設分支取工作流與設定,不從 PR 頭取,避免被審內容改掉自己的檢查(2025-11 起連非預設 base 分支也改從預設分支取)。採用:開關讀可信版本,沿用專案既有的 `_trusted_decl_ref`。來源 https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target 、 https://github.blog/changelog/2025-11-07-actions-pull_request_target-and-environment-branch-protections-changes/
- PRIOR-ART:丁組——Google 差異式變異測試:對改到的行逐一改壞,存活的就是測試缺口。採用:修補後對新判斷逐條改壞交統計表。來源 https://arxiv.org/pdf/2102.11378
