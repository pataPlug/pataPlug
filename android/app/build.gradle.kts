plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
android {
    namespace = "co.pataplug.wifi"
    compileSdk = 35

    defaultConfig {
        applicationId = "co.pataplug.wifi"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }
}
