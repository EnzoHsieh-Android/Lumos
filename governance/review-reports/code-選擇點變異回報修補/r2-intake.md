preflight-4: ran

# code-選擇點變異回報修補 第 2 輪收貨(2026-12-05,high,7 席)

材料:r2-snapshot.patch(7e73b4fda..d019bfbdb,10188 行,含第 1 輪卷證)。修補差異 r2-repair.patch(0596675213..d019bfbdb);排除本迴圈卷證後的 r2-repair-review.patch(184 行)給五席與架構對齊必讀,r2-snapshot-review.patch(3094 行)當上下文;歸因界線與 archive_only 清單在 r2-repair-binding.json。資安席讀整份 r2-snapshot.patch(卷證部分掃注入面)。七席全部交回後才一次寫進卷證(從逐字稿存)。

第 1 輪的折入全是文件與流程類(finding-kind spec/process),沒有程式修補,不寫修正紀錄、不跑 fix-check。派工鏡頭同第 1 輪:掛鉤逾時,固定席由編排者手跑後原樣貼進每席派工詞。

## 機械收貨

- 7 份都已正規化。正確性、邊界、整合三席總結句寫成「max severity: …」(整合另把 severity 寫成列表項),退回原席只改格式重交,存的是重交版。
- quote-check(對 r2-snapshot.patch):正確性、通才、架構對齊全數錨定;邊界、資源、資安沒有 finding。整合兩條引句錨不到:引的是 diff 沒碰的兩份計劃原文(席位自己註明)。照收貨紀律不直接丟,下面機械重現。
- 席位越權:架構對齊席在本工作樹跑了 `git checkout -q --detach`(席位自己在報告開頭坦承),HEAD 變成 detached、仍指 d019bfbdb、內容沒變。全席收齊後編排者 `git checkout -q choice-fixes-2026-12` 接回分支;reflog 留著那一筆。其餘席位報告沒有動過既有工作樹。

## 重現表

| id | 宣稱 | 重現命令 | 結果 |
|---|---|---|---|
| R1 | 改動選擇點計劃 S9 列改字,預期值表簽核失效(原有漏查) | 同第 1 輪 I1 的 `spec-gate --push-check` | HIT(第 1 輪已重現;r1-repro.txt) |
| R2 | 三份計劃註明舊字樣有四種寫法 | `grep -rn '前字樣\|前帳上字樣' docs/lumos-toolchain-knowledge/Projects` | HIT |
| R3 | 加速計劃 S17 條款句頭仍寫「沒有被判成測試掛住」,括號內已改 | `grep -n 測試掛住 docs/lumos-toolchain-knowledge/Projects/選擇點變異加速_計劃.md` | HIT:185(句頭)、214(表格列) |
| R4 | 第二段計劃 RETIRE-IF ④ 用「測試掛住」計數 | `grep -n 測試掛住 docs/lumos-toolchain-knowledge/Projects/選擇點變異加速第二段_計劃.md` | HIT:36 |
| R5 | 第四批計劃 REVISIT 看「測試掛住」筆數 | `grep -n 測試掛住 docs/lumos-toolchain-knowledge/Projects/選擇點表第四批常用語法_計劃.md` | HIT:111 |

## 發現與處置

本輪沒有 major,全部 minor。為了不再改檔(再改就要對最新凍結 patch 再派一次資安,迴圈多一輪),五條都附理由放行,後續改法列在下面交使用者決定。

| id | 席 | 一句 | 處置 |
|---|---|---|---|
| R1 | 正確性 | S9 列改字讓預期值表簽核失效 | 放行:同第 1 輪 I1(已折入、process),推前由使用者跑 `lumos signoff 改動選擇點都要有需求守住_計劃 --expected`;本分支自己的計劃也要簽。不是第 2 輪修補造成 |
| R2 | 架構對齊 | 舊字樣註記四種寫法 | 放行:意思相同、都指到同一份計劃,只是措辭;不修 |
| R3 | 通才 | S17 條款句頭舊字樣 | 放行:句頭「被判成測試掛住」是描述狀態,括號內的通過條件已寫明看 reason 開頭與舊新字樣,照做不會做錯;表格列 214 刻意不動(動了會讓那份計劃已簽的預期值表失效)。延後到下次動那份計劃時一起改 |
| R4 | 整合 | 第二段計劃 RETIRE-IF ④ 用舊鍵計數,會漏算新帳 | 放行:撤除條件還沒到評估時;下次評估時改看「測試掛住」與「壞版測試跑超過時限」兩個鍵合計。列入交棒建議 |
| R5 | 整合 | 第四批計劃 REVISIT(2027-02-15)看舊鍵筆數 | 放行:同 R4,到期時看兩個鍵合計;列入交棒建議 |

歸因(§3.1):R1 有證據的原有漏查(e03edb587 帶進,第 2 輪修補前就在);R2 有證據的修復造成(措辭);R3 有證據的修復造成(只改括號內);R4、R5 有證據的原有漏查。沒有一條是修補造成的行為回歸。第 1 輪修補的三問:改後說法與 `_CHOICE_TIMEOUT_WHY`、t_choice_kill_no_result(9 passed)、t_choice_kill_merge_failed_first(22 passed)一致(正確性、邊界、通才、整合四席各自跑過);預期值表列沒動、lint 0 問題(四席核過)。

## 先查世界

本輪不修,不另查(第 1 輪〈先查世界〉的改名同步做法仍適用;R4、R5 是同一族漏網,第 1 輪的出處清單只搜了「講現行字樣」的句子,沒搜「拿舊字樣當統計鍵」的回頭條件)。

## 歸因

regression_set:R2,R3——五條都已完成歸因;R2、R3 是第 1 輪修補帶出的措辭不一致(不是行為回歸),照實列入;R1、R4、R5 是原有漏查。
