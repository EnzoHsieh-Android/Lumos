severity: minor

沒有找到重大問題。三個小問題都在過渡期「認手打材料」的判斷上。我沒有跑任何測試;以下靠讀碼、直接呼叫 `hand_made`、比對雜湊得出。

## F1
severity: minor
blocking: 否

引句:「_DIFF_TOP = re.compile(rb"(?m)^(?:diff --git |--- .*\n\+\+\+ .*\n@@ )")」

依據: repro: 在臨時 repo 做出合併衝突後跑 `git diff > conflict.patch`,解完提交後跑 `git show HEAD > mergeshow.patch`,再分別呼叫 `review_cover.hand_made(檔名, 內容)`
```
conflict.patch False
mergeshow.patch False
plain.patch True     (對照:一般 git diff)
```

**合併差異會被認成看不懂的材料。** 位置是 `scripts/review_cover.py` 的 `_DIFF_TOP` 與 `hand_made`。

- 合併差異的開頭是 `diff --cc f.py`,區塊行是 `@@@ …`。兩個寫法都不符:第一個只認 `diff --git `,第二個要求 `@@` 後面接空白。
- 輸入:用合併提交的 `git show`,或解衝突時的 `git diff` 當手打材料。
- 結果:過渡期內,記帳回 `cover-odd`;已經記過帳的迴圈,問閘與記通過回「材料看不懂,認不出是差異檔」。
- 訊息與事實不符,它是差異檔。[[Systems/審過的內容]] 寫的是「真正手打的舊寫法……過渡期內照放」。
- `t_cover_hand_made_kinds` 的九種寫法沒有這一種。
- 只多擋、不漏放,重凍一份就能走下去,過渡也只有 7 天,所以列小問題。
- 改法:第一個分支加收 `diff --cc `、`diff --combined `。

## F2
severity: minor
blocking: 否

引句:「return not re.search(rb"lumos-f|base=|from=|head=", top)」

依據: repro: `git format-patch -1 --stdout` 產兩份,只差提交標題,再呼叫 `review_cover.hand_made`
```
標題 'fix: read value from config'          → True
標題 'fix: read database=prod from config'  → False
```

**差異前面的說明只要含這幾個子字串就整份被拒。** 比對沒有要求單字邊界。

- `database=` 命中 `base=`,`ahead=` 命中 `head=`。
- 手寫說明如「範圍: base=main head=abc123」也一樣被擋。
- 影響與 F1 相同:過渡期內多擋,不漏放。
- `.md` 那一支另有同類的窄處:第一行不是 `#` 或 `---` 開頭的設計文件(例如直接以一段話開頭)也會被擋。
- 編排者量到 2400 份裡認不得 4 份,所以實際碰到的機會低。

## F3
severity: minor
blocking: 否

引句:「認得出是手打的材料:一份差異檔(前面可以有說明),或 .md 文件。」

依據: file: `scripts/review_cover.py:50`

**工具產的材料有一種損壞形狀仍會被認成手打。** 具體形狀見附錄甲。

- 這跟 S47 的「第一行壞掉……應擋下」有落差。
- 要碰到它,得同時滿足:過渡期內、迴圈在生效日前開始、帳上沒有任何一輪的材料認得出是工具產的。
- 單靠內容很難跟真正手打的差異檔分開。計劃〈審查紀錄〉也記了,更嚴的分辨法會誤擋歷史上的手打材料。
- 我認為可以附理由放行。過渡那段程式拿掉時,這一條一起消失。

## 三題必答

**① 甲、乙有沒有補上**
- 甲:補上了。
  - `_codeloop_pass_no_ledger` 現在兩個資料夾、磁碟與沒取出都問。
  - 舊的 `loop_dirs` 在 `scripts/lumos` 沒有殘留呼叫。
  - `_drift_c4_existing` 仍只取審查報告裡的資料夾,行為不變。
  - 補取模組配不起來時的後備檢查多問了 `replay`,只會更嚴。
