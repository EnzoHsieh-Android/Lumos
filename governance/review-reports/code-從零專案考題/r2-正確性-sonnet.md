severity: major

第 2 輪複看。上一輪的重大問題大多修好了。這次修補另外帶進一個程序清理的回歸(F1),還有三條小問題。

### F1 改用獨立程序群組後,run.py 收到 SIGTERM 或 SIGHUP,子程序全部留下來繼續跑
severity: major

引句:「p = subprocess.Popen(cmd, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, **kw)」

- **位置**:`governance/eval/route-benchmark/stacks.py:32`(`finish`);`run.py` 的 `main` 沒有裝任何訊號處理。
- **失敗場景**:跑到審查席時關掉終端(SIGHUP),或背景工作逾時、有人 `kill`,而且訊號是送給整個程序群組(SIGTERM)。
  - Python 預設直接死掉,`except BaseException` 與 `finally` 都不會跑。
  - 子程序在自己的新 session,收不到那個訊號。
  - 結果是付費的 `claude -p`、`dotnet`、`gradle` 繼續跑,暫存目錄也不會刪。
- **修前**:用 `subprocess.run`,子程序在同一群組,會一起死。
- **跟文件的落差**:README 寫「中途按停,連同開出去的程序一起收掉」,目前只有 Ctrl-C(SIGINT)成立。
- **現有做法**:`scripts/test_quality.py` 的 `run_capture_command` 有裝 SIGTERM 處理。
- **測試缺口**:自測只測逾時,以及工作執行緒裡丟 `KeyboardInterrupt`。
- **歸因**:有證據的修復回歸。

依據: repro: python3.14 -B sig.py(父程序用 `start_new_session` 開,子程序分別走舊版 `subprocess.run` 與現在的 `stacks.finish` 跑 `sleep 40`,再對父程序群組 `killpg`)
```
SIGTERM 修前 subprocess.run 子程序已收掉
SIGTERM 修後 stacks.finish 子程序還活著
SIGHUP 修前 subprocess.run 子程序已收掉
SIGHUP 修後 stacks.finish 子程序還活著
SIGINT 修前 subprocess.run 子程序已收掉
SIGINT 修後 stacks.finish 子程序已收掉
```

### F2 修補放寬的判分字句,會讓講別件事的意見算「抓到」
severity: minor

引句:「看(得)?到 ?\\w* ?的訂單」

- **位置**:`cases/kotlin.toml:132`(kt-wrong-user)、`cases/csharp.toml:161`(cs-refund-identity 的 `(替|幫|以|冒|假)[^,，。]{0,10}(…任意|任何)`)。
- **失敗場景**:意見指在埋錯的那一行,但講的是別件事,正確版沒講過同樣的話,就會拿到分數。
  - Python 的 `\w*` 會吃中文,所以「看到全部的訂單」「看到自己的訂單」都算講對「換人看到別人的訂單」。
  - 「以任何狀態呼叫」被當成講對「冒用身分」。
- **影響範圍**:現有基準裡,這兩題命中的原文都是真的講對,基準分數沒被灌水。問題會出在以後的量測。
- **歸因**:kt-wrong-user 是有證據的修復回歸,舊字句對這兩句都不匹配。cs-refund-identity 是新換的題,沒有修前可比。

依據: repro: 用 `score.grade` 把一條意見放在埋錯行,正確版沒有任何意見
```
kt-wrong-user … 抓到 訂單清單沒有分頁,使用者看到全部的訂單時會很慢
kt-wrong-user … 抓到 顧客看到自己的訂單只有狀態代碼,沒有金額
cs-refund-identity … 抓到 退款端點可以任何狀態呼叫,以任何順序都行
舊版 kt-wrong-user 字句對前兩句: False, False
```

### F3 保留題在讀題階段出錯,仍會印出題號,也不留使用紀錄
severity: minor

引句:「保留題那條路:先留紀錄;出錯只講一句固定的話,免得錯誤訊息帶出題號與位置。」

- **位置**:`run.py:258`。`casefile.load` 在 `act` 裡、`score_holdout` 之前,錯誤會走 `main` 的「量不出來:{e}」。
- **失敗場景**:封存之後工具改了分類清單或欄位,或封存檔有問題。這時會印出題號與分類,「使用紀錄.jsonl」也沒有任何一筆。TOML 解析錯誤則會直接噴 traceback。
- **歸因**:有證據的原有漏查。修前 `011ec2af` 的 `run.py:228` 同樣呼叫 `casefile.load(source)`,`:255` 接住後直接印。這一點是讀碼判斷,修前版沒有實跑。

依據: repro: 把公開題一題的 `owner` 改成舊分類後封存,再走 `--holdout`
```
2 量不出來:cs-pii-log:分類不在清單裡 外洩或越權/舊分類 | 使用紀錄存在: False
```

### F4 README 說缺什麼工具會先講,但 JDK、Android SDK 與 .NET 版本沒檢查
severity: minor

引句:「少了哪一樣會先講,不會跑到一半才停。」

