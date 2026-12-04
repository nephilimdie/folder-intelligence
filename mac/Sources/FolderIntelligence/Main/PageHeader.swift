import SwiftUI

/// The top of every page: the section's tile, its large title and what it is for; optional controls
/// on the right. The same anatomy in every section is what makes the window read as one place.
struct PageHeader<Trailing: View>: View {
    let section: AppSection
    var title: String?
    var subtitle: String?
    @ViewBuilder var trailing: () -> Trailing

    var body: some View {
        HStack(alignment: .top, spacing: 14) {
            SectionTile(section: section, size: 44)
            VStack(alignment: .leading, spacing: 4) {
                Text(title ?? section.title)
                    .font(.system(size: 34, weight: .bold))
                    .foregroundStyle(Palette.ink)
                Text(subtitle ?? section.subtitle)
                    .font(.system(size: 13))
                    .foregroundStyle(Palette.muted)
                    .fixedSize(horizontal: false, vertical: true)
            }
            Spacer(minLength: 16)
            trailing()
        }
        .padding(.horizontal, 28)
        .padding(.top, 18)
        .padding(.bottom, 16)
    }
}

extension PageHeader where Trailing == EmptyView {
    init(section: AppSection, title: String? = nil, subtitle: String? = nil) {
        self.init(section: section, title: title, subtitle: subtitle) { EmptyView() }
    }
}
