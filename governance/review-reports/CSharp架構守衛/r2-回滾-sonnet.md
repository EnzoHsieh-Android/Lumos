severity: minor

我實跑了 Android 輸出的新舊比對,也逐條查了〈回退〉各入口。兩個發現都是 minor。沒有 blocker,也沒有 major。

**實跑比對(主線 b8434b27a 對工作樹版)**
- 方法:主線版放在假的 `scripts/` 目錄,資料檔取自主線。我在一個有兩個模組的臨時 git 專案裡跑,每個 `--scope` 各給一次。
- 四組開關各跑預覽整份加 `--print node|test|legacy|targets`,共 20 組:位元組全同,rc 全同。
- 錯誤路徑 59 組:`--root` 不合法、`--node ''`、範圍不存在、絕對路徑、`..` 段、空範圍、缺開關和各種缺參數,輸出與 rc 全同。
- 有差的只有三處:
  - `--help` 多了 `--events`、`csharp` 與各開關的說明字樣。
  - Android 帶 `--events none` 時,原本是「不認得這幾個參數」,現在是「android 不收 --events;android 收的開關是…」,rc 同為 2。
  - `arch-template bogus` 的訊息從「只收這幾個:android」變成「android, csharp」。
- 這三處都已寫在 spec 範圍 2 的說明裡。
- Android 資料檔 `android-arch-target.md` 與主線逐位元組相同。
- 〈回退〉的核對清單與工作樹逐項對得上:C# 測試共 11 支、`_ARCH_TPL_CS_*` 常數 5 個、輔助函式 6 加 1 支。
- 技能檔是 symlink 裝法,反向還原後 `target-arch-csharp-template.md` 會自己消失,不會留下指著已退版指令的殘檔。

**入口清單與逐一回答**
1. argparse `at_stack` 與 `--node` 預設:還原後回到原文,已跑過主線版確認 rc 2 的訊息。
2. `cmd_arch_template`、`_arch_tpl_args_error`、`_arch_tpl_render`:Android 路徑位元組不變,見上。
3. `_VENDORED_TREE_FILES`:見下面的 finding 1。
4. 消費專案已產出的節點、宣告與舊檔清單:舊檔清單格式沒改,spec 稱已交主線版 lint 與 doctor 驗過。我這邊沒有重跑,這句我沒查。
5. 新舊版混用:本機新版產出的檔,CI 舊版只當一般檔案讀,沒有新的欄位要認。

severity: minor
blocking: 否。不改,實作者不會做出壞系統,只是漏講一個殘留物。
1. 〈回退〉(第 528 到 535 行)。整份回退之後,已經跑過 `lumos update` 的消費專案手上會留一份 `scripts/templates/csharp-arch-target.md`。
   - 反向還原只改工具鏈 repo。這份檔在消費專案裡是複本,`_vendored_pending` 只比對清單上有的檔,所以 `update` 不會刪它。
   - 退版後它不在 `_VENDORED_ALL`(`scripts/lumos:38510`),在消費專案裡變成沒人管、也沒有家的孤檔。
   - 回頭看〈回退〉的核對清單,只講工具鏈 repo,沒有提消費專案這一側的殘留。
   - 孤檔本身不影響執行,所以只是 minor。建議加一句「消費專案手動刪那一份」,或明寫「不處理」。
   - file: `scripts/lumos:38798`(`_vendored_pending` 的 for 迴圈只看清單上的檔)
   引句:「已採用的專案手上的測試專案與舊檔清單是它自己的檔,不受影響、照常能跑」

severity: minor
blocking: 否。不改,不會做出壞系統。
2. 附錄 B 第 201 行與〈審計修正紀錄〉第 583 行講法不一致。
   - 第 47 行與第 201 行寫「320 份新舊比對全同」,但第 583 行承認回滾席比過的 Android 輸出第一輪折入後沒有再跟主線逐一比。
   - 這次我補比的 20 組輸出加 59 組錯誤路徑都全同,所以結論站得住。
   - 但那個「320 份」是折入前的一次性證據。S1 所靠的 `t_arch_template_android_output_unchanged` 只用小資料檔加手寫期望值。
   - 這個測試擋不到 Android 真資料檔經過查表層之後的變動。
   - 建議在「320 份」那句旁標上「折入前」,或折入後補跑一次。
   引句:「Android 的輸出逐位元組不變(320 份新舊比對全同)」

**風險類逐類**
- 併發:無,原因是產生器只讀、不寫檔。
- 資源:無,原因是 Android 路徑沒多走新的檔案掃描。
- 回滾路徑:
  - 反向還原功能提交會碰 `scripts/lumos` 與 `test_lumos.py`,這兩支是全 repo 共同熱點。功能提交之後若有別的提交也改它們,反向還原會衝突,spec 只講了要重 `anchor approve`,沒講衝突怎麼辦。
  - 還原提交本身改到 `scripts/lumos`,推送前是否被要求代碼審,我沒查。
  - 這兩點我沒驗證,所以不列成 finding。
- 守衛面:
  - 上線那一刻 Android 看到的輸出,位元組不變,見上。
  - 退版後誰的架構測試會壞:消費專案已採用的 ArchUnitNET 測試專案是它們自己的檔,不受影響。

最嚴重 severity:minor;blocking 共 0 條。
