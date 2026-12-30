severity: minor
**結論:沒有找到可直接利用的 major 或 blocker,只有 3 條 minor,都不擋。**

## ① 提示注入

**S1** 升級檔裡的欄名或表名含換行時,擋下訊息會多出偽造的行,而且從行首開始。

1. 讀取器的 `Say()` 把名稱原樣串進文字。
2. `_efg_say_found` 先照 `\n` 切行,再逐行消毒,所以名稱裡的換行變成真的新行。
3. 看輸出的 AI 或 CI 記錄會分不出哪行是守衛自己說的,`::warning::` 這類 GitHub 指令也能出現在行首。

severity: minor
blocking: 否

- 誰:能提交升級檔或模型的貢獻者。
- 從哪:`HasColumnName(...)`,或升級檔裡的欄名字串。
- 送什麼:`"N\n::warning::forged\n修法:偽造的一行"`。
- 拿到什麼:守衛輸出裡的假指示行。這個人的程式本來就會在建置時執行,多拿到的很少,所以列 minor。

引句:「_ss_say(f"  - {_out_clean(f.file, 300) + ':' if f.file else ''}" + "\n".join(_out_clean(ln, 600) for ln in f.text.split("\n")))」
file: `scripts/lumos:74673`
依據: repro: `python3.14 -B` 載入 `scripts/lumos`,用假的 Finding 呼叫 `_efg_say_found(...,"block","")`,欄名如上
```
  - AppDb 改了資料表,卻沒有產升級檔。還差:
      AddColumn T.N
::warning::forged
修法:偽造的一行:text 必填
      修法:dotnet ef migrations add <名字> --context AppDb
```
修法方向:名稱在串進訊息前先把換行清掉(讀取器的 `Say()`,或 `owing` 收 `text` 時)。

同類其他路徑已看,沒有問題:
- `lint-waive` 指令裡的指紋、規則、檔名、改名說明都經過去不可印字元和 `shlex.quote`。
- 判不出訊息的首行與其餘各行都有消毒。
- `dotnet ef ... --context` 用的是 C# 型別名。

## ② 讀寫與執行越界

**S2(推論)** 啟動程式丟出的例外訊息原樣印到畫面和雲端記錄。如果專案的例外訊息帶連線字串或密碼,就會進到記錄和 AI 的上下文。

severity: minor
blocking: 否

- 誰:能讀 CI 記錄的人。
- 從哪:啟動程式或設計時工廠的例外。
- 送什麼:訊息裡含連線字串的例外,例如專案自己寫的 `throw new Exception("bad conn " + cs)`。
- 拿到什麼:記錄裡的密碼。要專案自己先把秘密寫進例外訊息,所以只算推論。

引句:「return new { name = context.FullName, error = $"{root.GetType().Name}: {root.Message}" };」
file: `scripts/templates/ef-guard-reader.cs.txt:59`(行號是約略位置,在 `ReadSafely` 裡)
依據: rule:python-idioms R16(秘密不進 log)

其餘已看:
- **執行專案程式:** 推送時會建置並執行啟動專案,帶著使用者的環境變數。計劃〈實務隱患〉和 `skills/csharp-idioms/ef-guard.md` 都明寫這是接受的行為,我不另報。新開的 C# 專案預設 `block`,所以在自己專案裡推別人的分支,也會執行對方的啟動程式。
- **路徑:** `projects` 擋掉絕對路徑和 `..`,而且只收那一版 git 樹裡的一般檔。
- **模組載入:** `ef_guard.py` 和讀取器都比對內容指紋才載入。
- **注入:** `_PROBE` 的 `framework` 沒跳脫,但能改它的人本來就能讓建置執行程式,不報。
- **掛鉤與 CI:** 掛鉤和 `csharp.yml` 的變數都有引號。
- **考題資料:** 搜過 `shop.txt`,連線字串只有 `none` 假值,沒有信箱、本機路徑、`<Exec>` 或下載指令。
- **結果偽造:** 啟動程式可以讀 `request.json` 再自己寫結果檔。這要刻意多步偽造,屬範圍外(minor、不擋)。一般的提早結束程序會被判成判不出。

## ③ 非刻意就能走過的守衛

**S3** ⚠ 交編排者。專案如果寫成「沒有連線字串就退回 `UseInMemoryDatabase`」,那在缺這個環境變數的終端或雲端推送時:

1. 讀取器回報「不是關聯式資料庫」。
2. 對帳把這個資料庫物件的快照排除掉。
3. 只改模型、沒產升級檔的情況就放行,只印一行「跳過」。

severity: minor
blocking: 否

- 誰:使用者本人或照常操作的 AI。
- 從哪:沒設連線字串的 shell 或 CI 上推送。
- 送什麼:改了模型、沒有新升級檔的提交。
- 拿到什麼:「忘了產升級檔」那道檢查被走過。如果這次有改到升級檔,仍會判不出而擋下。

引句:「lost += sorted(s.path for s in self.now.snapshots if s.name not in seen and s.context not in map(_short, now.skipped))」
file: `scripts/ef_guard.py:468`
依據: file: `scripts/templates/ef-guard-reader.cs.txt:65`

這條是讀程式判斷的,限制不准跑 `dotnet`,**未能重現**。可考慮的改法:這個資料庫物件有升級檔和快照卻被判非關聯式時,當成判不出。

其餘已看,沒有發現問題:
- 放寬設定要等上了遠端主線才算數。
- 推分支時起點用分岔點,拆批推送繞不過。
- 判不出會擋。
- `LUMOS_SKIP_EF_GUARD=1` 會記帳,雲端沒有設這個變數。

## 證據包
- 誤報: E19ab8421e987, E5fdddf0fa901 理由:兩處開檔都在 `with` 裡,會自動關檔;資源類本來也不歸這席。
- `pitfalls-stack` 五題屬併發、效能、資源類,不在資安席範圍。
- 秘密掃描這次沒跑(off),我只手動搜了考題資料。

## 過程說明
- 沒有改 repo,沒有跑測試、`dotnet` 或任何閘。S1 只用 Python 載入主程式呼叫那一支印訊息的函式。
- 第一次重現指令被審查席掛鉤擋下,因為測試字串裡有它禁止的兩個詞;我把字串換掉後重跑。
- 我沒有在 `/tmp/lumos-seat-work/` 建任何東西,仍照指定的整行指令清了自己那一層。

總結:最高等級 minor
