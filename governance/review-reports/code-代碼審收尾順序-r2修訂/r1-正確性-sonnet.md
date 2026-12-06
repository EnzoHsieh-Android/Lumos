severity: minor

### F1 仲裁拆兩筆寫入,第二筆失敗時第一筆已落帳,錯誤訊息卻說「盲判沒寫」
severity: minor
blocking: 否 — 重跑能救回,留下的那筆是合法的票,只是訊息說謊
引句:「for judg in _kt_bj_split_by_first(entries, role, cells):」
file: `scripts/lumos:81024`(迴圈)與同函式 `return 2` 前那行 `print(f"擋下:{why}——盲判沒寫(CI 只讀得到治理帳)")`

具體失敗場景:
- 輸入是一份仲裁結果檔,同時含「配自己第一盲判」的格 D-2 和「配後備第一盲判」的格 D-1,而 D-1 的 `reason` 帶孤立代理字元 `"\ud800"`。
- `_kt_bj_validate` 只檢查 reason 是非空字串且不超長,孤立代理字元會通過。
- `_kt_bj_split_by_first` 把它拆成 `[own(D-2), fb(D-1)]`。
- own 那筆 `_codeloop_gov_append` 寫成功,fb 那筆在 `open(...).write` 丟 `UnicodeEncodeError`,回 `(False, "治理帳寫不進去(UnicodeEncodeError)")`。
- 迴圈 `return 2`,輸出「盲判沒寫」。治理帳其實已多一筆 D-2 的仲裁,而且帳只追加、撤不掉。
- 改動前整份是單一事件,失敗就是全沒寫;現在失敗會寫一半。

重現(in-proc,資料夾 `pw/docs` 已清掉):
```
js=m._kt_bj_split_by_first(entries,"arbiter",cells); len(js)=2
append(js[0]) -> True ; append(js[1]) -> False 治理帳寫不進去(UnicodeEncodeError)
.governance-log.jsonl 內容: ...{"D-2": {... "reason": "ok"}}...   (D-2 已落帳)
```

救回:改掉壞字串後重跑同一份檔就能補上。D-2 會被當成「已有紀錄」而不算 skipped 以外的新增,以第一筆為準,只多一筆重複列。所以不會卡死,只是訊息教人當成沒寫。

### 攻擊者試法(鏡頭 4 ①)

完整走過,逃不掉。

| 試法 | 怎麼造、結果 |
|---|---|
| 沒有遠端的 repo,只有 main,不帶 `--diff` 跑 `code-loop check` | 放行,tier=unknown,印原因句。這是使用者裁定的出口。 |
| 同一個 repo 帶 `--diff <空樹>..HEAD` | 走 else 分支,照判。 |
| 加遠端 `a b` | git 拒絕,名字不合法。 |
| 加遠端 `中文` | 有遠端,不放行,照舊從空樹算(輸出 tier=standard)。 |
| 加遠端 `-x`(`git remote add -- -x /tmp/z` 成功) | `git remote` 有列出,不放行。我一開始以為是孤兒分支沒放行,其實是這個遠端害的,移掉後孤兒分支放行,tier=unknown。 |
| `.git/config` 寫壞(附加 `[broken`) | 在更早的 `_codeloop_git_head` 就停:「問不到目前的 git 版本號」rc2。`_codeloop_no_remote` 本身失敗當有遠端的方向,由 mock 的測試③證明。 |
| 分離 HEAD | 走 `_codeloop_default_base`,「merge-base == HEAD」。 |
| 孤兒分支且沒有遠端 | 放行(跟計劃一致)。 |
| 有 origin(空 bare)的 main | 照舊從空樹算、照判。 |
| 刪遠端再推 | 見下面的呼叫鏈。 |

