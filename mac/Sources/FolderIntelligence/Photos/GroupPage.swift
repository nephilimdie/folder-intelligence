import SwiftUI

/// The photos of a face without a name yet: check them, take off the wrong ones, then name it.
struct GroupPage: View {
    @ObservedObject var store: PhotosStore
    let group: FaceGroupItem
    let preview: ([FileHit], Int) -> Void   // the system Quick Look; here the face preview is used instead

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
            }, remove: (String(localized: "Not this person"), { store.remove($0, from: group) }))
        }
    }
}
