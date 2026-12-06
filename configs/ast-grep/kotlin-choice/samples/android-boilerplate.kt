// Android 框架必要呼叫樣本(新專案骨架首推正規路_計劃 範圍 2):行尾 `// HIT <列號…>` = 那條規則有節點從這一行開始;`// MISS <列號…>` = 沒有節點從這一行開始。
// 直接寫在覆寫函式本體的 super.on<大寫開頭>(…)、覆寫 onCreate 本體裡沒有接收者的 setContent/setContentView/enableEdgeToEdge 不產生 C-18 刪除壞法;
// 呼叫的引數與 lambda 裡面照掃。新檔不插進既有樣本(既有樣本的行號被挑法釘值測試釘住)。
package sample

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState) // MISS C-18
        enableEdgeToEdge() // MISS C-18
        setContent { // MISS C-18
            if (count > limit) save(count) // HIT C-1
            save(count) // HIT C-18
            Greeting("Android")
        }
        this.setContent { Foo() } // HIT C-18
        super.save() // HIT C-18
        view.setContent(x) // HIT C-18
        finishSetup()
    }

    override fun onStart() {
        super.onStart() // MISS C-18
        setContent(text) // HIT C-18
        view.onResume() // HIT C-18
        fun local() {
            super.onDestroy() // HIT C-18
            log2()
        }
        local()
    }

    fun onCreate(x: Int) {
        setContentView(x) // HIT C-18
        done()
    }

    fun other() {
        super.onCreate(null) // HIT C-18
        setContent(text) // HIT C-18
        done()
    }
}
