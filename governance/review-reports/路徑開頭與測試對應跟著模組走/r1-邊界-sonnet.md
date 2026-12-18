severity: major

一句人話:這份 spec 大致可以照做。最大的洞是「測試骨架找目錄」只管「找到不只一個資料夾」,漏掉 Kotlin 與 Java 的「先找 androidTest、找到就不再試 test」這條路,多模組寫錯模組的老問題會原樣留著。

**各節結論**
- 名詞、為什麼、現況、不做、回退:已讀,無 finding。
- 效能:用現有三條正規式的形狀重跑,數字對得上。
  - 6 個選項:一般正文 2ms、反引號串 5ms。
  - 206 個選項:一般正文 9ms、反引號串 171ms。
  - 1006 個選項:一般正文 38ms、反引號串 809ms。
  - 斜線串都是 2ms 以內。
  - 這一項無 finding。
- 實務隱患的併發、資源、回滾:無風險。
  - 併發:只讀檔案系統與 git,沒有寫入競爭。
  - 資源:不開長駐程序,不留暫存檔。
  - 回滾:整個提交 revert 即可,沒有要救的資料。
- 前綴 `app` 與 `app2`、`core` 與 `core-ui`:正規式要求開頭名字後面緊接 `/`,所以選項順序不影響結果。
  - 實測 `app2/x.kt`、`core-ui/y.kt`、`c++/z.kt` 都配對正確。

**固定席節點**
- `Systems/派工鏡頭`、`Systems/lumos-cli-read`(search 排除 superseded 的 INVARIANT)、`Systems/筆記內容審`、`Systems/gradle模組認法`、`Issues/設計審鏡頭與接手視圖只認固定開頭的路徑`:
  - 判不影響。
  - spec 只加抽路徑的開頭與略過訊息,不動各節點宣稱的行為與合約,也沒碰 search 的篩選。
- `Systems/test-profile-multiplatform`:有影響,見 b1。

---

**b1**
severity: major
blocking: 是。照字面實作,spec 要修的「測試骨架寫進別的模組」在 Kotlin 與 Java 行為類合約上依然會發生。
- 位置:〈測試骨架找目錄(範圍 4)〉、〈不做〉第六條。
- 問題:`near` 只在「找到不只一個資料夾」時才用。
  - `_detect_test_dir` 對行為類(`behavioral`)是依序試 `androidTest`、`test`,第一個有命中的名字就用,另一個名字不看。
  - 輸入:`app/src/androidTest`、`core/src/test`,合約筆記的 `about_code` 是 `core/src/main/java/M.kt`,合約類型 `behavioral`。
  - 現況實測:`behavioral` 回 `app/src/androidTest`,`pure` 回 `core/src/test`。
  - 照 spec 實作:`androidTest` 只命中一個資料夾,屬於「只找到一個、不檢查模組」,`near` 不啟動,骨架仍寫進 `app`。
  - 〈名詞〉自己寫了「第一個找得到東西的名字就用、不再往下試」,但沒把它跟「只找到一個」連起來。
- 預期值表 S5 沒有 `behavioral` 或 `state` 的列,所以 `t_guard_scaffold_module_dir` 抓不到這個洞。
- 建議:`near` 要先作用在「各名字的命中合併後的候選」上,再選名字;或至少加一列 `androidTest` 只在別的模組的 `behavioral` 預期值。
- 佐證:`scripts/lumos:30898` 的 `_detect_test_dir` 在 `for p in inc` 迴圈裡 `hit = found; break`;`scripts/lumos:6793` 的 `kotlin-junit` 中 `behavioral` 是 `["androidTest","test"]`。
引句:「只在遞迴找模式、測試平台設定要求路徑有一段叫 `src`(`rglob_under` 是 `src`,也就是 Kotlin 與 Java)、而且找到不只一個資料夾時用到 `near`:」

**b2**
severity: minor
blocking: 否。多抓的候選還要過「檔存在」一道,最壞是列錯一支真的存在的檔。
- 位置:〈共用的開頭與正規式〉第二點。
- 問題:往回看 `(?<![\w/])` 只排除字母數字底線與斜線,不排除 `-`、`.`。
  - 頂層資料夾名常含 `-`(`feature-login`、`core-ui`、`my-app`),所以 `legacy-core-ui/x.kt` 會被當成 `core-ui/x.kt`。
  - 實測:開頭含 `x-y` 時,`foo-x-y/q.kt` 抽出 `x-y/q.kt`。
  - 現況的固定六種也有這個性質,但新增的動態開頭讓機率變大。
  - spec 聲明「形狀一字不差」,表裡沒有這類列。
