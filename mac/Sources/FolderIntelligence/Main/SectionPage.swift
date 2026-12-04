import SwiftUI

/// A section's page: its header, then the work. Every section is built this way.
struct SectionPage<Content: View, Trailing: View>: View {
    let section: AppSection
    @ViewBuilder var trailing: () -> Trailing
    @ViewBuilder var content: () -> Content

    var body: some View {
        VStack(spacing: 0) {
            PageHeader(section: section, trailing: trailing)
            Divider()
            // the page takes the room the window gives it, never asks for more (a tall page would
            // otherwise push the whole window, sidebar included, out of place)
            content()
                .frame(minWidth: 0, maxWidth: .infinity, minHeight: 0, maxHeight: .infinity)
                .clipped()
        }
        .background(Palette.paper)
        .tint(section.tint)
    }
}

extension SectionPage where Trailing == EmptyView {
    init(section: AppSection, @ViewBuilder content: @escaping () -> Content) {
        self.init(section: section, trailing: { EmptyView() }, content: content)
    }
}
