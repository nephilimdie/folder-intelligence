// Draws the app icon: a strip of contact-sheet film on photographic paper, the middle frame
// circled in red grease pencil. Usage: swift make-icon.swift <out.png>
import AppKit

let size: CGFloat = 1024
let image = NSImage(size: NSSize(width: size, height: size))
image.lockFocus()
func rgb(_ hex: Int, _ alpha: CGFloat = 1) -> NSColor {
    NSColor(srgbRed: CGFloat((hex >> 16) & 0xFF) / 255, green: CGFloat((hex >> 8) & 0xFF) / 255,
            blue: CGFloat(hex & 0xFF) / 255, alpha: alpha)
}
// paper squircle (macOS icon grid: 824 pt body, centred)
let body = NSRect(x: 100, y: 100, width: 824, height: 824)
let paper = NSBezierPath(roundedRect: body, xRadius: 185, yRadius: 185)
NSGraphicsContext.saveGraphicsState()
let shadow = NSShadow(); shadow.shadowColor = rgb(0x000000, 0.28); shadow.shadowBlurRadius = 28; shadow.shadowOffset = NSSize(width: 0, height: -12)
shadow.set()
NSGradient(starting: rgb(0xFAF8F2), ending: rgb(0xE9E4D7))!.draw(in: paper, angle: -90)
NSGraphicsContext.restoreGraphicsState()
// film strip
paper.addClip()
let strip = NSRect(x: 100, y: 330, width: 824, height: 364)
rgb(0x161615).setFill(); strip.fill()
rgb(0xF4F1EA, 0.9).setFill()
for i in 0..<9 {
    let x = 126 + CGFloat(i) * 88
    NSBezierPath(roundedRect: NSRect(x: x, y: 650, width: 44, height: 26), xRadius: 6, yRadius: 6).fill()
    NSBezierPath(roundedRect: NSRect(x: x, y: 348, width: 44, height: 26), xRadius: 6, yRadius: 6).fill()
}
// three frames: prints of different tones
let tones = [0x8E9AA3, 0xC9C2B0, 0x6F7F74]
for (i, tone) in tones.enumerated() {
    let frame = NSRect(x: 140 + CGFloat(i) * 252, y: 400, width: 224, height: 224)
    NSGradient(starting: rgb(tone).blended(withFraction: 0.25, of: .white)!, ending: rgb(tone))!
        .draw(in: NSBezierPath(rect: frame), angle: -90)
    // a horizon and a sun: something photographed
    rgb(0xFFFFFF, 0.35).setFill()
    NSBezierPath(ovalIn: NSRect(x: frame.minX + 130, y: frame.minY + 130, width: 50, height: 50)).fill()
    rgb(0x000000, 0.18).setFill()
    NSBezierPath(rect: NSRect(x: frame.minX, y: frame.minY, width: frame.width, height: 70)).fill()
}
// the chosen print, lifted off the strip: a white border and a soft shadow
NSGraphicsContext.saveGraphicsState()
let lift = NSShadow(); lift.shadowColor = rgb(0x000000, 0.45); lift.shadowBlurRadius = 26; lift.shadowOffset = NSSize(width: 0, height: -10)
lift.set()
rgb(0xFFFFFF).setFill()
NSBezierPath(roundedRect: NSRect(x: 372, y: 382, width: 280, height: 260), xRadius: 8, yRadius: 8).fill()
NSGraphicsContext.restoreGraphicsState()
let chosen = NSRect(x: 388, y: 398, width: 248, height: 228)
NSGradient(starting: rgb(0xE9E2D0), ending: rgb(0xB9AF98))!.draw(in: NSBezierPath(rect: chosen), angle: -90)
rgb(0xFFFFFF, 0.45).setFill()
NSBezierPath(ovalIn: NSRect(x: chosen.minX + 146, y: chosen.minY + 140, width: 54, height: 54)).fill()
rgb(0x000000, 0.16).setFill()
NSBezierPath(rect: NSRect(x: chosen.minX, y: chosen.minY, width: chosen.width, height: 76)).fill()
image.unlockFocus()
let tiff = image.tiffRepresentation!
let png = NSBitmapImageRep(data: tiff)!.representation(using: .png, properties: [:])!
try! png.write(to: URL(fileURLWithPath: CommandLine.arguments[1]))
