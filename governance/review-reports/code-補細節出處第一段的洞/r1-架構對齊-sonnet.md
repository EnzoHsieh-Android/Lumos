severity: minor

整份看下來結構對齊,沒有重大等級的不對齊。新碼沒有跨層直呼,也沒有引入專案裡原本沒有的做法。不對齊的地方有兩條,都屬次要。

## 1. 分層與依賴方向

- **新函式的位置、前綴和依賴方向跟鄰居一樣。** 新的 `_SO_*` 常數和 `_so_*` 函式留在 `_SO_SINCE` 到 `_so_report` 這一帶(`scripts/lumos:18815` 之後)。
  - 它們呼叫的是現成的 `_lazy_re`(`scripts/lumos:7458`)、`_h2_section_lines`(`scripts/lumos:14829`)、`_SO_WIDE`(`scripts/lumos:18830`)、`_tg_functions` 和 `_SoSource`。
  - 沒有另寫一套章節切分或全形轉半形。
  - 新的 `_so_quote_section`、`_so_quote_rows` 沿用原本 `_so_quotes` 的結構,只多一個 kind 參數(Q 或 P)。
- **`_ChoiceClauseOk` 沒有跨層。** 它是從選擇點(`scripts/lumos:100308` 一帶)呼叫 `_so_confirmed_clauses`,方向是選擇點讀規格閘那一層的結果,不是反過來。它沿用既有的 `self._plans` 快取,多存一格 `quoted`,取用方式跟 `srcs` 一樣。
- **測試規則的修改位置對。** `KOTLIN_TEST_RE`(`scripts/lumos:6612`)和 `_TG_NAME_RE`(`scripts/lumos:66653`)都只是就地改了原本那條。

## 2. 命名與錯誤處理

### F1 `_so_confirmed_clauses` 出錯時靜默吞掉,鄰居是帶原因講出來
severity: minor
blocking: no
引句:「只影響一句提醒;算不出來就照舊講找不到確認過的紀錄」
依據: file: `scripts/lumos:20095`
- 這條 `except Exception:` 直接回 `frozenset()`,不留原因。
- 同一段的鄰居都用 `except Exception as e`,並在註解和輸出裡講出原因:`scripts/lumos:19923`、`19959`、`20456`、`20467`、`20590` 都是「只丟這一支、原因照實帶出」。
- 這裡也是附帶資訊的性質(只影響一句提醒),跟鄰居同類,卻不帶原因。出錯時使用者只會看到「找不到確認過的紀錄」,看不出是核對本身壞了。
- 這是錯誤處理風格不一致,結構本身是對的。⚠ 靜默吞掉可能是刻意的(選擇點不該因此多印東西),我判不準。

### 命名其他都一致
- `_SO_PROP_H2_RE`、`_SO_PHEAD_PAT`、`_SO_HID_PAT`、`_SO_BASIS_RE` 跟 `_SO_QUOTE_H2_RE` 同一個命名模式。
- `_so_*` 函式名和 docstring 的寫法也沿用鄰居。
- 新規則首字用 `[^\W\d]\w*`,跟 `JAVA_TEST_RE`(`scripts/lumos:6628`)和 `_TG_NAME_RE` 的 `void` 分支完全相同,沒有另創寫法。
- `_so_hard_limit` 補的 `SIG_IGN` 那行,在原本 `finally` 區塊裡就地加,沒有改結構。

## 3. 第二種做法

### F2 測試端另寫了設定檔小工具,沒有沿用現成的 fixture 慣例
severity: minor
blocking: no
引句:「把一個假 repo 換成 Kotlin 或 Java 測試平台,放一支測試檔並提交。」
依據: file: `scripts/test_lumos.py` 的 `_zh_name_config`(位置見 `r1-snapshot.patch` 約第 1621 行)
- `_zh_name_config` 在 `_mk_spec_gate_repo`(`scripts/test_lumos.py:81504`)建好的假 repo 上,自己用 `json.dumps` 重寫 `.lumos/config.json`,把 `test_profile` 換成 `kotlin-junit` 或 `java-junit`。
- 這是新做法。既有測試寫 kotlin 設定時都是直接寫位元組,例如 `scripts/test_lumos.py:8172`。
- 名字的描述也不準:它說「提交」,實際上只寫檔,沒有 commit。
- 這只是測試小工具,結構沒錯,而且 `_mk_bound_tests_repo`(`scripts/test_lumos.py:12766`)、`_tqg_repo`、`_tqg_kt` 等現成 helper 新測試都有用到,沒有重造。所以只列次要。

### 其他沒有發現第二種做法
- 時間上限仍走 `_so_deadline` 加 `_so_hard_limit`。
- 全形轉換仍走 `_SO_WIDE`。
- 正規式一律走 `_lazy_re`。
- 防竄改測試用的 `_tqg_*`、規格閘測試用的 `_sg_plan2` 和 `_mk_spec_gate_repo` 都是現成的。

不對齊共 2 條,其中重大 0 條

## 固定席
這次沒附固定席節點,不適用。

最高等級:次要。
