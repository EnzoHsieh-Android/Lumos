severity: major

**結論:我檢查到的現有叫法都分對了,但「雲端流程檔帶了 `--keep-going`」這個錯,測試抓不住。** 另有一個小問題:擋下訊息叫人跑的查看指令,在有雲端變數的機器上看不到東西。

## 叫法表

| 叫法 | 旗標與變數 | 走到哪個分支 | 對不對 |
|---|---|---|---|
| 掛鉤推分支(`scripts/hooks/pre-push`) | `--keep-going`,環境任意 | `hook=True`,照判 | 對 |
| 掛鉤推 tag 或其他非分支 ref | `--security-only` | 不跑端到端這道,改前也一樣 | 不變 |
| 掛鉤印的重跑指令(`_cl_next`) | `--keep-going` | 照判。在雲端除錯時照抄會被擋,結果跟掛鉤一致,但訊息不會提到雲端 | 對 |
| 2026-10-14 到 12-22 的舊掛鉤搭新主程式 | 主程式原文有 `"--keep-going"` 這個字串才帶 | 新主程式有,所以帶,照判 | 對 |
| 10-14 前的掛鉤搭新主程式(端到端這道 10-27 才加) | 不帶 | 雲端變數仍可跳過,跟改前一樣,沒有更鬆 | 舊洞仍在,需要掛鉤舊兩個多月才會遇到 |
| 新掛鉤搭舊主程式 | `--keep-going` | 舊主程式照舊看雲端變數 | 要更新主程式才修到 |
| 本倉庫 `ci.yml` 分支步驟 | `--strict`,GitHub 變數 | `hook=False`,記 ci | 不變 |
| `ci.yml` tag 步驟 | `--security-only` | 不跑端到端 | 不變 |
| 給消費專案的範本(`_REVIEW_CI_STEP`) | `--strict` | 同上 | 不變 |
| 資安範本(`_SECEV_CI_STEP`) | `--security-only` | 不跑端到端 | 不變 |
| 歷代舊流程檔 | 不帶 `--strict` 或帶,歷代 `ci.yml` 與範本我抓到的行都沒帶過 `--keep-going` | 記 ci | 不變 |
| 雲端機器裝了掛鉤又推送 | `--keep-going` | 照判,從放行變擋 | 本倉庫流程檔與範本沒有這樣做;計劃〈已知限制〉已寫明 |
| 人或 AI 手動跑 `code-loop check`(含 `--strict`、速查表寫法) | 不帶,本機有 `CI=true` | 不判,印提醒,總結仍可能寫可以推 | 計劃已知限制;真的推送仍會擋 |
| `check` 自己印的建議指令(`--skip-bound-tests`、`--json`) | 不帶 | 同上 | 併入 F2 |
| `lumos android-e2e check`(技能文件教推前跑) | 無旗標 | 有雲端變數回 `ci`、rc 0 | 預覽與推送答案不同,見 F2 |
| 掛鉤裡跑的測試再叫一次檢查 | 旗標不是環境變數,不會漏下去 | 各照自己的參數 | 對 |
| `code-loop pass` 等走的 `mech_only` | 內部 `keep_going=True` | 端到端這道整個跳過 | 不變 |

**其他入口:** 推送時判端到端只有 `code-loop check` 和 `android-e2e check` 兩個,iOS 與 Android 共用同一支。我沒看到耗電或效能類檢查另外用雲端變數放行。

**變數值:**

| 值 | 判定 |
|---|---|
| 沒設、空字串、全空白、`false`、`False`、`0` | 不算雲端(全空白是行為改變,合理) |
| `no`、`off`、任意字串 | 算雲端 |
| `CI=false` 加 `GITHUB_ACTIONS=true` | 算雲端 |

`_in_ci()` 另外三個呼叫端是 Python 版本說明、回頭重讀的提示、回頭重讀帳的來源欄。`CI=false` 時只影響印字與來源欄(現在記 hook),不改擋不擋。

