package co.pataplug.wifi

import android.app.Activity
import android.content.Intent
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.Bundle
import android.provider.Settings
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable

class MainActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var details: TextView
    private lateinit var hotspotState: TextView
    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        render()
        refreshNetwork()
    }

    override fun onResume() {
        super.onResume()
        if (::status.isInitialized) refreshNetwork()
    }

    private fun text(value: String, size: Float, color: Int, bold: Boolean = false) =
        TextView(this).apply {
            text = value
            textSize = size
            setTextColor(color)
            if (bold) typeface = Typeface.DEFAULT_BOLD
        }

    private fun panel() = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(18), dp(18), dp(18), dp(18))
        background = GradientDrawable().apply {
            setColor(Color.rgb(27, 29, 40))
            cornerRadius = dp(18).toFloat()
        }
    }

    private fun action(label: String, onClick: () -> Unit) = Button(this).apply {
        text = label
        isAllCaps = false
        setOnClickListener { onClick() }
    }

    private fun render() {
        window.statusBarColor = Color.rgb(14, 16, 23)
        window.navigationBarColor = Color.rgb(14, 16, 23)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(22), dp(34), dp(22), dp(20))
            setBackgroundColor(Color.rgb(14, 16, 23))
        }
        root.addView(text("PataPlug", 30f, Color.WHITE, true))
        root.addView(text("WI-FI CONTROL CENTER", 11f, Color.LTGRAY).apply { setPadding(0, dp(3), 0, dp(22)) })

        val hot = panel()
        hot.addView(text("Your hotspot", 21f, Color.WHITE, true))
        hotspotState = text("Hotspot status is controlled by Android.", 14f, Color.LTGRAY)
        hotspotState.setPadding(0, dp(10), 0, dp(14))
        hot.addView(hotspotState)
        hot.addView(action("Open hotspot controls") { openTetherSettings() })
        hot.addView(action("Open internet settings") { startActivity(Intent(Settings.ACTION_WIRELESS_SETTINGS)) })
        root.addView(hot)

        root.addView(text("Live connection", 20f, Color.WHITE, true).apply { setPadding(0, dp(22), 0, dp(10)) })
        val network = panel()
        status = text("Checking connection…", 17f, Color.WHITE, true)
        network.addView(status)
        details = text("Reading Android network capabilities.", 13f, Color.LTGRAY)
        details.setPadding(0, dp(10), 0, dp(12))
        network.addView(details)
        network.addView(action("Refresh connection") { refreshNetwork() })
        root.addView(network)

        root.addView(text("PataPlug tools", 20f, Color.WHITE, true).apply { setPadding(0, dp(22), 0, dp(10)) })
        root.addView(text(
            "• Live internet and transport checks\n• Direct access to Android hotspot controls\n• Refresh after changing hotspot settings\n• Clear compatibility guidance for your phone",
            14f, Color.LTGRAY
        ))
        root.addView(text("Why Android asks you to use system controls", 17f, Color.WHITE, true).apply { setPadding(0, dp(22), 0, dp(8)) })
        root.addView(text(
            "Android reserves hotspot activation and client management for system or privileged apps on many devices. PataPlug opens the official controls and does not pretend it started a hotspot when Android has not confirmed it.",
            13f, Color.LTGRAY
        ))
        root.addView(text(
            "Only share connections you are authorized to use and where your provider and plan permit tethering.",
            12f, Color.rgb(196, 181, 253)
        ).apply { setPadding(0, dp(22), 0, 0) })
        setContentView(root)
    }

    private fun openTetherSettings() {
        val intents = listOf(
            Intent("android.settings.TETHER_SETTINGS"),
            Intent(Settings.ACTION_WIRELESS_SETTINGS),
            Intent(Settings.ACTION_SETTINGS)
        )
        for (intent in intents) {
            try { startActivity(intent); return } catch (_: Exception) { }
        }
        hotspotState.text = "Android settings could not be opened on this device."
    }

    private fun refreshNetwork() {
        try {
            val manager = getSystemService(CONNECTIVITY_SERVICE) as ConnectivityManager
            val network = manager.activeNetwork
            val caps = network?.let { manager.getNetworkCapabilities(it) }
            val props = network?.let { manager.getLinkProperties(it) }
            val internet = caps?.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) == true
            val validated = caps?.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED) == true
            val transport = when {
                caps?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true -> "Wi-Fi"
                caps?.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) == true -> "Mobile data"
                caps?.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET) == true -> "Ethernet"
                caps?.hasTransport(NetworkCapabilities.TRANSPORT_VPN) == true -> "VPN"
                else -> "Unknown / unavailable"
            }
            status.text = if (validated) "Internet reachable" else if (internet) "Network connected; internet not validated" else "No validated internet connection"
            val addresses = props?.linkAddresses?.joinToString("\n") { it.address.hostAddress ?: "" } ?: "Not available"
            details.text = "Connection type: $transport\nLocal addresses:\n$addresses\nInternet capability: " + if (internet) "Yes" else "No"
            hotspotState.text = "Hotspot: check Android system controls for the authoritative on/off state."
        } catch (ex: Exception) {
            status.text = "Connection status unavailable"
            details.text = ex.message ?: "Android did not provide network details."
        }
    }
}
