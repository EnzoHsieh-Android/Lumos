# r1 收貨紀錄(code-CSharp問題單提示批)

兩席:正確性-sonnet、架構對齊-sonnet。引句全錨、行號全對。整輪最高 minor,共 4 條,全部折入(提交 194c2969e)。

使用者裁決:維持推筆記認家 d1(只推正文寫到檔名的家),about_code 只登記的家只在人讀輸出列出、不進推送與 JSON。

## 發現與去向

| id | 席 | 嚴重度 | 一句 | 去向 | 重現 |
|---|---|---|---|---|---|
| c1 | 正確性-sonnet | minor | 「沒確認的家」那段旋鈕與大檔兩道早退沒測試守 | 折入 | HIT:實作者在複本拿掉任一道,舊測試照綠;新測試 t_impact_unconfirmed_home_knob_and_big_file 對三種改壞都紅 |
| a1 | 架構對齊-sonnet | minor | 新函式重寫旋鈕、大檔門檻與缺節點過濾,數法跟既有函式不同 | 折入 | HIT:新測試 t_impact_home_pool_counts_once 修前紅(確認過的那邊判大檔,沒確認的那邊不當大檔) |
| a2 | 架構對齊-sonnet | minor | 相等運算子另寫死一份常數 | 折入 | HIT:讀碼確認;改成從比較表的相等類子表推 |
| a3 | 架構對齊-sonnet | minor | no-contract 狀態在手冊帳類別與程式註解沒同步 | 折入 | HIT:新測試 t_bound_tests_zero_kinds_listed_in_docs 修前紅 4 條(同時抓到原本也漏的 no-vault) |

## 先查世界

- PRIOR-ART:a1 照「同一規則只算一次」抽共用小函式 `_impact_home_pool`,沿用既有確認過的家那邊的數法(先數對照表再濾缺節點),不另立第二種。
- PRIOR-ART:a3 照本 repo 既有「文件對程式常數漂移測試」的做法(資安手冊、C# 技能檔都有同類測試),讀程式常數逐一比對文件。
- c1、a2 是補測試與去重複,不涉外部做法。

## 修補的驗證(實作者回報,修後)

| 改壞 | 紅的測試 |
|---|---|
| 拿掉旋鈕那道早退 | t_impact_unconfirmed_home_knob_and_big_file ① |
| 拿掉大檔那道早退 | 同上 ② |
| 大檔門檻 >= 改成 > | 同上 ② |
| 先濾掉找不到的節點再數 | t_impact_home_pool_counts_once ① |
| 相等類表拿掉 != | t_choice_kill_hint_equality_and_csharp(4 條) |
| 手冊拿掉 no-contract | t_bound_tests_zero_kinds_listed_in_docs |
| 筆記拿掉 no-contract | 同上 |
