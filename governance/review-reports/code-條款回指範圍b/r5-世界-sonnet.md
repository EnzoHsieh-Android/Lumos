severity: clean

世界-sonnet 席,世界鏡頭。三個面都沒找到「不一致而且會做錯」的地方,所以沒有 finding。業界沒有可直接對照的現成做法,我只能用相近的做法旁證。

## 一、變異運算子與等價判定:一致,有一處弱點但在已放行範圍內

- **「條件包裝」在業界有近似物。**
  - PIT 的 Remove Conditionals 把判斷式換成 TRUE 或 FALSE,Negate Conditionals 把判斷反過來。
  - Stryker 有 ConditionalExpression,把條件換成 `true` 或 `false`。
  - 把值包成 `x if cond else []` 比它們更窄:它只在條件為假時才改值。這在語意上等於「把條件強制成假」,所以算同一族。
  - 出處:https://pitest.org/quickstart/mutators 、https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/
- **「刪正則選項」和「從 `_INV_TAG_KEYS` 拿掉一個鍵」沒有同名運算子。**
  - PIT、Stryker 都沒有對應的正則運算子。Stryker.NET 和 StrykerJS 有 Regex 類變異,會刪字元類、改量詞,精神相近。
  - cargo-mutants 和 mutmut 我這次沒查到官方運算子清單,不下結論。
  - 這兩類屬於這個 repo 自己加的運算子,方向合理,不構成不一致。
- **存活怎麼判。**
  - Stryker 官方文件寫明沒有可靠方法自動偵測等價變異,也還不能標記忽略。存活就是測試仍通過。
  - 第三方的存活分流指引(定義:不存在任何輸入能讓變異與原程式表現不同)的建議做法是記下推理、排除、接受分數代價。
  - r4-mutation.md 的做法(逐個寫理由、判等價)跟這個一致。
  - 出處:https://stryker-mutator.io/docs/mutation-testing-elements/equivalent-mutants/ 、https://tessl.io/registry/testland/mutant-survival-triage
- **「36 個條件包裝判等價(該處條件必成立)」有沒有實證說會誤判:沒有直接實證。**
  - 一般文獻把等價變異偵測列為實務最大障礙,人工判等價本來就有誤判風險。這是業界通病,不是這輪新增的缺陷。
  - 要擋這種誤判,業界會把「條件必成立」落成斷言或測試。我讀不到 36 個的逐筆理由(腳本不進卷證),所以拿不出「其中某個其實不等價」的具體反例。依派工紀律不列為發現。

## 二、`_INV_TAG_KEYS` 單一來源:一致

- 兩支正則(`INV_TAG_RE` 與 `_SCOPE_FIELD_OPEN_RE`)都由同一個元組用 `"|".join` 組出來。這是 Python 文件與 DRY 常見的做法:用字串串接組正則,只維護一份。
- 注意點:`_SCOPE_FIELD_OPEN_RE` 另外接了 `manual[:：]` 與 `keeps(?=\])`,這兩支沒進共用元組。
  - 這是已寫進 WHY 的刻意設計:`manual` 要接受全形冒號,`keeps` 沒有冒號。
  - 以後新增帶冒號的鍵會自動同步,新增無冒號或特殊形的鍵(像 `keeps`、`manual`)仍要手改兩處。這是結構上的殘餘,不是這輪造成的錯。
- 我不重做「`INV_TAG_RE` 逐字不變」的實測。那是別席的火力範圍。

## 三、新增兩條 skills 規則:有對應做法,沒有反例

- **修補後對修補差異重跑變異。**
  - Google 的差異式變異(Practical Mutation Testing at Scale)只對 changelist 改到的行生成變異,並用 arid node 啟發式濾掉無生產力的變異,包含許多等價變異。
  - 這輪「只對修補差異重跑」是同一個縮小範圍的思路。差別是 Google 用覆蓋率和 AST 自動濾,這邊靠人工寫理由。
  - 沒有「修補後重跑反而更差」的反例。
  - 出處:https://arxiv.org/pdf/2102.11378v1 、https://research.google/pubs/state-of-mutation-testing-at-google/
- **派工給整行刪除指令(字面絕對路徑、不用變數與萬用字元)。**
  - 公開事故多半是變數展開出錯或 `~` 被展開。例如 `rm -rf tests/ patches/ plan/ ~/` 刪光家目錄,以及 `$TARGET_DIR` 為空時刪到上層。
  - 業界緩解方式是工作區隔離(沙箱)與權限邊界。「事先算得出目標」的字面路徑是一致的方向,且比單靠沙箱更直接。
  - 沒有反例。這個 repo 的 r4 通才席自行組成 `rm -rf /tmp/lumos-seat-work` 的事故,正好支持「給整行指令」。
  - 出處:https://www.docker.com/blog/coding-agent-horror-stories-the-rm-rf-incident/ 、https://dev.to/dmaxdev/ai-agent-guardrails-that-work-4-production-wipes-4-fixes-394o 、https://tomshardware.com/tech-industry/artificial-intelligence/claude-nukes-a-developers-700-gb-home-directory-while-testing-a-script-to-ensure-it-wouldnt-do-so-automatic-model-downgrade-may-have-contributed-to-the-screw-up
  - 出處說明:Dev.to 的 dmaxdev 那篇內容是說明性的寫法,不是已證實的事故報告,所以只當佐證。
- **字面路徑的盲點(不算 finding)。** 字面路徑能防變數展開錯誤,擋不住「把路徑寫錯成上層」。這輪靠派工詞明寫「不准刪它的上層」補上,足夠。

最嚴重 severity:clean;blocking 共 0 條

臨時目錄的刪除指令已跑完。
