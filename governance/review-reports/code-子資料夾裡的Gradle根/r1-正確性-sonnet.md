severity: clean

我逐 hunk 讀完整份 diff。沒有找到會讓程式做錯事、破壞合約或讓測試抓不住錯的問題。

## 驗證做了什麼

- **不帶 `nested_roots` 的行為與改動前相同。**
  - 我把改動前(8390db688)的 `_android_build_texts` 抽出來,和新版在 300 棵隨機樹上逐一比對。
  - 樹裡有符號連結連到專案外、壞連結、同名資料夾、`build`、隱藏資料夾、空白與中文路徑。
  - 參數組合是 `max_files` 取 200、3、1,`max_depth` 取 3、0、1,共 2700 組,輸出完全相同。
  - 所以「先排序、再照順序驗檔到湊滿上限」和原本「先驗再排序截斷」結果一致,不合格檔會由後面的檔遞補。
- **兩條新測試實跑都綠。** `t_android_build_texts_build_root` 是 35 passed、0 failed,`t_e2e_wrong_root` 是 36 passed、0 failed。
- **層數起算逐步走過,沒有差一。**
  - 離建置根三層的模組讀得到,四層的讀不到。
  - 掃描根沒有設定檔時,往下第四層放設定檔到不了,第三層的到得了。
  - 每層都放設定檔時,`r1` 到 `r6` 讀得到,`r7` 被總上限 `2 * max_depth` 擋下。
  - `max_depth=0` 時兩個條件都不讓它往下走。
- **版本目錄的認法正確。** 條件只收「資料夾名叫 `gradle`、它的上一層離建置根零層、檔名正好叫 `libs.versions.toml`」。`misc/gradle/` 和 `android/catalog/` 都不讀,設定檔是符號連結的資料夾不算建置根。
- **`_e2e_wrong_root` 的邊界。**
  - 路徑不存在或 `git` 問不出來時,`_lens_git` 回 `None`,函式回 `None`,不擋。
  - 輸出用 `os.fsdecode` 解碼,中文路徑完整。
  - 符號連結兩邊都先 `resolve`。
  - 設定檔是資料夾時,`is_file()` 判成沒有。
- **六個子指令各自有接那一道。**
  - `_android_e2e_dispatch` 裡只有這六個,沒有第七個漏掉。
  - `_e2e_check_cmd` 沒有別的內部呼叫端,範本腳本傳的 `--repo` 是它自己的 cwd,不受影響。
  - `_e2e_coverage_cmd` 拆出 `_e2e_coverage_print` 後,印報告只用到傳進去的四個參數,沒有漏帶變數。
- **文件與程式相符。** README、技能說明、`Systems/android-e2e-acceptance` 寫的擋下訊息和程式輸出一致,`Systems/gradle模組認法` 與 `Systems/lint-declaration-health` 對「提醒那一處跟著建置根、另兩處照舊」的描述也和程式一致。
- **計劃預期值表逐列對測試。**
  - S1、S2、S7 各列都有對應斷言。
  - S3 各列大多走命令列(回 2 與訊息結尾)。
  - 少數列只驗函式回傳值,例如子資料夾或 git 根的設定檔是資料夾那兩列。這幾列另有走命令列的列和 `_e2e_wrong_root_blocked` 的接線守衛兜著,我講不出一個具體改壞會讓測試照綠。
  - S8 屬於手動條款,不在自動測試範圍。

## 圖譜鏡頭

派工詞寫明這次沒有附固定席筆記(鏡頭計算超時),也沒有「新增殘留」段,所以沒有逐條判定。我自己翻 diff 對照過 `Systems/android-e2e-acceptance`、`Systems/gradle模組認法`、`Systems/lint-declaration-health` 三篇被改的筆記:

- 新增的 WHY 行都綁了 `[test:]`,且該測試實際存在、通過。
- 沒看到違反既有合約的改動。
- 文字和程式行為一致,照文件做不會做出錯的操作。

## 清理

我的臨時目錄已用編排者給的字面指令刪掉。

共 0 條,最高等級為無發現。
