import SwiftUI

/// The photos of a face without a name yet: check them, take off the wrong ones, then name it.
struct GroupPage: View {
    @ObservedObject var store: PhotosStore
    let group: FaceGroupItem
    let preview: ([FileHit], Int) -> Void   // the system Quick Look; here the face preview is used instead

    @State private var confirmHide = false

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 14) {
                Button { store.show(group: nil) } label: { Label(String(localized: "People"), systemImage: "chevron.left") }
                    .buttonStyle(.borderless)
                PortraitView(store: store, group: group.id, size: 48)
                Text(String(localized: "\(store.personPhotos.count) photos"))
                    .font(.system(size: 11.5, design: .monospaced))
                    .foregroundStyle(Palette.muted)
                Spacer()
                Menu {
                    Button(String(localized: "Hide the whole face…")) { confirmHide = true }
                } label: { Image(systemName: "ellipsis.circle") }
                    .menuStyle(.borderlessButton)
                    .fixedSize()
                    .help(String(localized: "More"))
                NameField(store: store, group: group, width: 200)
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 14)
            Text(String(localized: "Choose a photo and use “Not this person” if it was grouped by mistake, then type who it is."))
                .font(.system(size: 12))
                .foregroundStyle(Palette.muted)
                .padding(.horizontal, 20)
            PhotoGrid(files: store.personPhotos, preview: { _, index in store.facePreview = index }, findPhoto: { file in
                store.tab = .search
                store.load(file.url)
            }, remove: (String(localized: "Take this photo off"), { store.remove($0, from: group) }),
            owner: (String(localized: "unnamed"), store.people, { file, other in store.assign(file, to: other) },
                    { store.assigning = $0 }))
        }
        .confirmationDialog(String(localized: "Hide the whole face (\(group.photos) photos)?"), isPresented: $confirmHide) {
            Button(String(localized: "Hide the face"), role: .destructive) { store.ignore(group) }
            Button(String(localized: "Cancel"), role: .cancel) {}
        } message: {
            Text(String(localized: "For a wrong or unrecognisable face: it leaves the list with all its photos, and similar faces will not come back. You can restore it from Hidden faces. To take off one photo only, use “Take this photo off”."))
        }
    }
}
