severity: minor

四件事裡有三件我實跑過,修補都成立。只有近名提醒漏了換位打錯,這條是 minor。

### C1 設定鍵相鄰兩字打反時,近名提醒不出聲
severity: minor
blocking: 否
歸因:有證據的原有漏查(`_levenshtein_le1` 在這輪修補前就沒算換位,這輪只改了開頭比對的方向)
引句:「for g in the lumos source: short, long_ = (a, b) if la < lb else (b, a)」

上面這句不是從差異逐字複製的,收貨端比對會落空。差異裡沒有改到 `_levenshtein_le1`,所以它不在修補差異。逐字可比的是 `near_to` 那一行:
引句:「near_to = lambda k, want, both: (flat(k) == flat(want) or _levenshtein_le1(flat(k), flat(want))」

近名判準只認「只差一個字」,把相鄰兩字打反算成兩個差異。換位是最常見的打字錯,而且 git 自己的 `levenshtein.c` 把換位當一個編輯(`w` 參數)。我在修後版本上實跑 `_ss_cfg_hint`:

| 輸入 | 結果 |
|---|---|
| `{"secert_scan":{"gate":"block"}}` | 回 `None`,整道閘靜默變成沒開 |
| `{"secret_scan":{"gate":"block","budegt_sec":5}}` | 回 `None`,預算設定靜默不生效 |
| `{"secret_scan":{"gtae":"block"}}` | 有「沒有 gate」的提醒,但沒有「是不是要寫 gate」的指向 |

- 兩版查證:`_levenshtein_le1` 在修前修後是同一支函式,結果一樣。
- 來源:https://github.com/git/git/blob/master/levenshtein.c
- 這道提醒本來就只提醒、不擋,所以留 minor。
- 檔案:`scripts/lumos:12848`(`_levenshtein_le1`)、`scripts/lumos`(`_ss_cfg_hint` 的 `near_to`)。

### 已驗主張

**① 補掃窗口 256 行**
- 我在臨時 repo 造了每行 64 字的假私鑰,只改一行,拿 `--diff 舊..新 --push-remote origin --pushed-ref refs/heads/main` 跑,結果如下。

| 鑰匙行數 | 改動位置 | 結果 |
|---|---|---|
| 200 | 最後一行 | 命中 |
| 250 | 最後一行 | 命中 |
| 300 | 第 150 行 | 命中 |
| 300 | 最後一行 | 漏掉 |

- 漏掉的那種超過 256 行,是計劃已寫明的限制。
- 照 RFC 7468 與 RFC 4880 每行 64 字估算,8192 位元 RSA 約 100 行,4096 位元主鑰加副鑰的 PGP 約 215 行。這是我的推算,沒有真生成鑰匙,也沒有逐字查 RFC。
- JSON 裡用 `\n` 連成一行的私鑰是單行,提交模式就掃得到,不靠窗口。
- 因為講不出實際會漏的常見金鑰,這件不報。

**② 不信本機追蹤分支(修前 `5370dbc`、修後 `fd9ac4b` 各跑一次)**
- 場景:遠端把分支改寫掉清除秘密提交,本機追蹤分支還指著那筆。
- 修前:畫面說乾淨(「排除了 2 筆 origin 已有的」),秘密漏過。
- 修後:擋下,命中 `s.txt` 的 `[github-pat]`,訊息講「遠端這條分支現在的位置跟本機記的不一樣;先 git fetch 再推」。
- 一般增量(追蹤分支等於舊值)修後仍然判為信,結果乾淨,沒有誤擋。
- 「其他分支的過期追蹤分支」這個偏差,計劃〈遠端追蹤資料過期時偏差是雙向的〉那一段已明寫,不重報。

**③ 開子程序與逾時收尾**
- 我只讀碼,沒有實跑逾時或 Ctrl-C 路徑。
- 讀碼結論:`_kill_proc_group` 在 `proc.wait` 之前呼叫,pid 不會被重用;`start_new_session` 加 `os.killpg` 的用法也對。
- 計時器先 `cancel` 再 `join`,之後才 `_lint_wait`;例外路徑傳 0 秒,會收整個程序群組。
- 我沒找到會做錯事的輸入。

**④ 近名判準**
- 開頭比對在頂層只認使用者的鍵比較長,段內認兩個方向。
- `secrets` 不誤報,`secret_scanning`、`secretscan`、`budget`、`budget-seconds` 都有提醒,行為符合修補說明。
- 缺口只有 C1 那一條。

### 回答三問
1. **原問題的修復效果**:②的修復有行為證據,見上面的修前修後對照。①是把窗口從 64 行加到 256 行,實測在 250 行內命中。
2. **修補處的正常、錯誤與相鄰呼叫路徑**:追蹤分支等於舊值的正常路徑仍然信、仍然乾淨。新分支首推(舊值全零)沒有跑,我只讀了 `_ss_remote_trust` 的程式,那條路徑沒動。
3. **新發現的同一案例修前修後**:C1 兩版結果相同。

### 未驗範圍
- 沒有實跑 ③ 的逾時與中斷路徑。
- 沒有跑 `lumos pitfalls --diff` 那一份 claims。
- 沒有看固定席節點。
- 沒有逐條判「這次新增的殘留」,因為派工詞寫明它算不出來。
- 沒有真生成 8192 位元 RSA 或 PGP 金鑰。
- 臨時目錄 `/tmp/lumos-seat-work/code-秘密掃描與套件弱點接進推送前/世界-sonnet` 已刪。

severity: minor
(最高等級:minor,只有 C1 一條)
