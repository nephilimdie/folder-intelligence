import SwiftUI

/// Circles around the faces found, drawn over a photo shown at any size (fractions of the photo).
struct FaceMarks: View {
    let rects: [CGRect]
    var lineWidth: CGFloat = 3

    var body: some View {
        GeometryReader { geometry in
            ForEach(Array(rects.enumerated()), id: \.offset) { _, rect in
                let w = geometry.size.width, h = geometry.size.height
                let ring = CGRect(x: rect.minX * w, y: rect.minY * h, width: rect.width * w, height: rect.height * h)
                    .insetBy(dx: -rect.width * w * 0.18, dy: -rect.height * h * 0.18)
                Ellipse()
                    .stroke(Color.white, lineWidth: lineWidth)
                    .shadow(color: .black.opacity(0.6), radius: lineWidth, x: 0, y: 0)
                    .frame(width: ring.width, height: ring.height)
                    .position(x: ring.midX, y: ring.midY)
            }
        }
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }
}
