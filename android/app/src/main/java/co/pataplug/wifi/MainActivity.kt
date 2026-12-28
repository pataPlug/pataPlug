package co.pataplug.wifi
import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable

class MainActivity : Activity() {
 private lateinit var status: TextView
 private fun dp(v:Int)= (v*resources.displayMetrics.density).toInt()
 override fun onCreate(savedInstanceState:Bundle?) { super.onCreate(savedInstanceState); render() }
 private fun render() {
  window.statusBarColor=Color.rgb(14,16,23); window.navigationBarColor=Color.rgb(14,16,23)
  val root=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL; setPadding(dp(22),dp(36),dp(22),dp(20)); setBackgroundColor(Color.rgb(14,16,23)) }
  fun text(value:String,size:Float,color:Int,bold:Boolean=false)=TextView(this).apply { text=value; textSize=size; setTextColor(color); if(bold) typeface=Typeface.DEFAULT_BOLD }
  root.addView(text("PataPlug",30f,Color.WHITE,true))
  root.addView(text("WI-FI CONTROL CENTER",11f,Color.LTGRAY).apply { setPadding(0,dp(3),0,dp(24)) })
  val panel=LinearLayout(this).apply { orientation=LinearLayout.VERTICAL; setPadding(dp(18),dp(20),dp(18),dp(20)); background=GradientDrawable().apply { setColor(Color.rgb(27,29,40));cornerRadius=dp(18).toFloat() } }
  panel.addView(text("Your hotspot",21f,Color.WHITE,true))
  status=text("Android manages hotspot activation. PataPlug will open the official system controls.",14f,Color.LTGRAY).apply { setPadding(0,dp(12),0,dp(18)) }
  panel.addView(status)
  val open=Button(this).apply { text="Open hotspot settings"; setOnClickListener { try { startActivity(Intent(Settings.ACTION_WIRELESS_SETTINGS)) } catch(_:Exception) { startActivity(Intent(Settings.ACTION_SETTINGS)) } } }
  panel.addView(open)
  root.addView(panel,LinearLayout.LayoutParams(-1,-2))
  root.addView(text("Network tools",20f,Color.WHITE,true).apply { setPadding(0,dp(24),0,dp(12)) })
  root.addView(text("•  Check connected network status\n•  Review Android hotspot controls\n•  Configure your hotspot name and password in system settings\n•  Share your network QR code using Android's built-in sharing panel where supported",14f,Color.LTGRAY))
  root.addView(text("Compatibility notice",18f,Color.WHITE,true).apply { setPadding(0,dp(24),0,dp(8)) })
  root.addView(text("Android restricts third-party hotspot control. Available controls depend on your phone, Android release and carrier. PataPlug never reports a hotspot as active unless the system confirms it.",13f,Color.LTGRAY))
  root.addView(text("Only share connections you are authorized to use and where tethering is permitted.",12f,Color.rgb(196,181,253)).apply { setPadding(0,dp(22),0,0) })
  setContentView(root)
 }
}
