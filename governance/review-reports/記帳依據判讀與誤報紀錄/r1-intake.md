preflight-4: ran

# r1 收貨紀錄(記帳依據判讀與誤報紀錄)

## 首輪前掃(2026-12-11,編排者)

四項清單:①未定義的詞 ②壞引用 ③範圍自相矛盾 ④機械宣稱驗語意。①②③與存在類直接修真檔;語意類逐條列改前→改後。

### 語意類(修真檔、留痕)

1. 凍結閉包
   - 改前:「這些欄位不進凍結閉包、不被任何閘讀。」
   - 改後:新欄位隨帳列整行進凍結閉包的指紋(閉包本來就收整行),處置閘、凍結判定、回放不讀;S7 補回放判定相同。
   - 依據:`scripts/lumos` 凍結判定收 `"rows": raw` 與 `all_row_shas`(整行)。
2. 區塊切分撞舊否決
   - 改前:「到下一條的 severity: 行或下一個同級以上標題為止,先到者為準」。
   - 改後:只用 `_report_severity_lines` 的宣告行切,不讀任何標題;計劃新增〈舊否決比對〉節。
   - 依據:`_report_findings_missing_severity` 說明記的使用者裁甲(逐段找範圍三輪被標題寫法打穿)。新形狀不分析標題結構,屬於裁甲允許的「只看宣告行」做法;未動核心裁定節,不升級為正式發現。
3. 去重鍵出處
   - 改前:依據來源表指 Systems/loop-convergence-recording。
   - 改後:指 `_review_yield_round` 的說明(同席同報告兩筆以席名加報告 sha256 併筆)。

### 矛盾、未定義、名字類(直接修)

- 標題層級「同級以上」沒基準:隨第 2 條一起刪除。
- 記帳端沒核對證據包範圍與讀檔防護:範圍 2 補讀檔照證據包讀端、head 對本輪派工單 `base_commit`(`_fix_dispatch_base`)、format 核對。
- `review_basis.gate` 沒預設值、非法值、讀法:範圍 8 補(沒設=on、看不懂當 on 並警告、`_review_basis_config` 照 `_note_lint_config` 形狀)。
- 欄位數寫「三個」實際五個以上:範圍 3、5 列明七個欄位與型別(basis_items、basis_total、basis_rev、evidence_path、evidence_sha256、false_positives、false_positives_total)。
- off 時「不寫新欄位」與「記 path 與 sha」打架:改成 off 時連路徑與 sha256 也不記。
- S6 漏 `rule:`、沒寫條款從哪棵樹讀:S6 與範圍 2 補;條款從 head 樹讀、用 `_clause_rows_noindex`。
- 沒限定只判代碼審:範圍 1 與 S1 補(`_roster_kind` 為 design 時不跑)。
- basis_items、false_positives 每筆鍵名與「來源」取值:範圍 3、5 補。
- 密鑰命中怎麼認:範圍 2 定 `source` 等於 `secret-scan`;證據包計劃沒寫字面鍵名,改在本計劃定讀端鍵名,文末 REVISIT 要求證據包實作照用(沒有回頭改已過審的證據包計劃)。
- pitfalls 題目編號讀哪幾張表:`_STACK_QUESTION_SPECS` 每題 `id` 加 `_PITFALL_QUESTIONS` 的鍵;`_PITFALL_GENERAL` 沒編號不收。
- `_REVIEW_BASIS_SINCE` 值、壞時間列、測試總檔預設:範圍 8 補(合進主線隔天、讀不出當生效前、測試總檔預設推到 9999-12-31)。
- 圍欄、引句行、總結句的定義沿用既有:範圍 1 寫明 `_visible_lines`、`引句:` 開頭、`_SEV_SUMMARY_LINE_RE`、`repro:` 用 `keep_fenced=True`。

## 排乾結果

- refcheck:ok 2、missing 0。
- prose-lint:沒掃到。
- pitfalls --check:有節。
- spec-gate:預期值表 13 列格式過;13 條測試全懸空(未實作,合法)。

## 席報告收貨(四席全數交回後一次寫入)

