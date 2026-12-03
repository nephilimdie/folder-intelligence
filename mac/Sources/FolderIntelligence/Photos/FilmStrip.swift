import SwiftUI

/// The thin black band of the contact sheet, here as the edge between the tabs and the work.
struct FilmStrip: View {
    var body: some View {
        GeometryReader { geometry in
            Path { path in
                var x: CGFloat = 12
                while x + 9 < geometry.size.width {
                    path.addRoundedRect(in: CGRect(x: x, y: 4, width: 9, height: 6), cornerSize: CGSize(width: 1.2, height: 1.2))
                    x += 15
                }
            }
            .fill(Palette.sprocket)
        }
        .frame(height: 14)
        .frame(maxWidth: .infinity)
        .background(Palette.edge)
        .accessibilityHidden(true)
    }
}
