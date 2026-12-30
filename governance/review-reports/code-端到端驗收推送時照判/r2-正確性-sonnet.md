severity: minor

這次修補沒有找到重大問題。上一輪兩條重大的主要情境都補上了:反斜線續寫現在抓得到,不用 `--gate` 的理由也寫進了計劃和函式說明。另有三條小問題。

### F1:不用 `--gate` 的理由寫錯事實,漂移檢查並沒有 `--gate`
severity: minor
blocking: 否
依據: repro: python3.14 scripts/lumos drift check --help
```
usage: lumos drift check [-h] --diff A..B [--repo DR_REPO] [--push-remote 遠端名]
                         [--pushed-ref ref]
```
引句:「不照回頭重讀、漂移檢查那樣另開專用的」

- **錯在哪:**計劃〈依據來源〉說回頭重讀和漂移檢查都另開了專用的 `--gate`。實際上只有 `note-audit reread-check` 有。`drift check` 沒有這個旗標,掛鉤也沒帶。所引的 [[Systems/存量漂移守衛]] 寫的也只有 reread-check 帶。漂移檢查反而是反例:它不靠旗標就會擋。
- **理由本身站得住:**回頭重讀那一半屬實。`f80352f6e` 同一個提交改掛鉤帶 `--gate` 並開始擋,沒帶的舊掛鉤只提醒。函式說明只提 reread-check,是對的。
- **「掛鉤 2026-10-14 起每一版都帶」:**10-14 到 12-22(`8c8b7d30a`)之間的掛鉤是有條件帶的:先在 lumos 原始碼裡找 `"--keep-going"` 字樣,有才帶。現行 lumos 有這個字樣,所以「改主程式就生效」仍成立,只是措辭不精確。
- **歸因:**有證據的修復回歸。這一列是本次修補新增的,修前沒有。

### F2:守衛仍漏掉 YAML 摺疊、旗標放變數、旗標縮寫
severity: minor
blocking: 否
依據: repro: 在複本分別改壞雲端流程檔,再跑 `python3.14 scripts/test_lumos.py -k t_keep_going_marks_hook`
```
cont(反斜線續寫,配對案例)         8 passed, 1 failed
var($EXTRA,env 裡放 --keep-going) 9 passed, 0 failed
abbrev(--keep-g)                   9 passed, 0 failed
folded-real(另放一支 run: >- 流程檔,旗標在下一行) 9 passed, 0 failed
```
引句:「反斜線加換行先接起來:shell 在切詞之前就會拿掉它」

- **漏掉的寫法:**三種在雲端實際都會帶到旗標,測試照綠。縮寫能用,是因為 argparse 預設接受前綴,我另用最小腳本確認 `--keep-g` 會解析成 `keep_going=True`,主程式裡沒有設 `allow_abbrev`。
- **為什麼只標小:**本 repo 的流程檔和兩段範本都沒用 `run: >`,變數和縮寫更少見,還得有人刻意把旗標加到雲端。最自然的續寫寫法已經守住。
- **歸因:**有證據的原有漏查。修前的守衛只認單行的 `$BEFORE` 行,這三種同樣抓不到(依修前正規式推讀,沒另外實跑)。

### F3:範本檢查從「掃整支主程式」縮成只看兩個指名常數
severity: minor
blocking: 否
依據: repro: 在 `_DRIFT_CI_STEP` 加一行帶 `--keep-going` 的 `code-loop check`,分別套修前正規式與跑新守衛
```
舊守衛抓到 2 行,帶旗標 1        ← 修前會紅
新守衛:9 passed, 0 failed      ← 修後照綠
```
引句:「("給新專案的安全證據步驟", m._SECEV_CI_STEP)」

- **影響:**以後若有第三段範本(或既有的別段)開始叫 `code-loop check`,守衛看不到。現在只有這兩段會叫,所以目前沒有實際漏網。
- **歸因:**有證據的修復回歸。

### 六項核對

| 項 | 結果 |
|---|---|
| A 守衛抓續寫 | 流程檔續寫、審查留痕範本續寫(`tmpl-cont`)都翻紅。剩下的缺口見 F2、F3。 |
| B 不用 `--gate` 的理由 | 結論站得住,一處事實錯,見 F1。 |
| C `hook` 改名 `from_hook` | `_e2e_gate_escape`(兩處呼叫)、`_e2e_gate_body`、`_e2e_gate_evaluate`、`_codeloop_e2e_step` 全部改齊,位置正確。另一個 `_e2e_gate_evaluate` 呼叫端(約第 67573 行)不傳,用預設 False。測試輔助 `_e2eg_cl(hook=)` 是它自己的參數,不受影響。 |
| D 改用現成輔助函式 | 沒有變弱。`_with_env` 離開時整份還原,值為 None 時會拿掉變數。`_e2eg_events` 少讀本機帳,但 `android-e2e` 不在本機帳白名單 `_GOV_LOCAL_PAIRS`,事件都進版控帳。`_e2e_isolated_env` 多清了 `GIT_DIR`。 |
| E 訊息與使用說明 | 跟行為一致:單獨跑帶 `CI` 時 `status` 是 `ci`、回 0;清掉變數就照判。沒有治理帳時不說已記帳,新案例有跑到。 |
| F iOS 筆記 | 引用的字串跟新訊息相符,`lumos lint` 0 問題。 |

### 三問

1. **原問題有沒有行為證據:**有。續寫在流程檔和範本都會讓守衛翻紅。
2. **正常、錯誤與相鄰路徑:**在 `d278bd522` 的複本一支一支跑,全部通過:

| `-k` 關鍵字 | 通過/失敗 |
|---|---|
| `t_keep_going_marks_hook` | 9/0 |
| `t_e2e_cloud`(含真的推送那支) | 27/0 |
| `t_android_e2e_gate_hook_ignores_ci` | 4/0 |
| `t_android_e2e_gate_ci_escape` | 4/0 |
| `t_in_ci_values` | 44/0 |
| `t_ios_e2e_gate_no_record` | 13/0 |
| `t_e2e_standalone` | 2/0 |

3. **新發現在修前、修後的結果:**見各條歸因。

**配對案例夠不夠:**保留組足夠涵蓋改名和輔助函式替換。修復組只有續寫這一種,沒涵蓋摺疊、變數和別段範本(F2、F3)。

**未驗:**全套測試沒跑;沒有真的在 GitHub 上跑摺疊寫法的流程;上一輪席報告照指示沒讀。實驗目錄已刪(只刪我自己那一層)。
