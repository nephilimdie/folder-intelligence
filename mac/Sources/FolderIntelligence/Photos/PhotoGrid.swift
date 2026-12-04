import SwiftUI

/// Files as prints on the sheet: a click chooses, a double click opens, space previews,
/// drag takes the file anywhere (Mail, Finder, Messages).
struct PhotoGrid: View {
    let files: [FileHit]
    let preview: ([FileHit], Int) -> Void
    var findPhoto: ((FileHit) -> Void)?
    /// On a person's photos: "Not <name>" takes the photo off them.
    var remove: (label: String, action: (FileHit) -> Void)?
    /// Under each photo: whose face it is, and a menu to give it to someone else.
    var owner: (current: String, people: [PersonItem], choose: (FileHit, PersonItem) -> Void,
                other: (FileHit) -> Void)?

    /// A click on a photo (the page shows it in its preview pane).
    var onSelect: ((FileHit) -> Void)?

    @State private var selection: Int?

    var body: some View {
        ScrollView {
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 150, maximum: 190), spacing: 18)], spacing: 20) {
                ForEach(Array(files.enumerated()), id: \.element.id) { index, file in
                    cell(file, index: index)
                }
            }
            .padding(20)
        }
        .focusable()
        .focusEffectDisabled()
        .onKeyPress(.space) {
            guard let selection else { return .ignored }
            preview(files, selection)
            return .handled
        }
        .onKeyPress(.return) {
            guard let selection, files.indices.contains(selection) else { return .ignored }
            FileActions.open(files[selection])
            return .handled
        }
        .onChange(of: files) { selection = nil }
    }

    private func cell(_ file: FileHit, index: Int) -> some View {
        let chosen = selection == index
        return VStack(alignment: .leading, spacing: 6) {
            ThumbnailView(url: file.url, size: CGSize(width: 340, height: 340), marks: file.faceRects)
                .frame(height: 150)
                .frame(maxWidth: .infinity)
            Text(file.name)
                .font(.system(size: 12, weight: .semibold))
                .foregroundStyle(Palette.ink)
                .lineLimit(1)
                .truncationMode(.middle)
            HStack(spacing: 6) {
                if let match = file.match {
                    Text(match)
                        .font(.system(size: 10.5, weight: .semibold))
                        .foregroundStyle(Palette.ink)
                        .padding(.horizontal, 6)
                        .padding(.vertical, 1)
                        .background(Palette.chip, in: Capsule())
                }
                Text(file.shortFolder)
                    .font(.system(size: 11))
                    .foregroundStyle(Palette.muted)
                    .lineLimit(1)
                    .truncationMode(.head)
            }
            if let owner {
                Menu {
                    ForEach(owner.people.filter { $0.name != owner.current }) { person in
                        Button(person.name) { owner.choose(file, person) }
                    }
                    Divider()
                    Button(String(localized: "Someone else…")) { owner.other(file) }
                } label: {
                    Text(String(localized: "It's: \(owner.current)")).font(.system(size: 11.5))
                }
                .menuStyle(.borderlessButton)
                .fixedSize()
                .help(String(localized: "Wrong face? Choose who it really is."))
            }
        }
        .padding(8)
        .background {
            RoundedRectangle(cornerRadius: 10, style: .continuous)
                .fill(chosen ? Palette.lifted : Color.clear)
                .overlay {
                    RoundedRectangle(cornerRadius: 10, style: .continuous)
                        .strokeBorder(chosen ? Palette.liftedEdge : Color.clear, lineWidth: 1)
                }
                .shadow(color: .black.opacity(chosen ? 0.10 : 0), radius: 4, y: 2)
        }
        .contentShape(Rectangle())
        .onTapGesture(count: 2) { FileActions.open(file) }
        .onTapGesture { selection = index; onSelect?(file) }
        .onDrag { NSItemProvider(contentsOf: file.url) ?? NSItemProvider() }
        .contextMenu {
            FileMenu(hit: file, open: { FileActions.open(file) }, preview: { preview(files, index) }, findPhoto: findPhoto)
            if let remove {
                Divider()
                Button(remove.label) { remove.action(file) }
            }
        }
        .overlay(alignment: .topTrailing) {
            if let remove, chosen {
                Button { remove.action(file) } label: {
                    Label(remove.label, systemImage: "person.crop.circle.badge.xmark")
                        .font(.system(size: 11, weight: .medium))
                        .padding(.horizontal, 7)
                        .padding(.vertical, 3)
                        .background(.regularMaterial, in: Capsule())
                }
                .buttonStyle(.plain)
                .padding(12)
            }
        }
        .help(file.path)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(chosen ? .isSelected : [])
        .accessibilityAction(named: Text(String(localized: "Open"))) { FileActions.open(file) }
        .accessibilityAction(named: Text(String(localized: "Quick Look"))) { preview(files, index) }
    }
}
