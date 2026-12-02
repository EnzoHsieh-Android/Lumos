severity: minor

派工詞指的鎖檔 `…/36df9849….json.warming` 由別的程序持有(內容 PID 60452)。我只讀它,沒有刪、沒有改。審查照派工詞做。

## 固定席與配對案例結論

**圖譜鏡頭(固定席節點逐條答):**
- `lumos-cli-read`(search 排除 superseded)、`guard-kill`(rc 優先序、JSON 純度)、`bound-tests-gate`、`lumos-cli-lifecycle`(re-inject)、`測試假綠形態`:這份 diff 沒碰到它們宣稱的行為。改的是規格閘的範圍覆蓋、選擇點提示和標記剝除,不在這些合約的路徑上。
- `design-loop`(處置閘第五步,條款要有綁定測試):有影響風險但守住了。實跑 `[test:t_red] [scope:1]` 與 `[scope:1] [test:t_red]` 兩種順序,條款綁定都是「綁了 1/1」。`[scope:1]` 單獨存在不會被當成綁定,兩種寫法都回報 `S1 沒標`。
- `pitfalls-code-loop`、`loop-convergence-recording`:未受影響。
- 殘留合約:派工鏡頭自己標了「殘留算不出來」。這份 diff 沒碰殘留問答的編號或判定,判不出更多。

**G2 preserve(`INV_TAG_RE` 逐字不變):**
- 把 a6074273a 的正則取出,和現在的比,`pattern` 與 `flags` 都相同(輸出 `True True`)。
- 另用 6 萬條隨機標記串比對。`_scope_fields` 的「欄位包住 scope」判定,和 `INV_TAG_RE` 加 `\[manual[:：][^\]]*\]` 的實際匹配,零不一致。

**G1、G3 repair 配對案例:** 都對上。
- `LUMOS_SCOPE_COVER_SINCE` 設 `20261201`、`2026-W01-1`、`2026-12-01T00`、`2026-02-30`、全形數字、`+2026-12-01`、零寬空白開頭,都退回 2026-12-15 並印「不採用」。
- ``[`scope`]`` 與 ``[`noclause`]`` 不報。
- ``[`scope`:1]``、``[`scope:1`]``、``[`noclause:`理由]`` 報疑似變體。
- `[audit:a [scope:1]]`、`[test:]`、`[kill:]`、`[src:]`、`[git:]`、`[residual:]` 內的 scope 都讀回空,並印「寫在其他標記的括號裡」。
- 兩個 `0.` 範圍項只報「編號有 0」。
- 範圍項 `1. [scope:3]` 的首行顯示空字串。
- 路一 `[scope:999,1]` 只列第 1 項。重複項、0 項、`S01`、不在進行中的計劃,實跑都不誤列。

**邊界輸入的其他結果:**
- 條款指紋:`[scope:1]` 放在句尾、句中、`[S1]` 後面、全形空白後、tab 後,`_clause_sha` 都等於沒寫標記的那行。
- `1.`、`1)`、`01.`、縮排、只有標記、`1.a`、`1.\t` 各種範圍項首行都沒有崩潰。我用 5300 個 Unicode 空白與控制字元做 fuzz,零崩潰。
- CRLF、單 CR、BOM、NBSP 標題、fence 裡的標題、HTML 註解裡的項,範圍項判讀都正確。
- 大輸入:
  - 20 萬個不收尾的 `[scope:1 `,0.2 秒。
  - 20 萬個 `[`scope`:1]`,0.6 秒。
  - 3000 項加 3000 條款,0.09 秒。
  - 10 萬行含 scope 字樣的散文,2.7 秒。
  - 全是線性,沒有指數或平方爆炸。

## E1 條款編號 4301 位數以上時,新的範圍覆蓋道讓規格閘與推送前閘崩潰

severity: minor
blocking: 否

file: `scripts/lumos:15500` 的 `_scope_cover` 有 `ids = sorted(first, key=lambda c: int(c[1:]))`。`scripts/lumos:15592` 的 `_spec_gate_push_scope` 與 `scripts/lumos:17945` 的呼叫端都沒有 try 包住。

具體場景:條款寫成 `- [S999…9(共 4301 個 9)] 當…`。`_CLAUSE_LEAD_RE` 的 `(\d+)` 不限位數,`int()` 超過 Python 預設的 4300 位上限就丟 `ValueError`。

實跑,走 `_scp_gate`,也就是規格閘 `--no-run`:

```
5    rc 0   範圍覆蓋 ✓
4301 EXC ValueError Exceeds the limit (4300 digits) for integer string conversion
```

修補前的版本(a6074273a)對同一份計劃走的是:

```
4301 rc 1 條款綁定: ✗ — 測試索引建不起來(ValueError: Exceeds the limit…),驗不了≠通過
```

差別在失敗方式:修補前整齊擋下並說明原因,現在整個 `spec-gate` 帶 traceback 崩潰。`--push-check` 的 `_spec_gate_push_scope` 沒有 try,崩潰時其他閘的擋下原因也一起看不到。spec-trace 有接住,印「範圍欄不可得」,沒問題。

觸發條件極不實際,單人自用的工具也不會真的寫出這種編號,所以降為 minor。它仍是這次新增路徑的退步:`_scope_cover_hints`、`_scope_cover` 取 id 排序該改成不轉 int(例如依長度再依字串排),或像 spec-trace 那樣整段包 try。

引句:「ids = sorted(first, key=lambda c: int(c[1:]))」

## 未列為 finding 的觀察

兩條只是設計取捨或既有行為,不報:
- `[noclause:\u200b理由x]` 的零寬字元會算進最少字數,跟 `[manual:]` 現行判法一致。
- `[scope1]`、`[noclause 理由]` 這類寫法沒有疑似變體提醒。它們一定會落到「範圍項沒有條款回指」或「條款沒有 `[scope:]`」,所以仍會擋或提醒,不是靜默漏掉。

我也實跑確認:`[manual：…]` 全形冒號、`[keeps]` 單獨沒綁測試而擋下,這兩個行為跟修補前相同,不是這次改動帶來的。

臨時目錄已用派工詞指定的那一行刪除。我另外用 TaskStop 停掉自己啟動的全 Unicode fuzz 背景任務(`bzkydrlpb`),沒有用 kill 類指令,也沒碰其他程序。

最嚴重 severity:minor;blocking 共 0 條
