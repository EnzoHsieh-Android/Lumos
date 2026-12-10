severity: major

我讀完整份 spec 並跑了實驗。實驗在臨時目錄複製 `sbr.yml` 照 spec 改寫,用 ast-grep 0.51.2 掃,也用真的 `lumos choice-points` 掃了一個仿 Android Studio 空白 Activity 的暫時 repo。臨時目錄已刪。

**固定席節點判定**
- 〈Systems/規格閘〉:範圍 1 只改 `guard["live"]` 為空的那一支,不翻 S17(沒規格照擋)。對照 `scripts/lumos:87239`,其他路徑沒動,不影響。
- 〈Systems/kotlin規則包〉:`sbr.yml` 的 `value-pos` 區塊沒動,而 `scripts/test_lumos.py:152531` 比對的是 `value-pos`,所以不影響。既有樣本沒有 `setContent`、`super.on`、`enableEdgeToEdge`(grep 過),`_CB2_S7_PIN` 不受影響。
- 〈Systems/每支檔有家〉:只改訊息排版,判定函式沒動,不影響。
- 〈Systems/棧別提問表態閘〉:列不做,不影響。
- 〈Issues/…沒有正規路〉:計劃只更正兩處根因。這份 Issue 是引用目標,但會談目錄還沒有,見下面第 1 條。

**各節**
- 白話、既有刻意決定、根因 4 與 5、不做、回退:已讀,無 finding。
- 範圍 1(`_choice_push_round`):邏輯與 `scripts/lumos:87239` 對得上,無 finding。

發現 1

severity: major
   blocking: 是(S7 與議題「框架樣板不產生選擇點」的修好條件,實作完仍達不成)
   - 位置:範圍 2、驗收 S7、預期值表 S7。
   - 問題:S7 只驗 `MainActivity.kt`。同一份 Empty Activity 骨架的 `ui/theme/Theme.kt` 也會產生選擇點,而且不是 C-18 的不刪清單能擋的。
   - 實驗:我用 Android Studio 空白專案範本的 Theme.kt(含 `dynamicColor && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S`、`if (darkTheme) dynamicDarkColorScheme(context) else …`、結尾 `MaterialTheme(…)`)掃出 3 行:
     - 17 行 C-9 LCR
     - 19 行 C-17 UOI
     - 26 行 C-18 SBR
   - 影響:新專案首推仍有 3 行無規格要逐行放行,議題第二條「框架樣板不產生選擇點」沒修好。計劃沒把 Theme.kt 列入範圍或「不做」,也沒說 S7 為什麼只看 MainActivity。
   - 引句:「框架樣板不產生選擇點」
   - 引句:「`MainActivity.kt` 內容為 Android Studio 空白 Activity 範本(含 `enableEdgeToEdge()`)」
   - 佐證:實跑 `lumos choice-points --diff 4b825dc..HEAD`。MainActivity 3 行是 C-18;Theme.kt 3 行(17、19、26 行)是選擇點。
   - file: `scripts/lumos:87239` 無規格那一支,N 仍會算上 Theme.kt 的行。

發現 2

severity: minor
   blocking: 否(誤排除範圍比 spec 寫的大,屬可由實務隱患記錄吸收的殘留風險)
   - 位置:範圍 2 第二支排除與〈實務隱患〉。
   - 問題:「沒有接收者的 `setContent`、`setContentView`、`enableEdgeToEdge`」只看名字,不看是不是框架的。使用者自己類別的方法也會被排除。
   - 實驗:`fun render() { setContent(text); log() }` 裡的 `setContent(text)` 被排除,刪掉它是業務改變。
   - 實務隱患只記了 `super.onXxx` 的殘留誤排除,REVISIT 也只追 super,沒涵蓋這一條。
   - 引句:「呼叫的直接子節點是 simple_identifier 而且是 `setContent`、`setContentView`、`enableEdgeToEdge` 其中之一」
   - 佐證:試作的規則掃描中,非 onCreate 的 `setContent(text)` 沒有 C-18 命中。

發現 3

severity: minor
   blocking: 否(只放過少數罕見寫法)
   - 位置:範圍 2 第一支排除的 `inside` 加 `stopBy: end`。
   - 問題:`stopBy: end` 會一路找到最外層的 override 函式。override 函式裡的非覆寫 local fun、匿名物件方法,裡面的 `super.onX()` 也被排除。
   - 實驗:`override fun onStart() { fun local() { super.onDestroy(); log2() } … }` 裡的 `super.onDestroy()` 沒有命中。spec 寫「覆寫函式裡」,沒交代巢狀怎麼算,樣本也沒釘這個邊界。
   - 引句:「而且這個呼叫在某個帶 `override` 修飾的 function_declaration 裡(ast-grep `inside` 加 `stopBy: end`)」

發現 4

severity: minor
   blocking: 否(明確寫成命中是刻意的,只是樣本沒釘)
   - 位置:範圍 2 與樣本清單。
   - 問題:`this.setContent { }`(Compose Activity 常見寫法)與 `super.setContentView(…)` 會照命中 C-18,因為前者有接收者、後者方法名不符 `on[A-Z]`。樣本只釘 `view.setContent(x)`,沒釘 `this.` 與 `super.setContentView`。
   - 實驗:`this.setContent { Greeting() }` 掃出 C-18。這些寫法要不要排除,spec 沒表態。
   - 佐證:試作掃描 `this.setContent` 那行有命中。

發現 5

severity: minor
   blocking: 否(訊息可讀性問題,不影響判定)
   - 位置:範圍 3 候選家那條路。
   - 問題:候選家最多 3 篇,又說「每支檔一行 `lumos append <那篇真名> about_code <檔>`」。候選有 2 到 3 篇時,每支檔對應哪一篇沒講,可能每檔印多行,或只印第一篇。S12 只測一篇候選。
   - 引句:「候選家列那幾篇(最多 3 篇,同 `_nodehome_candidates` 上限),每支檔一行 `lumos append <那篇真名> about_code <檔>`」

發現 6

severity: minor
   blocking: 否(多模組專案要走多輪,最後仍能走通)
   - 位置:範圍 3 的 10 支上限。
   - 問題:建置腳本超過 10 支的多模組專案,指令只帶前 10 支。建置組佔滿 10 支,資料夾分組一支都不印,只剩「還有 N 支沒列」。使用者要跑三輪以上才走完,第二輪起還會因 `max_files` 另需 `lumos set … responsibility`。S10 只驗 4 支,沒測超過上限。
   - 引句:「兩邊合計仍受同一個 10 支上限」

7. 已讀無 finding 的項目:
   - 〈實務隱患〉的超大輸入:範圍 1 只多一次集合扣除,範圍 3 只多一次檔名比對,是線性。範圍 2 只在 `not.any` 加兩支,未重引入 `sbr.yml` 註解寫的「正面寫 `inside: statements`」輸出膨脹問題。
   - 檔名大小寫與 NFD:`_nodehome_code_kind` 本來就大小寫敏感,`gradlew` 比對與它一致。
   - 註解夾在中間、多行呼叫、`super<Foo>.onStart()`:試作規則都正確排除。
   - 非覆寫函式的 `super.onCreate(null)` 照命中,與 spec 預期一致。

最嚴重 severity:major;blocking 共 1 條(第 1 條)。
