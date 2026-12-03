import SwiftUI

/// A loop drawn by hand with a china marker: slightly uneven, the end overshooting the start,
/// the way a photographer circles the keeper on a contact sheet.
/// Each frame's loop is a little different (seeded by its number), like a real hand.
struct GreasePencilLoop: Shape {
    var seed = 0

    func path(in rect: CGRect) -> Path {
        let x = rect.minX, y = rect.minY, w = rect.width, h = rect.height
        var step = 0
        func wobble() -> CGFloat {   // stable pseudo-random offset in ±1.5% of the size
            step += 1
            let v = sin(Double(seed) * 12.9898 + Double(step) * 78.233) * 43_758.5453
            return CGFloat(v - v.rounded(.down)) * 0.03 - 0.015
        }
        func point(_ px: CGFloat, _ py: CGFloat) -> CGPoint {
            CGPoint(x: x + w * (px + wobble() * 0.4), y: y + h * (py + wobble() * 2))
        }

        var path = Path()
        path.move(to: point(0.035, 0.62))
        path.addCurve(to: point(0.48, 0.03), control1: point(0.0, 0.14), control2: point(0.2, 0.0))
        path.addCurve(to: point(0.996, 0.46), control1: point(0.78, 0.06), control2: point(1.0, 0.1))
        path.addCurve(to: point(0.52, 0.985), control1: point(0.992, 0.9), control2: point(0.8, 1.0))
        path.addCurve(to: point(0.012, 0.52), control1: point(0.2, 0.975), control2: point(0.0, 0.9))
        path.addCurve(to: point(0.1, 0.12), control1: point(0.018, 0.3), control2: point(0.05, 0.2))
        return path
    }
}
