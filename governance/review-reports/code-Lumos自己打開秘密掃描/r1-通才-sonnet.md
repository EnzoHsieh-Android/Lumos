severity: major

## F1 gitleaks 8.19.3 以前能掃,改完後每次推送都被擋,訊息還叫人「重裝」
severity: major
blocking: 是
依據: repro: `PATH=<放官方 gitleaks 8.19.3 的目錄>:$PATH python3.14 scripts/lumos secret-scan --diff HEAD~1..HEAD --repo <只有 {"secret_scan":{"gate":"block"}} 加一個 a.txt 提交的小倉庫>`(舊版主程式取自 `git show bf905eea1:scripts/lumos`)
```
== 8.19.3 改動前
秘密掃描:乾淨——這次要掃的 1 筆提交(有內容的 1 筆、工具說掃了 1 筆)   rc=0
== 8.19.3 改動後
擋下:秘密掃描——沒掃:探針檢查沒過:檢查本身壞了,不是找到金鑰——長得像編號、但多一個字的假金鑰它沒有報出來(工具壞了,或放行規則寫太寬)。…處理:重裝 gitleaks(整套實跑過的是 8.30.1)再推   rc=1
== 8.20.1 改動前
秘密掃描:乾淨   rc=0
== 8.20.1 改動後
擋下:…探針檢查沒過:工具太舊——…處理:升級 gitleaks…   rc=1
```
引句:「(整套實跑過的版本;最低 8.19.0)並放進 PATH(macOS 例:brew install gitleaks);」

1. 位置:`scripts/leak_scan_guard.py` 的 `rules_text`,以及 `scripts/lumos` 的 `_SS_MIN_VERSION`、`_SS_INSTALL_NOTE`、`_ss_skipped`。
2. 版本下限仍寫 8.19.0,但 8.19.3 與 8.20.1 認不得新的 `[[rules.allowlists]]` 寫法。
3. 8.19.3 走到的是「檢查本身壞了」那一支,不是「工具太舊」,叫人重裝;照做裝回同一版仍然擋。我推測是舊版用同名規則整條蓋掉內建的 `generic-api-key`,這一點沒有另外驗。
4. 這違反計劃〈範圍 1〉「工具太舊,判沒掃、擋,訊息講要升級」。S32 的測試只用假工具,抓不到。
5. 開了擋人、沒設 `require_tool` 的別的專案也一樣從放行變成擋。8.20.1 被擋是計劃預期的,但安裝提示的「最低 8.19.0」是錯的。
6. 8.19.0 在改動前就跑不動(`flag accessed but not defined: source`),不算這次弄壞的。
7. 改法:下限提到實測認得窄規則的版本(推測 8.21.0,我沒有跑),低於它走「太舊」那一支;或讓貼邊探針失敗時也先比版本號。

## F2 逾時訊息說「整段歷史都掃」,實際可能只掃遠端舊值之後
severity: minor
blocking: 否
依據: file: `scripts/lumos:73356`
引句:「才把整段歷史都掃;先跑 git fetch --prune 再推」

1. `_ss_scope` 回的 `wide` 是 `stale and not mains`,沒看 `old_sha`。
2. 情境:遠端分支被別人推過、舊值那筆本機有,而問遠端主線失敗。
3. 這時範圍已排除舊值走得到的提交,同一畫面的提醒寫「只排除遠端這條分支現在的頂端走得到的提交」,逾時原因卻說整段歷史都掃,兩句互相矛盾。
4. 改法:`wide` 再加上「沒有 `old_sha`」的條件,或改訊息措辭。這條是讀程式得出的,沒有實跑。

## F3 問遠端主線時蓋掉使用者用 GIT_SSH 指定的連線程式
severity: minor
blocking: 否
依據: file: `scripts/lumos:72144`
引句:「ssh = os.environ.get("GIT_SSH_COMMAND")」

1. 只看 `GIT_SSH_COMMAND` 與 `core.sshCommand`,之後一律自己設 `GIT_SSH_COMMAND`。它的優先序高於 `GIT_SSH`。
2. 用 `GIT_SSH` 包裝指定金鑰的人,推送本身會成功,但這次詢問用預設 ssh 而失敗。
3. 後果是退回多掃整段歷史,大倉庫會撞時間上限。方向是多掃,不會漏。
4. 沒有實跑重現。

## F4 後盾工作為了一支 gitleaks 安裝五支工具
severity: minor
blocking: 否
依據: file: `.github/workflows/ci.yml:277`
引句:「# 裝在掃描前一步:這個工作只有掃描要用外部工具,前面的檢查先紅就不必下載」

1. `gates` 工作呼叫整個 `test-tools` 動作,連 detekt、compose-rules、oasdiff、ast-grep 一起下載。
2. 其中任何一個下載失敗(動作檔自己記著主線曾因 504 連紅四次),秘密掃描與後面的筆記形狀擋都不會跑,合併請求紅在跟秘密無關的地方。
3. 改法:給動作加一個只裝 gitleaks 的輸入。

## 證據包與固定席判讀
- 誤報: E85adb2447aae, E59184ba31f29, E131382efe64d, E0022ff702762, E712ff216671d 理由:這五處開檔都在 `with` 裡,離開就關。
- 誤報: Eb69420d34376 理由:`_SS_PUBLIC` 這個模組旗標在 `finally` 裡設回原值,單一程序依序使用。
- `lint:*`、`pitfalls-stack` 沒有要處理的項目。`secret-scan` 的「太大或讀不到的檔 1 支」是既有的「沒看內容」類,不是命中。
- 固定席:派工詞標明這次沒附固定席節點,沒有要逐條回答的。提到的 `.warming` 鎖檔我查的時候已經不在。

## 看過、沒立成發現的
- 改敏感路徑清單本身會因 `list_changed` 升高風險。
- 新測試檔與 `leak_scan_guard.py` 都有簽章錨點。
- 我沒有跑任何測試,結論來自讀碼與上面的實跑;測試抓不抓得住改壞,我沒有做變異驗證。
- 暫存目錄(含下載的舊版 gitleaks)已刪,只刪了我自己那一層。

最高等級是 major(F1),其餘三條都是 minor。

claude-sonnet-5-6
