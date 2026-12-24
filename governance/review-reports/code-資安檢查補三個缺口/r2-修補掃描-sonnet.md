severity: major

## F1 筆記庫裡任何一篇無關筆記有讀法問題,「沒有判」提醒就整個消失,資安證據檢查也沒判
severity: major
blocking: 是
依據: file: `scripts/lumos:89176`
依據: repro: 建臨時 repo,只有 `docs/x-knowledge/Systems/Home.md`(沒有任何資安登記)和 `src/A.cs`。另放一篇 `Systems/T.md`,開頭欄位寫 `tags: [flag/security-relevant]`;或放一篇非 UTF-8 的 `.md`;或放一個連結檔 `.md`。第二個提交在 `A.cs` 加 `[AllowAnonymous]`,跑 `lumos pitfalls --diff HEAD~1..HEAD --no-lint`、`lumos code-loop check --diff HEAD~1..HEAD`、`lumos security evidence`。
```
before latin1  pitfalls        → 提醒:資安證據檢查這次沒有判——碰到登入或權限(src/A.cs),專案一條資安護欄都沒登記(加怎麼登記那行)
after  latin1  pitfalls        → 只有 tier 與代碼審那幾行,沒有任何提醒
before latin1  code-loop check → 兩行提醒,rc=0
after  latin1  code-loop check → 沒有提醒,rc=0
after  symlink pitfalls        → 沒有任何提醒(before 有)
after  tags 行內清單 pitfalls   → 沒有任何提醒
after  latin1/symlink security evidence → 沒有任何資安登記痕跡(lumos-security-v1 圍欄):這一道不判。
```
引句:「if rep is None or rep["errors"]:」
歸因:有證據的修復回歸。latin1 與 symlink 兩個情境,修前 d5159477 有提醒,修後 c9e03e53 沒有;tags 情境只跑了修後。

失敗場景:
- `_secgap_registry` 只要盤點的 `errors` 不是空的就回 `broken`,然後不提醒。註解的理由是「資安證據那一道會擋」。
- 但 `_secev_evaluate_body` 在三版都沒有登記痕跡時(`_secev_trace_in` 為假),直接回 `no_registration`,不看 `errors`,所以不擋。
- `tag_format_unrecognized`、`not_utf8`、`symlink_rejected` 都不在 `_SECEV_TRACE_KINDS` 裡。
- 結果是一個沒登記護欄的專案,只要筆記庫裡有一篇這種筆記,之後每次推送都一字不印。這正是本功能要補的缺口。
- 起點版有這類錯誤時,也會走 `base` 那條而靜默。

計劃寫的「登記寫壞也不印,資安證據檢查會擋」在這些情況下不成立。`t_secgap_*` 72 條全綠,因為「寫壞」的案例只測了登記區塊本身寫壞。

建議修法:只有 `_secev_trace_in(rep)` 為真(資安證據那道真的會判或擋)時,`errors` 才回 `broken`;否則照常回 `none`。補一條「沒登記,另有一篇無關壞筆記,仍要提醒」的測試。

## F2 收窄 Stripe 之後,官方前端常用的 loadStripe、useStripe 與常見的 getStripe 不再叫出付款
severity: minor
blocking: 否
依據: repro: 用兩版 `scripts/lumos` 各自的 `_secgap_lines_hit([行])` 比對。
```
'loadStripe(pk)'          after: -   was {'付款'}
'useStripe()'             after: -   was {'付款'}
'getStripe()'             after: -   was {'付款'}
'createStripeSession('    after: -   was {'付款'}
```
引句:「(?:(?<![a-z])stripe(?![ds])|」
歸因:有證據的修復回歸(修前四條都中,修後都不中)。

失敗場景:
- `(?i)` 之下 `(?<![a-z])` 連大寫字母前綴一起排除。
- 一支只寫 `const stripePromise = loadStripe(key)` 的檔,不會提醒。
- `await getStripe().checkout.sessions.create(...)` 也不會提醒,因為 `checkout_?session` 對不上中間的點號。
- 計劃寫了「以 Stripe 起頭」,所以這是有意的取捨,但漏掉的不是罕見寫法。

建議修法:只排除已知的條紋詞(zebra、draw 接 Stripe,以及 Striped、stripes),或明列 `(load|use|get|create)Stripe`。

## F3 D-61 新樣式讓「具名引數加換行」的正確寫法整段沒有一行對得上
severity: minor
blocking: 否
依據: repro: 用兩版的 `_kt_sit_text_segments` 加 `check.py` 的 `_sit_first_pass`,檢查下面這段。
```
p.authenticate(
    info = promptInfo,
    crypto = BiometricPrompt.CryptoObject(cipher),
)
before segs 2 對得上
after  segs 2 對不上  段 …(a/X.kt:1-4)的 D-61(main)證據樣式對不上
```
引句:「^\s*(?:BiometricPrompt\.)?CryptoObject\s*\(」
歸因:有證據的修復回歸。

失敗場景:
- 第二個分支要求行首就是 `CryptoObject(`,`crypto = …` 這個前綴會讓它對不上。
- 第三個分支要求整行只有一個含 crypto 的識別字。
- 第一個分支要求跟 `authenticate(` 同一行。
- 所以照標準做的程式,推送前會收到「證據樣式對不上」,而且段內沒有任何一行可改指。這項只提醒、不擋。

建議修法:第二個分支允許 `(?:crypto\s*=\s*)?` 前綴(`val x = CryptoObject(` 照樣不認),並在 `D-61.kt.txt` 補這段正例。

## 三問

**① 原問題的修復效果有何行為證據?**
- 在修後版本的 clone 上跑三組子集全過:`t_secgap` 72 條、`t_kt_security` 9 條、`csharp_unsigned` 11 條。
- C# 停放規則用 ast-grep 實掃兩版的 bad 樣本:修後多抓到 `SignatureValidator = null` 和「SAML 與 JWT 設定同檔」兩支,原本抓得到的照抓。
- D-63 的 `FLAG_SECURE,` 單行在修前算對得上、修後不算,符合「換行寫的清除不認」的意圖。
- 修後的 `upload_fileobj`、`send_mail`、`send_sms`、`log_in`、`sign_in`、`user_login` 都叫得出,修前叫不出。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 不完全成立。錯誤路徑有 F1。
- 樣式有 F2、F3 兩處退步。
- 正常路徑(乾淨筆記庫、沒登記)兩版印法一致。
- 本 repo 自己的盤點實測 0 筆 errors,約 0.5 秒。所以本 repo 不會踩到 F1,消費專案才會。

**③ 新發現的同一案例在修前、修後各是什麼結果?**
- 見各條的歸因與輸出。F1、F2、F3 都是修前正常、修後退步。

**其他**
- 角色鏡頭:`be-api-compat` 是 `--json` 只新增 `security_gap` 鍵,沒看到欄位改名或刪除;`be-authz` 不適用,本次沒有端點。
- 圖譜鏡頭:這次沒附固定席節點,沒有逐條判。
- 沒跑全套測試。
- 臨時目錄 `/tmp/lumos-seat-work/code-資安檢查補三個缺口/修補掃描-sonnet` 已刪;repo 的 `git status` 只有原本那幾個未追蹤檔。
