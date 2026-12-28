using System.Diagnostics;
using System.Net.NetworkInformation;
using System.Windows;
namespace PataPlug.WiFi;
public partial class MainWindow : Window
{
 public MainWindow(){InitializeComponent();Loaded+=async(_,_)=>await RefreshStatus();}
 private async Task RefreshStatus()
 {
  StatusText.Text="Checking network interfaces…";
  var lines=new List<string>();
  foreach(var nic in NetworkInterface.GetAllNetworkInterfaces().Where(n=>n.OperationalStatus==OperationalStatus.Up))
  {
   var stats=nic.GetIPv4Statistics();
   lines.Add($"• {nic.Name} ({nic.NetworkInterfaceType}) — received {Format(stats.BytesReceived)}, sent {Format(stats.BytesSent)}");
  }
  DetailsText.Text=lines.Count==0?"No active network interfaces were found.":string.Join(Environment.NewLine,lines);
  try
  {
   var psi=new ProcessStartInfo("netsh","wlan show drivers"){RedirectStandardOutput=true,UseShellExecute=false,CreateNoWindow=true};
   using var p=Process.Start(psi);
   if(p is null){CapabilityText.Text="Unable to query WLAN driver.";StatusText.Text="Capability check unavailable.";return;}
   var output=await p.StandardOutput.ReadToEndAsync();await p.WaitForExitAsync();
   var supported=output.Contains("Hosted network supported",StringComparison.OrdinalIgnoreCase);
   CapabilityText.Text=supported?"Legacy hosted-network capability reported by driver. Windows Mobile Hotspot remains system-managed.":"Windows Mobile Hotspot capability is controlled by Windows and the installed driver.";
   StatusText.Text="Network interfaces detected. Hotspot state is controlled by Windows.";
  }
  catch(Exception ex){CapabilityText.Text="WLAN capability query unavailable: "+ex.Message;StatusText.Text="Partial network diagnostics available.";}
 }
 private static string Format(long bytes)=>bytes<1024?$"{bytes} B":bytes<1024*1024?$"{bytes/1024d:0.0} KB":$"{bytes/1024d/1024d:0.0} MB";
 private async void Refresh_Click(object sender,RoutedEventArgs e)=>await RefreshStatus();
 private void OpenSettings_Click(object sender,RoutedEventArgs e)
 {try{Process.Start(new ProcessStartInfo("ms-settings:network-mobilehotspot"){UseShellExecute=true});}catch(Exception ex){MessageBox.Show(ex.Message,"Unable to open Windows hotspot settings");}}
}
