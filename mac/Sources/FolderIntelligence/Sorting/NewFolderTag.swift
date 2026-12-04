import SwiftUI

/// "new": the folder does not exist yet and is made when the file moves.
struct NewFolderTag: View {
    var body: some View {
        Text(String(localized: "new folder"))
            .font(.system(size: 10.5, weight: .medium))
            .foregroundStyle(Palette.muted)
            .padding(.horizontal, 6)
            .padding(.vertical, 1.5)
            .overlay { Capsule().strokeBorder(Palette.hairline) }
    }
}
