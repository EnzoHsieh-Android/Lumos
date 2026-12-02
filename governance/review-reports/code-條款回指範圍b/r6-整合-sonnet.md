severity: minor

## I1 疑似變體正則的「反引號」字元類,讓 ``[scope`x` of work]`` 這類散文被報成疑似變體
severity: minor
blocking: 否
file: `scripts/lumos:13951`(`_SCOPE_MARK_VARIANT_RE`)、`scripts/lumos:14053`(`_scope_mark_variants` 第一趟)

失敗場景:
- 第一趟直接用原文比對 `_SCOPE_MARK_VARIANT_RE`。它的字元類 `[:：=`]` 含反引號本身。
- 因此 ``[scope`x` of work]`` 和 ``[scope`x`]`` 在第一趟就中了,沒走到第二趟「拿掉反引號再套同一支正則」。
- 計劃〈用詞〉寫的是「拿掉反引號後套用跟沒反引號同一支;散文 `[scope of work]` 類不報」。這兩個輸入拿掉反引號後是 `[scopex of work]`、`[scopex]`,照規則不該報。
- 我實測 `_scope_mark_variants` 回 `[(0,'scope')]`,會多印一行 ⚠。
- 只是提醒、不改擋不擋,而且是已放行的寬窄取捨附近的極端寫法,所以只列 minor。

引句:「_SCOPE_MARK_VARIANT_RE = re.compile(r"[\[［【]\s*(scope|noclause)(?:\s*[:：=`]|\s+(?=[0-9]))", re.I)」

## 驗收摘要(我查了,沒發現其他缺口)

**① 挑戰 r5-mutation 的存活分類**
- 在臨時 clone 對 r5 範圍內外各做了約 16 個變異。
- 變異內容:
  - 拿掉 `cur = None`
  - 舊計劃「另有 N 處」拿掉
  - 去重鍵拿掉 stage
  - 推送前 `_plan_sources_applies` 拿掉
  - `_scope_is_item_line` 拿掉條款行排除
  - 錯位提醒兩條分支關掉
  - 各處 `_scope_show` 的 40/30 截字改 41/31
  - `_SCOPE_HINT_MAX` 改 6
  - 事件 note 的 `[:300]` 改 301
  - 推送前 `cov["section"] is None` 守衛拿掉
  - 推送前標題的選擇點與範圍順序對調
  - 推送前尾段的「規格閘要紅」排除元組與範圍建議行
  - 路一 `plan in live` 拿掉
- 以上每個都被至少一支範圍測試翻紅。
- 兩個誤判已更正:
  - 我的批次腳本曾把「路一 `plan in live` 拿掉」記成存活。單獨重跑,`t_choice_points_scope_hint_live_only` 翻紅(rc=1),所以不是存活。
  - 「`_SCOPE_HINT_MAX` 改 6」的批次結果是 `t_spec_gate_scope_marker_variants` 翻紅,不是存活。
- 「推送前最多列 5 項」那一項,我的取代字串在檔內出現 3 次,批次腳本沒套用,所以沒驗到。
- 「狀態不變式 105」「其他等價 32」我沒有逐筆驗。能驗的幾筆(印前截字、重複剝除)都不等價,且被守住。
- 找不到「有行為差別卻照綠」的例子。

**② 變異範圍外的必要行為**
- 推送前的標題與尾段、`_spec_gate_front` 的順序、`--push-check` 併入位置,都有翻紅的測試。
- 預期值表裡冷門的列(`3.5 倍速`、`2026.`、NUL、U+E0041、8000 節、NFD、`[[Systems/規格閘.md]]`)在 B patch 裡都有對應斷言。

**③ 修補配對案例 G1–G4 逐列**
- G3:`_clause_id_key` 與 `int(c[1:])` 的差異模糊比對。
  - 條件:20000 組混合半形、全形、阿拉伯-印度數字、前導 0 的條款號。
  - 結果:排序完全相同。
- G2:疑似變體只會少報(拿掉反引號後不帶冒號、等號、數字的),不會漏報該報的。
  - ``[`scope`:1]``、`[`scope` 1]`、`[sc`o`pe=1]` 都照報;``[`scope` of work]``、`[sc`o`pe]` 不報。
  - 例外只有 I1。
- r3 測試「行尾 ``[sc`o`pe`` 改成不報」的理由成立。
  - 沒反引號的行尾 `[scope` 本來就不報,計劃〈用詞〉已補一句同樣寫法。
- G1、G4 各有測試,我沒找到破口。

**④ 文件與合約**
- 〈範圍〉〈天花板〉與 Systems/規格閘、skills(lumos-code-loop 的變異改法三類)跟程式一致,沒找到對不上的句子。
- 固定席圖譜鏡頭:
  - 鏡頭檔裡的固定席主要是 `lumos-cli-read`、`guard-kill`、`bound-tests-gate` 等 INVARIANT 節點,以及推送閘相關節點。
  - 這份 diff 沒碰它們宣稱的行為或合約。
  - 殘留索引那題因鏡頭超時沒算出來。
  - 我沒有改問答編號或殘留決策,對「重問」一題答:無影響。

**⑤ 指令**
- `python3.14 scripts/lumos spec-gate 條款回指範圍_計劃 --no-run`:範圍覆蓋 ✓(6 項)、條款綁定 26/26、預期值表 110 列。
- `spec-trace`:26 條全綁,範圍項 1–6 各有條款或免條款。

**環境**
- 我的紅燈測試在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 留了 `gctl-run-*` 暫存現場。
- 那裡有幾百個,混有別的會談的,無法確認哪些是我的,所以沒刪。
- 我的臨時目錄已用規定的那一行刪除。

最嚴重 severity:minor;blocking 共 0 條
