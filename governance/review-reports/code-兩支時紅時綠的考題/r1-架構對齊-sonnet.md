severity: clean

沒有發現不對齊的地方。

**1. 分層與依賴方向:跟鄰居一樣**
- `_hds_app` 新增的 `checks="block"` 只是原樣轉給既有的 `_css_repo(..., checks=)`,預設值跟原本寫死的一樣。其他呼叫端不受影響。
  - file: `scripts/lumos_tests/test_hint_and_docs_skip.py:254`
  - file: `scripts/lumos_tests/test_csharp_starter.py:160`
- 兩支考題都留在原檔原函式,沒有新增跨檔呼叫。`_css_events` 本來就是同檔其他考題在用的輔助函式。
  - file: `scripts/lumos_tests/test_hint_and_docs_skip.py:384`

**2. 命名與錯誤處理:跟鄰居一樣**
- 新的前置斷言用「★前置★」開頭、失敗時印 `f"{rc} {out}"`,跟同一函式的第一條前置斷言同形。
  - file: `scripts/lumos_tests/test_hint_and_docs_skip.py:284`
- 用 `[e["kind"] for e in _css_events(...)]` 比對帳上的種類,是既有寫法。
  - file: `scripts/lumos_tests/test_hint_and_docs_skip.py:384`
  - file: `scripts/lumos_tests/test_check_edges.py:593`
- 問題單的欄位跟鄰居一致:`FLAG:TECHNICAL`、`PITFALL:` 帶出處、根因、觸發、不適用、repro,另有獨立的 `REVISIT:` 行。
- 段落是症狀、根因、怎麼發現的、現在怎麼繞、什麼條件算修好。「怎麼發現的」在既有問題單裡很常見(13 篇同名標題)。
  - file: `docs/lumos-toolchain-knowledge/Issues/風險掃描遇到非UTF-8內容整支中斷.md:24`
- 標籤用 `scope/platform`,跟它掛的母計劃 `Projects/假告警多的規則改提示與純文件少跑_計劃` 相同。
- 在這棵工作樹跑 `lumos lint` 驗這篇問題單,結果是 0 問題。
- 兩份簽章檔的備註寫法「Oreo 代簽,待主人複核:…」跟既有簽章檔一致。

**3. 第二種做法:沒有引入**
- 開只提醒模式改用 `_css_repo(checks="warn")`,是 C# 起點考題原本就有的做法。舊寫法在考題裡手改 `config.json` 再提交,改完反而更貼近鄰居。
  - file: `scripts/lumos_tests/test_csharp_starter.py:394`
- 把 `now` 寫死成 `1000.0`,專案裡已有用固定 1000.0 當假時鐘的做法。這支考題測的是純函式,`now` 本來就是參數,直接傳值即可,不必換掉 `time.monotonic`。
  - file: `scripts/lumos_tests/test_041_probe_boundary.py:1898`

**順帶看到(不算不對齊)**
- 就讀碼判斷,改完的兩支仍守得住原本要守的行為。「只提醒模式也一樣跳」還是驗離開碼 4 且沒叫建置,新加的前置斷言也擋住了現場沒成立的情況。時限那支三個整數加減可精確表示,斷言沒有放寬。
- 少掉的一格是「同一次推送裡既放寬設定又通過」,問題單已經寫明,修產品時要補回來。
- 這兩支考題我沒有實跑,上面的判斷只靠讀碼。

我沒有改 repo 裡的檔。開工到收尾都沒建過臨時 repo,只照指定的字面指令清了自己那一層臨時目錄。

不對齊共 0 條,其中 major 0 條
