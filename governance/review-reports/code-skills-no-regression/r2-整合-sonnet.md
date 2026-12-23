severity: major

第 2 輪整合席。兩條 major 都出在「換兩個新提交照報告重跑」這條路上,執行器本身走得通。

**演練範圍**:我在臨時目錄的 clone 裡做,沒有呼叫 claude,而是把 `run.launch` 換成寫假事件流。
- `setup_arms.py` 用 `871231f4a`、`402de1354`、`origin/main` 三個改後提交都成功。
- `--pin`、試跑 66 場、`--make-effective`、正式場 132 場、`score.py` 都跑完,沒有撞牆。
- 假事件流不驗證真實模型的行為,也沒演練 `--regrade` 和換模型。

## F1 報告第 2 步的順序做不到「考新規則」,弄壞版是舊的,而且沒有任何提示
severity: major
blocking: 是
`governance/eval/skills-no-regression/report.md:126`、`setup_arms.py:49`

引句:「要考新的規則,先在 `sabotage.py` 加上要拿掉哪一段。」

- **具體情境**:弄壞版在第 1 步由 `setup_arms.py` 一次做好。接手的人到第 2 步才改 `sabotage.py`,然後沿用 `<W>` 跑試跑。
- **結果**:`arms/broken` 沒變,指紋也吻合,不會報錯。新規則在弄壞版上照樣做得到,於是被排出有效清單,不進通過率。
- **另一個陷阱**:同一個 `<W>` 的 `out/pilot` 若已有結果,`run.py` 會直接跳過。
- **修法方向**:第 2 步寫明改完 `sabotage.py` 要回第 1 步重新匯出,用新的 `<W>`、`<T>`。

依據: repro: 第 1 步之後在 sabotage.py 加一行 `drop(c / "SKILL.md", r"ci-wait")`,照第 2 步跑 `run.py … --pin`,再 `grep -c ci-wait` 兩版
```
rc=0
/private/tmp/skillreg-tn_2eqvc/arms/after/lumos-code-loop/SKILL.md:1
/private/tmp/skillreg-tn_2eqvc/arms/broken/lumos-code-loop/SKILL.md:0   ← 這是第 1 步舊版就已經拿掉的結果
```
這段輸出的限制:`after` 有 1 處、`broken` 有 0 處,代表這個字串原本就被舊的弄壞版刪掉了,所以 grep 本身分不出新舊。結論的依據是程式碼:`sabotage.main` 只在 `setup_arms.py:49` 被呼叫,`run.py` 完全不碰它。這條屬於讀碼確認,行為上沒有做出能區分新舊的重現。

## F2 第 4 步叫人整串貼上加跑場次,會超過登記檔的上限
severity: major
blocking: 是
`report.md:136`、`score.py:144-156`、`registration.md:54`

引句:「有列場次就整串貼進 `--jobs` 再跑一次第 3 步的兩道指令」

- **登記檔的規定**:加跑上限 16 場,不夠分時先給有硬規則差異的題;正式場總上限 160 場。
- **程式的行為**:`rerun()` 沒有上限,也不排優先順序。報告第 4 步沒提任何上限。
- **具體情境**:新的改後版讓 11 題都有差,輸出就是 44 場。照貼後總數是 132+44=176,兩個上限都超過,違反凍結的登記。

依據: repro: 把假資料正式場的規則題改成 before 全過、after 全不過,再跑 `score.py synth --effective effective.json --json r.json`,印出「要加跑題數、場次數、結論」
```
11 44 有退步
```

## F3 照第 3 步跑一定只有 33 場,跟「至少排 55 場」接不起來
severity: minor
blocking: 否
`report.md:141`、`jobs-round1.txt`、`Systems/技能檔改版評測.md:26`

引句:「觸發題每版至少排 55 場,不然多半又是無定論」

- 第 3 步固定用 `jobs-round1.txt`,每版只有 33 場觸發題。文件沒說怎麼產 55 場的清單。
- 55 場兩版加上規則題 66 場是 176 場,超過登記的 160。
- 圖譜那句 `引句:` 另見 F4。
- 數字本身我核過:33 場是 ±0.128,55 場是 ±0.096。

依據: file: `governance/eval/skills-no-regression/registration.md:54`

## F4 圖譜叫人「用判定程式算每版要幾場」,程式沒有這個功能
severity: minor
blocking: 否
`docs/lumos-toolchain-knowledge/Systems/技能檔改版評測.md:26`

引句:「登記前先用判定程式算每版要幾場」

`score.py --help` 沒有任何估場數的選項,只能自己 import `newcombe` 寫程式算。

依據: file: `governance/eval/skills-no-regression/score.py:209`

