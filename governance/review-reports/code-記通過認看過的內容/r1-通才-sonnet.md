severity: major

三條發現:一條當掉(major,但觸發範圍窄),兩條小問題。

## F1
severity: major
blocking: 是
引句:「stem = f"r{len(rows) + 1}" if tier == "light" else rec["round"] if re.fullmatch(r"[\w.-]{1,40}", str(rec.get("round"))) else "rN"」
依據: repro: `python3.14 <複本>/scripts/lumos canary record none --loop code-x --auditor b --severity clean --findings 0 --report r.md --spec m.patch --reviewed <m.patch 的 sha256>`
```
  File ".../repo/scripts/lumos", line 102510, in _review_cover_refreeze
    stem = f"r{len(rows) + 1}" if tier == "light" else rec["round"] if re.fullmatch(r"[\w.-]{1,40}", str(rec.get("round"))) else "rN"
                                                       ~~~^^^^^^^^^
KeyError: 'round'
```

**失敗情境**(`scripts/lumos:102510`,函式 `_review_cover_refreeze`)
- 這筆沒帶 `--round` 時,`str(rec.get("round"))` 得到字串 `"None"`,它符合那條正規式,接著 `rec["round"]` 就丟 `KeyError`。
- 會走到的迴圈:帳上每筆都不帶輪次、分級不是 light 的舊代碼審迴圈。輪次格式規則仍然放行這種迴圈。
- 兩條路都當掉:沒帶 `--spec`,或 `--spec` 是手打的差異檔。
- 第二條路在過渡期內本來應該「先收、提醒改用新指令」。但 102495 行先算凍結指令,之後才問過渡,所以照樣當掉,帳寫不進去。
- 範圍:本 repo 帳上這類非 light 迴圈有 9 個,最近一個停在 2026-10-06。新開的迴圈第一筆就被要求帶 `--round`,走不到。消費專案若有進行中的舊迴圈會撞到。

**重現步驟**
1. 開一個臨時 git 專案,有 `main` 與一條功能分支,`docs/` 底下有知識庫。
2. 在 `docs/.canary-log.jsonl` 放一行 `{"ts":"2026-12-01T00:00:00+08:00","kind":"none","loop":"code-x","auditor":"a","severity":"clean","findings":0}`。
3. `r.md` 第一行寫 `severity: clean`,`m.patch` 隨便寫一行。
4. 設 `LUMOS_REVIEW_COVER_SINCE=2026-12-26` 後跑上面那句。不帶 `--spec` 也得到同一個 traceback,帳仍是 1 筆。

**修法方向**:改成先取 `rid = rec.get("round")`,有值且符合格式才用。補一支「舊的無輪次迴圈、過渡期內、手打材料」的測試。

## F2
severity: minor
blocking: 否
引句:「return cmd + (f" --base {res.start}" if res.start else "")」
依據: file: `scripts/review_cover.py:612`

**失敗情境**
- `freeze_cmd` 只在 `state == "unseen"` 時帶 `--from`。狀態是 `seen` 時印出不帶參數的整份凍結指令。我直接呼叫過,輸出是 `lumos code-loop freeze --out X`。
- `seen` 加上「要複看」是走得到的:最後一輪的重大問題只修了筆記(判定略過筆記),或還沒改任何東西就跑 `loop next` 或 `code-loop pass`。
- 這時 `loop next` 上一行說「材料凍上次看過之後的全部改動」,下一行印的指令卻會凍整條分支。照抄的人會讓複看席重看整份;若修的是筆記,也沒指出要從上次看過的版本接。
- 這條是讀程式推出來的,整條命令列流程我沒有實跑。

## F3
severity: minor
blocking: 否
引句:「rnd = "" if fr["light"] else f" --round r{fr['rounds'] + 1}"」
依據: file: `scripts/lumos:26016`

**失敗情境**
- 同樣是帳上全無輪次的舊非 light 迴圈,而且最後一輪的材料讀不到。
- `_review_cover_next_step` 印的記帳範本帶 `--round rN`。照抄會被 `_round_format_write_block` 以「有的帶輪次、有的不帶」擋下,等於印了一條走不通的出口。
- 這條未實跑,跟 F1 同一族,建議一起處理。

## 證據包逐筆
- 誤報: Eb209a73e24f0 理由:`_review_cover_freeze_cmd` 的 `open` 包在 `with` 裡,只讀 4096 位元組,例外路徑也會關檔。
- 誤報: Efd5da2dd1c6e, Ec13ee3166176 理由:全部是同步的命令列程式,沒有 asyncio 或執行緒,併發類本案判範圍外。
- E876b46d7022a(外呼):判定路徑的 git 呼叫有單次 60 秒上限與整體 180 秒截止,逾時會轉成「判不出」,沒有發現問題。
- Ef346573f6e5f(熱路徑):往前找輪次的索引迴圈在輪數很小時沒有實際成本。`loop next` 會重新產生每一輪材料,有快取與截止時間,不另報。
- Eec3e726527a6(記憶體):內容型別判讀有分批上限。整份差異本身沒有大小上限,超大的產生檔會整份進記憶體;單人命令列工具,不另報。

## 固定席筆記
以下是照 diff 行為判的;我沒有逐篇打開這些節點的正文,也沒有讀到帶「⚠帶殘留」徽章的合約行或「新增的殘留」段。
- `lumos-cli-read`(search 排除 superseded):diff 沒動 search 路徑,不影響。
- `design-loop`(處置閘條款綁定合約):第五步沒動。改到的是資安席取檔來源與收斂記號;設計審不是 `code-` 迴圈,判定不介入,不影響。
- `測試假綠形態`(還原翻紅要配前置斷言):測試我只抽看,沒有逐支核對,這條沒驗。
- `loop-convergence-recording`、`pitfalls-code-loop`:收斂記號與記通過、推送檢查是刻意改的行為,除 F1 到 F3 外沒看到破壞。
- `canary-record未落盤事件`:F1 是記帳時當掉、帳沒寫進去,但有 traceback,不是安靜漏寫。
- `vendored測試套件在消費端假紅` 與其餘節點:`review_cover.py` 已加進自裝檔清單、兩支 git 掛鉤的白名單與 CI 語法守衛,沒看到遺漏。

## 驗過與沒驗
- `review_cover.py` 全文讀完;`scripts/lumos` 的改動大致逐段讀過。
- `_REVIEW_COVER_DIGEST` 與 `review_cover.py` 的實際指紋相符。
- 只跑了 `-k t_cover_record_needs_spec`,結果 12 passed。它沒涵蓋 F1 的無輪次情形。
- 測試檔、手冊與筆記只挑著看,沒跑整套測試。
- 我自己的臨時目錄已刪掉。

最高嚴重度:major