- 建議:補一列「前面緊接 `-`」的預期值,並說明接受或排除。
引句:「三條的形狀跟現在三條一字不差,只換開頭那一段。」

**b3**
severity: minor
blocking: 否。結果只是回頭重讀的材料多帶一支不相干的測試檔,spec 自己說補測試檔只是補充材料。
- 位置:〈補測試檔(範圍 3)〉第二點。
- 問題:「語言資料夾」那一段只在列管那一邊檢查,候選測試檔那一邊沒有「不到兩段不算」的條件。
  - 實測 `_srcset_hit` 對 `app/src/test/FooTest.kt` 命中、名字後只剩檔名一段。
  - 列管的是 `app/src/main/java/Foo.kt`(套件路徑是空的),候選是 `app/src/test/FooTest.kt`:「再跳過一段」會把檔名吃掉,「到檔名之前」變成空,兩邊都是空字串,字面實作判成相同而補。
  - 但 spec 要求沒有語言資料夾的不補。
  - 另外,兩邊套件路徑都空是常見形狀(`java/Foo.kt` 對 `java/FooTest.kt`),spec 沒說空等於空算不算「完全相同」;預期值表沒有這列。
- 建議:候選那一邊也套同一條「名字後不到兩段就不補」;補一列兩邊都在預設套件的預期值,寫明補或不補。
引句:「再跳過一段之後到檔名之前的路徑,跟那一筆的套件路徑完全相同」

**b4**
severity: minor
blocking: 否。使用者會看到一句過時的說明。
- 位置:〈同步清單〉、〈做法〉。
- 問題:接手視圖「沒找到檔」時有一句寫死固定六種的文案。
  - 同步清單的程式註解與說明文件都沒列到這一句,改完開頭規則後它會變成不實說明。
  - 實際文案是「計劃沒點名找得到的程式檔(scripts/ governance/ src/ … 這幾種路徑一個都沒有,或點名的都不存在)」。
- 佐證:`scripts/lumos:105840`。
引句:「接手視圖改用共用的開頭、多一行略過訊息。」

**b5**
severity: minor
blocking: 否。單人使用的威脅模型下影響小,但沒寫出口等於日後各自補。
- 位置:〈略過的要講(範圍 2)〉。
- 問題:鏡頭的略過行明寫「名字過既有的名字出口」。
  - 接手視圖那一行只寫「多同一行」,沒說用不用同一個出口。
  - `unknown_prefix_files` 的名字不要求檔存在,可含控制字元或 ANSI 跳脫序列,原樣印到終端。
  - 現行接手視圖直接 `print(f['path'])`,沒有消毒。
- 建議:寫明接手視圖該行也走 `_lens_spec_names_line`。
- 佐證:`scripts/lumos:105850`。
引句:「接手視圖在檔案清單後面多同一行。」

**b6**
severity: minor
blocking: 否。範圍 2「略過的要講」承諾的覆蓋面有幾處講不出來。
- 位置:〈略過的要講〉第二點與預期值表 S3。
- 問題:`unknown_prefix_files` 的來源是 `_arch_target_spec_bt_paths`,實測它對以下輸入的答案,spec 沒寫:
  - `` `a/b.kt:12` ``、`` `a/b.kt#L3` ``:副檔名成了 `kt:12`、`kt#L3`,不收。
    - 行號引用是計劃引程式最常見的寫法,所以像是 `login/Login.kt` 寫成 `login/Login.kt:12` 就不報,而不帶行號的會報。
  - `` `app\src\X.kt` ``(反斜線)與 `` `b.kt` ``(只有一段):不收,安靜。
  - `` `my dir/x.kt` ``(含空白):反引號正規式不收。
  - `` `./a/b.kt` ``、`` `~/a/b.kt` ``:收,並報成「開頭不是專案頂層資料夾」,這句話對 `./app/x.kt` 不精確。
  - `` `build/gen/A.kt` ``:收,報成「不是頂層資料夾」,但 `build` 其實是頂層資料夾,只是被略過名單擋掉。
- 另外,新模組計劃常寫還不存在的資料夾下的檔,每份都會多這一行。
- 建議:S3 表補這幾列,輸出文案改成「開頭不在認得的資料夾裡」。
- 佐證:`scripts/lumos:88676` 的 `_arch_target_spec_bt_paths` 與 `scripts/lumos:88673` 的 `_ARCH_TARGET_SPEC_BT_RE`。
引句:「來源是既有的 `_arch_target_spec_bt_paths`(反引號裡、形狀是「有斜線、結尾是點加英數字」的路徑)」

