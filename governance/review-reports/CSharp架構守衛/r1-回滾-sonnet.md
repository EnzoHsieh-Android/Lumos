severity: major

我是收拾殘局的人,假設上線後出事要退回去。我逐項實跑了主線版(`b8434b27a`)和工作樹版,再讀〈回退〉照做會留下什麼。總結:整份回退的清單大致可行,但有漏列的符號。計劃另外承諾的「只撤 C#、留查表與硬套防呆」做不到,而且 Android 有一處看得到的輸出變動沒被記下來。

**比對範圍(沒有窮舉)。** 我在假 Android 專案裡跑了 14 組以上的輸出比對,比對內容是 stdout、stderr 和 rc。
- **輸出比對(全相同):**
  - 單範圍預覽,開關 multi / new-only / required / full / deep / single。
  - 單範圍預覽,開關 single / new-only / optional / lite / always / any。
  - 兩範圍加 `--legacy all` 預覽。
  - 兩範圍加自訂 `--node` 預覽。
  - 單段 `--print node|targets|legacy|test` 四段(開關 multi / new-only / required / full / deep / single)。
  - 另一組開關的 `--print test`。
- **錯誤訊息比對(全相同):** 少給開關、`--root` 不合法、`--legacy all` 配 `--print legacy`、沒給 `--scope`、沒給 `--root`、檔案路徑當範圍。
- **範圍放行判定比對(全相同):** 範圍只有資源檔、只有 `.py`、只有 `.kts` 時都放行,結果跟主線一致。
- **沒比的:** 其餘開關組合(約 50 組)、多範圍的各種混合,以及 320 份的全量比對。
- **間接證據:** Android 資料檔 `android-arch-target.md` 在主線和工作樹之間零差異。
- **另跑的相容性實驗:** 新版產出的 C# 節點、`arch_targets` 宣告和舊檔清單,放進假專案後交給主線版 `lumos lint` 和 `lumos doctor`。lint 回報 0 問題,doctor 認得 4 條宣告和 8 支舊檔。

severity: major
blocking: 是,照〈回退〉字面做「只撤 C#、留查表與硬套防呆」會得到一個什麼都擋不到的防呆,和一支必紅的測試。
引句:「只想撤 C#、留查表:照 RETIRE-IF 的撤除清單做。」
spec 段落:〈回退〉最後一句「只想撤 C#、留查表:照 RETIRE-IF 的撤除清單做」,以及 RETIRE-IF 的「留著不撤」。
問題:清單要求保留 `_arch_tpl_stack_mismatch` 和 `t_arch_template_stack_scope_mismatch`,卻要拆掉 `_ARCH_TPL_STACKS` 的 csharp 那一列。
- 防呆靠「別的棧認得這些副檔名」才能擋。只剩 android 一列時,`.cs` 範圍找不到任何對得上的棧,函式直接回 None 放行。
- 我實測:把 csharp 那一列拿掉後,`arch-template android --scope cs/src --print targets` 回 rc 0,印出 Kotlin 宣告,完全不吭聲。
- 這等於回到主線現況,也就是計劃〈為什麼〉要修的洞。
- 被指定「留著」的 `t_arch_template_stack_scope_mismatch` 會必紅,因為它呼叫 `_arch_tpl_cs_call`,斷言「建議改用 csharp」。
- 計劃沒說清楚的是,留下的防呆變成死碼,卻還掛在「Android 也受益」的名目下。frag 塊和 `ROOT_RE` 佔位字、`_arch_tpl_args_error` 的「不收的選項」檢查也是同樣情形,只有 C# 用得到。
- 回退的人照字面做,測試一紅就得自己決定要改測試、還是整份回退。
file: `scripts/lumos:70250`(`_arch_tpl_stack_mismatch`,`fit` 來自 `_ARCH_TPL_STACKS`)。
file: `scripts/test_lumos.py:117654`(`t_arch_template_stack_scope_mismatch`,第 117666 行以後用 `_arch_tpl_cs_call`)。
建議:二選一。(a) 寫明只撤 C# 時硬套防呆也跟著撤,對應測試改成不用 csharp。(b) 把「留著」改成「留著但失效」,並刪掉測試裡的 csharp 斷言。

