# 代碼審第一輪收貨紀錄(2026-12-17;三席:正確性、架構對齊、合約與圖譜一致)

分級 standard(一位審查員加架構對齊),另多派一席只看筆記與說明文件。凍結快照 `r1-snapshot.patch` 拆成兩包:正確性與架構對齊看 `r1-pkg-code.patch`,文件席看 `r1-pkg-docs.patch`。派工鏡頭每次都印「這次新增的殘留算不出來(時間預算用完)」與「外部碼表補選因時間上限中止」,固定席節點段暖快取時有算出來,但三席都回報沒有收到附加段。

## 機械收貨

- 三份報告都是正規格式(`report-normalize` 不用改),從代理的原始紀錄原樣存檔。
- 引句對各席那一包:正確性 4 句、架構對齊 4 句全部錨得到;文件席 6 句有 1 句不到 10 字不算數(d2 的「最長 500 字元」),那一條改用下面的機械重現決定。
- 引用的檔案行號全部對得上(1、3、7 處)。
- 席位沒有動到 repo;三席的臨時目錄收貨時都已不存在(正確性席的清理指令晚了幾分鐘才跑完,它第二次通知確認已刪)。

## 機械重現

| 編號 | 席位原條 | 怎麼重現 | 結果 |
|---|---|---|---|
| c1 | 正確性 F1 | 把 `_nodehome_evaluate` 舊側那行 `_nodehome_required(…, srcset_decl=srcset_decl)` 的宣告拿掉,跑五支 `t_srcset_decl_*`:全綠 | HIT |
| c2 | 正確性 F2 | 把 `_nodehome_staged_route_tests` 舊側那次 `_nodehome_route_tests(…, reader=old_read, srcset_decl=srcset_decl)` 的宣告拿掉,跑五支:全綠 | HIT |
| c3 | 正確性 F3 | 把 `_pitfall_diff_collect` 建增行統計那一圈的 `_scan_test_path(f, srcset_decl)` 改成不帶宣告,跑五支:全綠 | HIT |
| c4 | 正確性 F4 | 讀 `_choice_is_test`:宣告成 `main` 時整圈跳過,那一圈含名字規則、以 Test 結尾、以 test 開頭、sharedTest 四種條件;守檔筆記原句只寫「名字像測試那一圈」,沒列出後三種 | HIT(行為是設計要的,說明不夠明) |
| a1 | 架構對齊 F1 | 讀 `_choice_changed`:宣告的警告走只印一次的那支,緊接著略過資料夾設定的警告直接印;讀略過資料夾設定時沒傳期限 | HIT |
| a2 | 架構對齊 F2 | `grep -n "^def _srcset_\|^_SRCSET_DECL\|^_TRUSTED_REF_WHY" scripts/lumos`:宣告那組函式與常數放在選擇點區塊、跟既有的名字規則函式隔了約六百行 | HIT |
| a3 | 架構對齊 F3 | 讀 `_nodehome_layout` 與 `_choice_changed`:宣告有選填參數與版面第四格兩種載體;退路寫了一份版面字面值 | HIT |
| a4 | 架構對齊 F4 | 讀 `_srcset_decl_from` 與 `_choice_skip_dirs_at`:git 失敗時前者只在工作目錄提到這個鍵才警告,後者無條件警告;前者多擋空樹 | HIT |
| d1 | 文件席 F1 | `grep -n "_scan_test_path(cur_file)\|_kt_sit_path_ok(cur, vend)\|_nodehome_layout(tree\[0\])" scripts/lumos`:三處都沒帶宣告;守檔筆記「不讀宣告的」清單沒列這三處與認程式檔那支;「讀哪一版」沒寫那一版讀不懂的情形 | HIT |
| d2 | 文件席 F2 | `grep -n source_sets docs/指令參考.md docs/command-reference.md skills/lumos-project-notes/commands/06-代碼審與推送.md`:技能那一列沒有 500 字元上限;三處都沒寫重複資料夾、萬用字元、開頭斜線、main 指到測試原始碼集會整鍵作廢 | HIT |
| d3 | 文件席 F3 | 讀驗證紀錄結果表:宣告成正式碼那一列每支檔有家新舊都擋,紀錄寫「符合條款」;條款句寫答案應相反、預期值表那一列只要求出題 | HIT |

沒有重現不到的發現。

## 先查世界

- PRIOR-ART(c1、c2、c3 同一組:選填參數沿呼叫鏈傳、漏傳不報錯、測試沒逐點驗):查了「mutation operator remove function argument default parameter」。學界有專為 Python 提的「拿掉呼叫引數」改壞法(RemFuncArg,理由是預設參數讓漏傳不會報錯、一般改壞法常漏掉這類錯),修補工具 TBar、PraPR、SequenceR 也把拿掉引數當成常見的人為錯誤;PIT 預設只拿掉整個呼叫。採用:每個把宣告交給下一支的呼叫點各拿掉一次引數,存活的補測試。來源:https://arxiv.org/abs/2601.19088 、https://arxiv.org/pdf/2303.00303 、https://arxiv.org/pdf/2104.02517
- PRIOR-ART(同一組,要不要改成漏傳就報錯):查了「Python optional parameter default sentinel keyword-only」。常見建議是用哨兵值分辨沒傳與傳空(PEP 661)、或把參數改成必填的關鍵字參數。不採:這條鏈上每支函式都有不帶宣告的合法呼叫端(計劃〈不做〉列的那幾處),改成必填要動十幾個不相干的呼叫端;改用讀程式結構的守衛只管「手上有宣告的函式」,達到同樣的擋法。來源:https://peps.python.org/pep-0661/ 、https://www.informit.com/articles/article.aspx?p=2314818

## 分組(依根因)與處置

1. **宣告沒交到下一支也不會被發現**(c1、c2、c3)——折入。除了被點名的三處,把全部呼叫點各拿掉一次引數(另 14 種),又找到 5 處照綠(情境段快取鍵的呼叫、提交前兩側版面各一、提交前新側路由證據、風險掃描逐棧改動行)。新增 `t_srcset_decl_wiring`:五個會答錯的小專案加一道結構守衛;8 處重跑全部會紅(其中提交前兩側版面那 2 處只有結構守衛會紅:兩側帶同一份宣告、判定取任一側為真,單拿掉一側結論不變)。程式本體沒有改。
2. **說明寫得比程式寬或漏寫**(c4、d1、d2、d3)——折入,只改文字:守檔筆記補「讀不懂那一版」「不可逆提示等四處不讀宣告」「選擇點那一圈含哪四種名字」;總路線加例外;三份說明補會整鍵作廢的寫法與 500 字元上限;驗證紀錄把「符合條款」改成對預期值表那一列,並寫明每支檔有家那一格沒有相反;計劃實作紀錄記下條款句比預期值表寬、以預期值表為準。
3. **跟鄰居的寫法不完全一樣**(a1、a2、a3、a4)——放行,理由見記帳。

## 效能

這一輪沒有改程式本體,只加測試與文字;新測試單獨跑約 40 秒。
