import AppKit
import SwiftUI

/// The contact-sheet palette: photographic paper (light) or developed film (dark), ink, the film
/// rebate band, and one grease-pencil red kept for the chosen frame and the caret.
enum Palette {
    static let paper = dynamic(light: 0xF4F1EA, dark: 0x161615)
    static let ink = dynamic(light: 0x1B1B1A, dark: 0xECE7DA)
    static let muted = dynamic(light: 0x5E5C57, dark: 0xA39E91)
    static let hairline = dynamic(light: 0xE0DACC, dark: 0x2C2B28)
    static let hover = dynamic(light: 0xEAE5D8, dark: 0x21201D)
    static let keyCap = dynamic(light: 0xE6E0D2, dark: 0x2A2926)
    static let grease = dynamic(light: 0xD7263D, dark: 0xF0485C)
    static let frameNumber = dynamic(light: 0x6E6A62, dark: 0x8E8A80)
    static let edge = dynamic(light: 0x141414, dark: 0x0B0B0A)
    static let edgeText = dynamic(light: 0xCFCABD, dark: 0xB9B3A5)
    static let sprocket = dynamic(light: 0x34332F, dark: 0x2A2926)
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
