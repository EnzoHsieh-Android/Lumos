preflight-4: ran

# r2 收貨紀錄:條款回指範圍

五席(通才、正確性、相容、架構對齊、世界)同輪收齊才落地,從逐字稿存。使用者 2026-12-01 指示範圍回指每輪加世界鏡頭,世界席照派。report-normalize 五份都已是正規格式;quote-check 五份全錨定(通才 10、正確性 11、相容 15、架構對齊 12、世界 1 句);refcheck 五份 0 不存在、0 超出行數;seat-check 派工單沒列材料,vacuous。

## 分組(依根因)

| 組 | id | 處置 |
|---|---|---|
| G1 選擇點提示另開資料流 | A1(major)、C7、H5、K4、H6、H7 | 折:吃 `_choice_seg_fill` 與 `_ChoiceLayerCtx`、out 參數、候選=guard live、不加 env、try/except 不印、choice-kill 補條款;H6 進天花板配 REVISIT |
| G2 標記剝除規則不一 | C1(major)、K1、H1、C11、C14 | 折:兩種標記同一支剝除與空白規則、只剝看得見的位置、不跨方括號與換行、線性時間條款 |
| G3 推送前讀不到與標題 | A2、K3、C5、C6、H3、H4 | 折:讀工作目錄、讀不到擋(跟鄰居一致)、混合標題各講各的 |
| G4 撤除條件量不到 | A4、C9、H2 | 折:新增 scope-missing 事件、RETIRE-IF 改讀它並有分母 |
| G5 寫歪與錯位沉默 | C2、C3、H9 | 折:冒號後空白合格、數字只認半形、變體與錯位印 ⚠ |
| G6 不適用與孤兒 | K2、C12、W3、C4 | 折:新計劃判不適用印 ⚠、往下一節找、孤兒條款 ⚠、重複定義照第一次 |
| G7 連結與理由字動門 | K5、H10 | 折:文件與預期值表註明要重跑規格閘 |
| G8 其餘 | A3、A5、C8、C10、C13、H8、K6、W2 | 折(見計劃審計修正紀錄 r2) |
| 重現不到 | W1 | 見下表 |

## 編排者機械重現

| id | 重現 | 結果 |
|---|---|---|
| W1 | 讀 `_plan_head`(`git rev-parse --is-shallow-repository HEAD`)與 `_plan_first_days`:淺複製時回 None、只看 created(決策 d11),不會讀到截斷邊界日期 | MISS:前提跟程式不符,不折;〈用詞〉改寫明淺複製偵測判法 |
| A1 | 讀 `_choice_seg_fill` 說明「choice-points、存活清單、判讀材料、推送閘共用一個算法」 | HIT |
| C1 | 讀 `_choice_plan_sections` 只 strip 整段頭尾 | HIT |

## 先查世界

PRIOR-ART: 讀不到輸入的閘多為擋下(fail-closed),放行要可觀測 https://oneuptime.com/blog/post/2026-07-25-gatekeeper-fail-open-fail-closed/view https://dev.to/qnbs/a-release-protocol-must-fail-closed-too-5h65 —— 採用,跟鄰居 `_spec_gate_push_sources` 一致。
PRIOR-ART: ESLint 停用註解的規則名拼錯不報是公認痛點,oxc 把不認得的規則名跟沒用到的停用分開處理 https://github-redirect.dependabot.com/eslint/eslint/issues/9647 https://codspeed.io/oxc-project/oxc/branches/taearls%3A11983%2Ffix%2Fcustom-lint-rules-reported-unused —— 採用:疑似變體與錯位印 ⚠。
PRIOR-ART: CommonMark 行內程式碼優先於其他行內語法 https://spec.commonmark.org/0.30/spec.txt —— 採用:反引號裡的字不當標記剝。
PRIOR-ART: 孤兒方向 Spec Kit analyze 與 NASA SWEHB 雙向追溯(見 r2-世界-sonnet.md W3)—— 採用,只提醒不擋。
