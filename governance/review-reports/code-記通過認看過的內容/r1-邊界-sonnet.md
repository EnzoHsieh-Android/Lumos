severity: minor

審的是第 2 包(`scripts/lumos` 後半與幾支測試改動)。沒找到會把沒人看過的改動放行的主路徑洞,有 6 條小問題。

重現用 `scripts/lumos_tests/test_review_cover.py` 的 `_Cov` 小專案,在我自己的複本裡跑,審過內容的生效日用環境變數設成昨天。腳本已隨我的臨時目錄刪掉,下面列的是呼叫內容與輸出。

## F1
severity: minor
blocking: 否

`scripts/lumos:102510`(`_review_cover_refreeze`),呼叫端在 `scripts/lumos:102495` 與沒帶 `--spec` 的分支。

引句:「stem = f"r{len(rows) + 1}" if tier == "light" else rec["round"] if re.fullmatch(r"[\w.-]{1,40}", str(rec.get("round"))) else "rN"」

依據: repro: `lumos canary record none --loop code-old --auditor s2 --severity clean --findings 0 --report rep.md --orchestrator codex --spec hand.patch --reviewed <sha>`(帳上先有一列沒帶 `round`、沒帶 `tier`、ts 在生效日前的舊列)
```
RAISED KeyError 'round'
```

- **原因**:沒帶 `--round` 時,`str(None)` 是 `"None"`,正規式比中,接著取 `rec["round"]` 就丟 `KeyError`。
- **影響**:`freeze = ...` 在過渡判斷之前就算。沒輪次的舊迴圈在過渡期內用手打材料記帳,本來該「收下並提醒」,實際是整支指令炸掉。不帶 `--spec` 時也一樣炸,看不到三段式訊息。
- **範圍**:新迴圈走不到,第一筆就被輪次規則要求帶 `--round`。只有很舊、還沒輪次的代碼審迴圈會中,所以列 minor。
- **修法方向**:用 `str(rec.get("round") or "")`。

## F2
severity: minor
blocking: 否

`scripts/lumos:102286`(`_review_cover_freeze_cmd`)

引句:「照抄就走得通的凍結指令:檔名已經被別的內容占了就往後編號;那個檔就是照這句凍出來的,就印同一個名字。」

依據: repro: 記通過被擋後,把印出的 `lumos code-loop freeze …` 原樣在專案子資料夾 `guide/` 執行
```
from subdir: 2 code-loop freeze:governance/review-reports/code-x/r2-snapshot.patch 要在這個 repo(執行這道指令的那個)的 governance/review-reports/ 底下,…
```

- **原因**:印出的指令是相對路徑,又不帶 `--repo`,而 `--out` 照執行所在資料夾解讀。同一段印的 `loop next` 與 `loop replay` 都帶 `--repo`。
- **另一種情境(讀碼推得,未重現)**:用 `code-loop pass --repo <別的工作樹>` 時,在原目錄照抄會凍到目前目錄那棵樹的 HEAD。後面的判定會列出差異而擋下,不會放行,但那一輪白派。
- **修法方向**:補上 `--repo`,跟鄰居一致。

## F3
severity: minor
blocking: 否

`scripts/lumos:102185`(`_review_cover_seat`)

引句:「aside = [n for n, counts in seats.items() if not counts]」

依據: rule:Projects/記通過認看過的內容_計劃

依據: repro: `_review_cover_seat(名, False)`,再用席名 `arch-sonnet` 單獨記一輪後跑 `code-loop pass`
```
架構對齊-sonnet None
arch-sonnet review
架構-codex review
外家-codex review
0 ✅ code-loop passed:審查通過,已留痕
```

- **跟計劃不一致**:計劃〈用詞〉寫不算人數的席(架構對齊、資安、外家這些)「用 `_auditor_matches_slot` 認出來」。實作只有資安走那支,其他是拿名冊全名做前綴比對。
- **影響**:`arch-…`、`架構-…`、`外家-…` 會被當成算人數的席,只派它就算「看完整」。
- **範圍**:這幾種名字審查帳上都出現過,但是少數舊寫法;現行的 `架構對齊-<模型>` 認得出來。

## F4
severity: minor
blocking: 否

`scripts/lumos:102091`(`cmd_code_loop_freeze`)

引句:「given = not seen and base not in (None, "root") and not tree.bases(head, host.mainlines(tree.deadline))」