severity: minor
blocking: 否,整份回退的清單漏列兩個常數和部分 argparse 改動,回退的人會留下殘渣,但不會做出壞系統。
引句:「還原產生器一族——拿掉 `_ARCH_TPL_STACKS`、`_ARCH_TPL_CSHARP`、`_ARCH_TPL_CS_CONVENTIONS`」
spec 段落:〈回退〉整份回退的 `scripts/lumos` 逐檔清單。
問題:清單點名的符號對不上實際差異。
- 漏列 `_ARCH_TPL_FRAG_RE` 和 `_ARCH_TPL_NUM`。前者是 frag 塊的塊頭樣式,後者是 `_arch_tpl_args_error` 用來把開關數換成中文數字的字串。
- 漏列 `_arch_tpl_blocks` 對 frag 塊頭的解析,以及 `_arch_tpl_render` 裡的 `ROOT_RE` 和 `str_lit` 欄位。
- 漏列 argparse 的 `--root` 說明、每個開關說明裡的「哪個棧收」字樣,以及 `add_parser` 的子指令說明。
- 清單寫「拿掉 `_ARCH_TPL_CS_CONVENTIONS`」,放在 `scripts/lumos` 條目底下。這個名字不在 `scripts/lumos`,只在 `scripts/test_lumos.py:117379`。
- 清單沒提 `test_lumos.py` 裡的測試輔助函式:`_arch_tpl_cs_repo`、`_arch_tpl_cs_call`、`_arch_tpl_cs_funs`、`_arch_tpl_cs_files`、`_arch_tpl_fake_android_data`,以及 `_arch_tpl_call` 新增的 `stack=` 參數。
- 清單也沒提 `governance/anchor-baseline.json` 的還原。
file: `scripts/lumos:70121`、`scripts/lumos:70122`、`scripts/lumos:70131`、`scripts/lumos:70236`。
建議:回退節直接寫「以那個功能提交的差異反向還原」當主要做法,逐檔清單降成核對用。

severity: minor
blocking: 否,Android 使用者會看到一處計劃沒記的行為變動,但只影響手誤情境。
引句:「`--node` 的預設從寫死的 `Systems/Android目標架構` 改成 None,由 `cmd_arch_template` 照棧別列補預設。」
spec 段落:範圍 1 說 `--node` 預設改成 None,由 `cmd_arch_template` 補預設;〈實務隱患〉說 Android 的錯誤訊息保留原文。
問題:`--node ''`(空字串)在主線 rc 2,訊息是「node 不合法」。工作樹裡 `node or row["node"]` 把空字串當成沒給,靜默改用預設節點,rc 0。
- 腳本裡變數沒設好、傳進空字串時,過去會被擋下,現在會悄悄產出預設節點的內容。
- 實測:主線 `--node ''` rc 2,工作樹 rc 0 印出預覽,範圍是 `app/src`。
file: `scripts/lumos:70462`(`node = node or row["node"]`)。
建議:改成 `if node is None`,並加一支 Android 測試釘住 `--node ''` 仍 rc 2。

severity: minor
blocking: 否,採用後重產的覆蓋風險是主線既有行為,這次加重了範圍,但 spec 已在〈不做〉寫明不處理。
引句:「不擴 `arch_targets` 欄位、不改舊檔清單格式、產生器不寫檔、舊檔清單採用後不重產。」
spec 段落:範圍 4(舊檔清單)、〈不做〉「舊檔清單採用後不重產」。
問題:產生器從不寫檔,所以工具退版或資料檔改版不會直接蓋掉人手改過的檔。但覆蓋只靠預覽行尾的括號「(採用之後不要重產)」擋,沒有任何機械防線。
- 我實測:`.lumos/arch-legacy.json` 已存在、我手動把一支檔移出清單(畢業),再新增一支採用後才有的 `.cs`。重跑 `--print legacy` 後,新清單把畢業的檔放回去,並把新檔也列為舊檔,stderr 沒有任何警告。
- 這等於把新檔的違規自動豁免。
- C# 產出的測試專案有四支多半要手改的檔,包括 `Layers.cs` 的 `Anchors`、專案參考路徑和 TargetFramework。產出裡沒有版本戳,資料檔改版後沒有任何方式知道採用者手上是哪一版。
- 重產 `--print test` 會把這些手改全部丟掉。採用者要升級規則,只能自己比對。
建議:`--print legacy` 在 `.lumos/arch-legacy.json` 已存在時印警告或拒絕。產出的每支 C# 檔頭多一行資料檔版本註記,日後要升級才有東西可比。