**b7**
severity: minor
blocking: 否。只是邊界行為沒寫死,兩種實作都能自稱符合。
- 位置:〈共用的開頭與正規式〉第一點、〈實務隱患〉。
- 問題:
  - 「取前 200 個」含不含固定六種?效能一節說「最多 206 個」,但沒寫排序規則。
    - Python `sorted` 是碼位序,大寫與數字在小寫前面;超過 200 個時丟掉的是排序後面的。
    - 預期值表沒有剛好 200 個與 201 個的列,測不出差別。
  - 指到根外的符號連結資料夾(`is_dir` 為真)會進開頭清單,但 `_here` 的 `resolve().relative_to(root)` 會把它底下的檔整支丟掉,也不報,與 spec 的「要講」宗旨衝突。
    - spec 沒寫符號連結資料夾算不算。
  - 〈實務隱患〉說超過 200 的「也不出聲」,與範圍 2 的「開頭認不得」衝突:反引號裡的程式路徑會被報。
  - 超過上限那一行會誤報重複的檔:第 6 候選若是已計入的檔的另一種寫法(`app/./f1.kt`、`app//f1.kt`),會被當成「沒算牽連」。
    - 去重只用 NFC 字串,不比實體路徑。
- 佐證:`scripts/lumos:88442` 的 `_lens_spec_code_files` 目前用 `_here` 判斷,同一支檔的不同寫法各占一個名額。
引句:「實際資料夾超過 200 個時照名字排序取前 200 個(固定六種一定在)。」

**b8**
severity: minor
blocking: 否。寫不寫都落在擋下並要 `--out` 的安全一側,但是 S5 缺列。
- 位置:〈測試骨架找目錄(範圍 4)〉第一點。
- 問題:
  - `about_code` 為空、或筆記沒有這個欄位:`near` 是空的,spec 字面是「留下零個」而擋下。
    - 表裡沒有這列,擋下的原因文字會寫成「列管的檔不在任何候選的模組裡」,不準。
  - `about_code` 只列模組資料夾(`core`、`core/`)而不是 `core/src/main/...`:這是 `src` 的上層,不算「落在那個 `src` 底下」,零個,擋下。
  - 「路徑前綴比對」沒說按字串還是按路徑段:字串比對下,`core/src` 是 `core/src2/X` 的前綴。
- 建議:S5 補三列,並寫明按路徑段比。
引句:「`about_code` 裡的萬用樣式與資料夾項照字面接,落不落在某個 `src` 底下只做路徑前綴比對、不看檔存不存在。」

**b9**
severity: minor
blocking: 否。S4 的前兩列可寫成斷言,第三列給的輸入還不夠。
- 位置:〈補測試檔〉第三點、預期值表 S4 第三列。
- 問題:
  - 候選那一邊交給 `_nodehome_is_test`,但它對 `app/src/androidTest/java/com/x/FooTest.kt` 在空版面下回 False。
    - 它要版面裡有同一模組的 `src/main` 同副檔名的檔才認。
    - S4 列只寫兩支路徑,沒寫版面,測試寫不出穩定的斷言。
  - 列管那一邊用 `_srcset_hit`,它不讀專案宣告(`source_sets`)。
    - 候選那邊吃宣告,列管那邊不吃,兩邊不對稱。
    - 若專案宣告 `src/shared` 是正式碼,列管在那裡的檔切不出來,就不補。
- 建議:S4 補寫版面,或寫明單測用 `layout` 參數。
- 佐證:`scripts/lumos:94890` 的 `_srcset_hit` 與 `scripts/lumos:60636` 的 `_nodehome_is_test`。
引句:「候選測試檔那一邊不要求原始碼集名被名字規則認得:它是不是測試已經由 `_nodehome_is_test` 判過(含專案宣告),這裡只比位置。」

**b10**
severity: minor
blocking: 否。S6 的驗收句子數不出數。
- 位置:S6。
- 問題:S6 說「五個情境的答案」,但 `t_srcset_decl_wiring` 目前是 5 個守衛自己的小案例加一批專案情境,沒有一個明確的「五個」,所以條款無法逐項對照。
  - 呼叫點 `scripts/lumos:62002` 已經傳 `route_srcset_decl=srcset_decl`,所以名單加上 `_nodehome_mark_note_content` 的實際變動可能是零處。
  - 這與範圍 5 的「加了之後守衛若點名新的漏傳處,在同一次補上」一致。
- 建議:S6 改寫成「守衛名單含 `_nodehome_mark_note_content`、`t_srcset_decl_wiring` 無漏傳」。
- 佐證:`scripts/test_lumos.py:23296` 的 `t_srcset_decl_wiring`。
引句:「手上有宣告的函式呼叫守衛名單上的函式(名單含 `_nodehome_mark_note_content`)應 都把宣告傳下去,五個情境的答案 應 照宣告」

---

最嚴重 severity 是 major,blocking 共 1 條(b1)。
