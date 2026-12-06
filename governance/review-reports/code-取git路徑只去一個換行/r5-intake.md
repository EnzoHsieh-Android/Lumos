# code-取git路徑只去一個換行 r5 收貨紀錄

人裁:r4 major(同族漏查 register.ts)無人值守代裁加開 r5 為最後一輪(cap-decision extra-round 已記;跑滿回顧已更新補 r4 並 --record)。

範圍:2263c81cf3dd06ac7193bdebff9a31fd11610c0a..a3e23eb12b339fa6d3540e0af094300893348dc7(凍結 r5-snapshot.patch,排除卷證與兩本帳的追加列,1338 行)。修補鏡頭:r5-repair-review.patch(377 行)、來源 r5-repair-binding.json(ancestry rc1)。r4 修正關卡全部通過(r4-fixcheck.txt,221 秒;第一次因外掛 TypeScript 測試名不在 Python 測試索引被擋,補 Python 端讀原始碼的形狀守衛 t_ledger_mod_git_paths_one_newline 後重跑)。三席:正確性-sonnet(載體)、架構對齊-sonnet、世界-sonnet,全新、未讀 r1–r4 卷證與回顧。外家席未派,結論為單家族視角。

r4 修補內容(派審前):register.ts 改兩次問、各用 gitLine 只去一個 LF;外掛測試補工作樹目錄名以換行或空白結尾、gitLine、第二次逾時三案(claude plugin test 32 條全綠;外掛 8 處改壞 6 紅,存活兩處等價:common 用 trim 對選主 checkout 無差、第二次呼叫移出 try 由呼叫端當暫時失敗);_gp_flag_call 只認旗標在命令參數序列裡,補內聯 _git_line 兩放行、元組與星號兩點到(5 處改壞 4 紅,存活一處等價:非呼叫節點沒有帶旗標的 args);r4 那批 24 處守衛變異在新判定上重跑全紅;Python 形狀守衛 4 種改壞全紅(r4-mutation.txt)。

收貨檢查:三份報告由逐字稿原樣存;report-normalize 都已正規化;quote-check 三席全數錨定。席位未動 repo:git reflog -2 只有編排者自己的 amend。

## 重現表

| id | 席 | 原報 | 重現 | 處置 |
|---|---|---|---|---|
| 世1 | 世界-sonnet | major(F1) | HIT:register.ts 把 top 改成 gitLine(r.stdout).trim(),-k ledger_mod_git_paths 4 條照綠(r5-repro.txt) | 折入(未修:r5 有 major,依指示停) |
| 世2 | 世界-sonnet | minor(F2) | HIT:清單相加組出的命令(['git','rev-parse'] + ['--show-toplevel'])修前點到、修後漏(席位兩版實測) | 折入(未修) |
| 正1 | 正確性-sonnet | minor(F1) | HIT:同世2 | 折入(同世2) |
| 正2 | 正確性-sonnet | minor(F2) | HIT:同世1 族(replace、slice 改壞形狀守衛照綠) | 折入(同世1) |
| 正3 | 正確性-sonnet | minor(F3) | HIT:議題〈進度〉r4 補那條寫「全 repo 只剩這處」,下一條自列 shell、探針、_git_out 三批 | 折入(未修) |
| 架1 | 架構對齊-sonnet | minor(A1,⚠) | HIT:掛鉤五處手寫 removesuffix(同 r1/r3/r4 架構席那條取捨) | 放行 |

重現不到(refuted):無。

## 先查世界

- 組 G9(世1、正2:用字面比對守外掛形狀,換個寫法就繞過):這是「守衛面字面判斷同類第二次被打穿」(r4 是守衛來源字面、r5 是形狀字面),依 skill 要換形狀:不再補字表,改用不靠字面的看門。候選方向:CI 端用 node 直接跑 gitLine 與 resolve 的行為(node 24 可直接載入 TypeScript 去型別,https://nodejs.org/api/typescript.html ),或把外掛的取根邏輯抽成可由 Python 測試以 node 真跑的小函式;Semgrep taint 的思路同樣適用(把 r.stdout/c.stdout 當來源、trim/replace/slice 當匯點,https://docs.semgrep.dev/writing-rules/data-flow/taint-mode/overview )。未動手,交人裁。
- 組 G10(世2、正1:清單相加):_gp_flag_call 收窄時漏了 BinOp;修法是旗標判定也走清單相加的兩邊(仍不鑽巢狀呼叫)。
- 組 G11(正3:筆記收窄句):改寫成「Python 與 TypeScript 端只剩外掛這處、已改;shell、探針、_git_out 見下條」。

## 放行理由(原報 minor,同輪有 major,逐條指回原條)

- 架1:同 r1 架1、r3 架2、r4 架1 的取捨(r1 辯方反證:_hookshared 只是收工兩支的共用模組,其他掛鉤不匯入它);席位自己也判是取捨題不是一致性違規。

## 歸因

- 世1、正2:未判定/修補新增的守衛自身盲點(r4 新增的 Python 形狀守衛,修前沒有這支)。
- 世2、正1:有證據的修復回歸(r4 修補把 _gp_flag_call 收窄,清單相加修前點到、修後漏)。
- 正3:有證據的修復回歸(r4 修補新寫的句子)。
- 架1:原有。
- regression-set:世2,正1,正3。

## 停手

r5 有 major(世1),是最後一輪,依代裁指示停下回報,交人攤給使用者裁;折入的五條尚未修。