**既有採用者在退版後的相容性。** 已經採用的專案不受影響,〈回退〉那句成立。
- 我把新版產生的節點、`arch_targets` 和舊檔清單放進假 C# 專案,用主線版跑 `lumos lint` 和 `lumos doctor`。lint 回報 0 問題,doctor 認得 4 條宣告和 8 支舊檔,RULE 也都正常。
- 退版後在採用者專案裡跑 `arch-template csharp`,會被 argparse 乾淨擋下,rc 2,不會有半套行為。
- 小殘渣:採用者專案裡 `scripts/templates/csharp-arch-target.md` 在退版後變成孤兒。舊版的 `_VENDORED_TREE_FILES` 不認得它,`_deinit_remove_vendored` 依 src 列舉逐檔刪,所以也不會刪它。檔案無害(`.md`、不在 `_NODEHOME_CODE_EXTS`),只是回退不會清掉它。

**新舊版混用(本機新版、CI 舊版)。** 沒有找到會壞事的路徑。
- 產生器只印不寫,CI 不呼叫它。CI 讀的是 `arch_targets`、節點 RULE 和 `.lumos/arch-legacy.json`,格式都沒變。
- 工具鏈自己 repo 的 CI 一律跑自己這版的測試,不會混版本。

**會改變輸出或判定的入口,逐一答。**

1. 位置參數 `at_stack`:
   - 現狀:`csharp` 在主線 rc 2。
   - 變動:工作樹認 csharp。Android 的 `swift` 錯誤訊息從「android」變成「android, csharp」,計劃已承認,不算 finding。
2. `--help`:
   - 現狀:我實跑 diff,Android 使用者看到的差異是 `--events` 旗標、說明字樣和用途說明多一句 C#。
   - 判斷:跟計劃宣稱一致。
3. `_arch_tpl_args_error` 的順序:
   - 變動:多了「不收的選項」檢查,排在「少給開關」之前。
   - 實測:Android 給 `--events outbox` 的訊息從「不認得這幾個參數」變成「android 不收 --events;…」。範圍 1 已提到。
4. `_arch_tpl_stack_mismatch`:
   - 變動:Android 範圍只有 `.cs`、或一個範圍混有 `.cs` 時 rc 0 變 rc 2,這是本計劃的預期變動。
   - 沒變:只有資源檔、`.kts`、`.py` 的範圍,輸出和 rc 跟主線完全相同。
5. `--node`:見上面的 minor 條目。
6. 四段輸出(預覽、node、targets、legacy、test 逐段):
   - 實測:9 組以上全部逐位元組相同。
   - 注意:「逐位元組不變」的永久守衛 `t_arch_template_android_output_unchanged` 用的是假資料檔,不是真的 Android 資料檔。計劃宣稱的 320 份比對是一次性的,第四版沒重跑。
   - 影響:日後有人改真資料檔,這支測試抓不到。這不是本計劃造成的問題,只是「逐位元組不變」的證據有一部分是一次性的。

**計劃牽連的節點,逐條判。**
- `Systems/android-arch-template`:不影響它宣稱的行為。開關資料檔形狀、`--scope` 檢查、「只讀不寫」都沒動,Android 的四段輸出實測不變。這篇節點已在工作樹裡加了 WHY、SEE 和 `responsibility`。整份回退時要改回,〈回退〉有列。
- `Issues/架構對齊席與棧別檢核題可能相反`:不影響。這份計劃沒碰架構對齊席與檢核題的張力機制,只是新增一個棧,張力表態那套照舊適用。

**實務隱患的風險類。**
- 併發:無,產生器只印不寫。
- 資源釋放、效能:無,不涉及。
- 回滾路徑:命中,見上面的 major 和 minor。
- 守衛面(上線那一刻 Android 專案看到什麼變了、退版後誰的架構測試會壞):上線時 Android 的輸出和說明只有上面列的差異。退版後採用者的測試專案仍能跑,測試只依賴自己的檔和 `.lumos/arch-legacy.json`。

我沒有跑 `test_lumos.py`,因為沒有 `timeout` 可限時,每個指令又要在兩分鐘內跑完。計劃自己宣稱的測試數字我沒有重現。

臨時目錄已用字面路徑刪除。我沒有碰 repo 的任何檔案,也沒有碰 `/Users/enzo/backend`。

總結:最嚴重是 major,blocking 共 1 條(只撤 C# 的路徑會讓硬套防呆失效且留一支必紅測試),另有 3 條 minor 為 blocking 否。
