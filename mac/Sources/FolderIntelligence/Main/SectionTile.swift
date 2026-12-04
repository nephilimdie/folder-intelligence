import SwiftUI

/// A section's symbol in its rounded colour tile (sidebar, page headers, crumbs).
struct SectionTile: View {
    let section: AppSection
    var size: CGFloat = 22

    var body: some View {
        Image(systemName: section.symbol)
            .font(.system(size: size * 0.52, weight: .semibold))
            .foregroundStyle(.white)
            .frame(width: size, height: size)
            .background(section.tint.gradient, in: RoundedRectangle(cornerRadius: size * 0.27, style: .continuous))
            .accessibilityHidden(true)
    }
}
