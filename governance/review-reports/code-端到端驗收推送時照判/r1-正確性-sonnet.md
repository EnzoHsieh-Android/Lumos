severity: major

## 審查結果:端到端驗收推送時照判(r1,正確性鏡頭)

主要行為沒有找到錯。我走過的路徑如下:
- **推送前掛鉤**:帶 `--keep-going`,`hook=True` 經過本體的出口和擋下後的第二次出口,兩處都不看雲端變數。
- **雲端流程檔**:不帶旗標,照舊不判。`--strict` 路徑的 `**kw` 有把 `keep_going` 原樣傳下去。
- **`code-loop pass` 的兩道**:`mech_only=True`,本來就不跑端到端。
- **單獨跑 `android-e2e check`**:`hook=False`,行為不變,只改了訊息。

`_in_ci()` 有四個呼叫端,`CI=false` 或 `0` 的行為變化都合理:

| 呼叫端 | 變化 |
|---|---|
| `_py_floor_message` | 不再附「在 CI 裡怎麼裝 3.14」 |
| `_e2e_gate_escape` | 照判 |
| `_note_reread_print` | 會印「掛鉤沒帶 --gate」的提醒 |
| `_note_reread_ledger_found` | 帳的來源記成 `hook` |

問題在測試。

### F1:雲端流程檔用反斜線續行加上 `--keep-going`,守衛測試照樣綠
severity: major
blocking: 是
file: `scripts/lumos_tests/test_e2e_cloud_env.py:199`

引句:「cloud = [ln for ln in text.splitlines() if _ql_re.match(r"\s*python3? scripts/lumos code-loop check .*\$BEFORE", ln)]」

- **原因**:掛鉤那一段先做了 `.replace("\\\n", " ")` 把續行接起來,雲端流程檔和範本這一段沒有接。
- **具體改壞**:把 `.github/workflows/ci.yml` 那一行改成 `… --repo . \`,換行寫 `--keep-going || {`。`ci.yml` 本來就有用反斜線續行的寫法。
- **後果**:雲端開始判端到端驗收,違反「雲端結果不可以變」。條款 S5 明寫「雲端流程檔帶了它時,測試應變紅」,這裡沒紅。給新專案的範本是同一套比對,有同樣的洞(範本我沒有另外改壞實跑)。
- **修法方向**:比對前對 `text` 做同樣的續行接合。

依據: repro: 在複本把 ci.yml 改成上述續行寫法,跑 `python3.14 scripts/test_lumos.py -k t_keep_going_marks_hook`
```
299:          python scripts/lumos code-loop check --strict --diff "$BEFORE..$SHA" --at-sha "$SHA" --branch "$BRANCH" --repo . \
300-            --keep-going || {
4 passed, 0 failed
```

### F2:「帳寫不進去時不說已記帳」沒有測試
severity: minor
blocking: 否
file: `scripts/lumos:121163`

引句:「print(f"  提醒:{title}在雲端裡不判(CI 或 GITHUB_ACTIONS 有設),這次沒判、{_skip_env_note(rep.get('ledger'), '已記帳')};"」

- **現況**:程式本身是對的。
- **具體改壞**:把 `{_skip_env_note(...)}` 換成寫死的「已記帳」,測試照綠。
- **影響**:計劃範圍第 4 點宣稱的「記帳寫不進去時不說已記帳」沒有東西守。S1 到 S5 沒有把它列成條款,所以判 minor。

依據: repro: 做上述替換後跑 `python3.14 scripts/test_lumos.py -k t_android_e2e_gate_ci_escape`
```
3 passed, 0 failed
```

### F3:iOS 筆記還在引用已經改掉的舊訊息
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Systems/ios-e2e-acceptance.md:26`

引句:「return _e2e_gate_out("ci", "在雲端裡不判(CI 或 GITHUB_ACTIONS 有設);推送時會照判")」

那篇的 PITFALL 寫「判定回『只在本機推送時判』就結束」,這句訊息這次已經換掉。教訓本身仍成立,因為直接呼叫判定函式預設是 `hook=False`。只需要改引用的字。

依據: file: `docs/lumos-toolchain-knowledge/Systems/ios-e2e-acceptance.md:26`

### 固定席筆記逐條
| 節點 | 判定 |
|---|---|
| `bound-tests-gate`(合約) | 不影響。合約測試的判定沒動,只多傳了一個 `hook` 給前面的端到端那道。 |
| `pitfalls-code-loop`(RISK) | 不影響。分級與留痕判定沒動。 |
| `lumos-cli-read`(search 合約) | 不影響。沒有碰搜尋。 |
| `guard-kill`(兩條合約) | 不影響。沒有碰 kill 的回傳碼或 JSON 輸出。 |
| `lumos-cli-lifecycle`(re-inject 合約) | 不影響。沒有碰注入區段。 |
| `測試假綠形態`(合約) | 沒有違反。F1 屬於「改壞了照綠」,但不是這條「還原翻紅釘要配前置斷言」的情形。 |
| `測試執行器`、`code-loop守衛main-direct盲區` | 不影響。新分檔照慣例命名,主線推送的判定沒動。 |

只列名未展開的節點我沒有逐篇讀。

### 其他核對
- **lint 那一筆**(`test_e2e_cloud_env.py:87` 的 `fr/json-shape-unchecked`):誤報。它讀的是被測程式自己寫的帳,形狀不對時 `.get` 會丟例外,測試會明確失敗。
- **筆記與程式**:S39、S57、S8 改寫、決策 d3 和新計劃的 S1 到 S5,跟程式行為對得上。`skills` 與 `scripts/templates` 裡沒搜到還在講舊行為的文字。
- **角色卡**:這次沒附,略過。
- **實跑範圍**:跑了 `t_keep_going_marks_hook`、`t_android_e2e_gate_ci_escape`、`t_e2e_cloud_env_real_push`(3 通過)。前兩支是在改壞的狀態下跑的。其餘新測試沒有另外跑。
- **清理**:我自己的臨時目錄 `/tmp/lumos-seat-work/code-端到端驗收推送時照判/正確性-sonnet` 已刪。

最高等級是 F1 那一條(1 筆 blocking)