- 正確性:11 條(major 2);整合:9 條(major 1);資源併發:8 條(major 7);架構對齊:2 條(minor)。共 30 條、blocking 10。
- report-normalize:四份都已正規化。quote-check:四份全數錨定。refcheck:missing 0(資源併發席的佐證寫成絕對路徑、機械沒抽到,下表由編排者重現)。seat-check:四份都沒提證據包計劃,只觀測不擋。

## 編排者機械重現

| 發現 | 指令 | 結果 |
|---|---|---|
| 正確性1、資源併發2、整合4:base 沒有來源 | `sed -n 24549,24570p scripts/lumos`(`_fix_dispatch_base` 只讀 `base_commit`) | HIT |
| 正確性2、資源併發3、整合2:圍欄標記行被跳過 | `sed -n 5501,5545p scripts/lumos`(`if i == start or i == end or not keep_fenced`) | HIT |
| 資源併發1、正確性3:git 失敗與不在都回 None | `sed -n 54211,54216p scripts/lumos`(`_nodehome_git`) | HIT |
| 資源併發4、正確性7、整合3:空帳看本筆 | `sed -n 20874,20892p scripts/lumos`(`first = min(good) if good else (rec_k if not keys else None)`) | HIT |
| 整合1:major 輪 accepted 要空 | `sed -n 41875,41885p scripts/lumos`;`sed -n 41530,41540p scripts/lumos` | HIT |
| 其餘(長度、預算、密鑰清單、gov 元素、七欄口徑、格式寬嚴、總綱矛盾、留痕) | 設計推理類,讀計劃原文即可確認缺口存在 | 採信 |

## 先查世界

- PRIOR-ART: 檔不在與 git 失敗怎麼分——git 郵件論壇:路徑不符時 `git ls-tree` 成功但沒輸出,物件缺時非零結束(128);採用,`file:` 判法改用 `git ls-tree` 判型別並把非零結束記判不了。https://lore.kernel.org/all/xmqqr38d9ova.fsf@gitster.mtv.corp.google.com/t/ 、https://lore.kernel.org/all/1311424051-29644-1-git-send-email-jon.seymour@gmail.com/T/
- PRIOR-ART: 圍欄邊界——CommonMark 討論與解析器實作:結尾圍欄同字元不少於開頭、沒收尾到檔尾;採用,改用既有 `_fence_regions`(本 repo 已照此實作),並限在同一條區塊內。https://talk.commonmark.org/t/a-problem-with-backtick-code-fences/1053
- PRIOR-ART: 誤報紀錄要附理由與留痕——SARIF suppression 有 justification 欄、業界分流指南要求每筆壓制附理由、作者、狀態;沒有找到長度上限的規範,長度上限(200 字)是本計劃自定。https://nhimg.org/sast-triage-guide 、https://docs.oasis-open.org/sarif/sarif/v2.0/sarif-v2.0.html
- 其餘各組(首筆帳、留痕事件、gov 元素檢查、原因代碼表)都有本 repo 既有做法可照抄,不另查世界。

## 折入

30 條全折(minor 也折)。分組:①證據包核對與判不了分類(base 祖先核對、sha256、原因代碼沿用證據包計劃表加 bad_shape、except Exception、git 失敗與型別)②repro 圍欄 ③首筆帳與留痕事件 ④帳欄長度與截斷保留順序 ⑤判讀預算與快取 ⑥密鑰清單跨輪、讀 sources 狀態、留事件 ⑦minor 提示照處置閘實際規則分三種 ⑧七欄口徑、clean、多行狀態合併、格式寬嚴 ⑨gov 元素檢查 ⑩總綱兩處凍結閉包說法改正。

## 鏡像核對(折入後派一位只看本輪差異的代理,材料含席報告目錄)

- 結果:30 條都找得到對應處理;另找出原因代碼說法前後不一、帳欄數「五個」殘留、`sources` 形狀沒核、`evidence_pack.gate` off 時密鑰行沒說、S4/S6 預期值表缺輸入、多條範圍細項沒有條款、diff 輸出沒上限、`--is-ancestor` 128 錯歸 range_mismatch、依據來源缺五列、總綱三處描述沒跟上。全部修進計劃與總綱(第二次提交)。
