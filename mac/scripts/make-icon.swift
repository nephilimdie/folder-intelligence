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
// grease-pencil loop around the middle frame
let loop = NSBezierPath()
let c = NSRect(x: 372, y: 382, width: 280, height: 262)
func p(_ x: CGFloat, _ y: CGFloat) -> NSPoint { NSPoint(x: c.minX + c.width * x, y: c.minY + c.height * (1 - y)) }
loop.move(to: p(0.04, 0.62))
loop.curve(to: p(0.48, 0.02), controlPoint1: p(-0.02, 0.12), controlPoint2: p(0.2, -0.02))
loop.curve(to: p(1.0, 0.46), controlPoint1: p(0.8, 0.05), controlPoint2: p(1.03, 0.1))
loop.curve(to: p(0.52, 0.99), controlPoint1: p(0.99, 0.92), controlPoint2: p(0.8, 1.02))
loop.curve(to: p(0.0, 0.52), controlPoint1: p(0.2, 0.98), controlPoint2: p(-0.02, 0.9))
loop.curve(to: p(0.12, 0.1), controlPoint1: p(0.0, 0.3), controlPoint2: p(0.05, 0.18))
loop.lineWidth = 22; loop.lineCapStyle = .round; loop.lineJoinStyle = .round
rgb(0xD7263D).setStroke(); loop.stroke()
image.unlockFocus()
let tiff = image.tiffRepresentation!
let png = NSBitmapImageRep(data: tiff)!.representation(using: .png, properties: [:])!
try! png.write(to: URL(fileURLWithPath: CommandLine.arguments[1]))
