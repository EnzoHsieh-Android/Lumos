severity: major

## F1 D-63 的主樣式把「清掉防截圖」的幾種寫法當成照做

severity: major
blocking: 是
依據: repro: 用 `check._sit_first_pass` 走 `lumos._kt_sit_text_segments` 與 `_kt_sit_row_check`,探針各包一個函式
```
D-63 main clearFlags 換行 => 對得上(算照做) 行:'WindowManager.LayoutParams.FLAG_SECURE'
D-63 main setFlags(0, SECURE) 清除 => 對得上(算照做) 行:'window.setFlags(0, WindowManager.LayoutParams.FLAG_SECURE)'
D-63 main inv() 清除 => 對得上(算照做) 行:'window.attributes.flags = window.attributes.flags and WindowManager.LayoutParams.FLAG_SECURE.inv()'
D-63 main clearFlags 單行 => 對不上(提醒)
```
引句:「主:`^(?!.*\bclearFlags\b).*\bFLAG_SECURE\b\|\bSecureFlagPolicy\.SecureOn\b`;例外:(無)」

- **失敗場景**:改動寫成下面這樣,表態把 evidence 指到第二行,推送前不提醒,也不進待盲判。
  ```
  window.clearFlags(
      WindowManager.LayoutParams.FLAG_SECURE
  )
  ```
- **同樣會過的寫法**:`window.setFlags(0, …FLAG_SECURE)` 和 `flags and FLAG_SECURE.inv()` 都是在移除旗標。
- **與設計的落差**:條款 S6 寫「壞寫法(含把防護關掉)應對不上」。`D-63.kt.txt` 的反例只放了單行 `clearFlags` 和 `SecureOff`,所以測試照綠。
- **建議修法**:主樣式改成只認正向的開啟寫法,例如 `addFlags(…FLAG_SECURE`、`setFlags(…FLAG_SECURE, …FLAG_SECURE`、`SecureOn`,並處理換行;上面三種寫法各補一段反例。

## F2 D-64 在 `apply {}` 或 `with()` 裡設綁定值會被誤提醒

severity: minor
blocking: 否
依據: repro: 同一支探針
```
D-64 main apply 裡 attestation => 對不上(提醒)
D-64 main with 裡 setNonce => 對不上(提醒)
D-64 main apply 裡 setRequestHash => 對不上(提醒)
D-64 main null 挑戰 => 對得上(算照做) 行:'fun s() = KeyGenParameterSpec.Builder("d", 4).setAttestationChallenge(null).build()'
```
引句:「主:`\.(?:setRequestHash\|setNonce\|setAttestationChallenge)\(`;例外:(無)」

- **失敗場景**:`KeyGenParameterSpec.Builder(...).apply { setAttestationChallenge(challenge) }` 是 Kotlin 很常見的寫法。樣式要求前面有 `.`,所以照做了仍被提醒。
- **反向問題**:`setAttestationChallenge(null)` 被當成照做。
- **建議修法**:`\.` 改成 `\b`,排除引數是 `null` 的情況,並補一段 `apply` 的正例。

## F3 D-61 只要那一行出現 CryptoObject 或 crypto 字樣就算綁了

severity: minor
blocking: 否
依據: repro: 同一支探針
```
D-61 main 建了 CryptoObject 卻單參數呼叫 => 對得上(算照做) 行:'val co = BiometricPrompt.CryptoObject(c)'
D-61 main crypto = null => 對得上(算照做) 行:'biometricPrompt.authenticate(promptInfo, crypto = null)'
D-61 main 換行帶加密 => 對不上(提醒)
D-61 alt 換行單參數 alt => 對不上(提醒)
```
引句:「主:`\bauthenticate\s*\(.*(?i:crypto)\|\bCryptoObject\s*\(`;例外:`\bauthenticate\s*\([^,]*\)`」

