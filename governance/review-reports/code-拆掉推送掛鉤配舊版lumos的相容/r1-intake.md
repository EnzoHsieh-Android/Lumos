# r1 收貨紀錄(code-拆掉推送掛鉤配舊版lumos的相容)

- 凍結:`r1-snapshot.patch`(4166 行,sha256 cebee3d25fc8c1c42091b8286d79541aba13317eb1c88e5c5e4ba60ed72e4869);範圍 3e2c24da3f7426ed78ac55c0c39f0cbf37487976..97bdf6598c5567f4a85cdbb14e989ad9194da0ee。
- 超過 1800 行,拆三包:程式包 `r1-pack-code.patch`(1227 行:掛鉤與 lumos)給正確性、邊界、資源、架構對齊;測試包 `r1-pack-tests.patch`(1724 行)給通才;文件包 `r1-pack-docs.patch`(1289 行:lumos、筆記、skills)給整合;資安看整份。
- 七席:正確性、邊界、整合、資源、通才、架構對齊、資安(全 sonnet,同門;外家未派——收斂結論只能寫「單家族視角下未發現」)。
- 派工鏡頭:暖過快取,席位回報固定席沒附上(鏡頭計算超時),也沒有新增殘留段;七席都照實寫了沒有可答。
- 格式退件:邊界、資源、通才三份的最後一行寫成「max severity: …」被收貨格式擋下,退回該席原樣重交、只改那一行;從逐字稿存的是重交版。

## 機械重現(引句在凍結快照錨不到的三句)

| id | 引句來源 | 重現指令 | 結果 |
|---|---|---|---|
| g3 | 通才 #3 `_SS_PPC_REG = '# 新版的樣子` | `grep -n "_SS_PPC_REG = '# 新版的樣子" scripts/test_lumos.py` | HIT(201163 行,這次沒改到的既有行);`grep -c 'FAKE_NEW="1"'` 得 48 |
| i4 | 整合 #4 `掛鉤自己用 while IFS` | `grep -n` 推送前一次列出全部擋下原因_計劃 | HIT(第 52 行,這次沒改到的既有行) |
| i7 | 整合 #7 08 檔 pre-push 那列 | `grep -n` skills/lumos-project-notes/commands/08-自動跑的.md | HIT(第 7 行,這次沒改到) |

三句都採信:引的是這次該改卻沒改的既有行,本來就不在快照裡。

## 編排者自己重現

