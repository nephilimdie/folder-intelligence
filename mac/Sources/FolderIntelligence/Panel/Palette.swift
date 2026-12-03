import AppKit
import SwiftUI

/// The contact sheet in two lights. Light: photographic paper and ink. Dark: the darkroom, warm
/// near-black with the film band blacker still, and red only as the safelight on the chosen file.
enum Palette {
    static let paper = dynamic(light: 0xF4F1EA, dark: 0x1C1A17)
    static let ink = dynamic(light: 0x1B1B1A, dark: 0xECE6D8)
    static let muted = dynamic(light: 0x5E5C57, dark: 0xA59F92)
    static let hairline = dynamic(light: 0xE0DACC, dark: 0x312E29)
    static let rim = dynamic(light: 0xD9D3C4, dark: 0x3D3933)       // the sheet's outline on any desktop
    static let hover = dynamic(light: 0xECE7DB, dark: 0x23211D)
    static let lifted = dynamic(light: 0xFCFBF7, dark: 0x2B2824)    // the chosen print, lifted off the sheet
    static let liftedEdge = dynamic(light: 0xE2DCCE, dark: 0x403C36)
    static let keyCap = dynamic(light: 0xE6E0D2, dark: 0x2D2A26)
    static let mark = dynamic(light: 0x1B1B1A, dark: 0xEE5A62)      // chosen number and caret: ink; safelight in the dark
    static let frameNumber = dynamic(light: 0x6E6A62, dark: 0x8F8A80)
    static let edge = dynamic(light: 0x141414, dark: 0x070606)
    static let edgeText = dynamic(light: 0xCFCABD, dark: 0xB3AC9D)
    static let sprocket = dynamic(light: 0x34332F, dark: 0x2F2C28)
    static let print = dynamic(light: 0xFFFFFF, dark: 0xF2EEE4)

    private static func dynamic(light: Int, dark: Int) -> Color {
        Color(nsColor: NSColor(name: nil) { appearance in
            let isDark = appearance.bestMatch(from: [.darkAqua, .aqua]) == .darkAqua
            return color(isDark ? dark : light)
        })
    }

    private static func color(_ hex: Int) -> NSColor {
        NSColor(srgbRed: CGFloat((hex >> 16) & 0xFF) / 255, green: CGFloat((hex >> 8) & 0xFF) / 255,
                blue: CGFloat(hex & 0xFF) / 255, alpha: 1)
    }
}
