import SwiftUI

/// The photo to search, with an optional piece of it chosen by dragging a rectangle across it.
struct CropCanvas: View {
    let image: NSImage
    @Binding var crop: CGRect?   // 0…1 inside the photo

    @State private var dragStart: CGPoint?

    var body: some View {
        GeometryReader { geometry in
            let frame = fitted(image.size, in: geometry.size)
            ZStack(alignment: .topLeading) {
                Image(nsImage: image)
                    .resizable()
                    .frame(width: frame.width, height: frame.height)
                    .offset(x: frame.minX, y: frame.minY)
                if let crop {
                    let rect = CGRect(x: frame.minX + crop.minX * frame.width, y: frame.minY + crop.minY * frame.height,
                                      width: crop.width * frame.width, height: crop.height * frame.height)
                    Path { path in
                        path.addRect(frame)
                        path.addRect(rect)
                    }
                    .fill(Color.black.opacity(0.5), style: FillStyle(eoFill: true))
                    Rectangle()
                        .strokeBorder(Color.white, lineWidth: 1.5)
                        .frame(width: rect.width, height: rect.height)
                        .offset(x: rect.minX, y: rect.minY)
                        .shadow(color: .black.opacity(0.4), radius: 2)
                }
            }
            .contentShape(Rectangle())
            .gesture(DragGesture(minimumDistance: 4)
                .onChanged { value in
                    let start = dragStart ?? value.startLocation
                    dragStart = start
                    crop = normalized(from: start, to: value.location, in: frame)
                }
                .onEnded { _ in
                    dragStart = nil
                    if let crop, crop.width < 0.03 || crop.height < 0.03 { self.crop = nil }
                })
        }
        .accessibilityLabel(Text(String(localized: "Photo to search. Drag across it to search only a piece.")))
    }

    private func fitted(_ size: CGSize, in box: CGSize) -> CGRect {
        guard size.width > 0, size.height > 0 else { return CGRect(origin: .zero, size: box) }
        let scale = min(box.width / size.width, box.height / size.height)
        let width = size.width * scale, height = size.height * scale
        return CGRect(x: (box.width - width) / 2, y: (box.height - height) / 2, width: width, height: height)
    }

    private func normalized(from a: CGPoint, to b: CGPoint, in frame: CGRect) -> CGRect {
        func clamp(_ p: CGPoint) -> CGPoint {
            CGPoint(x: min(max(p.x, frame.minX), frame.maxX), y: min(max(p.y, frame.minY), frame.maxY))
        }
        let p = clamp(a), q = clamp(b)
        return CGRect(x: (min(p.x, q.x) - frame.minX) / frame.width, y: (min(p.y, q.y) - frame.minY) / frame.height,
                      width: abs(q.x - p.x) / frame.width, height: abs(q.y - p.y) / frame.height)
    }
}
