# 第一輪收貨(2026-12-29,兩席,claude-sonnet-5-6)

只有同一家模型審過,沒派外家:單家族視角下的結論。派工說明檔尾端誤貼了別題的「複看輪」段落,正確性席跑到一半收到更正並在報告裡寫明整節忽略;架構對齊席自己認出、沒照做。

## 重現表

| 發現 | 出處 | 重現 | 處置 |
|---|---|---|---|
| a1 「判定依據是哪一列」的條件抄了第二份 | 架構對齊-sonnet F1(major) | HIT:grep 看到兩處同一個條件 | 折:抽成 `_choice_judge_weak`,判定函式與原因那行字共用 |
| a2 新測試函式名沒用選擇點的 `t_choice_` 開頭 | 架構對齊-sonnet F2(minor) | HIT:`-k choice` 挑不到那七支 | 折:改名 `t_choice_stale_*`,筆記的綁定一起改 |
| c1 「看不出在不在」那個分支沒有測試 | 正確性-sonnet F1(minor) | HIT:換成 `os.path.lexists` 測試照綠 | 折:補一案(假造查路徑時沒有權限),改壞會紅 |
| c2 問題筆記說停用後的壞法不帶原因,但試探快篩那幾個會帶 | 正確性-sonnet F2(minor) | HIT:讀程式,停用後每隔幾個壞法仍會呼叫快篩 | 折:改筆記那句 |

架構對齊席另轉一個範圍外的觀察:既有的 `t_choice_kill_merge_signal_race` 快篩那一案可能空過。編排者重現 HIT:拿掉「登記後再看一次停止訊號」那行,修前只有合併基準那案紅、快篩那案照綠。原因是這次把快篩的清理移到看停止旗標之前。同輪修掉:快篩那案改在算逾時上限時發訊號,拿掉那行後兩案都紅。

## 先查世界

PRIOR-ART: 路徑在不在——Python 文件寫 os.path.exists 沒有權限時可能回 False(https://docs.python.org/3/library/os.path.html);lexists 的文件沒寫,標準庫原始碼是任何 OSError 都回 False。所以維持自己分三種(不在、在、看不出),不改用 lexists。
PRIOR-ART: 刪除失敗——shutil.rmtree 的 ignore_errors 會忽略失敗、路徑不可以是符號連結(https://docs.python.org/3/library/shutil.html),維持刪完再看。
重複條件與命名:照專案既有的小函式拆法(`_choice_judge_strong_kill`),沒有另外查。

## 可機械檢查

機檢:dup-impl 架構對齊-sonnet#F1
機檢:test-gap 正確性-sonnet#F1
