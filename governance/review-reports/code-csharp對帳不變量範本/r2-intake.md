# 代碼審 r2 收貨紀錄(code-csharp對帳不變量範本)

- 分級:standard;席位:單審-sonnet(正確性兼修補回歸)、架構對齊-sonnet;兩席皆全新代理,派工詞不給 r1 結論。
- 凍結材料:r2-snapshot.patch(652199720..eeb67fab1,排除口徑同 r1),sha256 242fc3e818de1bb8275d38fba8f83275b0b08a0fce5fdba3125d13d36a4bf0f6;修補差異 r2-repair.patch(430f96f1c..eeb67fab1),來源 r2-repair-binding.json。
- 機械三道:兩份報告已是正規化格式;quote-check 全數錨定;refcheck 全對得上(3/3、2/2)。收貨後 `git reflog -2` 最新仍是 eeb67fab1,席位沒動 repo。
- r1 修正關卡:fix-check 全部通過(修正前 430f96f1 → 修正後 0948919b)。

## 重現表

| id | 席 | 原報 | 重現指令與結果 | 判讀 |
|---|---|---|---|---|
| b1 | 單審-sonnet | minor | 改假 dotnet 在還原時吐 3000 字,檢查 `out[-800:]` 有沒有提示 → 修前沒有(提示在開頭被截掉);PATH 只放空目錄 → 修前判還原失敗但不帶提示 | HIT,成立;是 r1 修補帶進來的 |
| b2 | 單審-sonnet | minor | 讀 `t_cs_restore_build_hint`:原本沒有 PATH 時 `old` 是空字串,還原會設成空字串而不是刪掉 | HIT,成立(實務上不會發生);r1 修補新增的測試 |
| c1 | 架構對齊-sonnet | minor | 讀 `_with_env`(mock.patch.dict 整份還原)與新測試手寫 try/finally | HIT,成立;同 b2 一個根因 |

## 處置

- b1 折:`_cs_restore_build` 拆成取原始結果的 `_cs_restore_build_raw` 與外層一處加提示,所有還原失敗出口(找不到 dotnet、逾時、非零結束)都在尾端帶提示。先紅:測試新增「長輸出尾端 800 字帶提示」「找不到 dotnet 帶提示」兩條,修前 2 紅,修後 5 綠。
- b2、c1 折:測試暫改 PATH 改用既有 `_with_env`,離開時整份還原。
- 回歸判定:b1、b2、c1 三條都出自 r1 修補(提示位置與新測試都是 r1 新寫的),記進回歸集合。
- 重現不到的:無。

## 修後驗證

- 逐道改壞(副本,清 __pycache__,改完還原並 cmp 確認):提示拿掉 → 2 紅;不分步驟都加 → 1 紅;提示放回開頭 → 1 紅;找不到 dotnet 不帶 → 1 紅。
- 子集:`-k restore_build_hint` 5 綠、`-k t4_recon` 33 綠、`-k cs_ledger_recon` 23 綠、`-k arch_template` 1487 綠;設 LUMOS_RECON_DOTNET=1 實跑 15 綠。
- lint-new 652199720..HEAD:clean。修補提交 91116de2c。

## 先查世界

- PRIOR-ART:b1(錯誤提示放哪裡)——上一輪已查 NuGet NU1301:還原失敗的原因不只離線,官方建議看詳細訊息;所以提示用「多半是」並保留原始輸出。這輪的問題是位置:呼叫端只印尾端,提示要跟著放尾端;這是本 repo 呼叫端的形狀決定,不另查外部。來源 https://learn.microsoft.com/en-us/nuget/reference/errors-and-warnings/nu1301
- PRIOR-ART:b2、c1——Python 官方 `unittest.mock.patch.dict` 離開時把字典還原成進入前的樣子(包含原本沒有的鍵會被刪掉),本 repo 已包成 `_with_env`;採用既有輔助,不另寫。來源 https://docs.python.org/3/library/unittest.mock.html#patch-dict