- b1/s1:讀 scripts/hooks/pre-push 的 have_vault(只認 docs/*-knowledge、docs/knowledge)與 scripts/lumos 的 `_vault_in`(另認根目錄 MOC/ 加 Systems/ 或 Verification/)——規則確實不同;改動前規格閘每次都叫,改動後先判再叫,根目錄型知識庫的專案整道跳過。HIT。
- i1:暫時工作樹把掛鉤與測試總檔都換回 3e2c24da3、lumos 留 HEAD,跑 `-k push_summary` 11 passed、`-k cl_reason` 5 passed、`-k prepush` 698 passed,全 0 failed——「只退掛鉤、測試不動」不可行(席位實測新測試紅),「掛鉤與測試總檔一起退、lumos 留著」可行。HIT。實驗工作樹已刪。

## 分組(依根因)

1. 判讀規則兩份(b1、s1):掛鉤自己判「有沒有知識庫」,跟 lumos 的判法不同。major。
2. 回退順序(i1):退回步驟沒驗過。major。
3. 測試缺口(g1 major、g2、g6、z1/b2 的空檔情境):掛鉤各道「這次沒檢查」與記帳沒人守;多 ref 測試自比;字串比版本抓不到;擋下檔讀不到時的那一行。
4. 第二套做法沒交代(a3 major、a4):掛鉤留著測試執行器探針(使用者裁定留著)卻沒寫理由;兩個版本常數沒說明差別。
5. 文件與殘留(i2、i3、i4、i5、i7、g3):舊計劃、手冊、說明、死參數還講已拆的東西。
6. 放行(z2、a1、a2、i6、g4、g5):見去向表。

## 先查世界

- PRIOR-ART:組 1 查「git hook delegate logic to tool binary single source of truth」——pre-commit、lefthook、samoyed 都是掛鉤只轉交、判法留在工具那一份(https://github.com/block/lhm/pull/12 、https://www.andymadge.com/2026/03/10/git-hooks-comparison/)。採用一半:掛鉤裡圖譜健檢早就有同一份判法,改成叫 lumos 問要每次推送多開一次 python(資源席實測約 1.2 秒);這次讓掛鉤的判法跟 `_vault_in` 一致(補根目錄型),另加一支測試拿根目錄型知識庫實跑掛鉤、斷言規格閘與圖譜健檢都有叫,判法再分岔會紅。不採:新增一支 lumos 查詢指令(多一個機制、多一次啟動)。
- PRIOR-ART:組 2 查「rollback two-step expand contract compatibility」——Fowler 的 Parallel Change 與 GitLab 多版本相容規範:每一步都要能單獨上線、單獨退,元件更新不是原子的(https://www.martinfowler.com/bliki/ParallelChange.html 、https://docs.gitlab.com/development/multi_version_compatibility/)。採用:回退第一步是「掛鉤與測試總檔」這一組(實驗證實能單獨過),第二步才退 lumos。
- PRIOR-ART:組 3 查「table-driven tests every branch exit code mapping shell script bats」——bats 的做法是每一列一個情境、逐列斷言離開碼與輸出(https://bats-core.readthedocs.io/en/stable/tutorial.html)。採用:九道逐 ref 閘各跑一次「回 2」,逐列斷言提示句與「其他閘」那一行。
- 組 4、5 是說明與文件,不涉做法選擇,沒查。

## 去向

| id | 席報告原條 | 等級 | 去向 | 一句 |
|---|---|---|---|---|
| b1 | 邊界 #1 | major | 折 | 掛鉤判知識庫補根目錄型,跟 `_vault_in` 一致;加根目錄型實跑測試 |
| s1 | 資安 #1 | major | 折 | 同 b1 |
| i1 | 整合 #1 | major | 折 | 計劃〈回退〉第一步改成掛鉤與測試總檔一起退,附實驗結果 |
| g1 | 通才 #1 | major | 折 | 九道逐 ref 閘各回 2 的表格測試:提示句與其他閘那一行 |
| a3 | 架構對齊 #3、#5 | major | 折 | 掛鉤測試執行器探針那段補註解:使用者裁定留著、為什麼不併進握手 |
| a4 | 架構對齊 #4 | minor | 折 | `_HOOK_API_VERSION` 註解寫明跟 `LUMOS_VERSION` 管的不同 |
| z1 | 正確性 #1 | minor | 折 | 擋下檔一行四欄都沒有、又沒擋下時,改印「沒有閘留下結果」那一句;加測試 |
| b2 | 邊界 #2 | minor | 折 | 同 z1 |
| g2 | 通才 #2 | minor | 折 | 多 ref 測試 ③ 改成寫死的整串預期 |
| g6 | 通才 #6 | minor | 折 | 握手測試加 `LUMOS-HOOK-API: 00`(字串比會放行、數值比要擋) |
| g3 | 通才 #3 | minor | 折 | 刪測試總檔裡沒人讀的 FAKE_NEW 參數與只剩預設值的註冊字樣參數 |
| i2 | 整合 #2 | minor | 折 | 計劃〈範圍〉8 與實作紀錄改成 S11 作廢 |
| i3 | 整合 #3 | minor | 折 | 秘密掃描計劃 S43 主句改講 lumos 的種類句子表 |
| i4 | 整合 #4 | minor | 折 | 舊計劃殘留講簡版彙總與 pp_cl_reason 的句子補「已拆」註 |
| i5 | 整合 #5 | minor | 折 | 06 手冊兩種說法分開講;HELP_WHEN 補「沒擋下而且有推送行時」;計劃實作紀錄改正 |
| i7 | 整合 #7 | minor | 折 | 08 手冊 pre-push 那列補握手 |
| z2 | 正確性 #2 | minor | 放行 | 版本是程式常數,不會到十位數;判錯方向是擋下不是放行 |
| a1 | 架構對齊 #1 | minor | 放行 | 句式一半是改動前就不一致,這次已收斂大半;剩下夾帶的原因句(CI 會再查)有資訊量,不硬統一 |
| a2 | 架構對齊 #2 | minor | 放行 | 呼叫端全是字面 passed 或 skipped,中斷清單與閘名表測試盯著呼叫;不加執行期檢查 |
| i6 | 整合 #6 | minor | 放行 | 日期寫的是實際改動那天(12-21);「雙向門放行」改名規格閘的用語統一另案 |
| g4 | 通才 #4 | minor | 放行 | 只是沒重用新輔助函式,行為一樣;下次動那支測試時順手改 |
| g5 | 通才 #5 | minor | 放行 | 句子的抓錯能力沒掉;計劃文字由預期值表簽核指紋守,改一字要重簽 |

refuted:none。
