plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}
// 畫面程式放在別處,用 -PappDir=<資料夾> 指過來;同一支蒐集程式不改就能接不同畫面
val appDir = (findProperty("appDir") ?: error("要給 -PappDir")).toString()
android {
    namespace = "com.example.lab"
    compileSdk = 36
    defaultConfig { applicationId = "com.example.lab"; minSdk = 26; targetSdk = 36 }
    buildFeatures { compose = true }
    sourceSets["main"].java.setSrcDirs(listOf("$appDir/java"))
    sourceSets["main"].kotlin.setSrcDirs(listOf("$appDir/java"))
    sourceSets["main"].assets.setSrcDirs(listOf("$appDir/assets"))
    testOptions.unitTests.isIncludeAndroidResources = true
    testOptions.unitTests.all {
        it.maxHeapSize = "3g"
        for (k in listOf("out", "golden", "crops", "cases", "states", "mode", "tap")) it.systemProperty("lab.$k", (findProperty(k) ?: "").toString())
        it.systemProperty("robolectric.pixelCopyRenderMode", "hardware")
        it.outputs.upToDateWhen { false }
    }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
}
kotlin { jvmToolchain(17) }
dependencies {
    val bom = platform("androidx.compose:compose-bom:2025.10.01")
    implementation(bom)
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.activity:activity-compose:1.10.1")
    testImplementation(bom)
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.robolectric:robolectric:4.16")
    testImplementation("androidx.compose.ui:ui-test-junit4")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
    testImplementation("io.github.takahirom.roborazzi:roborazzi:1.84.0")
    testImplementation("io.github.takahirom.roborazzi:roborazzi-compose:1.84.0")
    testImplementation("io.github.takahirom.roborazzi:roborazzi-accessibility-check:1.84.0")   // 沒用到它,但少了它 androidx.test 會解析到本機沒有的版本
}
