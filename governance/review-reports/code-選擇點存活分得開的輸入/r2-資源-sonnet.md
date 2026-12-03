severity: minor

## R1 修補後 `_apply` 與計劃的說明沒跟上「嫌疑太多」改成獨立原因
severity: minor
blocking: 否
file: `scripts/lumos:30499`(固定版本 d9f43b1f2)的 `_apply` 說明文字,以及 `docs/lumos-toolchain-knowledge/Projects/選擇點存活分得開的輸入_計劃.md:115`。

失敗場景:這輪修補把「嫌疑超過上限」從「觀測式編不過」(套不上類)改成「嫌疑太多」(時間與環境類)。照 `_apply` 說明或計劃第 115 行讀,會得到三個錯的結論:

- 超過上限會被記成「觀測式編不過」。
- 「時間與環境」類只有五個原因。
- 嫌疑太多會被算進 RETIRE-IF 的分母。

實際行為是 `_CHOICE_INFECT_WHY` 把「嫌疑太多」歸「時間與環境」,不進分母。計劃第 57 行與 `_solo` 說明已更新,同一份計劃裡前後不一致。

重現:`grep -n '嫌疑超過' /tmp/lumos-d9.py` 命中第 30499 行。計劃第 115 行的清單是「時間不夠、呼叫次數上限、HEAD 已變、平台組沒進準備、修改時間沒錯開」,沒有「嫌疑太多」。

建議改法:兩處都改成「超過上限整組記嫌疑太多」,第 115 行清單補上「嫌疑太多」。

引句:「還紅、錯誤對不回、輸出被截斷、或嫌疑超過 _CHOICE_COMPILE_SOLO_MAX 時整組記觀測式編不過。→ 留在樹上的定位集合。」

歸因:有證據的修復回歸(說明文字與歸類不一致是這輪修補造成的,修前兩處一致)。
兩版查證:`grep -n 嫌疑超過` 修前版(966aaaf7)與修後版(d9f43b1f2)的 `scripts/lumos`,修前說明與歸類一致,修後說明沒改而歸類改了。

## 對照紀錄(資源鏡頭三問與正向主張)

所有實驗用 `importlib` 載入 `git show` 抽出的兩版 `scripts/lumos`。修前是 966aaaf7,修後是 d9f43b1f2(含 58c8de777)。兩次實驗都沒動 repo,只用臨時目錄,已用派工詞那一行刪掉。

**主張 1:時窗不夠時,樹與檔照樣還原,而且每個單位都有記原因**

- claim:`_apply` 在 `apply_compile` 回 None 時,會把所有單位記「時間不夠」。
- input:替身 `comp.apply_compile` 回 `(None, {}, [])`,兩個單位 a、b。
- expected:兩個單位都回報 unobserved/時間不夠,回傳空集合。
- 修前:回傳 `set()`,回報清單是 `[]`。單位靜默消失,也沒有 unobserved 事件。
- 修後:回傳 `set()`,回報清單是 `[('a','unobserved','時間不夠'),('b','unobserved','時間不夠')]`。
- 歸因:有證據的修復。
- 樹與檔:`apply_compile` 裡 `self.cap() is None` 的提早返回在寫檔之前,沒有留下需要還原的檔。
- `compile()` 回 None 時會走 `finally` 的 `restore`,因為 `stay` 為 False。
- 第二次 `apply_compile(rest, keep=True)` 回 None 也一樣,`kept` 不會殘留。
- 這兩條是讀碼推論,沒有實跑。

**主張 2:`newline=""` 改動,CRLF 檔的合批編譯寫檔與還原不再損壞內容**

- input:暫時 git repo,檔 `A.kt` 內容是 `val a = 1 < 2\r\nval b = 3\r\n`,身分 old 是 `val a = 1 < 2\r`。
- 這個重現只涵蓋讀寫與套用,沒有涵蓋 git checkout 還原那段。
- 修前:old 對不上(讀進來的 CRLF 已被轉成 LF),結果 `{}`,`later=['g']`,壞法套不上。
- 修後:`ranges={'g': (1, 1)}`,`later=[]`,檔位元組內容還原為原樣。
- 歸因:有證據的修復(原有漏查被補上)。
- 另外讀碼確認:修前讀成 LF、git checkout 回 CRLF 後內容比對不同,會走直接寫回 LF 的分支,檔會被悄悄改成 LF。
- 修後讀、寫、比對三處都用 `newline=""`,同一種讀法。
- 沒有實跑的部分:修前這個損壞分支是讀碼推論;git checkout 失敗後直接寫回原文的分支也沒實跑。

**主張 3:「嫌疑太多」那條不少編、不多編**

- 修前:嫌疑超過上限和「沒有嫌疑」同樣走 `fail(live, "觀測式編不過"); return None`,不再編。
- 修後:拆成兩個分支,都不再編,編譯次數沒變,只改歸類。
- `suspects(cap=None)` 不截斷,所以超過上限是真的多於 8 個。同檔所有單位都算嫌疑是原設計,見 `_choice_compile_suspects` 說明,不是這輪引入。
- 上一輪編的那次紅編譯,已由 `apply_compile` 的 `finally` 還原,`_solo` 回 None 時樹上沒有殘留。

**主張 4:每條結束路徑的收尾**

- `_run` 的 `try/finally` 保證 `comp.release()` 一定跑。
- `_KillPrepAbort` 會被 `run` 接住並記還原失敗。
- 這輪修補沒有新增開程序或建暫存檔的路徑,`_infect_head_moved` 改用 `_git_head`,反而少了兩次 `subprocess`。
- 本席沒驗 `_git_head` 的逾時行為,屬於未驗範圍。

**三問回答**

1. 原問題的修復有行為證據:主張 1 和 2 都是同一案例兩版對照。
2. 修補處的正常、錯誤與相鄰路徑仍成立:CRLF 檔的原文還原是實跑確認。其餘路徑(`_solo`、第二次編、`_KillPrepAbort`)只靠讀碼,未驗證。
3. 新發現 R1 的同一案例,修前說明與歸類一致,修後不一致。

**未驗範圍**

- 沒跑真實的 Kotlin 編譯。
- 沒跑 `git checkout` 失敗的還原分支。
- 沒跑大量單位的效能。
- 沒驗 `autocrlf` 開啟時的行為。
- 沒驗修改時間錯開在多檔寫入下的表現。

最嚴重 severity:minor;blocking 共 0 條
