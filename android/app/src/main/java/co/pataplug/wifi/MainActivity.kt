package co.pataplug.wifi

import android.app.Activity
import android.content.Intent
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.Bundle
import android.os.SystemClock
import android.net.TrafficStats
import android.provider.Settings
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.util.Locale

class MainActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var details: TextView
    private lateinit var rxValue: TextView
    private lateinit var txValue: TextView
    private lateinit var sessionValue: TextView
    private lateinit var chart: TrafficChart
    private var baselineRx = TrafficStats.getTotalRxBytes().coerceAtLeast(0)
    private var baselineTx = TrafficStats.getTotalTxBytes().coerceAtLeast(0)
    private var openedAt = SystemClock.elapsedRealtime()
    private val historyRx = mutableListOf<Float>()
    private val historyTx = mutableListOf<Float>()
    private val green = 0xFFB8F34B.toInt()
    private val blue = 0xFF55C9A0.toInt()
    private val ink = 0xFFF4FFF6.toInt()
    private val muted = 0xFFA7B8AD.toInt()
    private val canvas = 0xFF07110D.toInt()
    private val card = 0xFF101D17.toInt()

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
    private fun label(value: String, size: Float, color: Int, bold: Boolean = false) =
        TextView(this).apply {
            text = value; textSize = size; setTextColor(color)
            if (bold) typeface = Typeface.create("sans-serif", Typeface.BOLD)
        }
    private fun rounded(color: Int, radius: Int = 20, stroke: Int = 0) = GradientDrawable().apply {
        setColor(color); cornerRadius = dp(radius).toFloat()
        if (stroke != 0) setStroke(dp(1), stroke)
    }
    private fun cardBox() = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(18), dp(17), dp(18), dp(17))
        background = rounded(card, 20, 0xFF294035.toInt())
    }
    private fun addGap(root: LinearLayout, height: Int = 14) {
        root.addView(View(this), LinearLayout.LayoutParams(1, dp(height)))
    }
    private fun button(title: String, primary: Boolean = true, click: () -> Unit) =
        Button(this).apply {
            text = title; isAllCaps = false; textSize = 14f
            setTextColor(if (primary) 0xFF14200B.toInt() else ink)
            background = rounded(if (primary) ink else 0xFF1C3025.toInt(), 13)
            setPadding(dp(12), dp(7), dp(12), dp(7))
            setOnClickListener { click() }
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        historyRx.addAll(listOf(0f, 0f, 0f, 0f, 0f, 0f, 0f))
        historyTx.addAll(listOf(0f, 0f, 0f, 0f, 0f, 0f, 0f))
        render()
        refreshNetwork()
        refreshAnalytics()
    }

    override fun onResume() {
        super.onResume()
        if (::status.isInitialized) { refreshNetwork(); refreshAnalytics() }
    }

    private fun render() {
        window.statusBarColor = canvas
        window.navigationBarColor = canvas
        window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        val scroll = ScrollView(this).apply { setBackgroundColor(canvas); isFillViewport = true }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(16), dp(20), dp(26))
        }
        scroll.addView(root)
        val top = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
        val mark = android.widget.ImageView(this).apply {
            setImageResource(co.pataplug.wifi.R.drawable.pataplug_mark)
            layoutParams = LinearLayout.LayoutParams(dp(48), dp(48))
        }
        top.addView(mark)
        val brand = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(11), 0, 0, 0) }
        brand.addView(label("PataPlug", 23f, ink, true))
        brand.addView(label("CONNECTION WORKSPACE", 10f, muted, true))
        top.addView(brand, LinearLayout.LayoutParams(0, -2, 1f))
        top.addView(label("LIVE", 11f, green, true))
        root.addView(top)
        addGap(root, 16)
        val updateCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(14), dp(16), dp(14))
            background = rounded(0xFF17271C.toInt(), 16, 0xFF41602D.toInt())
        }
        updateCard.addView(label("PataPlug updates", 14f, green, true))
        updateCard.addView(label("Get the latest release from the official PataPlug website.", 12f, muted).apply { setPadding(0, dp(4), 0, dp(10)) })
        updateCard.addView(button("Get latest version", true) {
            try { startActivity(Intent(Intent.ACTION_VIEW, android.net.Uri.parse("https://pataplug.onrender.com/#downloads"))) } catch (_: Exception) { }
        })
        root.addView(updateCard)
        addGap(root, 18)

        val hero = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(21), dp(20), dp(20))
            background = GradientDrawable(GradientDrawable.Orientation.TL_BR,
                intArrayOf(0xFF183324.toInt(), 0xFF0C1711.toInt())).apply { cornerRadius = dp(24).toFloat() }
        }
        hero.addView(label("YOUR NETWORK", 11f, 0xFFB8F34B.toInt(), true))
        hero.addView(label("Stay connected.\nStay in control.", 27f, 0xFFFFFFFF.toInt(), true).apply { setPadding(0, dp(9), 0, dp(8)) })
        hero.addView(label("Monitor this phone's connection and open the system hotspot controls.", 13f, 0xFFA7B8AD.toInt()))
        addGap(hero, 15)
        hero.addView(button("Open hotspot settings", true) { openTetherSettings() })
        root.addView(hero)
        addGap(root, 19)

        root.addView(label("Connection status", 19f, ink, true))
        addGap(root, 10)
        val network = cardBox()
        status = label("Checking connection…", 17f, ink, true)
        details = label("Reading network details", 13f, muted)
        details.setPadding(0, dp(9), 0, dp(13))
        network.addView(status); network.addView(details)
        network.addView(button("Refresh connection", false) { refreshNetwork() })
        root.addView(network)
        addGap(root, 20)

        root.addView(label("Usage analytics", 19f, ink, true))
        root.addView(label("This phone's network activity · since this screen opened", 12f, muted).apply { setPadding(0, dp(3), 0, dp(10)) })
        val stats = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val rx = metric("DATA RECEIVED")
        rxValue = rx.second
        val tx = metric("DATA SENT")
        txValue = tx.second
        stats.addView(rx.first, LinearLayout.LayoutParams(0, -2, 1f))
        stats.addView(View(this), LinearLayout.LayoutParams(dp(10), 1))
        stats.addView(tx.first, LinearLayout.LayoutParams(0, -2, 1f))
        root.addView(stats)
        addGap(root, 10)
        val session = cardBox()
        session.addView(label("Session overview", 15f, ink, true))
        sessionValue = label("Collecting session data…", 13f, muted)
        sessionValue.setPadding(0, dp(8), 0, dp(8))
        session.addView(sessionValue)
        chart = TrafficChart()
        session.addView(chart, LinearLayout.LayoutParams(-1, dp(126)))
        session.addView(button("Refresh analytics", false) { refreshAnalytics() })
        root.addView(session)
        addGap(root, 20)

        root.addView(label("PataPlug tools", 19f, ink, true))
        addGap(root, 10)
        val tools = cardBox()
        tools.addView(toolLine("Network diagnostics", "Connection type, internet validation and local IP."))
        tools.addView(toolLine("Android hotspot settings", "Use your phone's official hotspot controls."))
        tools.addView(toolLine("Live usage snapshot", "Refresh to update this phone's sent and received data."))
        root.addView(tools)
        addGap(root, 18)
        root.addView(label("Analytics note", 14f, ink, true))
        root.addView(label("Android does not expose hotspot-forwarded traffic totals or a reliable connected-device list to ordinary apps on every phone. These figures measure this phone's own network traffic, not the data used by devices connected to its hotspot.", 12f, muted).apply { setPadding(0, dp(6), 0, 0) })
        root.addView(label("Only share connections you are authorized to use and where tethering is permitted.", 12f, 0xFFB8F34B.toInt()).apply { setPadding(0, dp(18), 0, 0) })
        setContentView(scroll)
    }

    private fun metric(title: String): Pair<LinearLayout, TextView> {
        val box = cardBox()
        box.addView(label(title, 10f, muted, true))
        val value = label("0 B", 21f, ink, true)
        value.setPadding(0, dp(7), 0, 0)
        box.addView(value)
        return Pair(box, value)
    }

    private fun toolLine(title: String, description: String): View {
        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(0, dp(3), 0, dp(12)) }
        box.addView(label(title, 14f, ink, true))
        box.addView(label(description, 12f, muted).apply { setPadding(0, dp(3), 0, 0) })
        return box
    }

    private fun openTetherSettings() {
        val intents = listOf(Intent("android.settings.TETHER_SETTINGS"), Intent(Settings.ACTION_WIRELESS_SETTINGS), Intent(Settings.ACTION_SETTINGS))
        for (intent in intents) try { startActivity(intent); return } catch (_: Exception) {}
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
            status.text = if (validated) "● Internet reachable" else if (internet) "● Connected · not validated" else "● No validated internet"
            status.setTextColor(if (validated) green else 0xFFFFC46B.toInt())
            val addresses = props?.linkAddresses?.joinToString("\n") { it.address.hostAddress ?: "" } ?: "Not available"
            details.text = "Connection: $transport\nLocal IP: $addresses\nInternet capability: " + if (internet) "Available" else "Unavailable"
        } catch (ex: Exception) {
            status.text = "Connection status unavailable"
            details.text = ex.message ?: "Android did not provide network details."
        }
    }

    private fun refreshAnalytics() {
        if (!::rxValue.isInitialized) return
        val rxNow = TrafficStats.getTotalRxBytes().coerceAtLeast(baselineRx)
        val txNow = TrafficStats.getTotalTxBytes().coerceAtLeast(baselineTx)
        val rx = (rxNow - baselineRx).coerceAtLeast(0)
        val tx = (txNow - baselineTx).coerceAtLeast(0)
        rxValue.text = formatBytes(rx)
        txValue.text = formatBytes(tx)
        val elapsed = ((SystemClock.elapsedRealtime() - openedAt) / 1000).coerceAtLeast(0)
        sessionValue.text = "Active monitoring: ${elapsed / 60} min ${elapsed % 60} sec\nTotal observed traffic: ${formatBytes(rx + tx)}"
        historyRx.removeAt(0); historyRx.add(rx.toFloat())
        historyTx.removeAt(0); historyTx.add(tx.toFloat())
        chart.invalidate()
    }

    private fun formatBytes(bytes: Long): String = when {
        bytes < 1024 -> "$bytes B"
        bytes < 1024L * 1024 -> String.format(Locale.US, "%.1f KB", bytes / 1024.0)
        bytes < 1024L * 1024 * 1024 -> String.format(Locale.US, "%.1f MB", bytes / (1024.0 * 1024))
        else -> String.format(Locale.US, "%.2f GB", bytes / (1024.0 * 1024 * 1024))
    }

    private inner class TrafficChart : View(this@MainActivity) {
        private val p = Paint(Paint.ANTI_ALIAS_FLAG)
        override fun onDraw(c: Canvas) {
            super.onDraw(c)
            val w = width.toFloat(); val h = height.toFloat()
            p.color = 0xFF294035.toInt(); p.strokeWidth = dp(1).toFloat()
            for (i in 1..3) c.drawLine(0f, h * i / 4, w, h * i / 4, p)
            val max = (historyRx + historyTx).maxOrNull()?.coerceAtLeast(1f) ?: 1f
            fun draw(values: List<Float>, color: Int) {
                p.color = color; p.strokeWidth = dp(3).toFloat(); p.strokeCap = Paint.Cap.ROUND; p.style = Paint.Style.STROKE
                val step = w / (values.size - 1).coerceAtLeast(1)
                val path = android.graphics.Path()
                values.forEachIndexed { i, v ->
                    val x = i * step; val y = h - dp(8) - (v / max) * (h - dp(16))
                    if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
                }
                c.drawPath(path, p); p.style = Paint.Style.FILL
            }
            draw(historyRx, green); draw(historyTx, blue)
        }
    }
}