- **漏掉的壞寫法**:先建了 `CryptoObject`,卻呼叫 `authenticate(promptInfo)`,正是 ARCH-91 要抓的情況,evidence 指到建構那行就過。
- **誤提醒**:換行寫 `authenticate(\n promptInfo,\n cryptoObject,\n)`(傳變數),以及換行寫的單參數例外寫法,都會被提醒。
- **建議修法**:第二個分支限定成引數行的寫法(整行以 `CryptoObject(` 起頭),並排除 `= null`。

## F4 C# 規則有幾種沒列在已知漏裡的漏抓

severity: minor
blocking: 否
依據: repro: `ast-grep scan -r configs/ast-grep/csharp/rules-unwired/cs-auth-unsigned-token-accepted.yml <探針檔> --json=compact`(ast-grep 0.51.2),下列四種都回 `[]`
```
g_sigvalnull:       new TokenValidationParameters{ RequireSignedTokens = false, SignatureValidator = null }
d_commentmid:       RequireSignedTokens = /* dev */ false
s_cfg:              Saml2SecurityToken t; + s.Configure<JwtBearerOptions>(o => ... RequireSignedTokens = false)
m_saml_jwtsectok:   Saml2SecurityToken t; JwtSecurityToken Read(...); + RequireSignedTokens = false
i_saml_comment:     // TODO: migrate from Saml2SecurityToken  (檔裡沒有其他 SAML 用法)
```
引句:「已知漏:先建物件再改屬性(p.RequireSignedTokens = false;)、值是常數或從設定讀、(false) 這種加括號的寫法。」

- **`SignatureValidator = null`**:沒有自訂驗章,卻被「另給 SignatureValidator 就不報」放掉。
- **`Configure<JwtBearerOptions>`**:這是設定 JWT 的常見寫法,但不在那三個 JWT 字樣裡。跟 SAML 型別同檔時整檔不報。
- **註解**:只在註解提到 SAML 型別,整個檔就不報;註解夾在 `=` 和 `false` 中間也不報。
- **建議修法**:排除條件只認值不是 `null` 的指定,JWT 字樣加上 `JwtBearerOptions` 和 `JwtSecurityToken`;其餘寫進已知漏。

## 查過、沒問題的部分

- **官方事實**:Compose 屬性名 `isSensitiveData` 跟 androidx-main 的 `SemanticsProperties.kt` 一致。官方部落格文章寫的是 `sensitiveData`,型錄的寫法才是對的。部落格也支持「設了 `filterTouchesWhenObscured` 會自動視為敏感」。
- **.NET 預設值**:`RequireSignedTokens`、`ValidateIssuerSigningKey` 的行為我沒有另外實跑驗證,只看到型錄引了官方 API 頁。
- **其他平台 API**:`setHideOverlayWindows`、`CryptoObject`、`setAttestationChallenge`、`setRequestHash` 的 API 等級與型錄的來源網址,我沒有逐一上網核對。
- **測試**:我在臨時 clone 改壞 C# 規則的兩個排除條件,`-k csharp_unsigned` 有紅,但紅的原因是測試逐字釘住規則文字。拿掉 D-62 的 `setFilterTouchesWhenObscured(true` 那個分支,`-k kt_security_situation` 仍 8 passed,反查自檢也回 `[]`;那是少見寫法,沒另列發現。
- **圖譜固定席**:這次派工沒附固定席節點;這包 diff 沒有動 `governance/residual-index.json`。

我只在 `/tmp/lumos-seat-work/code-資安檢查補三個缺口/邊界-sonnet/` 做實驗,做完已刪掉這一層。另刪了一個自己那次紅測試留下的 `gctl-run-xcehhy2i` 暫存。repo 的 `git status` 只有原本就在的未追蹤審查目錄。

主要檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/scup/skills/kotlin-idioms/checks-catalog.md`(D-61 在 809 行,D-63 在 811 行,D-64 在 812 行)
- `/Users/enzo/orca/workspaces/lumos-toolchain/scup/configs/ast-grep/csharp/rules-unwired/cs-auth-unsigned-token-accepted.yml`(排除條件在 21–27 行)
