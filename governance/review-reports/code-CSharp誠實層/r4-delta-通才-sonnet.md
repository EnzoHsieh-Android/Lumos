severity: minor

我只找到一條 minor,沒有 major 或 blocker。

1. 沒給 deadline 時 `timeout` 參數整個被忽略,簽名與註解沒有反映
severity: minor
blocking: 否
引句:「有截止時間才給上限:取 timeout 與剩餘預算的較小者,沒時間就不跑(同 _lens_git_dl);沒給時照舊吃 _lens_git 的預設(代碼審 r4)」
佐證:
- `scripts/lumos:74173` 的簽名仍是 `timeout=10`,函式本文沒有說明「只有帶 deadline 才生效」。
- 全 repo 沒有任何呼叫端傳 `timeout`:`scripts/lumos:37661`、`68050`、`68051`、`74245`、`74246` 都只傳 `strict` 或 `deadline`,測試端 `scripts/test_lumos.py:161389` 與 `161390` 也一樣。
- `scripts/lumos:73079` 的 `_git_timeout(deadline, cap=20)` 在 deadline 為 None 時回 cap。
具體失敗場景:日後有人寫 `_json_at_ref(root, ref, p, timeout=3)` 且不給 deadline,以為上限是 3 秒,實際是 `_lens_git` 的 20 秒。目前沒有呼叫端中招,只是函式簽名會誤導,不影響現有行為。
歸因:未判定。這是 r4 修補為了還原 20 秒預設而留下的介面語意,沒有證據顯示是修復回歸。

已驗主張與證據:
- **修補符合宣稱**:沒給 deadline 的呼叫端(`scripts/lumos:74245`、`74246`)回到 `_lens_git` 的預設 20 秒,也就是 r3 之前的行為。有 deadline 的呼叫端(`37661`、`68050`、`68051`)取 `min(10, 剩餘秒數)`,跟修前一樣。剩餘秒數小於等於 0 時回 None、不跑 git,保留了。
- **新測試會對修前寫法翻紅**:修前一律傳 `timeout=10`,所以 `kws[0]` 是 10,不是 "預設"。新測試的 `kws[0] == "預設"` 因此會紅。
- **新測試只釘上限,沒釘剩餘秒數**:它用 `deadline=+60`,超過 10 秒的 cap,所以 `kws[1] <= 10` 只驗證 cap。「剩餘秒數取小」與「已過期就不跑」由既有斷言間接守住。
- **突變驗證**:我在 `/tmp` 副本把 `if kw["timeout"] <= 0: return None` 改成 `if False:`,跑 `-k honest_unseen` 後結果是 40 過、1 紅。紅的是 `t_honest_unseen_prep_deadline_and_trusted_skip`,斷言為「預算用完就不再叫讀工具副本的 git」。所以「已過期不跑」這個守衛被間接測到。新測試本身不覆蓋它,但整體沒漏。
- **文件與程式一致**:計劃筆記依據表、預期值表那一列(沒給 deadline 時用 20 秒、有給時取較小者)和審計紀錄 r4 那行,都與修後程式相符。「9 條、blocking 0」這些數字沒有逐一核對。

未驗範圍:沒有跑不帶 `-k` 的全套;沒有讀 `governance/review-reports/code-CSharp誠實層/` 底下的其他檔;其他函式與 dde9adb97 的差異沒有比對。

暫存已清:我自己的目錄 `/tmp/lumos-seat-work/code-CSharp誠實層/通才d-sonnet` 與測試留下的 `gctl-run-qqc0vjks` 都已刪除。

總結:最高 minor,共 1 條,blocking 0 條
