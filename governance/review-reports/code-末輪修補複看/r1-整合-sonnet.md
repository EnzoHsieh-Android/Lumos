severity: minor

審查方式:讀了整份差異、計劃和手冊。另用 repo 的 scripts 複本和測試檔的造帳工具,在暫存 repo 把流程實際走了一遍:第 3 輪有重大問題 → 複看輪 → 記通過;複看又有重大問題 → 人裁;以及 high 分級的複看輪。`-k fix_recheck` 子集 150 過、0 失敗。

主線走得通:
- **standard**:第 3 輪後記通過會被擋,`loop next` 只派一席。第 4 輪仍有重大問題時,記通過和 `loop next` 都要求記人裁。
- **high**:複看輪只派鏡頭1和資安。第 4 輪乾淨後,問閘和記通過都過。

沒有找到會做出錯誤放行或讓流程卡死的問題。下面 4 條都是 minor。

## F1 第 5 輪仍印「超過這個數一輪」
severity: minor
blocking: 否
引句:「"(複看輪可以超過這個數一輪)" if dispatching and n_next > cap else ""」

失敗場景:
1. 第 4 輪複看仍有重大問題,人裁 `extra-round`,再記跳過回顧。
2. `lumos loop next` 印出「接下來第 5 輪,這輪要 1 人審,最多跑 3 輪(複看輪可以超過這個數一輪)」。
3. 第 5 輪超出上限兩輪,能開是因為人裁,不是因為複看輪的額度。接手的人會以為複看輪本來就能開到第 5 輪,或覺得兩個數字對不上。

判斷結果本身是對的,只有這句話不對。可以改成只在 `n_next == cap + 1` 時印這句。

佐證:file: `scripts/lumos:31106`
依據: file: `scripts/lumos:31106`

## F2 指令手冊「記通過」那列沒寫新條件
severity: minor
blocking: 否
引句:「手冊與筆記:代碼審手冊與參考檔、派工範本修補鏡頭那節、指令手冊」

失敗場景:接手的人照 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 第 11 行「審完了」那列做:先凍結,再 `code-loop pass`。那列只寫「工具驗判定」,沒提最後一輪有重大問題時要先派複看輪。這次只改了 05 那篇講上限的一句。

擋下訊息本身會講原因和出口,所以不會卡死,只是多走一次凍結。

佐證:file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:11`
依據: file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:11`

## F3 人裁再開一輪但回顧還沒寫時,第一個出口走不到派工
severity: minor
blocking: 否
引句:「steps = [f"再開一輪,只看那次修補:lumos loop next {q} --spec {spec} --repo {repo}"]」

失敗場景(實跑過):
1. r1 到 r4 都是 major 且已折入,記了 `cap-decision --decision extra-round`,回顧還沒寫。
2. `code-loop pass` 擋下,第一個出口是「再開一輪,只看那次修補:lumos loop next …」。
3. 照做得到的是 `cap-reached`,附「跑滿 3 輪還沒收斂」和「換做法……再開一輪多半換不到東西」。這跟剛裁的「再開一輪」讀起來打架。
4. 同一段輸出後面有「回顧沒有——繼續之前先寫跑滿回顧」。`cap-decision` 當下也印過,所以走得出去。記跳過回顧後,`loop next` 回到派工。

這是既有的回顧規則疊上新訊息造成的。擋下訊息在這個狀態可以多帶一句「先寫回顧或記跳過」。

佐證:file: `scripts/lumos:96018`
依據: repro: `lumos loop cap-decision code-x --decision extra-round --note "<理由>"`,接著 `lumos loop next code-x --spec <r4 材料> --repo <根>`

```
[next] code-x:現在狀態 cap-reached,分級 standard,接下來第 5 輪,這輪要 1 人審,最多跑 3 輪
  note: 跑滿 3 輪還沒收斂——停下來,剩下的交給人裁決,別無限燒下去
  閘:還沒過(原因:跑滿回顧),先處理原因再收
  提示:換做法:最後一輪折入沒比前一輪少——…再開一輪多半換不到東西
  人裁:已有人裁紀錄(extra-round),回顧沒有——繼續之前先寫跑滿回顧:lumos loop retro code-x --template --write;…
```

## F4 先凍新材料再問 `loop next`,到上限時會被叫去記人裁
severity: minor
blocking: 否
引句:「處置閘過了,但最後一輪有重大問題而且修了東西時,還不能記通過」

失敗場景(實跑過):
1. 手冊〈一輪怎麼跑〉第 1 步是先凍結材料。`SKILL.md` 第 14 行又寫用 `loop next … --spec <凍結 patch>` 拿「第幾輪、幾人」。
2. 接手的人在第 3 輪修完後,先凍了第 4 輪的新 patch,再拿它問 `loop next`。
3. 處置閘因指紋對不上(G3)判不過,於是回 `cap-reached`,叫人 `cap-decision`。`[fix-recheck]` 段完全不出現。
4. 照做就多問了一次人,而這次改動的本意是上限後第一輪不用問。

手冊新增段寫的是 `<最後一輪材料>`,工具印的指令也帶舊快照,`[cap-hint]` 有寫原因是 G3,所以只列 minor。G3 判不過本身是既有行為。建議在新增段補一句「不是這一輪新凍的那份」。

佐證:file: `skills/lumos-code-loop/SKILL.md:14`
依據: repro: 第 3 輪 major 已折入,`lumos loop next code-x --spec <新的 r4 材料> --repo <根>`

```
[next] code-x:現在狀態 cap-reached,分級 standard,接下來第 4 輪,這輪要 1 人審,最多跑 3 輪
  閘:還沒過(原因:G3),先處理原因再收
  人裁:…要破例再開一輪或接受剩下的風險,先記人裁:lumos loop cap-decision code-x --decision extra-round|accept-risk --note "<理由>"
```

## 固定席與圖譜
- 派工詞尾端沒有附固定席節點(鏡頭計算超時),照指示沒有自行補算。
- 證據包沒附上。
- `Systems/pitfalls-code-loop` 與 `Systems/loop-convergence-recording` 新增的敘述,跟我實跑看到的行為一致:要複看時回派工、交給人時拒收新一輪、擋下訊息按輪次給出口。
- 資安席的涵蓋要求在 high 的複看輪仍照檔案內容比對,這份差異沒有放寬它。

## 清理
我建的席位資料夾和 6 個造帳暫存 repo 已用字面路徑刪掉。同一暫存區還有 3 個 `gctl-capretro-*` 不是我的,沒有動。
