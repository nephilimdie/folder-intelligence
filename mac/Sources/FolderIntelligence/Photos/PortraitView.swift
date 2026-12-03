import SwiftUI

/// A face, round, as the engine cropped it from the person's clearest photo.
struct PortraitView: View {
    @ObservedObject var store: PhotosStore
    var person: Int?
    var group: Int?
    var size: CGFloat = 88

    var body: some View {
        let image = store.portraits[PhotosStore.key(person: person, group: group)]
        ZStack {
            Circle().fill(Palette.keyCap)
            if let image, image.isValid {
                Image(nsImage: image).resizable().aspectRatio(contentMode: .fill)
            } else {
                Image(systemName: "person.fill")
                    .font(.system(size: size * 0.38))
                    .foregroundStyle(Palette.frameNumber)
            }
        }
        .frame(width: size, height: size)
        .clipShape(Circle())
        .overlay { Circle().strokeBorder(Palette.rim, lineWidth: 1) }
        .task { store.loadPortrait(person: person, group: group) }
        .accessibilityHidden(true)
    }
}
