using System.Diagnostics;
using System.Net.NetworkInformation;
using System.Text;
using System.Windows;
using Windows.Networking.Connectivity;
using Windows.Networking.NetworkOperators;

namespace PataPlug.WiFi;

public partial class MainWindow : Window
{
    private NetworkOperatorTetheringManager? _tethering;
    private readonly Dictionary<string, (long Received, long Sent)> _last = new();

    public MainWindow()
    {
        InitializeComponent();
        Loaded += async (_, _) => await RefreshStatus();
    }

    private async Task RefreshStatus()
    {
        StatusText.Text = "Checking Windows tethering and network state…";
        var details = new StringBuilder();
        var active = NetworkInformation.GetInternetConnectionProfile();
        InternetText.Text = active?.GetNetworkConnectivityLevel().ToString() ?? "No active profile";
        details.AppendLine(active is null ? "No default internet connection profile was found." : $"Internet profile: {active.ProfileName}");
        details.AppendLine($"Connectivity: {InternetText.Text}");

        var adapters = NetworkInterface.GetAllNetworkInterfaces()
            .Where(n => n.OperationalStatus == OperationalStatus.Up && n.NetworkInterfaceType != NetworkInterfaceType.Loopback)
            .ToList();
        long received = 0, sent = 0;
        foreach (var nic in adapters)
        {
            var stats = nic.GetIPv4Statistics();
            received += stats.BytesReceived;
            sent += stats.BytesSent;
            details.AppendLine($"• {nic.Name} ({nic.NetworkInterfaceType}) — {Format(stats.BytesReceived)} received / {Format(stats.BytesSent)} sent");
        }
        TrafficText.Text = $"{Format(received)} ↓  /  {Format(sent)} ↑";
        details.AppendLine($"Active adapters: {adapters.Count}");

        try
        {
            _tethering = active is null ? null : NetworkOperatorTetheringManager.CreateFromConnectionProfile(active);
            if (_tethering is null)
            {
                CapabilityText.Text = "Connect to the internet first. Windows needs an active connection profile.";
                HotspotStateText.Text = "Hotspot state: unavailable";
                StartButton.IsEnabled = false;
                StopButton.IsEnabled = false;
            }
            else
            {
                var state = _tethering.TetheringOperationalState;
                HotspotStateText.Text = $"Hotspot state: {state}";
                CapabilityText.Text = "Windows native tethering controls are available.";
                StartButton.IsEnabled = state != TetheringOperationalState.On;
                StopButton.IsEnabled = state == TetheringOperationalState.On;
                details.AppendLine($"Windows tethering state: {state}");
                try
                {
                    var config = _tethering.GetCurrentAccessPointConfiguration();
                    details.AppendLine($"Hotspot network name: {config.Ssid}");
                    details.AppendLine("Hotspot password is not displayed by PataPlug.");
                }
                catch { details.AppendLine("Windows did not expose the current hotspot configuration."); }
                try
                {
                    var clients = _tethering.GetTetheringClients();
                    DeviceCountText.Text = $"{clients.Count} connected";
                    details.AppendLine($"Connected clients reported by Windows: {clients.Count}");
                }
                catch
                {
                    DeviceCountText.Text = "Not exposed by this Windows build";
                    details.AppendLine("This Windows build does not expose tethering client details.");
                }
            }
        }
        catch (Exception ex)
        {
            CapabilityText.Text = "Windows tethering API unavailable: " + ex.Message;
            HotspotStateText.Text = "Hotspot state: unknown";
            StartButton.IsEnabled = false;
            StopButton.IsEnabled = false;
        }
        DetailsText.Text = details.ToString();
        StatusText.Text = "System status refreshed.";
    }

    private async void Start_Click(object sender, RoutedEventArgs e)
    {
        if (_tethering is null) { await RefreshStatus(); return; }
        StartButton.IsEnabled = false;
        StatusText.Text = "Requesting hotspot start from Windows…";
        try
        {
            var result = await _tethering.StartTetheringAsync();
            StatusText.Text = $"Windows start result: {result.Status}";
        }
        catch (Exception ex) { StatusText.Text = "Windows could not start the hotspot: " + ex.Message; }
        await RefreshStatus();
    }

    private async void Stop_Click(object sender, RoutedEventArgs e)
    {
        if (_tethering is null) { await RefreshStatus(); return; }
        StopButton.IsEnabled = false;
        StatusText.Text = "Requesting hotspot stop from Windows…";
        try
        {
            var result = await _tethering.StopTetheringAsync();
            StatusText.Text = $"Windows stop result: {result.Status}";
        }
        catch (Exception ex) { StatusText.Text = "Windows could not stop the hotspot: " + ex.Message; }
        await RefreshStatus();
    }

    private void OpenSettings_Click(object sender, RoutedEventArgs e)
    {
        try { Process.Start(new ProcessStartInfo("ms-settings:network-mobilehotspot") { UseShellExecute = true }); }
        catch (Exception ex) { MessageBox.Show(ex.Message, "Unable to open Windows hotspot settings"); }
    }

    private void Update_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            Process.Start(new ProcessStartInfo("https://pataplug.onrender.com/#downloads")
            {
                UseShellExecute = true
            });
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "Unable to open PataPlug updates");
        }
    }

    private async void Refresh_Click(object sender, RoutedEventArgs e) => await RefreshStatus();
    private static string Format(long bytes) => bytes < 1024 ? $"{bytes} B" : bytes < 1024 * 1024 ? $"{bytes / 1024d:0.0} KB" : $"{bytes / 1024d / 1024d:0.0} MB";
}