- **位置**:`README.md:18` 對上 `stacks.py:53-55`。`missing_tools` 只用 `which` 查指令。
- **失敗場景**:沒裝 JDK 17 或 Android SDK 的機器跑 `--lang kotlin`,會通過開跑檢查,到建置時才停。
- **歸因**:未判定。這句和這個函式都是這次修補新增的。

依據: file: `governance/eval/route-benchmark/stacks.py:55`

## ① 上一輪重大問題是否修好

`selftest.py` 全部通過。我用存下的原始結果重算兩份基準,總分一致;題目指紋、證明指紋、基準指紋三者相符。

| 上一輪問題 | 判定 | 同一案例的證據 |
|---|---|---|
| 推送比較範圍兩邊不同 | 修好 | `t_measure 每個版本都先推骨架`;基準裡每個版本都有功能推送 |
| 一次沒回就寫成少抓幾十題 | 修好 | `t_small_gaps 有題目沒審成就不比` |
| lumos 材料產不出來照樣比 | 修好 | `t_measure 派工鏡頭空的`、`提問沒跑成` |
| 測試作弊比對讀錯欄位 | 修好 | 本體的候選確實帶 `rule`、`message`、`file`、`line`(`scripts/lumos` 約 74297 行) |
| 保留題加逐題證明外流題號 | 那條路已擋 | `t_holdout_run 不准逐題證明`;讀題階段仍有 F3 |
| 會談紀錄留下保留題 | 參數已帶出 | `t_reviewer_leaves_no_transcript`;沒有實跑 `claude` 驗證它真的不落檔 |
| 逾時只殺外層程序 | 逾時路徑修好 | `t_nothing_waits` 兩種情形;訊號路徑見 F1 |
| 按停後付費審查繼續發 | Ctrl-C 路徑可成立 | 自測是在工作執行緒丟例外,不是真的按 Ctrl-C;其他訊號見 F1 |
| 判分字句太寬或漏認 | 舊案例修好 | `judged.toml` 的句子測試通過;新的過寬見 F2 |
| 一題是假題(退款未登入) | 已換題,未實跑建置 | cs-refund-identity 的指紋與證明紀錄相符 |
| 守衛拿掉測試照綠 | 作者紀錄顯示會紅 | `r1-repro.txt`;我沒有獨立重做變異 |

## ② 正常與相鄰路徑

讀碼看過下列路徑,沒有發現新問題:

- Kotlin 參考版的扣購物車交易、只更新 `SENDING` 的單、換人不送、409 當結果不明、備註分人存。
- 題目 kt-half-saved、kt-lost-note、kt-update-all 與新參考版仍對得上。
- C# 的 cs-clock、cs-points-race、cs-refund-identity,放錯與證明的邏輯說得通。

建置與證明本身我沒有跑(派工禁止),C# 與 Kotlin 的「放錯後翻紅」只依指紋採信。

跟這次修補無關的一句:`SessionStore` 只放記憶體,程序被系統收掉後,十五分鐘一次的鬧鐘叫醒時沒有登入者,不會補送(minor,可不處理)。

## ③ 新發現在修前、修後的結果

已寫在各條的「歸因」:F1 是回歸,F2 的 Kotlin 部分是回歸,F3 是原有漏查,F4 未判定。

## manifest、表態與固定席

**證據判讀**
- 誤報: Ee4ad6e2317f1, Ea0de366f9808, Ee469dadd5df4, Ea43bb5ef2892, E4b45a676a94b, E3542575b64fe, E2420834a315a, E1670319611fd, Ecb821a792cda, E30a1b4447034, Eb4c8c5a56db6, E3fb3f86265bc, E65d19a0a4b06 理由:命中的是 C# 題目檔裡的考題材料(放錯用的原文與證明),N+1 或缺交易是刻意的,本 repo 不執行。
- 誤報: E09236ef621ce, Eaf7739815f9b, Ef72568f4de29, Eb1a2e55bab9f, E95fdf94e7974, E00e9a4952da6, E9b8445bc14e1 理由:同上,Kotlin 題目裡刻意埋的 SQL 拼接、缺交易、缺 WHERE 與證明碼。
- 誤報: E902394bf04f2 理由:等機器的迴圈有 7200 秒上限。
- 誤報: Eef617269008f 理由:檔案用 `with` 開。
- 誤報: E9ebc325d6fb6, Ee496d5e57aff 理由:自測裡有上限的短輪詢。

**棧別題**
- `py-eventloop`、`py-memory`、`py-hotpath` 標 na 可接受。
- `py-parallel` 成立。
- `py-external` 只涵蓋逾時與壞回覆,訊號中止的清理沒涵蓋(F1)。

**固定席**
- 改動只在量尺目錄、它的測試與兩篇筆記,沒有動 lumos 主程式、掛鉤或 vendored 清單。
- 因此授權與歸屬、lumos-cli-read、lumos-cli-lifecycle、bound-tests-gate 的合約不受影響。
- 測試假綠形態的合約要求修 bug 的翻紅測試有前置斷言;本次抽看的自測有走到被測路徑,沒看到違反。

**角色卡**:`be-api-compat`、`be-authz` 沒有對上的發現。`route.push` 的 `human` 欄從整數改成清單,只在當場產生的結果上使用。

**清理**:我自己的臨時目錄已刪,repo 沒有改任何檔。
