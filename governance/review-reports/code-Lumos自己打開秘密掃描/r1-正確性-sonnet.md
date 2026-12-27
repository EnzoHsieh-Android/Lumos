severity: major

## F1 探針讓非 UTF-8 檔名變成永久「沒掃」
severity: major
blocking: 是
依據: repro: 第一步用真的 gitleaks 8.30.1 掃一個檔名含位元組 0xE9 的提交。第二步載入主程式,假工具照第一步的寫法回報,呼叫 `_ss_multiline`。

```
git -C "$D" init -q; B=$(printf 'token = ghp_R7kQ2mZx9LbT4vNc8WdY6sHj3PfG5aUe1KqB\n' | git -C "$D" hash-object -w --stdin)
printf '100644 %s\tcaf\351.txt\0' "$B" | git -C "$D" update-index -z --index-info   # 之後 write-tree、commit-tree、update-ref HEAD
gitleaks git --no-banner --redact --report-format json --report-path "$D/r.json" "$D"
報告的 File: 'caf\ufffd.txt'

probes = {"probe/n/0/" + os.fsdecode(b"caf\xe9.txt"): ("name", ...)};工具回報 File = "ml/probe/n/0/caf\ufffd.txt"
_SsNotScanned: 補掃改到的檔時工具報的檔名對不回去
```
引句:「if os.path.relpath(f, "ml") in probes:」

1. 位置:`scripts/lumos:72784-72789`、`scripts/leak_scan_guard.py:74`。
2. 輸入:Linux 上(含雲端那一步)任何範圍裡新增或改到一支非 UTF-8 檔名的檔,例如 Big5 檔名。內容完全乾淨也一樣。
3. 路徑:
   - 每個檔名都放一支假金鑰探針,工具一定報它。
   - 工具的 JSON 把壞位元組寫成 U+FFFD,而 `probes` 的鍵是代理字元。
   - 兩邊對不上,再查 `where` 也沒有,於是丟「沒掃」。沒有其他命中時整次擋下。
4. 改之前,新增的檔不是補掃候選,這種推送會過。
5. 雲端沒有單次略過,本機只能整道略過,也沒有逐筆放行的指紋。
6. ⚠ 沒在 Linux 上端到端跑:APFS 建不出這種檔名,所以主程式那一段是用假工具模擬的。若協調者把舊編碼檔名列在威脅模型外,可附理由放行。
7. 修法方向:探針檔名改用自己編的序號對回,或比對前兩邊用同一套取代規則。

## F2 逾時訊息在只掃新提交時也說「整段歷史都掃」
severity: minor
blocking: 否
依據: file: `scripts/lumos:72202`
引句:「"wide": stale and not mains}」

1. 輸入:遠端分支被別人推過(舊值跟本機追蹤分支不同),舊值那筆本機有,又問不到遠端主線,之後逾時。
2. 此時 `old_sha` 有值,實際排除了舊值走得到的提交。
3. `wide` 不看 `old_sha`,訊息仍寫「才把整段歷史都掃」(`scripts/lumos:73356`)。同一畫面的 notes 寫「只排除遠端這條分支現在的頂端」,兩句矛盾。
4. S30 的測試只有舊值全零那一種,抓不到。

## F3 檔名探針沒有沿用補掃的路徑防護
severity: minor
blocking: 否
依據: file: `scripts/leak_scan_guard.py:74`
引句:「put(f"{PROBE_DIR}/n/{i}/{name}", fake, "name", name)」

1. `_ss_ml_rel` 遇到 `..`、`.`、空段會退成 `<k>/blob`,`write_probes` 直接把專案路徑接上去。
2. 輸入:手工造的 git 樹(項目名是 `..`)會讓探針寫到 `ml` 之外,深度夠就寫出暫存資料夾,覆蓋成假金鑰內容。
3. 只讀程式判斷,沒實跑確認落點。一般 git 指令與 GitHub 的收件檢查造不出或收不下這種樹,所以列 minor。

## F4 使用者用 GIT_SSH 指定的連線程式被蓋掉
severity: minor
blocking: 否
依據: file: `scripts/lumos:72144`
引句:「"GIT_SSH_COMMAND": f"{ssh} -oBatchMode=yes"}」

1. 輸入:只設了 `GIT_SSH`(自訂金鑰的包裝腳本,或 plink),沒設 `GIT_SSH_COMMAND` 與 `core.sshCommand`。
2. 程式塞入 `GIT_SSH_COMMAND=ssh -oBatchMode=yes`,它的優先序高於 `GIT_SSH`,問遠端主線因此連不上。
3. 結果是掃整段歷史,可能撞時間上限。訊息裡的 `git fetch --prune` 仍是出路。
4. 沒實跑。

## F5 大檔讀取逾時時,已經抓到的命中整批消失
severity: minor
blocking: 否
依據: file: `scripts/lumos:73504`
引句:「big = _ss_read_big(repo_root, tmp, hits, blobs, deadline)」

1. 輸入:提交模式已抓到命中,範圍裡另有很大的檔,`_ss_read_big` 讀到截止時間。
2. 它在保留命中的 `try` 之外,例外直接往外丟,畫面只說「沒掃」,不列命中。警告模式下這筆命中就完全看不到。
3. 旁邊註解寫的是「已經抓到的照列」。擋人模式仍然擋,所以列 minor。沒實跑。

## 機器證據判讀
誤報: E85adb2447aae, E59184ba31f29, E131382efe64d, E0022ff702762, E712ff216671d 理由:都是 `with open`,離開區塊就關閉;規則檔在叫工具前已寫完關好。
誤報: Eb69420d34376 理由:`_SS_PUBLIC` 進出時在 `finally` 設回,單一程序依序操作。

秘密掃描那筆「太大或讀不到 1 支」沒有指出位置,沒有可判的東西。

## 角色鏡頭與固定席
1. **be-api-compat:**
   - `--json` 的 `unseen` 多了 `skipped_name`、`unfinished` 兩欄。主程式內的讀端同步改了,`cloud_run.py` 也排除了 `skipped_name`。
   - 舊編號長度不同,我查到的讀端只拿它當字串比對。沒發現問題。
2. **be-authz:** 這次沒有新增或改動端點,不適用。
3. **固定席:** 派工詞寫明鏡頭計算超時、沒附節點,所以沒有逐條要答的。

## 測試抽查
我在自己的 clone 拿掉 `require = require or got[4]`(主線那一版要求工具),`-k secret_scan_require_tool` 有轉紅(17 過 1 紅),這條守得住。其他「第一個」項目只讀了部分測試,沒逐一改壞。

自己的暫存目錄已照指定的字面指令刪除,repo 本身沒有改動。

模型:Claude Sonnet 5.6(`claude-sonnet-5-6`)
