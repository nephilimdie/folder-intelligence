import AppKit

/// A progress bar on the app's Dock icon while the engine works in the background, like the Finder
/// does when it copies files. It disappears when the work is done.
///
/// The view stays on the tile once it has shown a bar: removing it (contentView = nil) leaves the
/// Dock showing the last picture drawn, a bar stuck for good. It redraws the plain icon instead.
final class DockProgress: NSView {
    private var fraction: Double?

    func show(_ fraction: Double?) {
        guard fraction != self.fraction else { return }
        self.fraction = fraction
        let tile = NSApp.dockTile
        if tile.contentView !== self {
            guard fraction != nil else { return }   // nothing drawn yet: the Dock shows the icon
            tile.contentView = self
        }
        frame = NSRect(origin: .zero, size: tile.size)
        needsDisplay = true
        tile.display()
    }

    override func draw(_ dirtyRect: NSRect) {
        NSApp.applicationIconImage?.draw(in: bounds)
        guard let fraction else { return }
        let track = NSRect(x: bounds.width * 0.14, y: bounds.height * 0.1, width: bounds.width * 0.72,
                           height: bounds.height * 0.085)
        let radius = track.height / 2
        NSColor.black.withAlphaComponent(0.55).setFill()
        NSBezierPath(roundedRect: track, xRadius: radius, yRadius: radius).fill()
        let inset = track.insetBy(dx: 2, dy: 2)
        let filled = NSRect(x: inset.minX, y: inset.minY, width: max(inset.height, inset.width * fraction),
                            height: inset.height)
        NSColor.white.setFill()
        NSBezierPath(roundedRect: filled, xRadius: inset.height / 2, yRadius: inset.height / 2).fill()
    }
}
