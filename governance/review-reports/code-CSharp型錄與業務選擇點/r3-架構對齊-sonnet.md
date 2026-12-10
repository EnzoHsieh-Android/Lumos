severity: minor

已驗主張的證據:
- 在 `/Users/enzo/harness/lumos-csharp-l2b` 的 2cc8c084b 上跑 `python3.14 scripts/test_lumos.py --list --suite docs`,得 109 支。加 `--graph` 得 140 支。`comm -13` 取差集,加回的剛好 31 支。這跟計劃和註解寫的 31 一致。
- `python3.14 scripts/lumos lint Systems/測試執行器` 的結果是「0 問題」。
- 新增的 REVISIT 行寫法是 `REVISIT:YYYY-MM-DD 一句要做什麼`,放在 Systems 節點的 summary 裡。這跟同節點 25 行既有的 REVISIT 一樣,符合 CLAUDE.md 鐵則 4。
- 計劃新加的「### …(2026-12-07)」小節,標題格式、日期括號、`[[Systems/…]]` 連結,都跟緊鄰的前一節「落地推送被回頭條件擋下(2026-12-07)」相同。
- 註解採「日期加實測數字加理由」的寫法,跟同一函式內 2026-09-18 那條註解同風格。

未驗範圍:
- 沒有逐支讀 31 支是否都真的讀真圖譜。
- 沒有複製 scripts/ 做改壞挑法的實跑,所以 46 加上新增數的說法和「分不開」的說法都未獨立重現。
- 這兩項屬功能面鏡頭,不在架構對齊鏡頭內。

## a1 同函式已有「比例上限」寫法,新上限又是魔術數字
severity: minor
blocking: 否
引句:「check("--graph 只加回讀真圖譜的測試(不含只建假環境圖譜的評測 fixture)", len(gnames - names) < 40 and "t_eval_lane_buckets" not in gnames」
file: `scripts/test_lumos.py:84655`
- 這是同函式內、同樣想表達「挑法又鬆掉了」的斷言。緊接在後的「docs 子集不超過全套一成」用的是 `len(names) <= total * 0.10`,也就是跟總數掛鉤的比例,不是固定數字。
- 這次把固定上限從 30 調到 40,同一個函式裡就同時有「比例上限」和「絕對數字上限」兩種做法。
- 作者的 REVISIT 自己也寫了「改成跟讀真圖譜測試總數的比例,不再只調數字」,等於承認比例才是專案慣例。
- 風險不大。31 對 40 剩 9 支餘裕,2027-03-07 前有回頭條件兜著,所以只列 minor。
- 失敗場景:再長 9 支讀真圖譜的測試,CI 會再紅一次,又得調一次數字。
- 歸因:有證據的原有漏查(絕對數字上限在修前就存在,這次只是調值)。
- 查證:`grep -n "len(.*) *<= *total" scripts/test_lumos.py` 對照同函式 84657 行附近。

## a2 回頭條件日期與觸發事件的選法無對應慣例
severity: minor
blocking: 否
引句:「REVISIT:2027-03-07 重數 t_runner_suite_flags 的 --graph 加回支數(2026-12-07 是 31、上限 40),逼近上限就改成跟讀真圖譜測試總數的比例,不再只調數字」
file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:30`
- 這條的實際觸發條件是「逼近上限」,是個可由事件偵測的狀態。CLAUDE.md 鐵則 4 允許綁事件的寫法是 `REVISIT:[when-file:路徑][by:日期]`。
- 現在寫成純日期(約三個月後),到期才人工重數。上限被提前撞到時,CI 會先紅,不會等到那天。
- 這只是風格偏好,沒有講得出的具體風險,而且格式本身合法(lint 0 問題)。

歸因:兩條都不是這次修補造成的新退化。