**作者的實測證據有一個缺口:** `direct.py` 裡「不帶旗標」那幾列連 `--diff`、`--branch`、`--at-sha` 都沒帶,不是真實的舊流程檔叫法。repo 裡的 `t_e2e_cloud_result_unchanged` 有帶,所以這一格另有覆蓋。`GITHUB_ACTIONS` 單獨設、`0`、空字串也不在那份清單裡。

**附掛筆記:** `bound-tests-gate` 的合約(綁定測試真跑)不受分法影響。其餘 search、guard kill、re-inject、測試假綠、pitfalls 幾組跟分法無關。

## 發現

### F1:雲端流程檔用續行加上 `--keep-going`,守衛測試全綠
severity: major
blocking: 是

依據: repro: 在複本改 `ci.yml` 與 `_REVIEW_CI_STEP`,再跑下列三支

引句:「cloud = [ln for ln in text.splitlines() if _ql_re.match(r"\s*python3? scripts/lumos code-loop check .*\$BEFORE", ln)]」

位置:`scripts/lumos_tests/test_e2e_cloud_env.py` 約第 199 行。

- 掛鉤那段有先把反斜線續行接起來,流程檔與範本這段沒有。
- 把兩處改成下面這樣,bash 實際收到的指令就帶了 `--keep-going`:

```
python scripts/lumos code-loop check --strict --diff "$BEFORE..$SHA" --at-sha "$SHA" --branch "$BRANCH" --repo . \
  --keep-going || {
```
```
t_keep_going_marks_hook            4 passed, 0 failed
t_doctor_ci_review_step_hint      28 passed, 0 failed
t_e2e_cloud_result_unchanged      24 passed, 0 failed
```

- 後果:雲端跑到有端到端段、沒紀錄的改動時,會從記 ci 放行變成擋下。這破壞第二條(雲端結果不變),也違反條款 S5。
- 只改 `ci.yml` 時,`t_doctor_ci_review_step_hint` 的逐字比對會紅;兩處一起改就全綠。
- `t_e2e_cloud_result_unchanged` 用寫死的旗標,不讀流程檔,所以也抓不到。
- 同一個 regex 只認 `python3?`,新增一步寫 `python3.14 scripts/lumos …` 也看不到(這項只讀程式推得,沒實跑)。
- 修法:比對前做跟掛鉤那段一樣的續行接合,並放寬直譯器名稱。

### F2:擋下訊息叫人跑的 `android-e2e check`,在有雲端變數的機器上只回 `ci`
severity: minor
blocking: 否

依據: file: `scripts/lumos:121136`

引句:「return _e2e_gate_out("ci", "在雲端裡不判(CI 或 GITHUB_ACTIONS 有設);推送時會照判")」

- 情境:本機殘留 `CI=true`。掛鉤照判並擋下,清單太長時印「全部看 lumos android-e2e check」(另一處在 `scripts/lumos:121142`)。
- 照跑得到 `status: ci`、rc 0,一條清單都看不到。改前掛鉤也放行,兩邊一致;這個不一致是本次才出現的。
- 這句 `reason` 也沒講「清掉變數再跑」,那句只在 `code-loop check` 的提醒行裡有。
- `check` 印的另兩類建議指令(`scripts/lumos:121193`、`:121511`、`:121530`)同樣不帶 `--keep-going`。
- 我沒有實跑出超過上限的擋下訊息;`ci` 回傳這一半由 `t_e2e_standalone_check_says_push_judges` 的斷言支持。
- 修法:`reason` 補上清變數的提示即可。

## 清理
自己的 `/tmp/lumos-seat-work/code-端到端驗收推送時照判/分法-sonnet` 已刪。

有一個殘留沒刪:我第一次跑 `t_doctor_ci_review_step_hint` 時還沒改 `TMPDIR`,測試紅了保留現場在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-nfj3qwgh`。它在指定層之外,請編排者處理。

最高等級是 F1 那一條