**推送閘完全不走這個出口,呼叫鏈如下:**
- `_codeloop_default_range` 只有兩個呼叫端:`_codeloop_guard_verdict` 在 `if diff_range is None:` 分支內(`scripts/lumos:88379`),和 `_kt_bj_segments` 在 `if not diff_range:` 內。
- 推送前掛鉤 `scripts/hooks/pre-push:666` 一律帶 `--diff "$_brange"`,所以 `diff_range` 永遠不是 None。掛鉤問 `lumos push-range`(`_push_range_start`),push-range 失敗時退回 `pp_range_for`,兩條都有範圍字串。`_brange` 即使是空字串,`diff_range=""` 也不是 None,走 else。
- CI `.github/workflows/ci.yml:322` 帶 `--diff "$BEFORE..$SHA"`。標籤推送走 `--security-only`,另一支函式。
- 所以決定放行與否的那一行是 `if diff_range is None:`。只有人手跑、不帶範圍的本機 check、pass 的兩道、盲判樣板、盲判寫入和 situation-rule 才會到出口。
- 刪遠端再推:本機 check 會變放行,但推送時掛鉤仍帶 `--diff` 照判(含 `git push <URL>` 沒有具名遠端的形狀)。

## 鏡頭 4 三點結論

**② 常數與手冊同步:**
- `_FINISH_ORDER_BACK` 與 SKILL.md 第 28 行、06 子檔第 71 行,正規化圈號後一字相同。我逐字比過,包含 `\u2013` 對 `–`。
- 在臨時複本把 SKILL 的「回第 2 步往下走」改成「回第 3 步往下走」,`t_finish_order_back_to_reread` 紅(2 條失敗)。
- 沒有遺留的舊句:全 repo 搜尋,舊句只剩在計劃與 Issue 的敘述裡。
- 守衛只比對「全文出現在檔案某處」,不看是否在〈收尾順序〉節內。這是覆蓋精度,沒有具體壞法,不列 finding。

**③ 逐格合併與 first_branch 配對:**
- 讀程式路徑加既有測試 S26、S29 的案例,涵蓋下面幾種情況,都正確:
  - 合主線:fallback 有第一盲判、target 沒有,取 fallback 的格。
  - 拿掉 `carried_from`:`paired.get(fallback)` 變空,配後備的仲裁不用。
  - 來源分支自己後來補票:target 的 `fb_arb` 優先於 fallback 自己的仲裁。
  - 後備等於目標:整個走 `return cells`。
  - 空字串 `carried_from`:`_kt_bj_carried_from` 回 None。
  - fallback 自己帶 `carried_from`:它的 paired 被 `_fb_paired` 丟掉,只跟一層。
- 舊版 lumos 讀新帳:帶 `first_branch` 的事件被舊的 `_kt_bj_vote_ok` 整筆跳過,結果是多要一次仲裁,方向是多擋,不會漏放。
- 舊帳沒有 `first_branch`,新程式讀它,配自己的第一盲判,照舊。
- 有一個不影響放行的小副作用:`_gov_situation_collect` 在 `scripts/lumos:18575` 用 `_kt_bj_fold` 跨分支折。帶 `first_branch` 的仲裁可能先於 fallback 自己的仲裁佔格,只影響 `gov --stats` 的終局統計,不列 finding。
- 我背景跑的 `-k t_blind_judge` 在 120 秒超時後移到背景,到收工時還沒有結果,所以這些測試我沒有親眼看到全綠。

**① 的其他連帶:** pass 在沒有遠端時走放行,安全證據與 Android E2E 兩道在 `diff_range is None` 之前已先跑,沒被跳過。合約測試與 tier 判定被跳過,這是出口本身的設計,不是 bug。

## 固定席逐條判定

- `Systems/pitfalls-code-loop`、`Systems/loop-convergence-recording`:出口與常數同步都在家檔裡改,tier 判定在出口前提早回傳,沒破壞原本的 fail-open 語意,不影響。
- `Systems/bound-tests-gate` ★INVARIANT★:合約說「diff 算不出等情形不擋但寫 `gate=bound-tests` 帳」。新出口在 `if diff_range is None:` 內提早回傳,不會走到合約測試那段,所以沒有 bound-tests 帳,改記 `code-loop fail-open`。更早的「算不出 merge-base」提早回傳也是這樣,所以沒有新增破壞。合約的主體(測試紅就擋)只在判得了範圍時成立,不受影響。
- `Systems/guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop`:diff 沒碰這些檔或函式,不影響。
- 「還原翻紅釘須配前置斷言」:新測試 S21 有前置(孤兒分支與 main 沒有共同祖先),S22 有假 git 的前置(`git remote` 回 1),符合。
- 這次沒動 `governance/residual-index.json`,新增殘留沒有。

總結:max severity minor,blocking 條數 0。