- 乙:原本要擋的壞材料擋得住(截斷的第一行、空檔、空字元、認不出的文字)。剩下的是上面 F1 到 F3。
- `odd` 沒有找到被當成別的原因而放行的路。`_chained` 因內容是 None 會跳過,`no_header` 對它回假。
- `cover-odd` 只在生效日後、材料沒有合格第一行時才走到。對舊迴圈,只有認不出的材料會從「過渡期收下」變成拒收。

**② 丙、丁有沒有放鬆別的情況**
- 丙:沒有。環境變數在執行器以外讀不到值,推送前的無效設定提醒涵蓋它。`_codeloop_tier_env_key` 併回原函式,行為相同。
- 丁:讀碼沒有看到缺內容時放行或連遠端的路。
  - `missing` 只在原專案跑,入口的防護還在。
  - 凍結在寫檔前多查一次 `_git_missing_seen()`。
  - 不是部分複製時照舊停下。
  - 記手打材料時先印「先收」、後面又寫不進帳的情形,已登記在 [[Issues/審查材料兩個小問題]]。

**③ 無關改動與斷言**
- 沒看到無關的程式改動。`_ReviewCoverBox.outer` 與 `_CKD_ENV_WHOLE` 加名,是配合主線的環境守衛。
- 守衛名單移掉 `_review_cover_fetch` 是收緊。
- `_GMO_NET_KNOWN` 多一筆 `review_cover.py` 模組層的 `fetch`,是給「git fetch --unshallow」那句修法文字,可接受。
- `t_cover_grace_window` 移掉的推遲斷言,對應行為已經刪除,改由 `t_cover_since_not_settable` 守。
- 窮舉表拆三份,`[a::3]` 配全部 `b`,配對沒有漏。

**戊:接主線**
- `review_cover.py` 與 `evidence_sparse.py` 的 sha256 跟主程式裡兩個指紋相符。
- `governance/drift-acks.jsonl` 對兩個父提交的聯集沒有少任何一行。

## 證據包逐筆
- 誤報: E7c9a017b5433 理由:`_evidence_entries` 裡的 lambda 在同一圈迴圈內就被呼叫完,不會拿到之後的 `top`。
- 誤報: E88c5f2366908 理由:`_review_cover_freeze_cmd` 的 `open` 包在 `with` 裡,各條路都會關檔。
- Efd5da2dd1c6e、Ec13ee3166176:同意不適用,沒有 async 或執行緒。
- E876b46d7022a:外呼有截止時間,同意。表態指的 `scripts/review_cover.py:23` 是 `SPLIT_MIN`,應該是指下一行的 `BUDGET`。
- Eec3e726527a6:讀內容分批且有上限,同意。
- Ef346573f6e5f:索引迴圈的次數是輪次數,保留可以。
- 密鑰放行的 16 筆與那支沒掃到的大檔,我沒有打開查。

## 固定席筆記
- [[Systems/design-loop]]:不影響,處置閘第五步沒被碰到。
- [[Systems/lumos-cli-read]]:不影響,搜尋的狀態濾網沒改。
- [[Systems/loop-convergence-recording]]:不影響,記通過後補收斂記號的條件沒變。
- [[Systems/pitfalls-code-loop]]:分級比對行為不變;高風險通過紀錄那一格在生效日前放行、生效日後照查。
- [[Systems/審查證據補取]]:`entries` 只列名字,不對 `replay` 做補取或瘦身。
- [[Systems/測試執行器]] 與兩篇事故筆記:沒看到受影響之處。

## 角色鏡頭
- be-api-compat:`loop_dirs` 與 `_review_cover_fetch` 都是內部函式,沒有殘留呼叫。自己設 `LUMOS_REVIEW_COVER_SINCE` 不再有作用,是有意的改變,文件已寫。
- be-authz:沒有新增端點,不適用。