依據: repro: 讓第二次查主線丟 `Stop("timeout")`,再呼叫 `cmd_code_loop_freeze(..., base=<main>)`
```
RAISED Stop ('timeout', 'git remote') file written: True
```

- **原因**:這一行在 `try/except mod.Stop` 之外,又排在材料已經寫出去之後。
- **影響**:帶 `--base` 時遇到逾時或 git 暫時失敗,會丟堆疊、離開碼不是 0 或 2,但材料檔留在磁碟上。跟函式說明的「2 擋下(不留半份檔)」不符。
- **範圍**:只有逾時等少見情況,且是用注入故障重現的。

## F5
severity: minor
blocking: 否

`scripts/lumos:102148`(`_review_cover_notes`)

引句:「f"    git show {head}:{_sh_quote(wide[0])} | iconv -f UTF-16 -t UTF-8"]」

依據: repro: `iconv -f UTF-16 -t UTF-8 u32be | xxd`(帶 BOM 的 UTF-32BE,內容 `hello 中文`)
```
00000000: 0000 6800 6500 6c00 6c00 6f00 2000 e4b8  ..h.e.l.l.o. ...
```

- 訊息自己寫「UTF-16 或 UTF-32」,指令卻一律用 `-f UTF-16`。UTF-32 檔照抄進派工詞,席拿到的是夾著空字元的內容,離開碼還是 0。
- UTF-32 原始碼極少見。

## F6
severity: minor
blocking: 否

`scripts/lumos:49306`(這行在第 1 包,我做相鄰查證時看到,因為是壞引用所以照報)

引句:「由 t_code_loop_freeze_cmd_single_source 對照」

依據: file: `scripts/lumos:49306`

- repo 裡沒有這支測試。實際對照手冊與常數的是第 2 包改寫的 `t_code_loop_freeze_cmd_excludes_evidence_dir`。

## 證據包逐筆
誤報: Eb209a73e24f0 理由:`scripts/lumos:102278` 的 `open` 在 `with` 裡,各條路徑都會關檔。

誤報: Efd5da2dd1c6e, Ec13ee3166176 理由:本包沒有 async、執行緒或並行路徑。

- **E876b46d7022a(對外呼叫)**:本包的 git 呼叫大多有截止時間與單次上限;沒接住的例外見 F4。
- **Ef346573f6e5f(熱路徑)**:表態指的索引迴圈在 `review_cover.py`,本包沒看到另外的熱路徑問題。
- **Eec3e726527a6(記憶體)**:非程式二進位檔有 1 MiB 上限。整份文字差異仍是全部放進記憶體,沒有上限;我沒做大檔量測,不列發現。

## 固定席節點
只對照了派工尾端列出的名單與合約摘要,沒有逐篇打開全文。

| 節點 | 就本包的判斷 |
|---|---|
| `lumos-cli-read`(search 排除合約) | 不影響,本包沒動搜尋與排序。 |
| `design-loop`(處置閘第五步合約) | 不影響第五步的條款檢查;本包只動決定函式接線與補收斂記號,記號先查重再寫。 |
| `測試假綠形態` | S13 測試改寫後仍是真跑凍結指令、看產出的檔案清單,跑過 7 過 0 敗。 |
| `pitfalls-code-loop` | 高風險推送檢查多看一格,同版、只動簿記、合併側三條路都有接到;沒看到放寬。 |
| `loop-convergence-recording` | `_review_cover_after_pass` 與人裁放行路徑不會重複寫收斂記號。 |
| `canary-record未落盤事件` | 牽連檔只是 C# 慣例測試改一句釘住的字串,不影響落盤。 |
| `vendored測試套件在消費端假紅` | 牽連檔 `pre-commit` 不在本包;本包的自裝清單測試有同步加 `review_cover.py`。 |
| 其餘超出上限只列名的節點 | 沒有逐篇對照。 |

## 測試與清理
- 只單支跑了 `t_code_loop_freeze_cmd_excludes_evidence_dir`(7 過)與 `t_codeloop_pass_writes_loop_and_anchor_tier`(8 過,耗時 67.7 秒,餘裕提示 3 倍)。
- 我自己那一層臨時目錄已刪。
- 重現腳本建的小專案落在系統 TMPDIR(`gctl-cover-*`),我沒有刪,因為超出准刪範圍,也分不出哪些是別席的。

最高嚴重度:minor
