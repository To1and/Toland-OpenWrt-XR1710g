// SPDX-License-Identifier: GPL-2.0-only
// Local Wi-Fi metadata only. No network scan, location request or router login.
import CoreWLAN
import Foundation
import IOKit

// Some macOS versions omit CoreWLAN's country code. Keep the driver observation
// separate and never substitute an unrelated interface's country code.
func driverCountry(for device: String) -> String? {
    var iterator: io_iterator_t = 0
    guard IOServiceGetMatchingServices(kIOMainPortDefault,
            IOServiceMatching("IOUserNetworkWLAN"), &iterator) == KERN_SUCCESS else { return nil }
    defer { IOObjectRelease(iterator) }
    while case let entry = IOIteratorNext(iterator), entry != 0 {
        defer { IOObjectRelease(entry) }
        func property(_ key: String) -> AnyObject? {
            IORegistryEntryCreateCFProperty(entry, key as CFString, kCFAllocatorDefault, 0)?
                .takeRetainedValue()
        }
        guard let prefix = property("IOInterfaceNamePrefix") as? String,
              let unit = property("IOInterfaceUnit") as? Int,
              "\(prefix)\(unit)" == device else { continue }
        return property("IO80211CountryCode") as? String
    }
    return nil
}

guard let wifi = CWWiFiClient.shared().interface(), let name = wifi.interfaceName else {
    print("Wi-Fi interface unavailable")
    exit(1)
}
let bands: [(CWChannelBand, String)] = [(.band2GHz, "2.4"), (.band5GHz, "5"), (.band6GHz, "6")]
let widths: [CWChannelWidth: Int] = [.width20MHz: 20, .width40MHz: 40, .width80MHz: 80, .width160MHz: 160]
print("interface=\(name) corewlan_country=\(wifi.countryCode() ?? "unknown") driver_country=\(driverCountry(for: name) ?? "unknown")")
if let current = wifi.wlanChannel() {
    let band = bands.first { $0.0 == current.channelBand }?.1 ?? "unknown"
    let width = widths[current.channelWidth].map(String.init) ?? "unknown"
    print("band_GHz=\(band) channel=\(current.channelNumber) width_MHz=\(width)")
} else {
    print("current_channel=unknown")
}
guard let supported = wifi.supportedWLANChannels(), !supported.isEmpty else {
    print("supported_channels=unknown")
    exit(2)
}
for (band, label) in bands {
    let numbers = Set(supported.filter { $0.channelBand == band }.map { $0.channelNumber }).sorted()
    print("band_GHz=\(label) count=\(numbers.count) channels=\(numbers.map(String.init).joined(separator: ","))")
}
