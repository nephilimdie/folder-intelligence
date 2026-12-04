import AppKit

/// The menu bar version of the app icon: a folder outline with a magnifier over its corner, drawn
/// as a template so the menu bar tints it (light, dark, highlighted). Filled while the engine works.
enum MenuBarGlyph {
    static func image(working: Bool) -> NSImage {
        let image = NSImage(size: NSSize(width: 20, height: 16), flipped: false) { _ in
            NSColor.black.set()
            // the folder: body and tab
            let body = NSBezierPath(roundedRect: NSRect(x: 1.7, y: 2.2, width: 14.6, height: 9.3), xRadius: 2, yRadius: 2)
            body.lineWidth = 1.4
            if working { body.fill() } else { body.stroke() }
            NSBezierPath(roundedRect: NSRect(x: 1, y: 11, width: 6.2, height: 2.8), xRadius: 1.3, yRadius: 1.3).fill()
            // the magnifier, cut out of the folder so it reads at this size
            let lens = NSRect(x: 9.5, y: 3.5, width: 7, height: 7)
            NSGraphicsContext.current?.compositingOperation = .clear
            NSBezierPath(ovalIn: lens.insetBy(dx: -1.6, dy: -1.6)).fill()
            NSGraphicsContext.current?.compositingOperation = .sourceOver
            let ring = NSBezierPath(ovalIn: lens)
            ring.lineWidth = 1.6
            ring.stroke()
            let handle = NSBezierPath()
            handle.move(to: NSPoint(x: lens.maxX - 1, y: lens.minY + 1))
            handle.line(to: NSPoint(x: 19, y: 0.8))
            handle.lineWidth = 2
            handle.lineCapStyle = .round
            handle.stroke()
            return true
        }
        image.isTemplate = true
        return image
    }
}
