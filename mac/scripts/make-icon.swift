// Draws the app icon. Usage: swift make-icon.swift <out.png> [lens|folder|paper]
//   lens   - a white magnifier with a small sparkle in the lens (search that understands), on blue
//   folder - a folder with a magnifier over its corner, on blue
//   paper  - a blue magnifier over lines of text, on light paper
import AppKit

let args = CommandLine.arguments
let out = args.count > 1 ? args[1] : "icon.png"
let variant = args.count > 2 ? args[2] : "folder"
let size: CGFloat = 1024

func rgb(_ hex: Int, _ alpha: CGFloat = 1) -> NSColor {
    NSColor(srgbRed: CGFloat((hex >> 16) & 0xFF) / 255, green: CGFloat((hex >> 8) & 0xFF) / 255,
            blue: CGFloat(hex & 0xFF) / 255, alpha: alpha)
}

/// The magnifier: a ring and a rounded handle going down to the right.
func magnifier(center: NSPoint, radius: CGFloat, stroke: CGFloat, color: NSColor) {
    color.setStroke()
    let ring = NSBezierPath(ovalIn: NSRect(x: center.x - radius, y: center.y - radius, width: radius * 2, height: radius * 2))
    ring.lineWidth = stroke
    ring.stroke()
    let handle = NSBezierPath()
    let start = NSPoint(x: center.x + radius * 0.72 + stroke * 0.2, y: center.y - radius * 0.72 - stroke * 0.2)
    handle.move(to: start)
    handle.line(to: NSPoint(x: start.x + radius * 0.78, y: start.y - radius * 0.78))
    handle.lineWidth = stroke * 1.25
    handle.lineCapStyle = .round
    handle.stroke()
}

/// A four-point sparkle (the AI's touch).
func sparkle(center: NSPoint, size s: CGFloat, color: NSColor) {
    let path = NSBezierPath()
    path.move(to: NSPoint(x: center.x, y: center.y + s))
    path.curve(to: NSPoint(x: center.x + s, y: center.y), controlPoint1: NSPoint(x: center.x + s * 0.12, y: center.y + s * 0.12),
               controlPoint2: NSPoint(x: center.x + s * 0.12, y: center.y + s * 0.12))
    path.curve(to: NSPoint(x: center.x, y: center.y - s), controlPoint1: NSPoint(x: center.x + s * 0.12, y: center.y - s * 0.12),
               controlPoint2: NSPoint(x: center.x + s * 0.12, y: center.y - s * 0.12))
    path.curve(to: NSPoint(x: center.x - s, y: center.y), controlPoint1: NSPoint(x: center.x - s * 0.12, y: center.y - s * 0.12),
               controlPoint2: NSPoint(x: center.x - s * 0.12, y: center.y - s * 0.12))
    path.curve(to: NSPoint(x: center.x, y: center.y + s), controlPoint1: NSPoint(x: center.x - s * 0.12, y: center.y + s * 0.12),
               controlPoint2: NSPoint(x: center.x - s * 0.12, y: center.y + s * 0.12))
    color.setFill()
    path.fill()
}

let image = NSImage(size: NSSize(width: size, height: size))
image.lockFocus()
// macOS icon grid: an 824 pt squircle, centred, with a soft shadow
let body = NSRect(x: 100, y: 100, width: 824, height: 824)
let squircle = NSBezierPath(roundedRect: body, xRadius: 185, yRadius: 185)
NSGraphicsContext.saveGraphicsState()
let shadow = NSShadow()
shadow.shadowColor = rgb(0x000000, 0.25)
shadow.shadowBlurRadius = 28
shadow.shadowOffset = NSSize(width: 0, height: -12)
shadow.set()
switch variant {
case "paper": NSGradient(starting: rgb(0xFFFFFF), ending: rgb(0xE6ECF5))!.draw(in: squircle, angle: -90)
default: NSGradient(starting: rgb(0x5B9BFF), ending: rgb(0x1F5FE0))!.draw(in: squircle, angle: -90)
}
NSGraphicsContext.restoreGraphicsState()
squircle.addClip()

switch variant {
case "folder":
    // the folder: tab and body in white, a little translucent so the blue breathes through
    let folder = NSBezierPath()
    folder.appendRoundedRect(NSRect(x: 232, y: 300, width: 560, height: 380), xRadius: 54, yRadius: 54)
    folder.appendRoundedRect(NSRect(x: 232, y: 620, width: 230, height: 110), xRadius: 40, yRadius: 40)
    rgb(0xFFFFFF, 0.95).setFill()
    folder.fill()
    // the magnifier over its corner, with a blue ring behind it so it reads on the white
    magnifier(center: NSPoint(x: 600, y: 470), radius: 120, stroke: 70, color: rgb(0x1F5FE0))
    magnifier(center: NSPoint(x: 600, y: 470), radius: 120, stroke: 40, color: rgb(0xFFFFFF))
    rgb(0x3F80F5).setFill()
    NSBezierPath(ovalIn: NSRect(x: 500, y: 370, width: 200, height: 200)).fill()
    sparkle(center: NSPoint(x: 600, y: 470), size: 52, color: .white)
case "paper":
    // lines of text, then the magnifier over them, the lens tinted
    rgb(0xB8C4D6).setFill()
    for (i, width) in [520, 440, 500, 360].enumerated() {
        NSBezierPath(roundedRect: NSRect(x: 252, y: 660 - CGFloat(i) * 86, width: CGFloat(width), height: 34),
                     xRadius: 17, yRadius: 17).fill()
    }
    rgb(0x2F6FED, 0.12).setFill()
    NSBezierPath(ovalIn: NSRect(x: 400, y: 410, width: 250, height: 250)).fill()
    magnifier(center: NSPoint(x: 525, y: 535), radius: 150, stroke: 54, color: rgb(0x2F6FED))
default:   // "lens"
    rgb(0xFFFFFF, 0.14).setFill()
    NSBezierPath(ovalIn: NSRect(x: 290, y: 400, width: 360, height: 360)).fill()
    magnifier(center: NSPoint(x: 470, y: 580), radius: 180, stroke: 64, color: .white)
    sparkle(center: NSPoint(x: 470, y: 580), size: 74, color: .white)
    sparkle(center: NSPoint(x: 548, y: 660), size: 26, color: rgb(0xFFFFFF, 0.85))
}
image.unlockFocus()

guard let tiff = image.tiffRepresentation, let bitmap = NSBitmapImageRep(data: tiff),
      let png = bitmap.representation(using: .png, properties: [:]) else { fatalError("could not draw the icon") }
try! png.write(to: URL(fileURLWithPath: out))
