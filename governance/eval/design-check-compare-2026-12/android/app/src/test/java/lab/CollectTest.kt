package lab

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.activity.ComponentActivity
import androidx.compose.ui.semantics.*
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp
import com.github.takahirom.roborazzi.*
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.ParameterizedRobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

/**
 * 只蒐集證據,不判對照表的對錯。mode:table=元件資料加整張圖;crop=整張圖加裁圖比(Roborazzi);both=都做。
 * 裁圖清單 crops 是 json:{"情境":{"節點":外留點數}}。golden 有圖就比、沒圖就存成標準圖(只准正確版存)。
 */
@OptIn(ExperimentalTestApi::class, ExperimentalRoborazziApi::class)
@RunWith(ParameterizedRobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w440dp-h900dp-xxhdpi")
class CollectTest(private val case: String, private val state: String) {
    @get:Rule val rule = createAndroidComposeRule<ComponentActivity>()

    companion object {
        private fun p(k: String) = System.getProperty("lab.$k").orEmpty()
        private fun l(k: String) = p(k).split(",").filter { it.isNotBlank() }
        @JvmStatic @ParameterizedRobolectricTestRunner.Parameters(name = "{0}-{1}")
        fun data(): List<Array<Any>> = l("cases").flatMap { c -> l("states").map { arrayOf<Any>(c, it) } }
    }

    @Test fun collect() {
        val c = if (case.startsWith("BASE")) "" else case
        val env = labEnv(c, state); val mode = p("mode")
        rule.setContent {
            DeviceConfigurationOverride(
                DeviceConfigurationOverride.ForcedSize(DpSize(env.width.dp, env.height.dp)) then
                    DeviceConfigurationOverride.DarkMode(env.dark) then DeviceConfigurationOverride.FontScale(env.fontScale),
            ) { LabScreen(c, state) }
        }
        rule.waitForIdle()
        p("tap").split(":").let { if (it.size == 2 && it[0] == state) { rule.onNodeWithTag(it[1]).performClick(); rule.waitForIdle() } }   // 情境:要按的節點
        val out = File(p("out"), "$case-$state").apply { mkdirs() }
        File(out, "nodes.json").delete()   // 這一格重跑:中途失敗時不留上一次的
        val d = rule.density.density; val t0 = System.nanoTime()
        val nodes = JSONObject(); val full = StringBuilder()
        fun walk(n: SemanticsNode, depth: Int) {
            val pos = n.positionInRoot
            full.append(" ".repeat(depth)).append("${pos.x},${pos.y},${n.size.width},${n.size.height} ")
                .append(n.config.filterNot { it.value is AccessibilityAction<*> || it.value is Function<*> }.map { "${it.key.name}=${it.value}" }.sorted()).append('\n')
            n.config.getOrNull(SemanticsProperties.TestTag)?.let { tag ->
                val o = JSONObject()
                o.put("frame", JSONArray(listOf(pos.x / d, pos.y / d, n.size.width / d, n.size.height / d)))
                val b = n.boundsInRoot; o.put("shown", JSONArray(listOf(b.left / d, b.top / d, b.width / d, b.height / d)))
                o.put("text", n.config.getOrNull(SemanticsProperties.Text)?.joinToString("") { it.text })
                o.put("label", n.config.getOrNull(SemanticsProperties.ContentDescription)?.joinToString(""))
                o.put("click", n.config.contains(SemanticsActions.OnClick))
                o.put("enabled", !n.config.contains(SemanticsProperties.Disabled))
                val r = mutableListOf<TextLayoutResult>()
                n.config.getOrNull(SemanticsActions.GetTextLayoutResult)?.action?.invoke(r)
                r.firstOrNull()?.let { t ->
                    val s = t.layoutInput.style
                    o.put("fontSize", s.fontSize.value.toDouble()); o.put("fontWeight", s.fontWeight?.weight ?: 400)
                    if (s.lineHeight.isSp) o.put("lineHeight", s.lineHeight.value.toDouble())
                    o.put("strike", s.textDecoration?.contains(TextDecoration.LineThrough) == true)
                    o.put("color", JSONArray(listOf(s.color.red, s.color.green, s.color.blue, s.color.alpha).map { Math.round(it * 255) }))
                    o.put("lines", t.lineCount)
                    o.put("truncated", t.didOverflowHeight || (0 until t.lineCount).any { t.isLineEllipsized(it) })
                }
                nodes.put(tag, if (nodes.has(tag)) nodes.getJSONObject(tag).put("dup", true) else o)
            }
            n.children.forEach { walk(it, depth + 1) }
        }
        walk(rule.onRoot(useUnmergedTree = true).fetchSemanticsNode(), 0)
        val t1 = System.nanoTime()
        val shot = File(out, "shot.png")
        rule.onRoot().captureRoboImage(shot.path, roborazziOptions = RoborazziOptions(taskType = RoborazziTaskType.Record))
        val t2 = System.nanoTime()
        val crops = JSONObject()
        if (mode != "table") {
            val bmp = BitmapFactory.decodeFile(shot.path)
            val list = JSONObject(File(p("crops")).readText()).optJSONObject(state) ?: JSONObject()
            for (k in list.keys()) {
                val f = nodes.optJSONObject(k)?.getJSONArray("frame")
                if (f == null) { crops.put(k, "缺"); continue }
                val m = list.getDouble(k)
                fun px(v: Double, max: Int) = Math.round(v * d).toInt().coerceIn(0, max)
                val x0 = px(f.getDouble(0) - m, bmp.width); val y0 = px(f.getDouble(1) - m, bmp.height)
                val x1 = px(f.getDouble(0) + f.getDouble(2) + m, bmp.width); val y1 = px(f.getDouble(1) + f.getDouble(3) + m, bmp.height)
                if (x1 <= x0 || y1 <= y0) { crops.put(k, "看不到"); continue }
                val cut = Bitmap.createBitmap(bmp, x0, y0, x1 - x0, y1 - y0)
                val g = File(p("golden"), "$state-$k.png")
                if (!g.exists()) {
                    // 只有正確版准存。別的版本照實寫「沒標準圖」,由判定程式看正確版是不是本來就看不到它,不是就停
                    if (!case.startsWith("BASE")) { crops.put(k, "沒標準圖"); continue }
                    g.parentFile!!.mkdirs(); val half = File(g.path + ".tmp")
                    half.outputStream().use { cut.compress(Bitmap.CompressFormat.PNG, 100, it) }
                    check(half.renameTo(g)) { "標準圖存不進去 $g" }   // 寫完才改名,中斷不會留下半張
                    crops.put(k, "新存"); continue
                }
                val res = JSONObject()
                for (th in listOf(0.01f, 0.005f, 0.001f)) {
                    val e = runCatching {
                        cut.captureRoboImage(g.path, RoborazziOptions(taskType = RoborazziTaskType.Verify,
                            compareOptions = RoborazziOptions.CompareOptions(outputDirectoryPath = File(out, "diff").path, changeThreshold = th)))
                    }.exceptionOrNull()
                    res.put(th.toString(), if (e == null) "ok" else if (e is AssertionError) "red" else "error ${e.javaClass.simpleName} ${e.message}")
                }
                crops.put(k, res)
            }
        }
        val t3 = System.nanoTime()
        File(out, "tree.txt").writeText(full.toString())
        File(out, "nodes.json").writeText(JSONObject().put("platform", "android").put("scale", d.toDouble()).put("fontScale", env.fontScale.toDouble())
            .put("nodes", nodes).put("crops", crops).put("ms", JSONObject().put("tree", (t1 - t0) / 1e6).put("shot", (t2 - t1) / 1e6).put("crop", (t3 - t2) / 1e6)).toString(1))
    }
}