## F5 第 7 步的指令會讓 `results/runs.jsonl` 掉 Opus 的 12 行
severity: minor
blocking: 否
`report.md:139`

引句:「逐場清單用 `score.py <W>/out/formal --runs results/runs.jsonl`」

提交的 `runs.jsonl` 有 152 行,是正式場 140 加 Opus 12。指令只給 `formal` 一個資料夾,照做會覆寫成 140 行。`--runs` 支援多個資料夾,應該把 Opus 的批次一起列出。

依據: file: `governance/eval/skills-no-regression/score.py:214`

## F6 「中斷」作廢不在登記檔的封閉清單裡
severity: minor
blocking: 否
`registration.md:20`、`run.py:223-229`

引句:「只有這些理由,作廢後同題同版補跑」

程式會把按 Ctrl-C 停下的場次記成「執行中斷」並作廢。登記檔的清單沒有這一項,〈同日再補〉也沒提。

依據: file: `governance/eval/skills-no-regression/run.py:229`

## F7 兩個數字在文件裡對不起來
severity: minor
blocking: 否
`Verification/技能檔改版不退步評測_結果_2026-12-23.md:25`、`report.md:85`

引句:「判分程式修過三次、每次都全部重判」

報告只交代了兩次:正式場後改兩處,以及代碼審後那次。

依據: file: `governance/eval/skills-no-regression/report.md:96`

## F8 試跑場數寫 99,別處是 66
severity: minor
blocking: 否
`report.md:85`

引句:「試跑 99 場另用約 4,100 萬」

登記檔的〈同日再補〉寫試跑 66,`pilot-summary` 也是 22+11+22+11=66。多出的 33 場可能是換掉的題,但沒有說明。

依據: file: `governance/eval/skills-no-regression/registration.md:82`

## 核過沒問題的地方
- 89.1% 與 94.5%、30/33、±12.8、有效 28 條、硬規則 16 條、改後版讀章節 20/21,都跟結果 JSON 一致。
- 重新匯出的三份手冊指紋與 `results/pins.json` 完全相同。工具指紋不同,因為 `bin/lumos` 裡寫了隨機的暫存路徑。文件沒有宣稱它可重現,所以不列發現。

## 證據包逐條判定
- **誤報:** Eae79b54dedbf。理由:那是自製小專案裡給受測者審的範例程式。
- **誤報:** Eb93acfce582d、Ee288c3fb7ef0。理由:兩個是 `threading.Event`,本身執行緒安全。
- **誤報:** Eeb05bd181428、E5aa9c61cd85c。理由:用 `with` 開檔,子程序有逾時與 `check`。
- **誤報:** E5d00a904379d、Ed49a584f07c3。理由:自測的小輪詢,有 60 秒期限。
- **誤報:** Efd5da2dd1c6e。理由:沒有 asyncio。
- **已滿足:** E876b46d7022a(git 與受測會談都有逾時)。
- **誤報:** Ef346573f6e5f、Eec3e726527a6。理由:沒有熱路徑,也沒有累積大量資料。
- **不構成隱患:** Ec13ee3166176。題目起點先逐一建好才平行執行,`LIVE` 只做單步操作。併發類的鎖與交易題依指示判範圍外。

## 圖譜固定席
這次正式程式面只在 `scripts/test_lumos.py` 加了一支測試(10 行),沒有改 `scripts/lumos`、掛鉤或技能檔。
- **測試假綠形態:** 不影響。新測試不是還原翻紅釘;它另外要求 `ok t_` 多於 30 行,不只看回傳碼。
- **授權與歸屬:** 不影響。沒有動 vendored 白名單,也沒有刪檔邏輯。
- **bound-tests-gate、canary-audit、guard-kill:** 不影響。閘、帳本寫入與 kill 的程式都沒改。
- **test-quality-handbook、測試執行器、arch-alignment-lens:** 不影響。只新增一支測試函式,沒改執行器或審查鏡頭。
- **只列名的其餘節點**(lumos-cli-*、slim-*、design-loop、cochange-guard、check-r-guard、節點範圍與索引守衛,以及各計劃):不影響。它們描述的行為不在這次改動的程式裡。
- **殘留:** `871231f4a..402de1354` 之間 `governance/residual-index.json` 沒有改動,治理帳也沒有新增 `residual-ask` 列。所以沒有重問或換編號的情形,第二個代理的問題不適用。

## 清理
我自己建的六個 `skillreg-`、`lmtool-` 資料夾,以及 `/tmp/lumos-seat-work/code-skills-no-regression/整合-sonnet`,都已用字面路徑刪掉。`/private/tmp` 裡剩下的同類資料夾不是我建的,沒動。repo 本身沒有改。

總結:最高等級為 major,共兩條(F1、F2),其中 F1 是讀碼確認;其餘六條為 minor。
